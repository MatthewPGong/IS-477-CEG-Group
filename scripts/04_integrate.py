"""04_integrate.py: join flights, airports and weather into one analysis dataset.

Reads   data/clean/flights_ord_jan2026_clean.csv
        data/clean/airports_ord_clean.csv
        data/clean/weather_ord_jan2026_clean.csv
Writes  data/integrated/ord_jan2026_integrated.csv
        results/integration_log.csv

Join logic
  flights  + airports : ORIGIN = iata (many-to-one)
  flights  + weather  : each flight gets the most recent weather observation at or
                        before its scheduled departure (merge_asof, backward, 90 min
                        tolerance). This gives exactly one weather row per flight, so
                        flights cannot be duplicated by the several NOAA report types.
  flights  + traffic  : number of scheduled ORD departures in the same calendar hour,
                        computed from the BTS data itself (many-to-one on the hour).

Run from the repo root:  python scripts/04_integrate.py
"""
from pathlib import Path

import pandas as pd


def find_root() -> Path:
    try:
        return Path(__file__).resolve().parents[1]
    except (NameError, IndexError):
        here = Path.cwd().resolve()
        for p in [here, *here.parents]:
            if (p / "scripts").is_dir():
                return p
        raise SystemExit("Open the repo root folder first.")


ROOT = find_root()
CLEAN = ROOT / "data" / "clean"
OUT_DIR = ROOT / "data" / "integrated"
RESULTS_DIR = ROOT / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

TOLERANCE = pd.Timedelta("90min")
LOW_VISIBILITY_KM = 4.83   # 3 statute miles, the usual threshold for poor (IFR) visibility
STRONG_WIND_MS = 8.0       # about 15 knots

LOG = []


def log(step, detail, value):
    LOG.append({"step": step, "detail": detail, "value": value})
    print(f"[{step}] {detail}: {value}")


# %% Cell 1: load cleaned data
flights = pd.read_csv(CLEAN / "flights_ord_jan2026_clean.csv", parse_dates=["FL_DATE"])
airports = pd.read_csv(CLEAN / "airports_ord_clean.csv")
weather = pd.read_csv(CLEAN / "weather_ord_jan2026_clean.csv", parse_dates=["DATE"])
N_FLIGHTS = len(flights)
log("load", "flights / airports / weather rows", f"{N_FLIGHTS:,} / {len(airports):,} / {len(weather):,}")

# %% Cell 2: scheduled departure timestamp (CRS_DEP_TIME is an HHMM integer, local time)
hhmm = flights["CRS_DEP_TIME"].astype(int)
flights["sched_dep"] = (flights["FL_DATE"]
                        + pd.to_timedelta(hhmm // 100, unit="h")
                        + pd.to_timedelta(hhmm % 100, unit="m"))
flights["sched_hour"] = flights["sched_dep"].dt.floor("h")
log("time", "flights with a valid scheduled departure timestamp", f"{flights['sched_dep'].notna().sum():,}")

# %% Cell 3: prepare weather observations
# Keep hourly airport observations: FM-15 (routine METAR) and FM-16 (special METAR, issued
# when conditions change quickly). FM-12 is a synoptic report at the top of the hour with
# no precipitation field; it duplicates an FM-15 hour, so it is excluded.
obs = weather[weather["REPORT_TYPE"].str.strip().isin(["FM-15", "FM-16"])].copy()
log("weather", "rows kept (FM-15 + FM-16) of", f"{len(obs):,} of {len(weather):,}")

# NOAA LCD units here: temperature degC, wind m/s, visibility km, precipitation mm.
precip = obs["HourlyPrecipitation"].astype("string").str.strip()
obs["precip_reported"] = precip.notna()                 # any value, including trace
obs["precip_trace"] = precip.eq("T").fillna(False).astype(bool)   # 'T' = trace amount
# A blank precipitation field on a METAR means none was reported, so blank -> 0.0 mm.
# Trace ('T') is also stored as 0.0 mm and flagged separately.
obs["precip_mm"] = pd.to_numeric(precip.str.replace(r"[A-Za-z]+$", "", regex=True),
                                 errors="coerce").fillna(0.0)
obs = obs.rename(columns={"DATE": "obs_time", "REPORT_TYPE": "obs_report_type",
                          "HourlyDryBulbTemperature": "temp_c",
                          "HourlyWindSpeed": "wind_ms",
                          "HourlyVisibility": "visibility_km"})
obs = obs[["obs_time", "obs_report_type", "temp_c", "wind_ms", "visibility_km",
           "precip_mm", "precip_reported", "precip_trace"]]
obs = obs.sort_values("obs_time")
dup_obs = int(obs["obs_time"].duplicated().sum())
log("weather", "observations sharing the same timestamp (kept last)",
