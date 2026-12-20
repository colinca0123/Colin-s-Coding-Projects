"""Reproduce the NASA battery aging analysis and regenerate the offline dashboard."""
from pathlib import Path
import base64
import html
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
RATED_AH = 2.0
LIMIT_AH = 0.70 * RATED_AH
PERSISTENCE = 3
CUTOFFS = {"B0005": 2.7, "B0006": 2.5, "B0007": 2.2, "B0018": 2.5}
COLORS = dict(zip(CUTOFFS, ["#2764ae", "#b34726", "#68738d", "#087f70"]))
PAIR = ["B0006", "B0018"]

plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.labelcolor": "#26354b",
                     "text.color": "#172940", "axes.edgecolor": "#95a4b6",
                     "xtick.color": "#26354b", "ytick.color": "#26354b"})


def first_run(capacity, limit=LIMIT_AH, length=PERSISTENCE):
    """Return the first index of the first qualifying consecutive run."""
    below = capacity.le(limit).rolling(length).sum().eq(length)
    positions = np.flatnonzero(below)
    return int(capacity.index[positions[0] - length + 1]) if len(positions) else None


def load_inputs():
    discharge = pd.read_csv(ROOT / "data/discharge.csv").rename(columns={
        "battery_id": "cell", "cycle_index": "operation", "discharge_cycle_num": "cycle",
        "ambient_temp_c": "ambient_c", "capacity_ahr": "capacity_ah",
        "voltage_mean": "mean_voltage_v", "temp_max_c": "peak_temp_c",
        "temp_mean_c": "mean_temp_c",
    }).drop(columns="eol_cutoff_v").sort_values(["cell", "cycle"])
    independent = pd.read_csv(ROOT / "data/capacity_check.csv").rename(columns={
        "Battery": "cell", "id_cycle": "cycle", "Capacity": "capacity_check_ah",
    })
    merged = discharge.merge(independent, how="outer", on=["cell", "cycle"],
                             validate="one_to_one", indicator=True)
    if not merged["_merge"].eq("both").all():
        raise ValueError("Capacity extracts differ in which cell-cycles they cover")
    if not np.allclose(merged["capacity_ah"], merged["capacity_check_ah"], rtol=0, atol=1e-10):
        raise ValueError("Capacity extracts disagree")
    for cell, group in discharge.groupby("cell"):
        if group["cycle"].tolist() != list(range(1, len(group) + 1)):
            raise ValueError(f"{cell} has missing or duplicate discharge cycles")
        if not group["operation"].is_monotonic_increasing or group["operation"].duplicated().any():
            raise ValueError(f"{cell} has invalid discharge operation order")

    eis = pd.read_csv(ROOT / "data/impedance.csv").rename(columns={
        "battery_id": "cell", "cycle_index": "operation", "imp_cycle_num": "eis_measurement",
        "Re_ohms": "re_ohm", "Rct_ohms": "rct_ohm",
    })
    for resistance in ["re_ohm", "rct_ohm"]:
        eis[resistance] = eis[resistance].where(np.isfinite(eis[resistance]) & eis[resistance].gt(0))
    # Place each EIS operation after the most recent recorded discharge.
    eis = pd.merge_asof(eis.sort_values("operation"),
                        discharge[["cell", "operation", "cycle"]].sort_values("operation"),
                        on="operation", by="cell", direction="backward")
    return discharge, eis


def summarize(discharge):
    records = []
    for cell, group in discharge.groupby("cell"):
        capacity = group.set_index("cycle")["capacity_ah"]
        initial = capacity.iloc[:5].median()
        crossing = first_run(capacity)
        records.append({
            "cell": cell, "cutoff_v": CUTOFFS[cell], "discharges": len(group),
            "initial_5_median_ah": initial, "latest_ah": capacity.iloc[-1],
            "latest_pct_of_rating": capacity.iloc[-1] / RATED_AH * 100,
            "capacity_fade_pct_vs_initial": (1 - capacity.iloc[-1] / initial) * 100,
            "first_below_cycle": first_run(capacity, length=1),
            "persistent_eol_cycle": crossing,
            "confirmed_at_cycle": crossing + PERSISTENCE - 1 if crossing is not None else None,
            "status": "Threshold crossed" if crossing is not None else "No sustained crossing observed",
        })
    return pd.DataFrame(records).set_index("cell")


def case_windows(discharge, eis, eol):
    early = (1, 20)
    late = (int(eol) - 19, int(eol))
    rows = []
    for cell in PAIR:
        for name, (left, right) in [("Early", early), ("Near earlier crossing", late)]:
            d = discharge[discharge.cell.eq(cell) & discharge.cycle.between(left, right)]
            e = eis[eis.cell.eq(cell) & eis.cycle.between(left, right)]
            # Reduce repeat EIS operations to one median per discharge index.
            rct = e.groupby("cycle")["rct_ohm"].median().dropna() * 1000
            rows.append({
                "cell": cell, "window": name, "start_cycle": left, "end_cycle": right,
                "discharges": len(d), "eis_cycle_bins": len(rct),
                "median_capacity_ah": d.capacity_ah.median(),
                "median_peak_temp_c": d.peak_temp_c.median(),
                "median_ambient_c": d.ambient_c.median(),
                "median_discharge_voltage_v": d.mean_voltage_v.median(),
                "median_rct_mohm": rct.median() if len(rct) else np.nan,
            })
    return pd.DataFrame(rows)


def plot_capacity(discharge, summary, cells):
    fig, ax = plt.subplots(figsize=(8, 3.55), layout="constrained")
    for cell in cells:
        d = discharge[discharge.cell.eq(cell)]
        ax.plot(d.cycle, d.capacity_ah, color=COLORS[cell], lw=1.7,
                label=f"{cell}  ({CUTOFFS[cell]:.1f} V cutoff)")
        event = summary.at[cell, "persistent_eol_cycle"]
        if pd.notna(event):
            y = d.loc[d.cycle.eq(event), "capacity_ah"].iloc[0]
            ax.scatter(event, y, s=42, color=COLORS[cell], zorder=4,
                       edgecolor="white", linewidth=0.7)
    ax.axhline(LIMIT_AH, color="#445469", ls="--", lw=1, label=f"{LIMIT_AH:.2f} Ah criterion")
    ax.set(xlabel="Discharge cycle", ylabel="Delivered capacity (Ah)")
    ax.grid(axis="y", color="#e3e9ef")
    ax.legend(loc="upper right", frameon=False, fontsize=8, ncol=2)
    return fig


def plot_diagnostics(discharge, eis, cells):
    fig, axes = plt.subplots(3, 1, figsize=(8, 5.2), sharex=True, layout="constrained")
    for cell in cells:
        d = discharge[discharge.cell.eq(cell)]
        resistance = eis[eis.cell.eq(cell)].dropna(subset=["cycle"])
        rct = resistance.groupby("cycle")["rct_ohm"].median().dropna()
        axes[0].plot(d.cycle, d.peak_temp_c, lw=1, color=COLORS[cell], label=cell)
        axes[1].plot(d.cycle, d.mean_voltage_v, lw=1, color=COLORS[cell])
        axes[2].scatter(rct.index, 1000 * rct, s=11, alpha=0.8, color=COLORS[cell])
    for ax, label in zip(axes, ["Peak temp. (°C)", "Mean voltage (V)", "EIS Rct (mΩ)"]):
        ax.set_ylabel(label)
        ax.grid(axis="y", color="#e3e9ef")
    axes[0].legend(frameon=False, loc="upper left", ncol=len(cells), fontsize=8)
    axes[-1].set_xlabel("Discharge cycle")
    return fig


def save_chart(fig, path):
    fig.savefig(path, dpi=180, facecolor="white")


def image_tag(fig, alt):
    buffer = io.BytesIO()
    fig.savefig(buffer, format="svg", facecolor="white")
    plt.close(fig)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{encoded}" alt="{html.escape(alt)}">'


def build_dashboard(discharge, eis, summary):
    views = {"All cells": list(CUTOFFS), "2.5 V comparison": PAIR}
    views.update({cell: [cell] for cell in CUTOFFS})
    options, sections = [], []
    for i, (name, cells) in enumerate(views.items()):
        options.append(f'<option value="{i}">{html.escape(name)}</option>')
        hidden = " hidden" if i else ""
        table = summary.loc[cells, ["cutoff_v", "discharges", "latest_ah", "persistent_eol_cycle", "status"]].copy()
        table["persistent_eol_cycle"] = table["persistent_eol_cycle"].astype("Int64")
        table.columns = ["Cutoff (V)", "Discharges", "Latest (Ah)", "Threshold cycle", "Status"]
        table.index.name = "Cell"
        sections.append(
            f'<section data-view="{i}"{hidden}>'
            + table.to_html(border=0, formatters={"Latest (Ah)": "{:.3f}".format}, na_rep="—").replace("&lt;NA&gt;", "—")
            + "<h2>Capacity fade</h2>"
            + image_tag(plot_capacity(discharge, summary, cells), f"Capacity by cycle, {name}")
            + "<h2>Diagnostic trends</h2>"
            + image_tag(plot_diagnostics(discharge, eis, cells), f"Peak temperature, mean discharge voltage and charge-transfer resistance, {name}")
            + "</section>"
        )
    template = (ROOT / "dashboard_template.html").read_text(encoding="utf-8")
    return (template.replace("{{OPTIONS}}", "".join(options))
            .replace("{{VIEWS}}", "".join(sections))
            .replace("{{LIMIT}}", f"{LIMIT_AH:.2f}")
            .replace("{{PERCENT}}", f"{LIMIT_AH / RATED_AH:.0%}".rstrip("%")))


def main():
    OUT.mkdir(exist_ok=True)
    discharge, eis = load_inputs()
    summary = summarize(discharge)
    early = summary.loc[PAIR, "persistent_eol_cycle"].min()
    case = case_windows(discharge, eis, early)
    discharge["capacity_pct_of_rating"] = discharge.capacity_ah / RATED_AH * 100
    discharge.to_csv(OUT / "discharge_metrics.csv", index=False)
    eis.to_csv(OUT / "impedance_aligned.csv", index=False)
    summary.to_csv(OUT / "cell_summary.csv")
    case.to_csv(OUT / "case_windows.csv", index=False)
    fig = plot_capacity(discharge, summary, list(CUTOFFS))
    save_chart(fig, OUT / "capacity_fade.png")
    plt.close(fig)
    fig = plot_diagnostics(discharge, eis, PAIR)
    save_chart(fig, OUT / "matched_pair_diagnostics.png")
    plt.close(fig)
    (OUT / "Cell_Reliability_Dashboard.html").write_text(
        build_dashboard(discharge, eis, summary), encoding="utf-8")
    print(summary.to_string())
    print(case.to_string(index=False))


if __name__ == "__main__":
    main()
