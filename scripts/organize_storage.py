"""Set up project folders and record a file inventory.

Run from the repo root:
    python scripts/organize_storage.py
"""

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ["data/raw", "data/clean", "results", "metadata"]


def main():
    # Create any folders that are missing.
    for folder in FOLDERS:
        (ROOT / folder).mkdir(parents=True, exist_ok=True)

    inventory_path = ROOT / "results" / "storage_inventory.csv"
    records = []

    # Record each file's relative path, size, and fingerprint.
    for folder in FOLDERS:
        for path in sorted((ROOT / folder).rglob("*")):
            if not path.is_file() or path == inventory_path or path.is_symlink():
                continue

            checksum = hashlib.sha256()
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    checksum.update(chunk)

            records.append({
                "path": path.relative_to(ROOT).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": checksum.hexdigest(),
            })

    # Save the inventory as a CSV.
    with inventory_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(
            output,
            fieldnames=["path", "size_bytes", "sha256"],
        )
        writer.writeheader()
        writer.writerows(records)

    print(f"Saved inventory of {len(records)} files to results/storage_inventory.csv")


if __name__ == "__main__":
    main()
