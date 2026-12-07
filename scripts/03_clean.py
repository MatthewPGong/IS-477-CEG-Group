"""03_clean.py: clean the three raw datasets (flights, airports, weather).

Every operation is tied to an issue found in scripts/02_assess_quality.py.
Reads  data/raw/*  and writes  data/clean/*  plus results/cleaning_log.csv.

Run from the repo root:  python scripts/03_clean.py
Requires pandas >= 2.0
"""
# %% Cell 1: setup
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
CLEAN = ROOT / "data" / "clean"
RESULTS_DIR = ROOT / "results"
CLEAN.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

LOG = []


def log(dataset, step, issue, rows_before, rows_after):
    LOG.append({"dataset": dataset, "step": step, "issue_found": issue,
                "rows_before": rows_before, "rows_after": rows_after,
                "rows_removed": rows_before - rows_after})
    print(f"[{dataset}] {step}: {rows_before:,} -> {rows_after:,} rows")


# %% Cell 2: flights
D = "flights"
flights = pd.read_csv(RAW / "T_ONTIME_REPORTING.csv")
n0 = len(flights)

# Issue: FL_DATE is text like "1/1/2026 12:00:00 AM", not ISO; ORIGIN may carry spaces/case.
flights["ORIGIN"] = flights["ORIGIN"].str.strip().str.upper()
flights["FL_DATE"] = pd.to_datetime(flights["FL_DATE"], format="mixed", errors="coerce").dt.normalize()
log(D, "standardize ORIGIN and FL_DATE", "FL_DATE not ISO format, ORIGIN text unchecked", n0, len(flights))

# Issue: file is nationwide (all airports); the project only needs departures from ORD in January 2026.
ord_jan = flights.loc[flights["ORIGIN"].eq("ORD") & flights["FL_DATE"].between("2026-01-01", "2026-01-31")]
log(D, "keep ORD departures in Jan 2026", "file contains every US airport", len(flights), len(ord_jan))

# Issue: duplicate check (0 exact duplicates found in the assessment, kept as a safeguard).
deduped = ord_jan.drop_duplicates()
log(D, "drop exact duplicates", "duplicate rows (none found in raw data)", len(ord_jan), len(deduped))

# NOT changed on purpose (kept for the analysis stage): cancelled flights that still have
# DEP_DELAY / DEP_TIME, and extreme delays beyond 12 h. Analysis should filter CANCELLED == 0.
deduped.to_csv(CLEAN / "flights_ord_jan2026_clean.csv", index=False)


# %% Cell 3: airports
D = "airports"
AIRPORT_COLS = ["airport_id", "name", "city", "country", "iata", "icao", "latitude",
                "longitude", "altitude_ft", "utc_offset", "dst", "timezone", "type", "source"]
# Issue: file has no header row, and missing values are written as \N.
airports = pd.read_csv(RAW / "airports.dat", header=None, names=AIRPORT_COLS, na_values=r"\N")
log(D, "add header, read \\N as missing", "no header row, \\N for missing values", len(airports), len(airports))

airports["iata"] = airports["iata"].str.strip().str.upper()

# Issue: 1,626 airports have no IATA code; the join key is iata, and only ORD is needed.
ord_airport = airports.loc[airports["iata"].eq("ORD"),
                           ["iata", "icao", "name", "latitude", "longitude", "timezone"]].drop_duplicates()
log(D, "keep ORD only", "7,698 airports worldwide, join needs one row", len(airports), len(ord_airport))
assert len(ord_airport) == 1, "Expected exactly one airport record for ORD."
ord_airport.to_csv(CLEAN / "airports_ord_clean.csv", index=False)


# %% Cell 4: weather
D = "weather"
weather = pd.read_csv(RAW / "noaa_lcd_ord_2026.csv", low_memory=False)
weather["DATE"] = pd.to_datetime(weather["DATE"], errors="coerce")
FIELDS = ["HourlyDryBulbTemperature", "HourlyPrecipitation", "HourlyWindSpeed", "HourlyVisibility"]

# Issue: file covers Jan to Nov 2026, the project only needs January.
jan = weather[(weather["DATE"] >= "2026-01-01") & (weather["DATE"] < "2026-02-01")]
log(D, "keep January 2026", "file covers Jan-Nov 2026", len(weather), len(jan))

# Issue: daily/monthly summary rows (SOD, SOM) have no hourly readings and share a
# timestamp with an hourly row.
with_reading = jan[jan[FIELDS].notna().any(axis=1)]
log(D, "keep rows with at least one hourly reading", "SOD/SOM summary rows without readings",
    len(jan), len(with_reading))

# Issue: 125 columns, the analysis only needs four weather fields plus identifiers.
cols = ["STATION", "DATE", "REPORT_TYPE", "SOURCE"] + FIELDS
clean_weather = with_reading[cols].copy()
before = len(clean_weather)
clean_weather = clean_weather.drop_duplicates().sort_values("DATE")
log(D, "drop duplicates, sort by DATE", "duplicate rows (none found in raw data)", before, len(clean_weather))
clean_weather.insert(0, "iata", "ORD")  # join key to airports

# NOT changed on purpose: HourlyPrecipitation keeps the text value T (trace);
# the analysis stage converts it to a number.
clean_weather.to_csv(CLEAN / "weather_ord_jan2026_clean.csv", index=False)


# %% Cell 5: save cleaning log
pd.DataFrame(LOG).to_csv(RESULTS_DIR / "cleaning_log.csv", index=False)
print("\nSaved", len(LOG), "steps to results/cleaning_log.csv")
