# Week 1 dataset research

What was checked for each source in the project plan, what was found, and how it is accessed.
Station IDs and URLs live in [`scripts/config.py`](../scripts/config.py).

## Tier 1: outcome and exposure data

### 1. Beach Water Quality Monitoring Results - Bacteria (BeachWatch)
- **Publisher:** California State Water Resources Control Board, on data.ca.gov
  (dataset `beach-water-quality-postings-and-closures`).
- **What it is:** San Mateo County Environmental Health's weekly samples: enterococcus
  (Enterolert), E. coli and total coliform (Colilert-18), all in MPN/100 mL.
- **Linda Mar stations:**

  | Station_id | Name | Records | Notes |
  |---|---|---|---|
  | 782 | Linda Mar Beach #5 | 2005-2026 | Creek mouth; the 303(d) listing site. Enterococcus weekly. |
  | 783 | Linda Mar Beach #6 | 2005-2008 | Inactive since 2008 |
  | 1120 | Linda Mar Beach #7 (S. pump station) | 2021-2026 | Added 2021 |
  | 789 | San Pedro Creek | 2015-2026 | Freshwater: E. coli and total coliform, almost no enterococcus |

- **Access:** the statewide CSV is 1.75 GB. The portal's datastore API accepts SQL, so
  `week01_download_beachwatch.py` pulls only San Mateo County (77,301 rows since 2005).
- **Finding:** the data.ca.gov file ends on **2 March 2026**. The same samples run later in CEDEN (below).
- **Also pulled:** station metadata (coordinates, sampling schedule) and the advisories
  (postings/closures) file, 510 records at Linda Mar.

### 2. Surface Water - Fecal Indicator Bacteria Results (CEDEN + BeachWatch)
- **Publisher:** State Water Board, data.ca.gov (`surface-water-fecal-indicator-bacteria-results`),
  three files: before 2010, 2010-2020, 2020-present.
- **What it adds:** BeachWatch samples back to 1998, samples through **19 October 2026**,
  the state's precomputed 30-day and 6-week geometric means, and a handful of upstream creek
  sites (San Pedro Creek North Fork, Adobe Drive, Shamrock outfall, and others).
- **Overlap check:** 1,045 Linda Mar #5 enterococcus samples appear in both sources;
  99.0% have identical values. The cleaned table keeps the BeachWatch row when both exist.
- **Trap:** a second **San Pedro Creek in Goleta** (stations GVWSP1, GVWSP3, 315SPC,
  latitude 34.4) matches a name search. Sites are selected by a coordinate box instead.

### 3. Surfrider Blue Water Task Force
- Weekly enterococcus at the creek mouth, sampled on different days than the county.
- **Not downloadable in bulk.** Needs an export request to the San Mateo chapter. Week 2.

### 4. Linda Mar Water Quality Coalition
- Creek FIB at 4 sites since July 2024; HF183 human-marker and other source-tracking markers.
- **Needs a data-sharing agreement.** Week 2 outreach.

### 5. CIWQS Sanitary Sewer System flat files
- **Publisher:** State Water Board; flat files refreshed daily at
  `waterboards.ca.gov/water_issues/programs/sso/docs/data_files/`.
- **City of Pacifica WDID:** `2SSO10100` (Calera Creek Water Recycling Plant collection system).
- **Files used:** `SSO.txt` (2007 to 5 June 2023, 157 Pacifica spills), `Cat1-2-3-Spills.txt`
  (2022 General Order, June 2023 onward, 4 spills after collapsing report versions),
  `PLSD.txt` (private laterals, 11), `plps_spills.txt` (new-order private laterals, 1).
- **Confirms the abstract:** 24 Oct 2021, **2,938,986 gallons** from the Linda Mar Lift Station
  to the beach.

### 6. USGS 11162655 San Pedro C A Pacifica
- **Finding: no continuous discharge record.** The site catalog shows only two field
  visits (1977-08-29 and 2015-09-02).
- **Substitute:** USGS **11162630 Pilarcitos Creek at Half Moon Bay**, daily since 1966, the
  nearest coastal gauge. It tracks how wet coastal watersheds are, not San Pedro Creek itself.
  The San Pedro Creek Watershed Coalition may hold local stage data.

### 7. Integrated Report fact sheets
- Used as a check: the draft 2026 report counts 203 of 306 six-week geometric means above
  30 MPN/100 mL at Linda Mar #5. Week 1 could not match it exactly without the report's
  data window (see `reports/week01_findings.md`, section 2).

## Tier 2: environmental covariates

| Source | Station(s) | Coverage | Notes |
|---|---|---|---|
| NOAA NCEI GHCN-Daily | US1CASM0033 Pacifica 1.9 S | Dec 2015 - now | CoCoRaHS volunteer gauge, ~Linda Mar |
| | US1CASM0001 Pacifica 0.3 W | Jun 2008 - now | CoCoRaHS |
| | USC00043714 Half Moon Bay | 2005 - now | Fallback before 2008 |
| | USW00023234 SFO | 2005 - now | Last resort |
| Open-Meteo archive (ERA5) | grid cell 37.64, -122.44 | 2005 - now, hourly | Gap-free; hourly rain for 24/48/72 h windows; solar radiation, cloud, temperature |
| NOAA NDBC buoys | 46012 Half Moon Bay | 2005-2023 + last 45 days | No yearly files for 2024-2025 |
| | 46026 San Francisco | 2005 - now | Fills 46012 gaps |
| NOAA CO-OPS tides | 9414290 San Francisco | 2005 - 2026, hourly predictions | Observed hourly heights were not returned by the API; predictions are gap-free |
| CDEC / county rain gauges | - | - | Not needed: GHCN has two Pacifica gauges |
| Calera Creek plant influent | - | - | Public records request (Week 2-4) |
| PRISM / soil moisture | - | - | Week 3-4 |

**Rain timing:** CoCoRaHS gauges are read around 7 a.m. for the prior 24 hours, so the value
dated D covers the morning of D-1 to the morning of D. Most county samples are taken 8-11 a.m., so
`rain_72h_mm` on the sample date (D + D-1 + D-2) is the rain in the 72 hours before sampling.

## Tier 3: health and context
Not part of Week 1. The Surfer Health Study, EPA 2012 criteria, Census ACS and county GIS are
planned for Weeks 15-26.
