"""Run the whole Week 1 pipeline: download -> clean -> analyze.

    python scripts/run_week01.py            # everything (downloads take ~5 minutes)
    python scripts/run_week01.py --no-download   # reuse data/raw/ already in the repo
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOWNLOADS = [
    "week01_download_beachwatch.py", "week01_download_ceden.py",
    "week01_download_sewer_spills.py", "week01_download_weather.py",
    "week01_download_ocean.py", "week01_download_streamflow.py",
]
steps = ([] if "--no-download" in sys.argv else DOWNLOADS) + ["week01_clean.py", "week01_analysis.py"]

for script in steps:
    print(f"\n=== {script} ===", flush=True)
    subprocess.run([sys.executable, str(HERE / script)], cwd=HERE, check=True)
print("\nDone. See reports/week01_findings.md")
