# Data Center Interconnection and Flexible Load Study

This project uses OpenDSS and Python to test whether a 13.8 kV distribution feeder can serve a proposed **3 MW data center** alongside existing customers. It also tests whether a larger **3.45 MW** load could connect under a flexible operating limit that changes with existing feeder demand.

## Model and screening limits

The model represents a balanced three-phase source feeding a single 5 km line. The existing customers and the data center are both connected at the far end. The existing load is modeled at 0.95 power factor, and the data center at 0.98. Two snapshots represent peak and off-peak conditions, with **1.00 MW** and **0.50 MW** of existing demand, respectively.

Each run checks the voltage at the customer bus and the highest phase current at either end of the feeder. The study uses a minimum customer voltage of **0.95 per unit** (95% of nominal) and an assumed feeder rating of **200 A**.

## Results

| Existing load | Data-center load | Customer voltage (pu) | Highest feeder current (A) | Result |
| ---: | ---: | ---: | ---: | --- |
| 1.00 MW | 0.00 MW | 0.98868 | — | Existing-load voltage baseline |
| 1.00 MW | 3.00 MW | 0.95655 | 179.7 | Passes both checks |
| 1.00 MW | 3.25 MW | 0.95373 | 191.4 | Passes both checks |
| 1.00 MW | 3.40 MW | 0.95204 | 198.5 | Passes both checks |
| 1.00 MW | 3.45 MW | 0.95147 | 200.8 | Passes voltage and exceeds the current limit |
| 0.50 MW | 3.45 MW | Pass | Pass | Passes both checks |

An em dash indicates an unrecorded current reading. The off-peak run was recorded as pass or fail.

The proposed **3.00 MW connection passes at peak demand**. The largest tested load that passed both peak checks was **3.40 MW**. At **3.45 MW**, voltage was still above the minimum, but current exceeded the assumed rating. **Feeder current was the first limit reached.**

## Flexible connection

A flexible connection lets the utility vary how much power the data center can draw based on the feeder's available capacity. The two tested operating points suggest the following limits:

| Modeled condition | Existing demand | Data-center limit |
| --- | ---: | ---: |
| Peak | 1.00 MW | 3.40 MW |
| Off-peak | 0.50 MW | 3.45 MW |

The off-peak test shows that **3.45 MW can pass on the same feeder when existing demand is lower**. During the modeled peak, the data center could shift or curtail **50 kW** of demand to stay within the tested 3.40 MW cap. That peak case has only **1.5 A** of current headroom.

The model uses a synthetic feeder, assumed screening limits, and two steady-state snapshots. A utility would need actual feeder and load data, an operating margin, and a control scheme before adopting a flexible connection. A time-series study would help estimate how often and for how long the cap would apply.

## Run the study

From this project folder, install OpenDSSDirect.py and run the model:

```bash
python -m pip install OpenDSSDirect.py
python data_center_study.py
```

You can also open the script in Spyder and press **F5**. To reproduce the scenarios, edit the `kW` setting in `Load.Existing` and `Load.DataCenter`. For example, use `1000` and `3450` for the peak expansion case, then change the existing load to `500` for the off-peak case.
