# California Grid-Scale Battery Storage Valuation

This project compares 40 MWh and 80 MWh configurations at a 20 MW site using 2025 CAISO SP15 day-ahead hourly prices. The model buys charging energy during the lowest-priced hours before 6 p.m., then discharges at 10 MW or 20 MW during the same four-hour evening commitment. It includes charging losses and an assumed capacity payment of $5/kW-month.

The original study estimated about $546,000 in incremental annual energy margin and $600,000 in assumed annual capacity payments. Over 15 years at an 8% discount rate, those cash flows imply an upgrade break-even price of about $9.81 million.

## Run

```bash
python -m pip install -r requirements.txt
python annual_data.py
```

The first run downloads the CAISO data and saves monthly price caches in `outputs/`. It also writes the daily results and monthly summary CSVs there. Historical prices and fixed dispatch and payment assumptions make this a scenario analysis.
