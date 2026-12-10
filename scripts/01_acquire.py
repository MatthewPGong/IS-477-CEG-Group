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

BOX_URL = "https://uofi.app.box.com/index.php?rm=box_download_shared_file&shared_name=6ey4qu0rwg3zm39cbl1smtaun92lmtct&file_id=f_2636508474307"

SOURCES = {
    "airports.dat": {
        "url": "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat",
        "note": "OpenFlights airport data",
    },
    "noaa_lcd_ord_2026.csv": {
        "url": None,  # downloaded manually from NOAA NCEI LCD (station USW00094846); committed to the repo
        "note": "NOAA LCD, O'Hare station USW00094846, Jan-Nov 2026 (committed, 7 MB)",
    },
    "T_ONTIME_REPORTING.csv": {
        "url": BOX_URL,  # Box shared link (file is over 50 MB); see data/raw/T_ONTIME_REPORTING.md
        "note": "BTS On-Time Performance, January 2026, all airports (stored on Box, >50MB)",
    },
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, expected: str = "") -> bool:
    """Download url to dest. Return False (and leave no file) if the download fails,
    returns a web page instead of data (e.g. a Box login page), or fails the checksum."""
    print(f"  downloading {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        urllib.request.urlretrieve(url, tmp)
        with open(tmp, "rb") as f:
            start = f.read(200).lstrip().lower()
        if start.startswith(b"<!doctype html") or start.startswith(b"<html"):
            print("  download returned a web page, not the data file")
            tmp.unlink()
            return False
        if expected and sha256_of(tmp) != expected:
            print("  downloaded file does not match the expected checksum")
            tmp.unlink()
            return False
        tmp.replace(dest)
        return True
    except Exception as err:
        print(f"  download failed: {err}")
        if tmp.exists():
            tmp.unlink()
        return False


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    known = json.loads(CHECKSUMS.read_text()) if CHECKSUMS.exists() else {}
    failed = False

    for name, info in SOURCES.items():
        path = RAW / name
        print(f"{name}: {info['note']}")

        if not path.exists():
            if not (info["url"] and download(info["url"], path, known.get(name, ""))):
                print(f"  MISSING. Manually place the file at {path.relative_to(ROOT)} "
                      f"(see data/raw/T_ONTIME_REPORTING.md and the README, Reproducing section).")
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
