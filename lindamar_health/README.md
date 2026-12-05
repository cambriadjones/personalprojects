# Linda Mar Surfer Health & Pollution
**Biostatistics & Data Science** · Cambria Jones

> From sewage pollution data, predicting when surfing at Linda Mar Beach is unsafe, estimating how many surfers get sick, and ranking city fixes by illness prevented per dollar.

## Abstract

Linda Mar Beach (Pacifica State Beach) is one of the Bay Area's most popular surf breaks and one of its most polluted. Surfrider's volunteer testing at the San Pedro Creek mouth failed health criteria **72% of the time in 2025**, and the state's draft 2026 impaired-waters assessment found **203 of 306** county samples at Linda Mar #5 exceeded the enterococcus geometric-mean objective. New DNA source tracking points to **human sewage** in the lower creek, which drains directly into the surf zone.

Pollution comes from two sources: chronic dry-weather contamination from San Pedro Creek, much of it likely from aging private sewer laterals, and acute storm-driven sewer overflows. Current advisories rely on weekly samples that take a day or more to process, so they describe yesterday's water. No study has measured the illness burden among Linda Mar surfers or compared fixes on cost per illness prevented.

This project builds an open, reproducible pipeline that joins 10+ public datasets (bacteria, sewer spills, rainfall, creek flow, waves and tides) into a daily site-level table. Generalized linear models explain what drives contamination. Gradient boosting and random forests predict unsafe days, benchmarked against the current sample-based method. Clustering defines storm types for evidence-based closures. Causal time-series methods, quantitative microbial risk assessment (QMRA) and a proposed surfer cohort study estimate illness risk and the effect of past sewer repairs. The results feed a cost-effectiveness ranking of interventions for the City of Pacifica.

## Objectives

1. Predict enterococcus exceedances (>104 MPN/100 mL) same-day and 1–3 days ahead
2. Identify the rainfall and creek conditions that precede sewer overflows
3. Separate human-sewage from animal contamination and locate where it enters the watershed
4. Estimate illness per 1,000 surf sessions by weather and water quality
5. Evaluate whether past sewer repairs reduced bacteria at the beach
6. Rank interventions by illness prevented per dollar

## Methods at a glance

| Layer | Methods |
|---|---|
| Data engineering | Python ingestion pipeline, DuckDB/Parquet, ~100 engineered features per site-day |
| Biostatistics | Logistic, negative binomial, gamma, mixed-effects (GLMM) and GAM models |
| Machine learning | Gradient boosting (XGBoost/LightGBM/H2O), random forest, clustering, SHAP |
| Causal inference | Interrupted time series, synthetic control, changepoint detection |
| Health risk | QMRA, Bayesian hierarchical modeling, prospective cohort design |
| Strategy | Cost-effectiveness analysis with Monte Carlo uncertainty |

## Data sources

California BeachWatch · CEDEN fecal indicator bacteria · Surfrider Blue Water Task Force · Linda Mar Water Quality Coalition (HF183 source tracking) · CIWQS sewer spill records · USGS stream gauge 11162655 · NOAA precipitation, buoy and tide data · SCCWRP Surfer Health Study

## Status

🚧 Proposal stage. Data pipeline in development.
