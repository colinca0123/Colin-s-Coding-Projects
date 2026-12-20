"""Run the five-design battery stack study in Spyder with F5.

Requires PyBaMM, NumPy, and SciPy. Results are written alongside this script.
The model is isothermal. Pack sizing uses gross cell energy and assumes
unconstrained charger current. The 80% endpoint uses coulomb counting
from 10% initial model SOC with the measured low-rate reference capacity.
"""

import csv
import math
from pathlib import Path

import numpy as np
import pybamm
from scipy.integrate import trapezoid

SCALES = (0.70, 0.85, 1.00, 1.15, 1.30)
ANODE_UM, CATHODE_UM = 85.2, 75.6
INACTIVE_UM = 12.0 + (12.0 + 16.0) / 2  # Separator and shared current collectors
SERIES_CELLS = 96
TARGET_WH = 75_000
CHARGE_TARGET_MIN = 23.0
V_MAX = 4.2
V_MIN = 2.5
CHARGE_C_RATE = 2.0  # Current in amps is twice the numerical capacity in Ah.


def geometry(scale):
    """Hold wound stack volume constant using an equivalent continuous area."""
    baseline_pitch = ANODE_UM + CATHODE_UM + INACTIVE_UM
    pitch = scale * (ANODE_UM + CATHODE_UM) + INACTIVE_UM
    area_ratio = baseline_pitch / pitch
    return area_ratio, scale * area_ratio


def dfn_model(scale):
    """Isothermal Doyle–Fuller–Newman model using PyBaMM's Chen2020 data."""
    area_ratio, active_ratio = geometry(scale)
    params = pybamm.ParameterValues("Chen2020")
    params.update({
        "Negative electrode thickness [m]": scale * ANODE_UM * 1e-6,
        "Positive electrode thickness [m]": scale * CATHODE_UM * 1e-6,
        "Electrode height [m]": params["Electrode height [m]"] * area_ratio,
    })
    estimated_capacity = params["Nominal cell capacity [A.h]"] * active_ratio

    def solve(steps, initial_soc, period="2 seconds"):
        experiment = pybamm.Experiment([tuple(steps)], period=period)
        simulator = pybamm.Simulation(
            pybamm.lithium_ion.DFN({"thermal": "isothermal"}),
            parameter_values=params,
            experiment=experiment,
            solver=pybamm.CasadiSolver(mode="safe", rtol=1e-6, atol=1e-7),
        )
        return simulator.solve(initial_soc=initial_soc)

    def discharge(current, hours):
        step = f"Discharge at {current:.8f} A for {hours} hours or until {V_MIN} V"
        return solve([step], 1.0, period="30 seconds")

    reference = discharge(estimated_capacity / 20, 30)
    if float(reference["Voltage [V]"].entries.ravel()[-1]) > V_MIN + 0.01:
        raise RuntimeError(f"Scale {scale:.2f}: low-rate discharge ended above the voltage cutoff")
    capacity = float(reference["Discharge capacity [A.h]"].entries[-1])
    loaded = discharge(capacity / 5, 8)
    voltage = loaded["Voltage [V]"].entries.ravel()
    current = loaded["Current [A]"].entries.ravel()
    energy = trapezoid(voltage * current, loaded.t) / 3600

    charge = solve([
        f"Charge at {CHARGE_C_RATE * capacity:.8f} A until {V_MAX} V",
        f"Hold at {V_MAX} V until {capacity / 50:.8f} A",
    ], 0.10)
    charge_capacity = charge["Discharge capacity [A.h]"].entries.ravel()
    added_ah = charge_capacity[0] - charge_capacity
    if added_ah[-1] < 0.70 * capacity:
        raise RuntimeError(f"Scale {scale:.2f}: target charge increment was not reached")
    minutes = np.interp(0.70 * capacity, added_ah, charge.t) / 60
    cc_step = charge.cycles[0].steps[0]
    cc_capacity = cc_step["Discharge capacity [A.h]"].entries.ravel()
    cc_to_cv = 10 + 100 * (cc_capacity[0] - cc_capacity[-1]) / capacity
    return capacity, float(energy), float(minutes), float(cc_to_cv)


def main():
    print(f"PyBaMM {pybamm.__version__} | Fixed-volume electrode thickness sweep")
    rows = []
    for scale in SCALES:
        print(f"Solving {scale:.2f}x electrode thickness...", flush=True)
        area_ratio, active_ratio = geometry(scale)
        try:
            capacity, energy, minutes, cc_to_cv = dfn_model(scale)
        except (pybamm.SolverError, RuntimeError) as error:
            print(f"  Run incomplete: {error}")
            continue

        parallel = math.ceil(TARGET_WH / (SERIES_CELLS * energy))
        passes_target = minutes <= CHARGE_TARGET_MIN
        rows.append({
            "thickness_scale": scale,
            "anode_um": round(ANODE_UM * scale, 3),
            "cathode_um": round(CATHODE_UM * scale, 3),
            "relative_coated_area": round(area_ratio, 6),
            "relative_active_volume": round(active_ratio, 6),
            "capacity_ah": round(capacity, 6),
            "discharge_energy_wh": round(energy, 6),
            "charge_10_to_80_min": round(minutes, 6),
            "cv_onset_soc_pct": round(cc_to_cv, 6),
            "series_cells": SERIES_CELLS,
            "parallel_cells": parallel,
            "total_cells": SERIES_CELLS * parallel,
            "meets_charge_target": passes_target,
        })
        print(f"  {capacity:.2f} Ah | {energy:.2f} Wh | {minutes:.2f} min | "
              f"{SERIES_CELLS * parallel:,} cells | {SERIES_CELLS * parallel * energy / 1000:.2f} kWh")

    if not rows:
        raise RuntimeError("No design completed. See solver messages above.")
    if len(rows) < len(SCALES):
        print(f"Completed {len(rows)} of {len(SCALES)} cases. The CSV contains completed cases.")

    output = Path(__file__).resolve().with_name("pybamm_stack_results.csv")
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

    passing = [row for row in rows if row["meets_charge_target"]]
    if passing:
        best = min(passing, key=lambda row: (row["total_cells"], row["charge_10_to_80_min"]))
        print(f'Lowest completed cell count within the {CHARGE_TARGET_MIN:g} min target: '
              f'{best["thickness_scale"]:.2f}x thickness, {best["total_cells"]:,} cells.')
    else:
        print("All completed designs exceeded the charge target.")
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
