"""Week 1 - Download sanitary sewer spill reports for the City of Pacifica (CIWQS).

Source: State Water Board "Sanitary Sewer System Data Flat Files", refreshed daily.
    SSO.txt              spills reported Jan 2007 - Jun 5 2023 (old General Order)
    Cat1-2-3-Spills.txt  spills reported under the 2022 General Order (Jun 2023 on)
    PLSD.txt             private lateral sewage discharges, 2007 - Jun 2023
    plps_spills.txt      private lateral spills under the new order

We keep the rows for Pacifica's sewer system (WDID 2SSO10100) plus any private
lateral rows whose city is Pacifica.

Outputs (data/raw/): ciwqs_sso_pacifica.csv, ciwqs_cat123_pacifica.csv,
ciwqs_plsd_pacifica.csv, ciwqs_plps_pacifica.csv
"""
import io

import pandas as pd

from config import CIWQS_BASE, PACIFICA_WDID, RAW_DIR
from utils import get


def read_flat(name):
    r = get(f"{CIWQS_BASE}/{name}", timeout=600)
    return pd.read_csv(io.BytesIO(r.content), sep="\t", encoding="latin1",
                       low_memory=False, on_bad_lines="warn", dtype=str)


def mentions_pacifica(df):
    return df.apply(lambda c: c.str.contains("pacifica", case=False, na=False)).any(axis=1)


def main():
    jobs = {
        "SSO.txt": "ciwqs_sso_pacifica.csv",
        "Cat1-2-3-Spills.txt": "ciwqs_cat123_pacifica.csv",
        "PLSD.txt": "ciwqs_plsd_pacifica.csv",
        "plps_spills.txt": "ciwqs_plps_pacifica.csv",
    }
    for src, dst in jobs.items():
        print(f"CIWQS {src} ...")
        df = read_flat(src)
        if "WDID" in df.columns:
            keep = df["WDID"].eq(PACIFICA_WDID)
            if src == "PLSD.txt":
                keep |= df.get("CITY", pd.Series("", index=df.index)).str.contains(
                    "pacifica", case=False, na=False)
        else:   # plps_spills has no WDID column
            keep = mentions_pacifica(df)
        out = df[keep]
        out.to_csv(RAW_DIR / dst, index=False)
        print(f"  {len(df):,} statewide rows -> {len(out)} Pacifica rows")


if __name__ == "__main__":
    main()
