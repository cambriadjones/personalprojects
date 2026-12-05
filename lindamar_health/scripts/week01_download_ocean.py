"""Week 1 - Download ocean covariates: waves (NDBC buoys) and tides (NOAA CO-OPS).

Waves: NDBC standard meteorological data, yearly archive files plus the last
45 days of real-time data. Buoy 46012 (Half Moon Bay) is closest, but its archive
has gaps (no yearly files after 2023), so 46026 (San Francisco) is kept as backup.

Tides: NOAA predicted hourly water level at San Francisco (9414290). The station
publishes verified observations too, but predictions have no gaps, and
tide stage and range are what matter for the creek plume.

Outputs (data/raw/): ndbc_<buoy>_stdmet.csv.gz, tides_9414290_hourly_pred.csv.gz
"""
import gzip
import io
from datetime import date

import pandas as pd

from config import NDBC_BUOYS, RAW_DIR, START_DATE, TIDE_STATION
from utils import get, save_raw

START_YEAR = int(START_DATE[:4])
THIS_YEAR = date.today().year


def parse_ndbc(text):
    """NDBC text files: header line starts with '#YY' (or 'YYYY' pre-2007)."""
    lines = text.splitlines()
    header = lines[0].lstrip("#").split()
    rows = [ln.split() for ln in lines[1:] if not ln.startswith("#")]
    df = pd.DataFrame(rows, columns=header[:len(rows[0])] if rows else header)
    if "YYYY" in df.columns:
        df = df.rename(columns={"YYYY": "YY"})
    return df


def ndbc(buoy):
    frames = []
    for yr in range(START_YEAR, THIS_YEAR + 1):
        url = f"https://www.ndbc.noaa.gov/data/historical/stdmet/{buoy}h{yr}.txt.gz"
        r = get(url)
        if r.status_code == 404:
            continue
        frames.append(parse_ndbc(gzip.decompress(r.content).decode()))
    # Monthly files for the current year, when NDBC has posted them
    for mon in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]:
        r = get(f"https://www.ndbc.noaa.gov/data/stdmet/{mon}/{buoy}.txt")
        if r.status_code == 200 and r.text.startswith("#"):
            frames.append(parse_ndbc(r.text))
    r = get(f"https://www.ndbc.noaa.gov/data/realtime2/{buoy}.txt")
    if r.status_code == 200:
        frames.append(parse_ndbc(r.text))
    df = pd.concat(frames, ignore_index=True)
    years = sorted(pd.to_numeric(df["YY"], errors="coerce").dropna().astype(int).unique())
    print(f"  buoy {buoy}: {len(df):,} rows, years present: {years[0]}-{years[-1]}, "
          f"missing: {sorted(set(range(START_YEAR, THIS_YEAR + 1)) - set(years))}")
    save_raw(df, RAW_DIR / f"ndbc_{buoy}_stdmet.csv.gz")


def tides():
    print(f"NOAA tide predictions, station {TIDE_STATION} ...")
    frames = []
    for yr in range(START_YEAR, THIS_YEAR + 1):
        r = get("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter", params={
            "product": "predictions", "interval": "h", "station": TIDE_STATION,
            "begin_date": f"{yr}0101", "end_date": f"{yr}1231", "datum": "MLLW",
            "units": "metric", "time_zone": "lst_ldt", "format": "json",
            "application": "lindamar_health"})
        frames.append(pd.DataFrame(r.json()["predictions"]))
    df = pd.concat(frames, ignore_index=True).rename(columns={"t": "time", "v": "tide_m"})
    save_raw(df, RAW_DIR / f"tides_{TIDE_STATION}_hourly_pred.csv.gz")


if __name__ == "__main__":
    for b in NDBC_BUOYS:
        print(f"NDBC buoy {b} ({NDBC_BUOYS[b]}) ...")
        ndbc(b)
    tides()
