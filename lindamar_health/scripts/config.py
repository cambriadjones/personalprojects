"""Shared settings for the Linda Mar Surfer Health project.

Every script imports paths, station IDs and thresholds from here, so a
change (for example a new start date) only has to be made once.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "clean"
FIG_DIR = PROJECT_DIR / "figures"
REPORT_DIR = PROJECT_DIR / "reports"
for _d in (RAW_DIR, CLEAN_DIR, FIG_DIR, REPORT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- study window
START_DATE = "2005-01-01"   # BeachWatch history at Linda Mar is solid from 2005
TIMEZONE = "America/Los_Angeles"

# ---------------------------------------------------------------- location
# Mouth of San Pedro Creek at Linda Mar (Pacifica State Beach)
LINDA_MAR_LAT, LINDA_MAR_LON = 37.5961, -122.5056

# Bounding box around the San Pedro Creek watershed and the beach.
# Used to filter CEDEN by coordinates, NOT by name: there is a second
# "San Pedro Creek" in Goleta (Santa Barbara County) that a name search picks up.
PACIFICA_BBOX = dict(lat_min=37.56, lat_max=37.63, lon_min=-122.53, lon_max=-122.44)

# ---------------------------------------------------------------- BeachWatch (data.ca.gov)
CKAN_API = "https://data.ca.gov/api/3/action"
BEACHWATCH_RESULTS_ID = "7bd961cf-abe4-433b-8033-378161237ff3"
BEACHWATCH_STATIONS_URL = (
    "https://publish.data.ca.gov/dataset/b9c8ce91-40ff-4ad3-8164-bc17c46afb44/"
    "resource/98e628ff-d012-4982-ad32-b9f9ad8ab524/download/beach-monitoring-stations.csv"
)
BEACHWATCH_ADVISORIES_URL = (
    "https://publish.data.ca.gov/dataset/b9c8ce91-40ff-4ad3-8164-bc17c46afb44/"
    "resource/d5cd6a23-829c-426d-a63e-689a55a3db9c/download/beach-advisories.csv"
)
# Station_id -> short label. #5 sits at the creek mouth (the 303(d) listing site).
LINDA_MAR_STATIONS = {
    789: "San Pedro Creek (mouth)",
    782: "Linda Mar #5",
    783: "Linda Mar #6",
    1120: "Linda Mar #7 (pump stn)",
}
PRIMARY_STATION = 782

# ---------------------------------------------------------------- CEDEN surface-water FIB
CEDEN_RESOURCE_IDS = {
    "pre2010": "1d333989-559a-433f-b93f-bb43d21da2b9",
    "2010_2020": "04d98c22-5523-4cc1-86e7-3a6abf40bb60",
    "2020_present": "15a63495-8d9f-4a49-b43a-3092ef3106b9",
}

# ---------------------------------------------------------------- sewer spills (CIWQS)
CIWQS_BASE = "https://www.waterboards.ca.gov/water_issues/programs/sso/docs/data_files"
PACIFICA_WDID = "2SSO10100"   # City of Pacifica, Calera Creek Water Recycling Plant CS

# ---------------------------------------------------------------- weather
# NOAA GHCN-Daily rain gauges, nearest first
GHCN_STATIONS = {
    "US1CASM0033": "Pacifica 1.9 S (CoCoRaHS, ~Linda Mar)",
    "US1CASM0001": "Pacifica 0.3 W (CoCoRaHS)",
    "USC00043714": "Half Moon Bay",
    "USW00023234": "San Francisco Intl Airport",
}

# ---------------------------------------------------------------- creek flow (USGS)
# USGS 11162655 (San Pedro C at Pacifica) has NO continuous flow record:
# only two field visits (1977, 2015). Pilarcitos Creek at Half Moon Bay is the
# nearest coastal gauge with a daily record and is used as a regional wetness proxy.
USGS_SITES = {"11162630": "Pilarcitos Creek at Half Moon Bay"}

# ---------------------------------------------------------------- ocean
NDBC_BUOYS = {"46012": "Half Moon Bay", "46026": "San Francisco"}
TIDE_STATION = "9414290"  # San Francisco (Golden Gate)

# ---------------------------------------------------------------- standards
ENT_SSM = 104          # enterococcus single-sample maximum, MPN or CFU / 100 mL (AB 411)
ENT_STV = 110          # Ocean Plan statistical threshold value
ENT_GM = 30            # Ocean Plan 6-week rolling geometric mean objective
WET_SEASON_MONTHS = {11, 12, 1, 2, 3, 4}   # Nov-Apr
