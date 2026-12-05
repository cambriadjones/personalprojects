"""Week 1 - Download surface-water fecal indicator bacteria (CEDEN + BeachWatch).

Source: "Surface Water - Fecal Indicator Bacteria Results" on data.ca.gov
(three files: before 2010, 2010-2020, 2020-present). This dataset adds
upstream creek sites in the San Pedro Creek watershed and the state's
precomputed 30-day and 6-week geometric means.

Sites are selected by coordinates inside the Pacifica box. A name search for
"San Pedro Creek" also returns a creek in Goleta (Santa Barbara County,
stations GVWSP1, GVWSP3, 315SPC), which must not be mixed in.

Output: data/raw/ceden_fib_pacifica.csv.gz
"""
import pandas as pd

from config import CEDEN_RESOURCE_IDS, PACIFICA_BBOX, RAW_DIR
from utils import ckan_sql, save_raw

KEEP = [
    "Program", "Project", "StationName", "StationCode", "SampleDate",
    "CollectionTime", "SampleDateTime", "LocationCode", "SampleTypeCode",
    "CollectionReplicate", "ResultsReplicate", "MatrixName", "MethodName",
    "Analyte", "Unit", "Result", "ResultQualCode", "MDL", "RL", "QACode",
    "DataQuality", "SampleAgency", "TargetLatitude", "TargetLongitude",
    "RegionNumber", "DataSource", "ResultSub", "ResultSubComments",
    "GeoMean_30Day", "Count_30Day", "GeoMean_6Week", "Count_6Week",
]


def main():
    b = PACIFICA_BBOX
    cols = ", ".join(f'"{c}"' for c in KEEP)
    frames = []
    for label, rid in CEDEN_RESOURCE_IDS.items():
        print(f"CEDEN FIB {label} ...")
        sql = (f'SELECT {cols} FROM "{rid}" WHERE '
               f'"TargetLatitude" BETWEEN {b["lat_min"]} AND {b["lat_max"]} AND '
               f'"TargetLongitude" BETWEEN {b["lon_min"]} AND {b["lon_max"]} '
               f'ORDER BY "_id"')
        df = ckan_sql(sql)
        df["source_file"] = label
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    print(out.groupby("StationName").size().sort_values(ascending=False).to_string())
    save_raw(out, RAW_DIR / "ceden_fib_pacifica.csv.gz")


if __name__ == "__main__":
    main()
