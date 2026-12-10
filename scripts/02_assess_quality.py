"""02_assess_quality.py: pre-integration data quality assessment
(accuracy, completeness, timeliness, consistency) for the three raw datasets.

Run from the repo root:  python scripts/02_assess_quality.py
"""
# %% Cell 1: setup, paths, helpers
from pathlib import Path

import pandas as pd


def find_root() -> Path:
    try:
        return Path(__file__).resolve().parents[1]
    except (NameError, IndexError):  # cell by cell, or file not saved yet
        here = Path.cwd().resolve()
        for p in [here, *here.parents]:
            if (p / "scripts").is_dir():
                return p
        raise SystemExit("Open the repo root folder in VS Code first.")


ROOT = find_root()
RAW = ROOT / "data" / "raw"
RESULTS_DIR = ROOT / "results"

# (raw file, cleaned file used only until the raw files are uploaded)
INPUTS = {
    "flights": (RAW / "T_ONTIME_REPORTING.csv", ROOT / "flights_ord_jan2026_clean.csv"),
    "airports": (RAW / "airports.dat", ROOT / "airports_ord_clean.csv"),
    "weather": (RAW / "noaa_lcd_ord_2026.csv", ROOT / "weather_ord_jan2026_clean.csv"),
}


def pick(name: str) -> Path:
    raw, cleaned = INPUTS[name]
    if raw.exists():
        return raw
    print(f"WARNING: {raw.relative_to(ROOT)} not found, using the CLEANED file "
          f"{cleaned.name}. Results are NOT a pre-cleaning assessment.")
    return cleaned


RESULTS = []


def report(dataset, dimension, check, value, note=""):
    RESULTS.append({"dataset": dataset, "dimension": dimension,
                    "check": check, "value": value, "note": note})
    print(f"[{dataset}/{dimension}] {check}: {value}" + (f"  ({note})" if note else ""))


print("ROOT:", ROOT)

# %% Cell 2: flights - completeness, accuracy, consistency, timeliness
D = "flights"
FLIGHTS_PATH = pick(D)
flights = pd.read_csv(FLIGHTS_PATH, low_memory=False)
report(D, "completeness", "rows", f"{len(flights):,}", FLIGHTS_PATH.name)

# Completeness
for col, n in flights.isna().sum().items():
    if n:
        report(D, "completeness", f"missing {col}", f"{n:,} ({n / len(flights):.1%})")
cancelled = flights["CANCELLED"].eq(1)
report(D, "completeness", "non-cancelled flights missing DEP_DELAY",
       int((~cancelled & flights["DEP_DELAY"].isna()).sum()))

# Accuracy
t = flights["CRS_DEP_TIME"]
bad_time = t.notna() & ~(t.between(0, 2359) & (t % 100 < 60))
report(D, "accuracy", "CRS_DEP_TIME not a valid HHMM time", int(bad_time.sum()))
delay = flights["DEP_DELAY"]
report(D, "accuracy", "DEP_DELAY min / max (minutes)", f"{delay.min():.0f} / {delay.max():.0f}")
report(D, "accuracy", "DEP_DELAY beyond +/-720 min (12 h)", int((delay.abs() > 720).sum()),
       "possible outliers, review before removing")
has_delay = delay.notna()
flag_mismatch = flights.loc[has_delay, "DEP_DEL15"] != (delay[has_delay] >= 15).astype(float)
report(D, "accuracy", "DEP_DEL15 disagrees with DEP_DELAY >= 15", int(flag_mismatch.sum()))
code_ok = (flights["ORIGIN"].astype(str).str.fullmatch(r"[A-Z]{3}")
           & flights["DEST"].astype(str).str.fullmatch(r"[A-Z]{3}"))
report(D, "accuracy", "ORIGIN/DEST not a 3-letter uppercase code", int((~code_ok).sum()))

# Consistency
report(D, "consistency", "fully duplicated rows", int(flights.duplicated().sum()))
key = ["FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM", "CRS_DEP_TIME", "ORIGIN", "DEST"]
report(D, "consistency", "duplicate flights (date, carrier, flight no., time, origin, dest)",
       int(flights.duplicated(key).sum()))
iso = flights["FL_DATE"].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}")
report(D, "consistency", "FL_DATE not in YYYY-MM-DD format", int((~iso).sum()))
for c in ["ORIGIN", "DEST"]:
    s = flights[c].astype(str)
    report(D, "consistency", f"{c} with stray spaces or lowercase",
           int((s != s.str.strip().str.upper()).sum()))
report(D, "consistency", "cancelled flights that still have DEP_DELAY",
       int((cancelled & flights["DEP_DELAY"].notna()).sum()))
report(D, "consistency", "cancelled flights that still have DEP_TIME",
       int((cancelled & flights["DEP_TIME"].notna()).sum()))
report(D, "consistency", "cancelled flights without CANCELLATION_CODE",
       int((cancelled & flights["CANCELLATION_CODE"].isna()).sum()))
report(D, "consistency", "non-cancelled flights with CANCELLATION_CODE",
       int((~cancelled & flights["CANCELLATION_CODE"].notna()).sum()))

# Timeliness
dates = pd.to_datetime(flights["FL_DATE"], format="mixed", errors="coerce").dt.normalize()
report(D, "timeliness", "FL_DATE unparseable", int(dates.isna().sum()))
report(D, "timeliness", "FL_DATE range", f"{dates.min().date()} to {dates.max().date()}")
expected_days = pd.date_range(dates.min(), dates.max())
report(D, "timeliness", "days in range with no flights",
       len(expected_days.difference(dates.dropna().unique())))


# %% Cell 3: airports - completeness, accuracy, consistency, timeliness
D = "airports"
AIRPORTS_PATH = pick(D)
AIRPORT_COLS = ["airport_id", "name", "city", "country", "iata", "icao", "latitude",
                "longitude", "altitude_ft", "utc_offset", "dst", "timezone", "type", "source"]
if AIRPORTS_PATH.suffix == ".dat" or AIRPORTS_PATH.name.endswith(".dat.txt"):
    airports = pd.read_csv(AIRPORTS_PATH, header=None, names=AIRPORT_COLS, na_values=r"\N")
else:  # cleaned file already has a header
    airports = pd.read_csv(AIRPORTS_PATH)
report(D, "completeness", "rows", f"{len(airports):,}", AIRPORTS_PATH.name)
for col in ["iata", "icao", "timezone"]:
    if col in airports:
        n = int(airports[col].isna().sum())
        report(D, "completeness", f"missing {col}", f"{n:,} ({n / len(airports):.1%})")
ord_rows = airports[airports["iata"].astype(str).str.strip().str.upper().eq("ORD")]
report(D, "completeness", "ORD record has iata, icao, name, lat, lon, timezone",
       bool(len(ord_rows) == 1 and ord_rows[["iata", "icao", "name", "latitude",
                                              "longitude", "timezone"]].notna().all().all()))

if "latitude" in airports:
    report(D, "accuracy", "latitude outside -90..90 or longitude outside -180..180",
           int((~airports["latitude"].between(-90, 90) | ~airports["longitude"].between(-180, 180)).sum()))
iata = airports["iata"].dropna().astype(str)
report(D, "accuracy", "iata not a 3-letter uppercase code", int((~iata.str.fullmatch(r"[A-Z]{3}")).sum()),
       "e.g. codes that contain digits")
if len(ord_rows) == 1:
    r = ord_rows.iloc[0]
    report(D, "accuracy", "ORD latitude / longitude", f"{r['latitude']:.4f} / {r['longitude']:.4f}",
           "compare with the real O'Hare location (about 41.98, -87.90)")

if "airport_id" in airports:
    report(D, "consistency", "duplicate airport_id", int(airports["airport_id"].duplicated().sum()))
report(D, "consistency", "duplicate iata codes (non-missing)", int(iata.duplicated().sum()))
report(D, "consistency", "ORD records", len(ord_rows), "must be exactly 1 for the join")
report(D, "consistency", "iata with stray spaces or lowercase", int((iata != iata.str.strip().str.upper()).sum()))

report(D, "timeliness", "date field in the file", "none",
       "static snapshot; last update of OpenFlights not verified, airport locations rarely change")


# %% Cell 4: weather - completeness, accuracy, consistency, timeliness
D = "weather"
WEATHER_PATH = pick(D)
weather = pd.read_csv(WEATHER_PATH, low_memory=False)
weather["DATE"] = pd.to_datetime(weather["DATE"], errors="coerce")
FIELDS = ["HourlyDryBulbTemperature", "HourlyPrecipitation", "HourlyWindSpeed", "HourlyVisibility"]
report(D, "completeness", "rows x columns", f"{len(weather):,} x {weather.shape[1]}", WEATHER_PATH.name)
report(D, "completeness", "stations", weather["STATION"].nunique())
jan = weather[(weather["DATE"] >= "2026-01-01") & (weather["DATE"] < "2026-02-01")]
report(D, "completeness", "rows in January 2026", f"{len(jan):,}")
for c in FIELDS:
    n = int(jan[c].isna().sum())
    report(D, "completeness", f"January rows missing {c}", f"{n:,} ({n / len(jan):.1%})")
no_reading = ~jan[FIELDS].notna().any(axis=1)
report(D, "completeness", "January rows with none of the 4 fields", int(no_reading.sum()),
       "types: " + str(jan.loc[no_reading, "REPORT_TYPE"].value_counts().to_dict()))

prec = jan["HourlyPrecipitation"].dropna().astype(str)
report(D, "accuracy", "HourlyPrecipitation non-numeric values", int((~prec.str.fullmatch(r"-?\d+(\.\d+)?")).sum()),
       "T = trace amount, must be converted before analysis")
num = jan[["HourlyDryBulbTemperature", "HourlyWindSpeed", "HourlyVisibility"]].apply(pd.to_numeric, errors="coerce")
report(D, "accuracy", "temperature outside -50..50", int((~num["HourlyDryBulbTemperature"].dropna().between(-50, 50)).sum()),
       "values look metric (degrees C)")
report(D, "accuracy", "wind speed outside 0..60", int((~num["HourlyWindSpeed"].dropna().between(0, 60)).sum()))
report(D, "accuracy", "visibility outside 0..100", int((~num["HourlyVisibility"].dropna().between(0, 100)).sum()))
report(D, "accuracy", "temperature min / max in January", f"{num['HourlyDryBulbTemperature'].min():.1f} / {num['HourlyDryBulbTemperature'].max():.1f}")

report(D, "consistency", "fully duplicated rows", int(weather.duplicated().sum()))
report(D, "consistency", "January rows sharing station and timestamp",
       int(jan.duplicated(["STATION", "DATE"], keep=False).sum()),
       "daily summary rows (SOD/SOM) share a timestamp with an hourly row")
report(D, "consistency", "report types in January", str(jan["REPORT_TYPE"].value_counts().to_dict()),
       "mixed sources: FM-15 routine, FM-16 special, FM-12 synoptic, SOD/SOM summaries")
report(D, "consistency", "precipitation column dtype", str(weather["HourlyPrecipitation"].dtype),
       "text because of T and flag values")

report(D, "timeliness", "DATE unparseable", int(weather["DATE"].isna().sum()))
report(D, "timeliness", "DATE range in file", f"{weather['DATE'].min().date()} to {weather['DATE'].max().date()}",
       "file covers more than the project period")
report(D, "timeliness", "rows outside January 2026", f"{len(weather) - len(jan):,}")
hourly = jan.loc[~no_reading, "DATE"].dt.floor("h").nunique()
report(D, "timeliness", "January hours with at least one reading", f"{hourly} of 744 ({hourly / 744:.1%})")


# %% Cell 5: pre-integration feasibility (can the three datasets be joined?)
D = "integration"
ORD_FLIGHTS = flights[flights["ORIGIN"].astype(str).str.strip().str.upper().eq("ORD")].copy()
report(D, "feasibility", "flights in the file / departing ORD", f"{len(flights):,} / {len(ORD_FLIGHTS):,}")
report(D, "feasibility", "ORD found in airports (join key ORIGIN = iata)", len(ord_rows) == 1)
f_dates = pd.to_datetime(ORD_FLIGHTS["FL_DATE"], format="mixed", errors="coerce").dt.normalize()
report(D, "feasibility", "flight dates vs weather dates",
       f"{f_dates.min().date()}..{f_dates.max().date()} vs {jan['DATE'].min().date()}..{jan['DATE'].max().date()}")

hhmm = ORD_FLIGHTS["CRS_DEP_TIME"].astype(int).astype(str).str.zfill(4)
ORD_FLIGHTS["sched_dep"] = f_dates + pd.to_timedelta(hhmm.str[:2].astype(int), unit="h") \
    + pd.to_timedelta(hhmm.str[2:].astype(int), unit="m")
# Same rule as the integration step (04): hourly airport reports FM-15 and FM-16 only,
# each flight gets the most recent reading before its scheduled departure.
is_hourly = jan["REPORT_TYPE"].astype(str).str.strip().isin(["FM-15", "FM-16"])
obs = jan.loc[~no_reading & is_hourly, ["DATE"] + FIELDS].sort_values("DATE").rename(columns={"DATE": "obs_time"})
flights_sorted = ORD_FLIGHTS.dropna(subset=["sched_dep"]).sort_values("sched_dep")
for label, tol in [("60 min", "60min"), ("90 min", "90min")]:
    merged = pd.merge_asof(flights_sorted, obs, left_on="sched_dep", right_on="obs_time",
                           direction="backward", tolerance=pd.Timedelta(tol))
    report(D, "feasibility", f"ORD flights with an hourly weather reading in the {label} before scheduled departure",
           f"{merged['obs_time'].notna().mean():.1%}", "assumes BTS scheduled time and NOAA LCD time are both local time")
    report(D, "feasibility", f"flights with delay value AND a weather reading in the {label} before departure",
           f"{int((merged['obs_time'].notna() & merged['DEP_DELAY'].notna()).sum()):,}")


# %% Cell 6: save the results table
RESULTS_DIR.mkdir(exist_ok=True)
out = pd.DataFrame(RESULTS)
out.to_csv(RESULTS_DIR / "quality_assessment_pre_integration.csv", index=False)
print(f"\nSaved {len(out)} checks to", (RESULTS_DIR / "quality_assessment_pre_integration.csv").relative_to(ROOT))
