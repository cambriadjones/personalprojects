# Linda Mar Surfer Health & Sewage Pollution

**When is surfing at Linda Mar Beach (Pacifica State Beach) unsafe, how many surfers get sick,
and which city fixes prevent the most illness per dollar?**

Linda Mar has two pollution problems: chronic contamination from San Pedro Creek, where DNA source
tracking points to human sewage, and acute storm-driven sewer overflows. Advisories rely on weekly
samples that take a day or more to process, so they describe yesterday's water. This project builds
an open, reproducible pipeline from public data toward a same-day bacteria forecast, an illness-burden
estimate, and a ranked list of interventions for the City of Pacifica.

*This is a learning and advocacy project, not a substitute for official advisories. San Mateo County
Health remains the authority on beach closures.*

## Week 1: data foundation

<img src="figures/week01_exceedance_by_year.png" width="700" alt="Linda Mar #5 exceedance rate by year, 2005-2026">

- **Linda Mar #5 is the worst of 28 San Mateo County monitoring stations.** Since 2015, 48% of its
  weekly samples exceeded the enterococcus limit (104 MPN/100 mL).
- **It has gotten much worse:** exceedances ran about 9% in 2005-2013 and 62% since 2022. The lab method,
  station location and sampling time did not change.
- **Rain matters:** 26% of samples exceed with no rain in the prior 72 hours, and 68% after more than an inch.
- **Sewer spills:** Pacifica reported 172 spills since 2007. The largest, 2.94 million gallons from the Linda Mar
  Lift Station on 24 October 2021, went straight to the beach.
- **The baseline to beat:** acting on last week's sample catches 50% of unsafe samples, so a forecast must
  reach at least 60% sensitivity to meet the California NowCast bar.
- **Research corrections to the plan:** the San Pedro Creek USGS gauge has no daily flow record, the
  data.ca.gov BeachWatch file stops in March 2026 (CEDEN fills it), and a second "San Pedro Creek" in
  Goleta has to be filtered out.

[→ Full Week 1 findings](reports/week01_findings.md) · [Dataset research](docs/datasets.md) ·
[Data dictionary](docs/data_dictionary.md)

## Data

| Dataset | Source | Coverage |
|---|---|---|
| Beach & creek bacteria (enterococcus, E. coli, coliforms) | State Water Board BeachWatch + CEDEN | 1998-2026, 52 San Mateo stations |
| Sewer spills, City of Pacifica | CIWQS flat files | 2007-2026, 172 spills |
| Beach advisories & closures | BeachWatch | 1999-2026 |
| Daily rain (2 Pacifica gauges + fallbacks), hourly reanalysis | NOAA GHCN-Daily, Open-Meteo | 2005-2026 |
| Waves, water temperature | NOAA NDBC buoys 46012, 46026 | 2005-2026 |
| Tides | NOAA CO-OPS 9414290 | 2005-2026 |
| Creek flow proxy | USGS 11162630 Pilarcitos Creek | 2005-2026 |

Raw extracts (filtered to San Mateo County / Pacifica) are in `data/raw/`, cleaned tables in `data/clean/`.

## Reproduce

```bash
pip install -r requirements.txt
python scripts/run_week01.py                 # download, clean, analyze (~5 min)
python scripts/run_week01.py --no-download   # rerun cleaning + analysis on the committed raw data
```

## Layout

```
scripts/
  config.py                         station IDs, URLs, thresholds
  week01_download_*.py              one script per source -> data/raw/
  week01_clean.py                   units, non-detects, duplicates, merges -> data/clean/
  week01_analysis.py                inventory, exceedance rates, drivers, baseline -> figures/, reports/
  run_week01.py                     runs all of the above
data/raw/  data/clean/  figures/  reports/  docs/
```

## Roadmap

| Weeks | Phase |
|---|---|
| **1-4** | **Data foundation:** pull and clean all sources, build the daily feature table, reproduce official counts |
| 5-8 | Explain: EDA, GLMs (logistic, negative binomial, GAM, mixed effects), storm and site clustering |
| 9-14 | Predict: gradient boosting and random forest NowCast, 1-3 day forecast, sewer-overflow model |
| 15-20 | Health and causality: QMRA, Bayesian illness model, interrupted time series, synthetic control |
| 21-26 | Strategy: cost-effectiveness model, dashboard, decision memo for the City of Pacifica |

**Tools:** Python · pandas · statsmodels · matplotlib · requests (data.ca.gov CKAN, NOAA, USGS APIs)
