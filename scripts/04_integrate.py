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
log("weather", "observations sharing the same timestamp (kept last)", dup_obs)
obs = obs.drop_duplicates("obs_time", keep="last")

# %% Cell 4: flights + weather (as-of join)
flights = flights.sort_values("sched_dep", kind="stable").reset_index(drop=True)
merged = pd.merge_asof(flights, obs, left_on="sched_dep", right_on="obs_time",
                       direction="backward", tolerance=TOLERANCE)
assert len(merged) == N_FLIGHTS, "as-of join changed the number of flights"
merged["obs_lag_min"] = (merged["sched_dep"] - merged["obs_time"]).dt.total_seconds() / 60
matched = merged["obs_time"].notna()
log("join weather", "flights with a weather observation", f"{matched.sum():,} of {N_FLIGHTS:,} ({matched.mean():.1%})")
log("join weather", "median / max minutes between observation and departure",
    f"{merged['obs_lag_min'].median():.0f} / {merged['obs_lag_min'].max():.0f}")

# %% Cell 5: flights + airports
airports = airports.rename(columns={"name": "airport_name", "latitude": "airport_lat",
                                    "longitude": "airport_lon", "timezone": "airport_tz"})
airports = airports[["iata", "airport_name", "airport_lat", "airport_lon", "airport_tz"]]
merged = merged.merge(airports, how="left", left_on="ORIGIN", right_on="iata", validate="many_to_one")
assert len(merged) == N_FLIGHTS, "airport join changed the number of flights"
log("join airports", "flights matched to an airport record", f"{merged['iata'].notna().sum():,} of {N_FLIGHTS:,}")
merged = merged.drop(columns=["iata"])

# %% Cell 6: traffic (scheduled ORD departures per hour and per day)
per_hour = merged.groupby("sched_hour").size().rename("sched_deps_in_hour")
per_day = merged.groupby(merged["sched_dep"].dt.normalize()).size().rename("sched_deps_in_day")
merged = merged.merge(per_hour, how="left", left_on="sched_hour", right_index=True, validate="many_to_one")
merged = merged.merge(per_day, how="left", left_on=merged["sched_dep"].dt.normalize(),
                      right_index=True, validate="many_to_one")
merged = merged.drop(columns=["key_0"], errors="ignore")
assert len(merged) == N_FLIGHTS, "traffic join changed the number of flights"
log("join traffic", "scheduled departures per hour: min / median / max",
    f"{per_hour.min()} / {per_hour.median():.0f} / {per_hour.max()}")

# %% Cell 7: derived analysis fields
merged["cancelled"] = merged["CANCELLED"].eq(1)
merged["weather_cancelled"] = merged["cancelled"] & merged["CANCELLATION_CODE"].eq("B")
merged["delayed_15"] = merged["DEP_DEL15"].eq(1)     # only meaningful when not cancelled
# Weather flags use pandas' nullable boolean type so that "no weather observation" stays
# missing (<NA>) instead of being counted as good weather.
merged["low_visibility"] = (merged["visibility_km"] < LOW_VISIBILITY_KM).astype("boolean")
merged["precip_any"] = merged["precip_reported"].astype("boolean")
merged["strong_wind"] = (merged["wind_ms"] >= STRONG_WIND_MS).astype("boolean")
merged["poor_weather"] = merged["low_visibility"] | merged["precip_any"] | merged["strong_wind"]
for c in ["low_visibility", "precip_any", "strong_wind", "poor_weather"]:
    merged[c] = merged[c].where(matched.to_numpy(), pd.NA)
merged["dep_hour"] = merged["sched_dep"].dt.hour
log("derived", "flights in poor weather (low visibility, precipitation, or strong wind)",
    f"{int(merged['poor_weather'].sum()):,}")

# %% Cell 8: save
merged = merged.sort_values(["sched_dep", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM"]).reset_index(drop=True)
assert len(merged) == N_FLIGHTS
merged.to_csv(OUT_DIR / "ord_jan2026_integrated.csv", index=False)
pd.DataFrame(LOG).to_csv(RESULTS_DIR / "integration_log.csv", index=False)
print(f"\nSaved {len(merged):,} rows x {merged.shape[1]} columns to data/integrated/ord_jan2026_integrated.csv")