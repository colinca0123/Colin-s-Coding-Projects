# Battery Cell Degradation & Failure Investigation

This portfolio project uses NASA Ames lab data to answer two engineering questions. Which cells crossed a capacity qualification limit first? Does the order change when capacity is measured relative to each cell's starting point?

## Open or reproduce

- Open `results/Cell_Reliability_Dashboard.html` in a browser. It works offline. Use the dropdown to select a cell or compare the two cells tested at a 2.5 V discharge cutoff.
- Read `results/Cell_Reliability_Report.pdf` for the decision, evidence, and suggested follow-up.
- Run the pipeline from this directory with Python 3.10+.

```sh
python -m pip install -r requirements.txt
python analyze.py
python make_report.py
```

No download is required. The pipeline uses the included CSV extracts and checks each capacity value against a second extract of the same NASA dataset. This cross-check verifies transcription and alignment. Both extracts trace back to the same physical experiments.

## Reproduce the key finding yourself

1. Open `results/cell_summary.csv`. The rated capacity is 2.0 Ah, so 70% is 1.40 Ah. B0018 starts a run below the limit on cycle 97. The third consecutive qualifying discharge is cycle 99, when the crossing can first be confirmed. B0006 crosses on 109 and can be confirmed on 111. B0007 ends observation at 168 without a sustained crossing.
2. Filter `results/discharge_metrics.csv` to cycle 97 and the cells B0006 and B0018. Divide each capacity by its own median of cycles 1–5, from `cell_summary.csv`. B0006 retains about 72.1%, and B0018 retains about 75.9%. B0018 crossed the absolute limit earlier while B0006 had lost the larger fraction of its starting capacity.
3. Open `results/case_windows.csv`. Compare medians for cycles 1–20 and 78–97. Check the EIS sample counts before interpreting the differences. B0006 has just two early-window cycle bins, which limits confidence in its apparent increase in fitted charge-transfer resistance.
4. Try a sensitivity check in a copy of the project. Change `LIMIT_AH` in `analyze.py` from `0.70 * RATED_AH` to `0.80 * RATED_AH` and rerun **only** `analyze.py`. Inspect the new `cell_summary.csv`. Why does moving the limit move the crossing cycles? The original NASA criterion and the supplied report use 70%. Restore the original setting and rerun both scripts afterward.

## Interview walkthrough

**What is the failure?** Failure is an observed capacity criterion crossing. At 1.40 Ah, the cell delivers 70% of the 2.0 Ah nominal charge capacity under its test. This is a qualification event.

**Why compare B0006 and B0018?** Their documented discharge cutoff matches at 2.5 V. Across the full set, different cutoff voltages can change the delivered capacity and confound comparisons. The matching cutoff provides a more informative descriptive comparison.

**What does the evidence support?** B0018's lower starting capacity gave it less headroom to the fixed limit. B0006 lost more relative capacity by the time B0018 crossed. B0006 also showed a larger temperature increase and a larger apparent change in fitted charge-transfer resistance across the two windows. Sparse early EIS, differences in test history, and the small cohort limit inference about degradation mechanisms.

**What would you do next?** Run replicated, standardized capacity checks at a common current, voltage window and temperature. Collect complete voltage curves and EIS at fixed state of charge and temperature on a consistent schedule. Use a follow-up diagnostic to test a specific mechanism if the standardized measurements support one.

**How did AI fit into the work?** The initial pipeline, dashboard and report were developed with ChatGPT. Once you reproduce the analysis and check the figures, describe the specific validation, interpretation or modifications you performed.

## Inputs, units and outputs

| File | Contents |
| --- | --- |
| `data/discharge.csv` | 636 NASA discharge records extracted by Wondermindimran. Includes operation order, ambient temperature, reported capacity, mean terminal voltage and measured battery temperatures. Original field `eol_cutoff_v` names the experimental discharge cutoff in volts. |
| `data/impedance.csv` | 887 NASA EIS records from the same extraction. `Re_ohms` is fitted electrolyte resistance and `Rct_ohms` is fitted charge-transfer resistance. |
| `data/capacity_check.csv` | Independent capacity extraction published by otwin-core, used only for the row-level cross-check. |
| `results/discharge_metrics.csv` | Tidy per-discharge records, including capacity as a percentage of the 2.0 Ah rating. Mean voltage is a summary over the discharge, so it also reflects discharge duration and sampling. |
| `results/impedance_aligned.csv` | EIS records aligned to the most recent prior discharge by cell and operation order. One EIS record precedes the first discharge and remains unlabeled. |
| `results/cell_summary.csv` | One row per cell with cutoff, capacity, first crossing, confirmation cycle, and status. |
| `results/case_windows.csv` | Matched-cycle diagnostic summaries. Multiple EIS measurements following the same discharge are collapsed to one median per discharge index before the window median. |

The source documentation describes the reported capacity field as discharge to 2.7 V and lists differing experimental discharge cutoffs. The analysis uses the reported capacity as supplied. It does not recompute capacity to a uniform voltage boundary from raw traces. Here `cycle` counts discharge operations, excluding charge and EIS operations. The three-consecutive-cycle rule is a project convention that guards against isolated dips. Three cells crossed under both the first-hit and persistence rules at the same onset cycles.

## Data sources

- B. Saha and K. Goebel (2007), *Battery Data Set*, NASA Ames Prognostics Data Repository, FY08Q4. https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/
- Discharge and impedance extraction and data dictionary. https://github.com/Wondermindimran/Battery_Energy_Storage_System_Performance_Analysis/blob/main/data_dictionary.md
- Discharge CSV. https://github.com/Wondermindimran/Battery_Energy_Storage_System_Performance_Analysis/blob/main/data/clean/clean_discharge.csv
- Impedance CSV. https://github.com/Wondermindimran/Battery_Energy_Storage_System_Performance_Analysis/blob/main/data/clean/clean_impedance.csv
- Capacity cross-check CSV. https://github.com/otwin-core/otwin-hybrid/blob/main/data/battery_soh.csv

## Main result

B0018 crossed the 1.40 Ah qualification threshold at cycle 97, 12 cycles before B0006. Both used a 2.5 V discharge cutoff. At cycle 97, B0006 had lost 27.9% of its starting capacity versus 24.1% for B0018. This comparison separates a fixed qualification limit from fading relative to each cell’s starting capacity.
