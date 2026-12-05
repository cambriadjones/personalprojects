"""Week 1 - Clean every raw dataset into tidy, analysis-ready tables.

Run after the week01_download_*.py scripts. Reads data/raw/, writes data/clean/.

Cleaning rules (see docs/data_dictionary.md for every output column):

Bacteria
  * BeachWatch (county samples) and CEDEN are merged. CEDEN repeats BeachWatch
    for Pacifica (99% identical values) but also has 1998-2004, samples after the
    data.ca.gov BeachWatch file stops (Mar 2026) and upstream creek sites.
    When both have a sample for the same station, day and analyte, BeachWatch wins
    because it carries the sample time and field notes.
  * Non-detects ("<10") are left-censored: `result` keeps the detection limit,
    `censored` = "left", and `result_sub` uses half the limit (sensitivity
    analyses can swap in DL or DL/sqrt(2)). Values like ">24196" are right-censored
    at the upper limit of the test.
  * One routine sample per station, day and analyte: the earliest. Later
    samples that day are flagged `is_resample` (AB 411 resampling after an
    exceedance) so they cannot double-count in rates.
Spills
  * Old (2007-Jun 2023) and new (Jun 2023-) CIWQS systems are combined; the new
    system's multiple report versions are collapsed to the latest version.
Covariates
  * Rain: best available daily gauge in priority order (Pacifica 1.9 S, then
    Pacifica 0.3 W, Half Moon Bay, SFO), with the source recorded.
  * Waves: buoy 46012 hourly, NDBC missing codes (99, 999, 9999) set to NaN,
    filled from 46026 when 46012 has no data that day.
  * Tides: daily max, min, range of predicted hourly level.
"""
import numpy as np
import pandas as pd

from config import (CLEAN_DIR, ENT_SSM, GHCN_STATIONS, LINDA_MAR_LAT,
                    LINDA_MAR_LON, LINDA_MAR_STATIONS, RAW_DIR,
                    WET_SEASON_MONTHS)

ANALYTE_MAP = {
    "Enterococcus": "enterococcus", "E. Coli": "e_coli", "E. coli": "e_coli",
    "Total Coliforms": "total_coliform", "Coliform, Total": "total_coliform",
    "Fecal Coliforms": "fecal_coliform", "Coliform, Fecal": "fecal_coliform",
}
# California ocean single-sample standards (AB 411), MPN/100 mL
SSM = {"enterococcus": ENT_SSM, "e_coli": 400, "fecal_coliform": 400, "total_coliform": 10000}

# CEDEN station code -> BeachWatch Station_id, for sites present in both
CEDEN_TO_BW = {
    "Linda Mar Beach #5": 782, "Linda Mar Beach #6": 783, "Linda Mar Beach #7": 1120,
    "San Pedro Creek": 789, "Rockaway Beach": 652, "Sharp Park Beach #3": 711,
    "Calera Creek": 786,
}


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def season(month):
    return np.where(pd.Series(month).isin(WET_SEASON_MONTHS), "wet", "dry")


# ======================================================================== bacteria
def clean_bacteria():
    bw = pd.read_csv(RAW_DIR / "beachwatch_results_sanmateo.csv.gz", low_memory=False)
    bw = pd.DataFrame({
        "station_key": bw["Station_id"].astype(str),
        "station_name": bw["Station_Name"],
        "beach_name": bw["Beach_Name"],
        "lat": bw["Station_UpperLat"], "lon": bw["Station_UpperLon"],
        "sample_date": pd.to_datetime(bw["SampleDate"]),
        "sample_time": bw["StartTime"].where(bw["StartTime"] != "00:00:00"),
        "analyte": bw["Parameter"].map(ANALYTE_MAP),
        "qualifier": bw["Qualifier"], "result": pd.to_numeric(bw["Result"], errors="coerce"),
        "unit": bw["Unit"].str.replace("ml", "mL"), "method": bw["AnalysisMethod"],
        "field_weather": bw["Weather"], "field_storm_drain_flow": bw["StormDrainFlow"],
        "source": "BeachWatch",
    })

    ce = pd.read_csv(RAW_DIR / "ceden_fib_pacifica.csv.gz", low_memory=False)
    ce_time = ce["CollectionTime"].astype(str).str[11:19]
    ce = pd.DataFrame({
        "station_key": ce["StationCode"].map(CEDEN_TO_BW).astype("Int64").astype(str)
                        .where(ce["StationCode"].isin(CEDEN_TO_BW), ce["StationCode"]),
        "station_name": ce["StationName"],
        "beach_name": None,
        "lat": ce["TargetLatitude"], "lon": ce["TargetLongitude"],
        "sample_date": pd.to_datetime(ce["SampleDate"].str[:10]),
        "sample_time": ce_time.where(~ce_time.isin(["00:00:00", ""])),
        "analyte": ce["Analyte"].map(ANALYTE_MAP),
        "qualifier": ce["ResultQualCode"], "result": pd.to_numeric(ce["Result"], errors="coerce"),
        "unit": ce["Unit"].str.replace(" mL", "mL").str.replace("MPN/100mL", "MPN/100mL"),
        "method": ce["MethodName"], "field_weather": None, "field_storm_drain_flow": None,
        "source": "CEDEN:" + ce["DataSource"].astype(str),
    })

    df = pd.concat([bw, ce], ignore_index=True)
    n0 = len(df)
    df = df.dropna(subset=["analyte", "result", "sample_date"])
    df["unit"] = "MPN/100mL"   # every Pacifica result is MPN (Colilert / Enterolert)

    # Same station + date + analyte + value from both sources = one sample. Keep BeachWatch.
    df["_src_rank"] = (df["source"] != "BeachWatch").astype(int)
    df = df.sort_values(["station_key", "sample_date", "analyte", "_src_rank", "sample_time"])
    df = df.drop_duplicates(["station_key", "sample_date", "analyte", "result", "qualifier"])
    # A CEDEN row for a station-day-analyte BeachWatch already has (value differs ~1%) is dropped
    has_bw = df[df["source"] == "BeachWatch"].set_index(["station_key", "sample_date", "analyte"]).index
    key = df.set_index(["station_key", "sample_date", "analyte"]).index
    df = df[(df["source"] == "BeachWatch") | ~key.isin(has_bw)].copy()
    print(f"  bacteria: {n0:,} raw rows -> {len(df):,} after merging sources")

    # Fill station names / coordinates for BeachWatch-coded CEDEN rows
    meta = (df[df["source"] == "BeachWatch"].groupby("station_key")[["station_name", "beach_name", "lat", "lon"]]
            .first())
    for c in meta.columns:
        df[c] = df[c].fillna(df["station_key"].map(meta[c]))

    # Censoring
    df["qualifier"] = df["qualifier"].fillna("=").str.strip()
    df["censored"] = df["qualifier"].map({"<": "left", ">": "right"}).fillna("none")
    df["result_sub"] = np.where(df["censored"] == "left", df["result"] / 2, df["result"])
    df["log10_result"] = np.log10(df["result_sub"].clip(lower=1))

    # Standard exceedance (a left-censored value never exceeds; right-censored >= limit does)
    df["ssm"] = df["analyte"].map(SSM)
    df["exceeds_ssm"] = (df["result"] > df["ssm"]) & (df["censored"] != "left")
    df.loc[(df["censored"] == "right") & (df["result"] >= df["ssm"]), "exceeds_ssm"] = True

    # One routine sample per station-day-analyte
    df = df.sort_values(["station_key", "analyte", "sample_date", "sample_time"], na_position="first")
    df["is_resample"] = df.duplicated(["station_key", "analyte", "sample_date"])

    # Context columns
    df["linda_mar"] = df["station_key"].isin([str(k) for k in LINDA_MAR_STATIONS])
    df["site_label"] = df["station_key"].map({str(k): v for k, v in LINDA_MAR_STATIONS.items()})
    df["site_type"] = np.where(df["station_name"].str.contains("Creek|Outfall|Drainage|Bridge|u/s|Adobe|Peralta",
                                                              case=False, na=False), "creek", "beach")
    df["km_to_creek_mouth"] = haversine_km(df["lat"], df["lon"], LINDA_MAR_LAT, LINDA_MAR_LON).round(2)
    df["year"] = df["sample_date"].dt.year
    df["month"] = df["sample_date"].dt.month
    df["season"] = season(df["month"])
    df = df.drop(columns="_src_rank").sort_values(["station_key", "sample_date", "analyte"])
    df.to_csv(CLEAN_DIR / "bacteria_samples.csv.gz", index=False, compression="gzip")
    print(f"  saved bacteria_samples.csv.gz ({len(df):,} rows, "
          f"{df['station_key'].nunique()} stations, {df['sample_date'].min():%Y-%m-%d} to "
          f"{df['sample_date'].max():%Y-%m-%d})")
    return df


# ======================================================================== spills
def _dt(s, fmt=None):
    return pd.to_datetime(s, format=fmt, errors="coerce")


def clean_spills():
    old = pd.read_csv(RAW_DIR / "ciwqs_sso_pacifica.csv", dtype=str)
    old = pd.DataFrame({
        "spill_id": old["SPILL ID"], "report_system": "CIWQS SSO (2007-2023)",
        "category": old["SPILL TYPE"],
        "start_dt": _dt(old["START DT"], "%m/%d/%Y %H:%M"),
        "end_dt": _dt(old["EST END DT"], "%m/%d/%Y %H:%M"),
        "volume_gal": pd.to_numeric(old["SPILL VOL"], errors="coerce"),
        "volume_recovered_gal": pd.to_numeric(old["SPILL VOL RECOVER"], errors="coerce"),
        "volume_to_surface_water_gal": pd.to_numeric(old["SPILL VOL REACH SURF"], errors="coerce"),
        "destination": old["FINAL SPILL DEST"], "cause": old["SPILL CAUSE"],
        "location": old["SPILL LOC NAME"],
        "lat": pd.to_numeric(old["LATTITUDE DECIMAL DEGREES"], errors="coerce"),
        "lon": pd.to_numeric(old["LONGITUDE DECIMAL DEGREES"], errors="coerce"),
        "storm_related": None,
    })

    new = pd.read_csv(RAW_DIR / "ciwqs_cat123_pacifica.csv", dtype=str)
    new["_v"] = pd.to_numeric(new["SPILL_REPORT_VERSION"], errors="coerce")
    new = new.sort_values("_v").drop_duplicates("SPILL_EVENT_ID", keep="last")
    new = pd.DataFrame({
        "spill_id": new["SPILL_EVENT_ID"], "report_system": "CIWQS 2022 Order (2023-)",
        "category": new["SPILL_TYPE"],
        "start_dt": _dt(new["ESTIMATED_SPILL_START_DATE_AND_TIME"], "%m/%d/%Y %H:%M"),
        "end_dt": _dt(new["SPILL_END_DATE_AND_TIME"], "%m/%d/%Y %H:%M"),
        "volume_gal": pd.to_numeric(new["ESTIMATED_TOTAL_SPILL_VOLUME_EXITING_THE_SYSTEM_(GAL)"], errors="coerce"),
        "volume_recovered_gal": pd.to_numeric(new["ESTIMATED_TOTAL_SPILL_VOLUME_RECOVERED_(GAL)"], errors="coerce"),
        "volume_to_surface_water_gal": pd.to_numeric(
            new["ESTIMATED_SPILL_VOLUME_THAT_DISCHARGED_TO_SURFACE_WATERS_(GAL)"], errors="coerce"),
        "destination": new["SPILL_DESTINATION(S)"], "cause": new["SPILL_CAUSE(S)"],
        "location": new["SPILL_LOCATION_NAME"],
        "lat": pd.to_numeric(new["LATITUDE"], errors="coerce"),
        "lon": pd.to_numeric(new["LONGITUDE"], errors="coerce"),
        "storm_related": new["WAS_THE_SPILL_ASSOCIATED_WITH_A_STORM_EVENT_(YES_NO)?"],
    })

    plsd = pd.read_csv(RAW_DIR / "ciwqs_plsd_pacifica.csv", dtype=str)
    plsd = pd.DataFrame({
        "spill_id": plsd["SPILL_ID"], "report_system": "Private lateral (PLSD)",
        "category": "Private lateral",
        "start_dt": _dt(plsd["START_DT"], "%d-%b-%y %I.%M.%S.%f %p"),
        "end_dt": _dt(plsd["EST_END_DT"], "%d-%b-%y %I.%M.%S.%f %p"),
        "volume_gal": pd.to_numeric(plsd["SPILL_VOL"], errors="coerce"),
        "volume_recovered_gal": pd.to_numeric(plsd["SPILL_VOL_RECOVER"], errors="coerce"),
        "volume_to_surface_water_gal": pd.to_numeric(plsd["SPILL_VOL_REACH_SURF"], errors="coerce"),
        "destination": plsd["FINAL_SPILL_DEST"], "cause": plsd["SPILL_CAUSE"],
        "location": plsd["SPILL_LOC_NAME"],
        "lat": pd.to_numeric(plsd["LATTITUDE_DECIMAL_DEGREES"], errors="coerce"),
        "lon": pd.to_numeric(plsd["LONGITUDE_DECIMAL_DEGREES"], errors="coerce"),
        "storm_related": None,
    })

    df = pd.concat([old, new, plsd], ignore_index=True)
    df["start_date"] = df["start_dt"].dt.normalize()
    df["duration_hr"] = ((df["end_dt"] - df["start_dt"]).dt.total_seconds() / 3600).round(2)
    df["reached_surface_water"] = df["volume_to_surface_water_gal"].fillna(0) > 0
    df["km_to_creek_mouth"] = haversine_km(df["lat"], df["lon"], LINDA_MAR_LAT, LINDA_MAR_LON).round(2)
    # Rough San Pedro Creek watershed: south Pacifica, south of ~37.61 N
    df["south_pacifica"] = df["lat"].between(37.56, 37.61)
    df["year"] = df["start_dt"].dt.year
    df["season"] = season(df["start_dt"].dt.month)
    bad = df["start_dt"].isna().sum()
    if bad:
        print(f"  warning: {bad} spills with unparsed start time")
    df = df.sort_values("start_dt")
    df.to_csv(CLEAN_DIR / "sewer_spills_pacifica.csv", index=False)
    print(f"  saved sewer_spills_pacifica.csv ({len(df)} spills, "
          f"{df['start_dt'].min():%Y-%m-%d} to {df['start_dt'].max():%Y-%m-%d})")
    return df


def clean_advisories():
    a = pd.read_csv(RAW_DIR / "beachwatch_advisories_sanmateo.csv", low_memory=False)
    out = pd.DataFrame({
        "advisory_id": a["Advisory id"], "station_id": a["Station_id"],
        "station_name": a["HistoricalStationName"].fillna(a["Station_Name"]),
        "beach_name": a["Beach_Name"],
        "date_issued": _dt(a["DateofAdvisory"], "%m/%d/%Y"),
        "date_opened": _dt(a["DateOpened"], "%m/%d/%Y"),
        "type": a["AdvisoryType"], "cause": a["AdvisoryCause"],
        "duration_days": pd.to_numeric(a["DURATION CALCULATED"], errors="coerce"),
        "enterococcus": a["Enterococcus"], "source_text": a["Source"],
    })
    out["linda_mar"] = out["station_id"].isin(LINDA_MAR_STATIONS)
    out = out.sort_values("date_issued")
    out.to_csv(CLEAN_DIR / "beach_advisories_sanmateo.csv", index=False)
    print(f"  saved beach_advisories_sanmateo.csv ({len(out)} advisories, "
          f"{out['linda_mar'].sum()} at Linda Mar)")


# ======================================================================== covariates
def clean_rain():
    g = pd.read_csv(RAW_DIR / "ghcn_daily_precip.csv")
    g["DATE"] = pd.to_datetime(g["DATE"])
    # GHCN attribute string: measurement flag, quality flag, source, obs time.
    # Drop values that failed NOAA quality checks (non-blank quality flag).
    qflag = g["PRCP_ATTRIBUTES"].astype(str).str.split(",").str[1].fillna("")
    g.loc[qflag.str.strip() != "", "PRCP"] = np.nan
    wide = g.pivot_table(index="DATE", columns="STATION", values="PRCP", aggfunc="first")
    wide = wide.rename(columns=lambda s: f"rain_mm_{s}")

    om = pd.read_csv(RAW_DIR / "openmeteo_daily.csv", parse_dates=["time"]).set_index("time")
    days = pd.date_range(min(wide.index.min(), om.index.min()), max(wide.index.max(), om.index.max()))
    out = wide.reindex(days)
    out["rain_mm_openmeteo"] = om["precipitation_sum"].reindex(days)

    out["rain_mm"] = np.nan
    out["rain_source"] = None
    for st in GHCN_STATIONS:                      # priority order
        col = f"rain_mm_{st}"
        if col in out:
            fill = out["rain_mm"].isna() & out[col].notna()
            out.loc[fill, "rain_mm"] = out.loc[fill, col]
            out.loc[fill, "rain_source"] = st
    fill = out["rain_mm"].isna()
    out.loc[fill, "rain_mm"] = out.loc[fill, "rain_mm_openmeteo"]
    out.loc[fill & out["rain_mm"].notna(), "rain_source"] = "openmeteo"

    # Rolling totals. CoCoRaHS gauges are read ~7 am for the prior 24 h, so the
    # value dated D covers D-1 morning to D morning: rain_72h on D ends that morning.
    out["rain_24h_mm"] = out["rain_mm"]
    out["rain_48h_mm"] = out["rain_mm"].rolling(2, min_periods=1).sum()
    out["rain_72h_mm"] = out["rain_mm"].rolling(3, min_periods=1).sum()
    out["rain_7d_mm"] = out["rain_mm"].rolling(7, min_periods=1).sum()
    wet = out["rain_mm"] >= 2.54                  # 0.1 inch
    last_wet = out.index.to_series().where(wet).ffill()
    out["days_since_0p1in"] = (out.index.to_series() - last_wet).dt.days
    wy = np.where(out.index.month >= 10, out.index.year + 1, out.index.year)   # water year Oct-Sep
    out["water_year"] = wy
    out["season_to_date_mm"] = out.groupby("water_year")["rain_mm"].cumsum()
    out.index.name = "date"

    met = om.drop(columns=["precipitation_sum"]).add_prefix("om_")
    out = out.join(met)
    out.to_csv(CLEAN_DIR / "rain_weather_daily.csv")
    print(f"  saved rain_weather_daily.csv ({len(out):,} days); rain source share:\n"
          + out["rain_source"].value_counts(normalize=True).round(3).to_string())


def _ndbc_daily(buoy):
    b = pd.read_csv(RAW_DIR / f"ndbc_{buoy}_stdmet.csv.gz", dtype=str, low_memory=False)
    b["WDIR"] = b.get("WDIR", pd.Series(dtype=str)).fillna(b.get("WD"))
    yy = pd.to_numeric(b["YY"], errors="coerce")
    yy = np.where(yy < 100, yy + 1900, yy)
    # Files before 2005-ish have no minute column; since 2018 buoys report every
    # 10 minutes, with waves only at :40, so the minute must be part of the key.
    minute = pd.to_numeric(b["mm"], errors="coerce").fillna(0) if "mm" in b else 0
    ts = pd.to_datetime(dict(year=yy, month=pd.to_numeric(b["MM"]), day=pd.to_numeric(b["DD"]),
                             hour=pd.to_numeric(b["hh"]), minute=minute), errors="coerce", utc=True)
    out = pd.DataFrame({"ts": ts.dt.tz_convert("America/Los_Angeles")})
    for c in ["WVHT", "DPD", "APD", "MWD", "WTMP", "WSPD", "WDIR"]:
        v = pd.to_numeric(b[c].replace("MM", np.nan), errors="coerce")
        out[c] = v.mask(v.isin([99.0, 999.0, 9999.0]))
    out = out.dropna(subset=["ts"]).drop_duplicates("ts")
    out["date"] = out["ts"].dt.tz_localize(None).dt.normalize()
    d = out.groupby("date").agg(
        wave_ht_mean_m=("WVHT", "mean"), wave_ht_max_m=("WVHT", "max"),
        dom_period_s=("DPD", "mean"), avg_period_s=("APD", "mean"),
        wave_dir_deg=("MWD", "median"), water_temp_c=("WTMP", "mean"),
        wind_speed_ms=("WSPD", "mean"), n_obs=("WVHT", "count"))
    return d


def clean_waves():
    primary, backup = _ndbc_daily("46012"), _ndbc_daily("46026")
    days = pd.date_range(min(primary.index.min(), backup.index.min()),
                         max(primary.index.max(), backup.index.max()))
    p, b = primary.reindex(days), backup.reindex(days)
    use_backup = p["wave_ht_mean_m"].isna() & b["wave_ht_mean_m"].notna()
    out = p.copy()
    out.loc[use_backup] = b.loc[use_backup]
    out["buoy"] = np.where(use_backup, "46026", np.where(p["wave_ht_mean_m"].notna(), "46012", None))
    out.index.name = "date"
    out.round(3).to_csv(CLEAN_DIR / "waves_daily.csv")
    print(f"  saved waves_daily.csv ({len(out):,} days); buoy share:\n"
          + out["buoy"].value_counts(normalize=True, dropna=False).round(3).to_string())


def clean_tides():
    t = pd.read_csv(RAW_DIR / "tides_9414290_hourly_pred.csv.gz", parse_dates=["time"])
    t["date"] = t["time"].dt.normalize()
    d = t.groupby("date")["tide_m"].agg(tide_max_m="max", tide_min_m="min", tide_mean_m="mean")
    d["tide_range_m"] = d["tide_max_m"] - d["tide_min_m"]
    # spring/neap: 7-day centered mean of daily range, above median = spring
    d["spring_tide"] = d["tide_range_m"].rolling(7, center=True, min_periods=1).mean() > d["tide_range_m"].median()
    d.round(3).to_csv(CLEAN_DIR / "tides_daily.csv")
    print(f"  saved tides_daily.csv ({len(d):,} days)")


def clean_streamflow():
    q = pd.read_csv(RAW_DIR / "usgs_daily_discharge.csv")
    out = pd.DataFrame({
        "date": pd.to_datetime(q["dateTime"].str[:10]),
        "site_no": q["site_no"].astype(str),
        "discharge_cfs": pd.to_numeric(q["value"], errors="coerce"),
        "qualifier": q["qualifiers"].astype(str).str.strip("[]'\""),
    })
    out.loc[out["discharge_cfs"] < 0, "discharge_cfs"] = np.nan    # -999999 = missing
    out = out.sort_values("date")
    out["discharge_change_1d"] = out["discharge_cfs"].pct_change(fill_method=None).round(3)
    out.to_csv(CLEAN_DIR / "streamflow_daily_pilarcitos.csv", index=False)
    print(f"  saved streamflow_daily_pilarcitos.csv ({len(out):,} days, "
          f"{out['discharge_cfs'].isna().mean():.1%} missing)")


def main():
    print("Cleaning bacteria ...");     clean_bacteria()
    print("Cleaning spills ...");       clean_spills()
    print("Cleaning advisories ...");   clean_advisories()
    print("Cleaning rain/weather ..."); clean_rain()
    print("Cleaning waves ...");        clean_waves()
    print("Cleaning tides ...");        clean_tides()
    print("Cleaning streamflow ...");   clean_streamflow()


if __name__ == "__main__":
    main()
