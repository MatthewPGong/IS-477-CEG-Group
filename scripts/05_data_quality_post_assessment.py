# %%
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "data" / "integrated" / "ord_jan2026_integrated.csv"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS = []

def report(dataset, dimension, check, value, note=""):
    RESULTS.append({
        "dataset": dataset,
        "dimension": dimension,
        "check": check,
        "value": value,
        "note": note,
    })
    print(f"[{dataset}/{dimension}] {check}: {value}" + (f"  ({note})" if note else ""))

print("INPUT:", INPUT_PATH)
print("RESULTS:", RESULTS_DIR)

# %%
flights = pd.read_csv(INPUT_PATH, low_memory=False)
dataset = "integrated_flights"

report(dataset, "completeness", "rows", f"{len(flights):,}", INPUT_PATH.name)
report(dataset, "completeness", "columns", len(flights.columns))

for col, count in flights.isna().sum().items():
    if count:
        report(dataset, "completeness", f"missing {col}",
               f"{count:,} ({count / len(flights):.1%})")

cancelled = flights["CANCELLED"].eq(1)
report(dataset, "completeness", "non-cancelled flights missing DEP_DELAY",
       int((~cancelled & flights["DEP_DELAY"].isna()).sum()))

t = pd.to_numeric(flights["CRS_DEP_TIME"], errors="coerce")
bad_time = flights["CRS_DEP_TIME"].notna() & ~(t.between(0, 2359) & (t % 100 < 60))
report(dataset, "accuracy", "CRS_DEP_TIME not a valid HHMM time", int(bad_time.sum()))

delay = pd.to_numeric(flights["DEP_DELAY"], errors="coerce")
report(dataset, "accuracy", "DEP_DELAY min / max (minutes)",
       f"{delay.min():.0f} / {delay.max():.0f}")
report(dataset, "accuracy", "DEP_DELAY beyond +/-720 min (12 h)",
       int((delay.abs() > 720).sum()), "possible outliers, review before removing")

has_delay = delay.notna()
dep_del15 = pd.to_numeric(flights["DEP_DEL15"], errors="coerce")
flag_mismatch = dep_del15[has_delay].fillna(-1) != (delay[has_delay] >= 15).astype(float)
report(dataset, "accuracy", "DEP_DEL15 disagrees with DEP_DELAY >= 15",
       int(flag_mismatch.sum()))

code_ok = (flights["ORIGIN"].astype(str).str.fullmatch(r"[A-Z]{3}")
           & flights["DEST"].astype(str).str.fullmatch(r"[A-Z]{3}"))
report(dataset, "accuracy", "ORIGIN/DEST not a 3-letter uppercase code",
       int((~code_ok).sum()))

report(dataset, "accuracy", "airport_latitude outside -90..90",
       int((~flights["airport_lat"].between(-90, 90)).sum()))
report(dataset, "accuracy", "airport_longitude outside -180..180",
       int((~flights["airport_lon"].between(-180, 180)).sum()))

ord_rows = flights["ORIGIN"].astype(str).str.strip().str.upper().eq("ORD")
ord_lat = flights.loc[ord_rows, "airport_lat"]
ord_lon = flights.loc[ord_rows, "airport_lon"]
report(dataset, "accuracy", "ORD latitude / longitude",
       f"{ord_lat.min():.4f} / {ord_lon.min():.4f}",
       "known O'Hare location is about 41.9786 / -87.9048")

report(dataset, "consistency", "fully duplicated rows", int(flights.duplicated().sum()))
key = ["FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM", "CRS_DEP_TIME", "ORIGIN", "DEST"]
report(dataset, "consistency", "duplicate flights (date, carrier, flight no., time, origin, dest)",
       int(flights.duplicated(key).sum()))

iso = flights["FL_DATE"].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}")
report(dataset, "consistency", "FL_DATE not in YYYY-MM-DD format", int((~iso).sum()))
for col in ["ORIGIN", "DEST"]:
    values = flights[col].astype(str)
    report(dataset, "consistency", f"{col} with stray spaces or lowercase",
           int((values != values.str.strip().str.upper()).sum()))

report(dataset, "consistency", "cancelled flights that still have DEP_DELAY",
       int((cancelled & flights["DEP_DELAY"].notna()).sum()))
report(dataset, "consistency", "cancelled flights that still have DEP_TIME",
       int((cancelled & flights["DEP_TIME"].notna()).sum()))
report(dataset, "consistency", "cancelled flights without CANCELLATION_CODE",
       int((cancelled & flights["CANCELLATION_CODE"].isna()).sum()))
report(dataset, "consistency", "non-cancelled flights with CANCELLATION_CODE",
       int((~cancelled & flights["CANCELLATION_CODE"].notna()).sum()))
report(dataset, "consistency", "ORD rows missing or wrong airport_tz",
       int((ord_rows & ~flights["airport_tz"].fillna("").eq("America/Chicago")).sum()))

dates = pd.to_datetime(flights["FL_DATE"], format="mixed", errors="coerce").dt.normalize()
report(dataset, "timeliness", "FL_DATE unparseable", int(dates.isna().sum()))
report(dataset, "timeliness", "FL_DATE range",
       f"{dates.min().date()} to {dates.max().date()}")
expected_days = pd.date_range(dates.min(), dates.max())
report(dataset, "timeliness", "days in range with no flights",
       len(expected_days.difference(dates.dropna().unique())))

# %%
csv_path = RESULTS_DIR / "integrated_quality_post_assessment.csv"
json_path = RESULTS_DIR / "integrated_quality_post_assessment.json"

pd.DataFrame(RESULTS).to_csv(csv_path, index=False)
json_path.write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")

print(f"Saved {len(RESULTS)} checks to:")
print(csv_path)
print(json_path)


