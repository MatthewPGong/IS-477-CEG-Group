"""01_acquire.py: download raw data (where possible) and verify integrity with SHA-256.

Run from the repo root:  python scripts/01_acquire.py
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CHECKSUMS = ROOT / "data" / "checksums.json"

# One entry per raw file. url=None means the file must be committed manually.
SOURCES = {
    "airports.dat": {
        "url": "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat",
        "note": "OpenFlights airport data",
    },
    "noaa_lcd_ord_jan2026.csv": {
        # VERIFY this URL in your browser before relying on it (station ID and dates).
        "url": ("https://www.ncei.noaa.gov/access/services/data/v1"
                "?dataset=local-climatological-data&stations=72530094846"
                "&startDate=2026-01-01&endDate=2026-01-31&format=csv"),
        "note": "NOAA LCD, O'Hare station",
    },
    "T_ONTIME_REPORTING.csv": {
        "url": None,  # Box link requires manual download; see data/raw/T_ONTIME_REPORTING.md
        "note": "BTS On-Time Performance, January 2026, all airports (stored on Box, >50MB)",
    },
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    print(f"  downloading {url}")
    urllib.request.urlretrieve(url, dest)


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    known = json.loads(CHECKSUMS.read_text()) if CHECKSUMS.exists() else {}
    failed = False

    for name, info in SOURCES.items():
        path = RAW / name
        print(f"{name}: {info['note']}")

        if not path.exists():
            if info["url"]:
                download(info["url"], path)
            else:
                print(f"  MISSING. Manually place the file at {path.relative_to(ROOT)} "
                      f"(see README, Reproducing section).")
                failed = True
                continue

        digest = sha256_of(path)
        if name in known:
            if known[name] == digest:
                print(f"  OK, checksum matches ({digest[:12]}...)")
            else:
                print(f"  MISMATCH! expected {known[name][:12]}..., got {digest[:12]}...")
                failed = True
        else:
            known[name] = digest
            print(f"  first run, recorded checksum ({digest[:12]}...)")

    CHECKSUMS.write_text(json.dumps(known, indent=2) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
    
