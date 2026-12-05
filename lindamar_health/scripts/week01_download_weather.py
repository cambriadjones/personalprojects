"""Week 1 - Download rainfall and weather covariates.

1. NOAA NCEI GHCN-Daily rain gauges (Pacifica CoCoRaHS gauges, Half Moon Bay, SFO).
   Gauge readings are the ground truth for daily rain totals.
2. Open-Meteo historical archive (ERA5 reanalysis) for Linda Mar: hourly
   precipitation, so 24/48/72-hour windows can be built later, plus daily
   temperature, cloud cover and solar radiation (UV kills bacteria). It has no
   gaps, which fills days the volunteer gauges missed.

Outputs (data/raw/): ghcn_daily_precip.csv, openmeteo_hourly.csv.gz, openmeteo_daily.csv
"""
import io
from datetime import date

import pandas as pd

from config import (GHCN_STATIONS, LINDA_MAR_LAT, LINDA_MAR_LON, RAW_DIR,
                    START_DATE, TIMEZONE)
from utils import get, save_raw

TODAY = date.today().isoformat()


def ghcn():
    print("NCEI GHCN-Daily rain gauges ...")
    r = get("https://www.ncei.noaa.gov/access/services/data/v1", params={
        "dataset": "daily-summaries", "stations": ",".join(GHCN_STATIONS),
        "dataTypes": "PRCP", "startDate": START_DATE, "endDate": TODAY,
        "format": "csv", "units": "metric", "includeAttributes": "true",
    }, timeout=300)
    df = pd.read_csv(io.StringIO(r.text))
    df.to_csv(RAW_DIR / "ghcn_daily_precip.csv", index=False)
    print(df.groupby("STATION")["DATE"].agg(["count", "min", "max"]).to_string())


def openmeteo():
    print("Open-Meteo archive (hourly + daily) ...")
    url = "https://archive-api.open-meteo.com/v1/archive"
    base = dict(latitude=LINDA_MAR_LAT, longitude=LINDA_MAR_LON,
                start_date=START_DATE, end_date=TODAY, timezone=TIMEZONE)
    h = get(url, params={**base, "hourly": "precipitation,temperature_2m,cloud_cover"},
            timeout=300).json()
    hourly = pd.DataFrame(h["hourly"])
    print(f"  grid cell used: {h['latitude']}, {h['longitude']}")
    save_raw(hourly, RAW_DIR / "openmeteo_hourly.csv.gz")

    d = get(url, params={**base, "daily": ",".join([
        "precipitation_sum", "precipitation_hours", "temperature_2m_max",
        "temperature_2m_min", "shortwave_radiation_sum", "daylight_duration",
        "wind_speed_10m_max", "wind_direction_10m_dominant"])}, timeout=300).json()
    daily = pd.DataFrame(d["daily"])
    daily.to_csv(RAW_DIR / "openmeteo_daily.csv", index=False)
    print(f"  daily rows: {len(daily):,}")


if __name__ == "__main__":
    ghcn()
    openmeteo()
