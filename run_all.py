"""run_all.py: run the whole pipeline with one command.

Run from the repo root:  python run_all.py

It runs every script named scripts/NN_*.py (01, 02, 03, ...) in numeric order and
stops at the first one that fails. New numbered scripts are picked up automatically.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
scripts = sorted((ROOT / "scripts").glob("[0-9][0-9]_*.py"))

if not scripts:
    sys.exit("No scripts found in scripts/. Run this file from the repo root.")

print("Pipeline steps:")
for s in scripts:
    print("  ", s.name)

for s in scripts:
    print(f"\n=== {s.name} ===", flush=True)
    start = time.time()
    result = subprocess.run([sys.executable, str(s)], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"\nSTOPPED: {s.name} failed (exit code {result.returncode}). "
                 f"Fix the problem above and run again.")
    print(f"--- {s.name} finished in {time.time() - start:.1f}s")

print("\nAll steps finished.")
