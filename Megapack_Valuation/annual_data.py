from pathlib import Path

from math import ceil

import gridstatus
import pandas as pd

folder = Path(__file__).resolve().parent / "outputs"
folder.mkdir(parents=True,exist_ok=True)

caiso=gridstatus.CAISO()
site_limit_mw=20
daily_results=[] #creates list

def charging_cost(before_6pm, capacity_mwh, efficiency): #defines a function charging_cost with three inputs
    energy_to_buy = capacity_mwh / efficiency #finds the amoutn of energy needed to supply 40 or 80 MWh
    hours_needed = ceil(energy_to_buy / site_limit_mw) #ciel rounds up to the next whole number

    cheapest = before_6pm.nsmallest(hours_needed, "LMP").copy() #selects three of the smallest pprices from LMP
    purchases = [site_limit_mw] * hours_needed #gives [20, 20, 20]
    purchases[-1] = energy_to_buy - site_limit_mw * (hours_needed - 1) #purchases[-1] selects the last index
    #since prices are ordered from from cheapest to most expensive, we want the last index with the less MWh to have the highest power


    cheapest["MWh bought"] = purchases #makes a column called "MWh bought" to the cheapest table
    return (cheapest["LMP"] * cheapest["MWh bought"]).sum() #finds the total amount bought in dollars and sums across the rows

for month in range(1,13): #the end is the boundary to stop before so this will start at 1 go to 12
    start=pd.Timestamp(year=2025, month=month, day=1) #woudl start first at (year=2025, month=1, day=1)
    end=start+pd.DateOffset(months=1) #offsets date by one month
    month_name=start.strftime("%Y-%m") #turns date into the from 2025-01, %Y means 4 digit year and %m means two digit month
    price_file=folder / f"SP15_prices_{month_name}.csv"

    if price_file.exists():
        prices=pd.read_csv(price_file)
    else:
        prices=caiso.get_lmp(date=start.strftime("%Y-%m-%d"),end=end.strftime("%Y-%m-%d"), market="DAY_AHEAD_HOURLY", locations=["TH_SP15_GEN-APND"])

    prices.columns=prices.columns.str.strip() #removes extra spaces from the start and end of every column name
    prices=prices[['Interval Start', 'LMP']].copy() #creates a table with the column Interval Start and LMP
    prices['LMP']=pd.to_numeric(prices['LMP'],errors='raise') #if LMP is not recognized as a numeric value then it raises an eroor
    prices['Interval Start']=pd.to_datetime(prices['Interval Start'], utc=True).dt.tz_convert("America/Los_Angeles")
    prices=prices.sort_values('Interval Start')
    expected = pd.date_range(
        start=start,
        end=end,
        freq="h",
        inclusive="left",
        tz="America/Los_Angeles",
        )
    actual = pd.DatetimeIndex(prices["Interval Start"])
    if not actual.equals(expected) or prices["LMP"].isna().any():
        raise ValueError(f"Check for missing hours, duplicate hours, or missing prices in {month_name}")
    if not price_file.exists():
        prices.to_csv(price_file, index=False)

    for date, day in prices.groupby(prices["Interval Start"].dt.date):
        hour = day["Interval Start"].dt.hour
        before_6pm = day.loc[hour < 18]
        evening = day.loc[hour.between(18, 21)]

        small_cost = charging_cost(before_6pm, 40, 0.92)
        large_cost = charging_cost(before_6pm, 80, 0.937)

        small_sales = (evening["LMP"] * 10).sum()
        large_sales = (evening["LMP"] * 20).sum()

        daily_results.append({
            "Date": date,
            "Small charging cost ($)": small_cost,
            "Large charging cost ($)": large_cost,
            "Small sales ($)": small_sales,
            "Large sales ($)": large_sales,
            "Small margin ($)": small_sales - small_cost,
            "Large margin ($)": large_sales - large_cost,
        })

    print(f"Finished {month_name}: {len(prices)} hourly prices")


daily = pd.DataFrame(daily_results)
daily["Date"] = pd.to_datetime(daily["Date"])
daily["Month"] = daily["Date"].dt.to_period("M")

daily["Extra sales ($)"] = daily["Large sales ($)"] - daily["Small sales ($)"]
daily["Extra charging cost ($)"] = (
    daily["Large charging cost ($)"] - daily["Small charging cost ($)"]
)
daily["Extra energy margin ($)"] = daily["Large margin ($)"] - daily["Small margin ($)"]

monthly = daily.groupby("Month")[
    ["Extra sales ($)", "Extra charging cost ($)", "Extra energy margin ($)"]
].sum()

# Extra 10 MW contracted × 1,000 kW/MW × assumed $5/kW-month.
monthly["Extra capacity payment ($)"] = (20 - 10) * 1000 * 5
monthly["Total extra contribution ($)"] = (
    monthly["Extra energy margin ($)"] + monthly["Extra capacity payment ($)"]
)

daily.to_csv(folder / "Megapack_2025_daily_results.csv", index=False)
monthly.to_csv(folder / "Megapack_2025_monthly_summary.csv")

print(monthly.round(2).to_string())
print("Days modeled:", len(daily))
print("Annual extra energy margin ($):", round(monthly["Extra energy margin ($)"].sum(), 2))
print("Annual extra capacity payment ($):", round(monthly["Extra capacity payment ($)"].sum(), 2))
print("Results saved in:", folder)
