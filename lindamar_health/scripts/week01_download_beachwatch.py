"""Week 1 - Download county beach bacteria samples (BeachWatch) for San Mateo County.

Source: California State Water Board, "Beach Water Quality Monitoring Results -
Bacteria" on data.ca.gov. The statewide CSV is 1.75 GB, so instead of downloading
it we query the portal's datastore and pull only San Mateo County rows
(Linda Mar plus the neighbouring beaches used later for cross-site features).

Outputs (data/raw/):
    beachwatch_results_sanmateo.csv.gz   one row per lab result
    beachwatch_stations_sanmateo.csv     station metadata (coordinates, schedule)
    beachwatch_advisories_sanmateo.csv   postings / closures
"""
import io

import pandas as pd

from config import (BEACHWATCH_ADVISORIES_URL, BEACHWATCH_RESULTS_ID,
                    BEACHWATCH_STATIONS_URL, RAW_DIR, START_DATE)
from utils import ckan_sql, get, save_raw

# Columns worth keeping; the full table has ~90, most are beach/agency metadata
# that is repeated on every row and lives in the stations file instead.
KEEP = [
    "RESULTS id", "Station_id", "Station_Name", "BeachName_id", "Beach_Name",
    "SampleDate", "StartTime", "StartTimeInd", "Parameter", "Qualifier",
    "QualifierDescription", "Result", "Unit", "AnalysisMethod", "SampleType",
    "Results Comments", "RL", "MDL", "Dilution", "StormDrainFlow", "Weather",
    "TidalHeight", "SurfHeight", "Turbidity", "WaterColor", "Odor",
    "Station_UpperLat", "Station_UpperLon", "Result Record Create Date",
]


def main():
    print("BeachWatch results (San Mateo County) ...")
    cols = ", ".join(f'"{c}"' for c in KEEP)
    sql = (f'SELECT {cols} FROM "{BEACHWATCH_RESULTS_ID}" '
           f"WHERE \"County\" = 'San Mateo' AND \"SampleDate\" >= '{START_DATE}' "
           f'ORDER BY "RESULTS id"')
    results = ckan_sql(sql)
    save_raw(results, RAW_DIR / "beachwatch_results_sanmateo.csv.gz")

    print("BeachWatch stations ...")
    st = pd.read_csv(io.BytesIO(get(BEACHWATCH_STATIONS_URL).content), encoding="utf-8-sig")
    st = st[st["CountyName"] == "San Mateo"]
    st.to_csv(RAW_DIR / "beachwatch_stations_sanmateo.csv", index=False)
    print(f"  saved {len(st)} stations")

    print("BeachWatch advisories (30 MB statewide, filtered locally) ...")
    adv = pd.read_csv(io.BytesIO(get(BEACHWATCH_ADVISORIES_URL, timeout=300).content),
                      encoding="utf-8-sig", low_memory=False)
    county_col = next(c for c in adv.columns if c.lower().startswith("county"))
    adv = adv[adv[county_col].astype(str).str.contains("San Mateo", case=False)]
    adv.to_csv(RAW_DIR / "beachwatch_advisories_sanmateo.csv", index=False)
    print(f"  saved {len(adv)} advisory records")


if __name__ == "__main__":
    main()
