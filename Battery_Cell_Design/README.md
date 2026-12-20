# Electrode Thickness and Fast Charging

A PyBaMM Doyle–Fuller–Newman model compares five electrode thicknesses at fixed wound-stack volume. It estimates 10–80% charge time at 2C and the corresponding cell count for a 75 kWh, 96-series pack.

| Relative coating thickness | Charge time (min) | Constant voltage begins (% SOC) | Pack cells |
| --- | ---: | ---: | ---: |
| 0.70× | 28.03 | 53.6 | 4,320 |
| 0.85× | 29.41 | 50.1 | 4,128 |
| 1.00× | 31.37 | 45.2 | 4,032 |
| 1.15× | 34.62 | 38.6 | 3,936 |
| 1.30× | 39.22 | 31.5 | 3,936 |

The table records the original case study results. All five designs exceeded the 23-minute target. The 1.30× design added 4.60 minutes versus 1.15× without reducing cell count.

## Run

```bash
python -m pip install -r requirements.txt
python pybamm_stack_study.py
```

The script writes `pybamm_stack_results.csv` beside the source. In Spyder, open the script and press F5. The simulation uses Chen2020 parameters, gross cell energy, and an isothermal model. It assumes unconstrained charger current and excludes thermal limits, plating and aging.
