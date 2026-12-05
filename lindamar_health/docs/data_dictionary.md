# Data dictionary - cleaned tables (`data/clean/`)

Produced by `scripts/week01_clean.py`. Dates are local Pacific time.

## bacteria_samples.csv.gz
One row per lab result (sample x analyte), San Mateo County, BeachWatch + CEDEN merged.

| Column | Meaning |
|---|---|
| station_key | BeachWatch `Station_id` (as text), or the CEDEN `StationCode` for CEDEN-only sites |
| station_name, beach_name | Names as published |
| lat, lon | Station coordinates |
| sample_date, sample_time | Date and local time (time blank when not recorded) |
| analyte | `enterococcus`, `e_coli`, `total_coliform`, `fecal_coliform` |
| qualifier | `=`, `<` (below detection), `>` (above test range) |
| result | Reported value, MPN/100 mL (for `<` and `>` this is the limit) |
| unit | Always `MPN/100mL` |
| method | Enterolert (enterococcus), Colilert-18 (E. coli, total coliform) |
| field_weather, field_storm_drain_flow | Sampler's field notes (BeachWatch only, often blank) |
| source | `BeachWatch` or `CEDEN:<data source>` |
| censored | `left` (non-detect), `right` (above range), `none` |
| result_sub | Value used for statistics: half the detection limit for non-detects, else `result` |
| log10_result | log10 of `result_sub` |
| ssm | Single-sample standard for the analyte (enterococcus 104, E. coli 400, fecal 400, total 10,000) |
| exceeds_ssm | True if the sample is above the standard (non-detects never exceed) |
| is_resample | True for any sample after the first of that station-day-analyte |
| linda_mar | True for stations 782, 783, 1120, 789 |
| site_label | Short Linda Mar label (blank for other stations) |
| site_type | `beach` or `creek` |
| km_to_creek_mouth | Distance to the San Pedro Creek mouth |
| year, month, season | Calendar parts; `season` = `wet` (Nov-Apr) or `dry` |

## sewer_spills_pacifica.csv
One row per reported spill, City of Pacifica.

| Column | Meaning |
|---|---|
| spill_id | CIWQS spill / event ID |
| report_system | Old order (2007-2023), new order (2023-), or private lateral |
| category | Category 1 (reached surface water or not fully recovered, >= 1,000 gal), 2, 3, or private lateral |
| start_dt, end_dt, start_date | Estimated start and end |
| duration_hr | end - start, hours |
| volume_gal, volume_recovered_gal, volume_to_surface_water_gal | Gallons |
| reached_surface_water | volume_to_surface_water_gal > 0 |
| destination, cause, location | As reported |
| lat, lon, km_to_creek_mouth | Location and distance to the creek mouth |
| south_pacifica | Latitude 37.56-37.61 (rough San Pedro Creek watershed) |
| storm_related | New order only: reporter's yes/no |
| year, season | Calendar year; wet/dry season |

## beach_advisories_sanmateo.csv
Postings and closures. `type` (Posting/Closure), `cause` (e.g. Sewage Spill, Rain),
`date_issued`, `date_opened`, `duration_days`, `linda_mar`.

## rain_weather_daily.csv
One row per day.

| Column | Meaning |
|---|---|
| rain_mm_<station> | Daily gauge total (GHCN, quality-flagged values removed) |
| rain_mm_openmeteo | ERA5 reanalysis daily total |
| rain_mm, rain_source | Best available value: Pacifica 1.9 S > Pacifica 0.3 W > Half Moon Bay > SFO > Open-Meteo |
| rain_24h_mm, rain_48h_mm, rain_72h_mm, rain_7d_mm | Rolling totals ending the morning of `date` |
| days_since_0p1in | Days since the last day with >= 0.1 in (2.54 mm) |
| water_year, season_to_date_mm | Oct-Sep water year and cumulative rain within it |
| om_* | Open-Meteo daily weather: precipitation hours, temperature max/min (C), shortwave radiation (MJ/m2), daylight (s), wind max (km/h), dominant wind direction |

## waves_daily.csv
Daily summaries of hourly buoy data. `wave_ht_mean_m`, `wave_ht_max_m` (significant wave height),
`dom_period_s`, `avg_period_s`, `wave_dir_deg` (median direction waves come from), `water_temp_c`,
`wind_speed_ms`, `n_obs`, `buoy` (46012, or 46026 when 46012 had no data that day).

## tides_daily.csv
From predicted hourly water level at San Francisco (MLLW datum): `tide_max_m`, `tide_min_m`,
`tide_mean_m`, `tide_range_m`, `spring_tide` (7-day mean range above the long-run median).

## streamflow_daily_pilarcitos.csv
USGS 11162630 daily mean discharge: `discharge_cfs`, `qualifier` (A = approved, P = provisional),
`discharge_change_1d` (fractional change from the previous day).
