"""Week 1 - Download daily creek discharge from USGS.

Research note: the abstract planned to use USGS 11162655 (San Pedro C A Pacifica).
Its site catalog shows no continuous discharge record, only two field visits
(1977 and 2015), so it cannot supply daily flow. Pilarcitos Creek at Half Moon
Bay (USGS 11162630, daily since 1966) is the nearest coastal gauge and serves
as a proxy for how wet coastal San Mateo watersheds are. Direct San Pedro Creek
flow would need the San Pedro Creek Watershed Coalition or the city.

Output: data/raw/usgs_daily_discharge.csv
"""
import pandas as pd

from config import RAW_DIR, START_DATE, USGS_SITES
from utils import get


def main():
    frames = []
    for site, name in USGS_SITES.items():
        print(f"USGS {site} ({name}) ...")
        r = get("https://waterservices.usgs.gov/nwis/dv/", params={
            "format": "json", "sites": site, "parameterCd": "00060",
            "statCd": "00003", "startDT": START_DATE, "siteStatus": "all"})
        for ts in r.json()["value"]["timeSeries"]:
            vals = pd.DataFrame(ts["values"][0]["value"])
            vals["site_no"] = site
            vals["site_name"] = name
            frames.append(vals)
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(RAW_DIR / "usgs_daily_discharge.csv", index=False)
    print(f"  {len(df):,} daily values, {df['dateTime'].min()[:10]} to {df['dateTime'].max()[:10]}")


if __name__ == "__main__":
    main()
