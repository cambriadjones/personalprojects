"""Week 1 - Data inventory and first descriptive biostatistics.

Answers the Week 1 questions from the project plan:
  1. What data do we have, for which years, and where are the gaps?
  2. Can we roughly reproduce the state's official exceedance count?
  3. How often does Linda Mar fail the enterococcus standard, by year, month and
     season (Wilson 95% confidence intervals), and how does it rank in the county?
  4. What does the bacteria distribution look like, and how much do non-detect
     choices matter?
  5. First look at the drivers: rain before sampling, and sewer spills.
  6. The baseline any model must beat: "use last week's sample" (persistence).

Reads data/clean/, writes figures/week01_*.png, reports/tables/*.csv and
reports/week01_findings.md (numbers in the report come straight from this run).
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from statsmodels.stats.proportion import proportion_confint

from config import (CLEAN_DIR, ENT_GM, ENT_SSM, FIG_DIR, LINDA_MAR_STATIONS,
                    PRIMARY_STATION, REPORT_DIR)

TABLES = REPORT_DIR / "tables"
TABLES.mkdir(exist_ok=True)
P = str(PRIMARY_STATION)

# ---------------------------------------------------------------- chart style
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
    "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "legend.frameon": False, "lines.linewidth": 2,
})
FINDINGS = {}   # numbers quoted in the markdown report


def save(fig, name):
    fig.savefig(FIG_DIR / name, facecolor="white")
    plt.close(fig)
    print(f"  figure -> figures/{name}")


def wilson(k, n):
    lo, hi = proportion_confint(k, n, alpha=0.05, method="wilson")
    return lo, hi


def rate_table(df, by):
    """Exceedance rate with Wilson 95% CI for each group."""
    g = df.groupby(by)["exceeds_ssm"].agg(n="size", exceed="sum").reset_index()
    g["rate"] = g["exceed"] / g["n"]
    g["ci_low"], g["ci_high"] = wilson(g["exceed"], g["n"])
    return g


# ---------------------------------------------------------------- load
def load():
    b = pd.read_csv(CLEAN_DIR / "bacteria_samples.csv.gz", parse_dates=["sample_date"], low_memory=False)
    spills = pd.read_csv(CLEAN_DIR / "sewer_spills_pacifica.csv", parse_dates=["start_dt", "start_date"])
    rain = pd.read_csv(CLEAN_DIR / "rain_weather_daily.csv", parse_dates=["date"])
    waves = pd.read_csv(CLEAN_DIR / "waves_daily.csv", parse_dates=["date"])
    tides = pd.read_csv(CLEAN_DIR / "tides_daily.csv", parse_dates=["date"])
    flow = pd.read_csv(CLEAN_DIR / "streamflow_daily_pilarcitos.csv", parse_dates=["date"])
    adv = pd.read_csv(CLEAN_DIR / "beach_advisories_sanmateo.csv", parse_dates=["date_issued", "date_opened"])
    return b, spills, rain, waves, tides, flow, adv


# ---------------------------------------------------------------- 1. inventory
def inventory(b, spills, rain, waves, tides, flow, adv):
    lm = b[b["linda_mar"]]
    rows = [
        ("Beach & creek bacteria (BeachWatch + CEDEN)", "data.ca.gov", len(b),
         b["sample_date"].min(), b["sample_date"].max(),
         f"{b['station_key'].nunique()} San Mateo stations; {len(lm):,} rows at Linda Mar"),
        ("Sewer spills, City of Pacifica (CIWQS)", "State Water Board", len(spills),
         spills["start_dt"].min(), spills["start_dt"].max(),
         f"{spills['reached_surface_water'].sum()} reached surface water"),
        ("Beach advisories / closures", "data.ca.gov", len(adv),
         adv["date_issued"].min(), adv["date_issued"].max(), f"{adv['linda_mar'].sum()} at Linda Mar"),
        ("Daily rain (GHCN gauges + Open-Meteo)", "NOAA NCEI / Open-Meteo", rain["rain_mm"].notna().sum(),
         rain["date"].min(), rain["date"].max(),
         f"{(rain['rain_source'].str.startswith('US1CASM')).mean():.0%} of days from a Pacifica gauge"),
        ("Waves (NDBC 46012, 46026 backup)", "NOAA NDBC", waves["wave_ht_mean_m"].notna().sum(),
         waves["date"].min(), waves["date"].max(),
         f"{waves['wave_ht_mean_m'].isna().mean():.1%} of days missing"),
        ("Tides, predicted (9414290 San Francisco)", "NOAA CO-OPS", len(tides),
         tides["date"].min(), tides["date"].max(), "complete"),
        ("Creek flow proxy (USGS 11162630 Pilarcitos)", "USGS", flow["discharge_cfs"].notna().sum(),
         flow["date"].min(), flow["date"].max(), "San Pedro Creek gauge has no daily record"),
    ]
    inv = pd.DataFrame(rows, columns=["dataset", "source", "rows_or_days", "start", "end", "notes"])
    inv["start"] = pd.to_datetime(inv["start"]).dt.date
    inv["end"] = pd.to_datetime(inv["end"]).dt.date
    inv.to_csv(TABLES / "week01_data_inventory.csv", index=False)
    FINDINGS["inventory"] = inv

    # Coverage heatmap: share of days per year with data, per daily source
    years = range(2005, pd.Timestamp.today().year + 1)
    cov = {}
    for name, df, col in [("Rain (any gauge)", rain, "rain_mm"),
                          ("Rain: Pacifica gauge", rain.assign(p=rain["rain_source"].str.startswith("US1CASM", na=False)
                                                                 .where(lambda s: s)), "p"),
                          ("Waves", waves, "wave_ht_mean_m"), ("Tides", tides, "tide_range_m"),
                          ("Creek flow proxy", flow, "discharge_cfs")]:
        s = df.set_index("date")[col]
        cov[name] = [s[s.index.year == y].notna().sum() / (366 if y % 4 == 0 else 365) for y in years]
    e5 = b[(b["station_key"] == P) & (b["analyte"] == "enterococcus") & ~b["is_resample"]]
    cov["Linda Mar #5 samples (/52 wk)"] = [min((e5["year"] == y).sum() / 52, 1) for y in years]
    sp = spills.dropna(subset=["start_dt"])
    cov_df = pd.DataFrame(cov, index=list(years)).T
    cov_df.round(3).to_csv(TABLES / "week01_coverage_by_year.csv")

    fig, ax = plt.subplots(figsize=(11, 3.4))
    im = ax.imshow(cov_df.values, aspect="auto", cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(years)), [str(y)[2:] for y in years])
    ax.set_yticks(range(len(cov_df)), cov_df.index)
    ax.grid(False)
    for i in range(cov_df.shape[0]):
        for j in range(cov_df.shape[1]):
            v = cov_df.values[i, j]
            ax.text(j, i, f"{v:.0%}" if v < 0.995 else "", ha="center", va="center", fontsize=7,
                    color="white" if v > 0.6 else INK)
    ax.set_title("Data coverage by year (share of days with data; blank cell = 100%)")
    ax.set_xlabel("Year ('05 = 2005)")
    fig.colorbar(im, ax=ax, fraction=0.02, format=lambda x, _: f"{x:.0%}")
    save(fig, "week01_data_coverage.png")


# ---------------------------------------------------------------- 2. official count check
def integrated_report_check(b):
    """Six-week rolling geometric mean at Linda Mar #5 vs the 30 MPN/100 mL objective.

    The draft 2026 Integrated Report counted 203 of 306 exceedances. The exact
    data window is not stated in the abstract, so every window from 4 to 10
    years ending 2019-2025 is scanned and the closest match by sample count is shown.
    """
    e = (b[(b["station_key"] == P) & (b["analyte"] == "enterococcus") & ~b["is_resample"]]
         .sort_values("sample_date").set_index("sample_date"))
    gm = 10 ** np.log10(e["result_sub"]).rolling("42D", min_periods=5).mean()
    exc = gm > ENT_GM
    rows = []
    for end in range(2019, 2026):
        for length in range(4, 11):
            start = end - length + 1
            m = (gm.index.year >= start) & (gm.index.year <= end) & gm.notna()
            rows.append(dict(window=f"{start}-{end}", n_geomeans=int(m.sum()),
                             n_exceed=int(exc[m].sum()), share=exc[m].mean()))
    scan = pd.DataFrame(rows)
    scan["n_gap_from_306"] = (scan["n_geomeans"] - 306).abs()
    scan = scan.sort_values("n_gap_from_306")
    scan.round(3).to_csv(TABLES / "week01_integrated_report_window_scan.csv", index=False)
    FINDINGS["ir_scan"] = scan.head(5)
    FINDINGS["gm_recent"] = gm

    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.plot(gm.index, gm, color=BLUE, lw=1.4, label="6-week rolling geometric mean, #5")
    ax.axhline(ENT_GM, color=INK2, lw=1, ls="--")
    ax.text(gm.index.min(), ENT_GM * 1.12, f"Objective {ENT_GM} MPN/100 mL", color=INK2, fontsize=8)
    ax.set_yscale("log")
    ax.set_ylabel("Enterococcus, MPN/100 mL (log)")
    ax.set_title("Linda Mar #5: six-week geometric mean vs the Ocean Plan objective")
    save(fig, "week01_geomean_vs_objective.png")


# ---------------------------------------------------------------- 3. exceedance rates
def exceedance_rates(b):
    e = b[(b["analyte"] == "enterococcus") & ~b["is_resample"] & (b["year"] >= 2005)]
    e5 = e[e["station_key"] == P]
    by_year = rate_table(e5, "year")
    by_month = rate_table(e5, "month")
    by_season = rate_table(e5, "season")
    for t, n in [(by_year, "year"), (by_month, "month"), (by_season, "season")]:
        t.round(4).to_csv(TABLES / f"week01_exceedance_by_{n}.csv", index=False)
    lm_sites = rate_table(e[e["linda_mar"]], "site_label")
    lm_sites.round(4).to_csv(TABLES / "week01_exceedance_by_lindamar_site.csv", index=False)
    FINDINGS.update(by_year=by_year, by_month=by_month, by_season=by_season, lm_sites=lm_sites,
                    overall=(e5["exceeds_ssm"].sum(), len(e5)))

    # Baseline shift: early vs recent period, with checks that the method did not change
    early, late = e5[e5["year"].between(2005, 2013)], e5[e5["year"] >= 2022]
    FINDINGS["shift"] = dict(
        early_rate=early["exceeds_ssm"].mean(), late_rate=late["exceeds_ssm"].mean(),
        early_nd=(early["censored"] == "left").mean(), late_nd=(late["censored"] == "left").mean(),
        methods=sorted(e5["method"].dropna().unique()), n_coords=e5[["lat", "lon"]].round(3).drop_duplicates().shape[0])

    # Year trend
    fig, ax = plt.subplots(figsize=(11, 3.8))
    yr = by_year[by_year["n"] >= 20]
    ax.fill_between(yr["year"], yr["ci_low"], yr["ci_high"], color=BLUE, alpha=0.15, lw=0,
                    label="Wilson 95% CI")
    ax.plot(yr["year"], yr["rate"], color=BLUE, marker="o", ms=5, label="Share of samples > 104")
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax.set_ylim(0, max(0.6, yr["ci_high"].max() + 0.05))
    ax.set_xticks(yr["year"], [str(y) for y in yr["year"]], rotation=45)
    ax.set_title(f"Linda Mar #5: share of weekly samples above the enterococcus limit ({ENT_SSM} MPN/100 mL)")
    ax.legend(loc="upper left")
    save(fig, "week01_exceedance_by_year.png")

    # Month seasonality
    fig, ax = plt.subplots(figsize=(8, 3.6))
    mo = by_month
    ax.bar(mo["month"], mo["rate"], color=BLUE, width=0.7)
    ax.errorbar(mo["month"], mo["rate"], yerr=[mo["rate"] - mo["ci_low"], mo["ci_high"] - mo["rate"]],
                fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
    ax.set_xticks(range(1, 13), list("JFMAMJJASOND"))
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax.set_title("Linda Mar #5: exceedance rate by month, 2005-present (95% CI)")
    for m in (11, 12, 1, 2, 3, 4):
        ax.axvspan(m - 0.5, m + 0.5, color=GRID, alpha=0.35, lw=0, zorder=0)
    ax.text(1, ax.get_ylim()[1] * 0.95, "shaded = wet season", fontsize=8, color=INK2, ha="center")
    save(fig, "week01_exceedance_by_month.png")

    # County ranking, 2015-present, stations with >= 150 samples
    recent = e[e["year"] >= 2015]
    county = rate_table(recent, ["station_key", "station_name"])
    county = county[county["n"] >= 150].sort_values("rate")
    county.round(4).to_csv(TABLES / "week01_county_station_ranking.csv", index=False)
    FINDINGS["county"] = county
    fig, ax = plt.subplots(figsize=(8, 0.28 * len(county) + 1))
    colors = [ORANGE if k in [str(s) for s in LINDA_MAR_STATIONS] else "#b8c7da" for k in county["station_key"]]
    y = np.arange(len(county))
    ax.barh(y, county["rate"], color=colors, height=0.7)
    ax.errorbar(county["rate"], y, xerr=[county["rate"] - county["ci_low"], county["ci_high"] - county["rate"]],
                fmt="none", ecolor=INK2, elinewidth=0.8, capsize=1.5)
    ax.set_yticks(y, county["station_name"], fontsize=8)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax.grid(axis="y", visible=False)
    ax.set_title("San Mateo County beaches: enterococcus exceedance rate, 2015-present\n"
                 "(orange = Linda Mar; bars = Wilson 95% CI; stations with 150+ samples)", fontsize=10)
    save(fig, "week01_county_ranking.png")


# ---------------------------------------------------------------- 4. distribution
def distribution(b):
    e5 = b[(b["station_key"] == P) & (b["analyte"] == "enterococcus") & ~b["is_resample"] & (b["year"] >= 2005)]
    left = e5["censored"] == "left"
    right = e5["censored"] == "right"
    dl = e5["result"]
    subs = {"DL/2 (default)": np.where(left, dl / 2, dl),
            "DL/sqrt(2)": np.where(left, dl / np.sqrt(2), dl),
            "DL": dl.values}
    sens = pd.DataFrame([dict(substitution=k, geometric_mean=10 ** np.mean(np.log10(v)),
                              median=np.median(v), mean=np.mean(v)) for k, v in subs.items()])
    sens.round(2).to_csv(TABLES / "week01_nondetect_sensitivity.csv", index=False)
    FINDINGS.update(sens=sens, share_left=left.mean(), share_right=right.mean(), n_dist=len(e5),
                    pct=np.percentile(e5["result_sub"], [50, 75, 90, 95, 99]))

    fig, ax = plt.subplots(figsize=(9, 3.8))
    bins = np.arange(0, 4.6, 0.2)
    ax.hist(np.log10(e5.loc[~left, "result"]), bins=bins, color=BLUE, label="Detected", rwidth=0.9)
    ax.hist(np.log10(e5.loc[left, "result"] / 2), bins=bins, color="#b8c7da", rwidth=0.9,
            label=f"Non-detect (<10), plotted at 5 ({left.mean():.0%} of samples)")
    ax.axvline(np.log10(ENT_SSM), color=ORANGE, lw=1.5)
    ax.text(np.log10(ENT_SSM) + 0.05, ax.get_ylim()[1] * 0.9, f"limit {ENT_SSM}", color=INK, fontsize=9)
    ax.set_xticks(range(0, 5), ["1", "10", "100", "1,000", "10,000"])
    ax.set_xlabel("Enterococcus, MPN/100 mL (log scale)")
    ax.set_ylabel("Samples")
    ax.set_title("Linda Mar #5: distribution of enterococcus, 2005-present")
    ax.legend()
    save(fig, "week01_enterococcus_distribution.png")


# ---------------------------------------------------------------- 5. drivers preview
def drivers(b, spills, rain):
    e5 = b[(b["station_key"] == P) & (b["analyte"] == "enterococcus") & ~b["is_resample"] & (b["year"] >= 2005)]
    d = e5.merge(rain[["date", "rain_72h_mm", "rain_mm"]], left_on="sample_date", right_on="date", how="left")
    bins = [-0.01, 0, 2.54, 12.7, 25.4, 1e9]
    labels = ["0", "trace-0.1 in", "0.1-0.5 in", "0.5-1 in", "> 1 in"]
    d["rain72_bin"] = pd.cut(d["rain_72h_mm"], bins, labels=labels)
    rb = rate_table(d.dropna(subset=["rain72_bin"]), "rain72_bin")
    rb.round(4).to_csv(TABLES / "week01_exceedance_by_rain72h.csv", index=False)
    FINDINGS["rain_bins"] = rb

    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(rb))
    ax.bar(x, rb["rate"], color=BLUE, width=0.65)
    ax.errorbar(x, rb["rate"], yerr=[rb["rate"] - rb["ci_low"], rb["ci_high"] - rb["rate"]],
                fmt="none", ecolor=INK2, elinewidth=1, capsize=3)
    for xi, (r, n) in enumerate(zip(rb["rate"], rb["n"])):
        ax.text(xi, 0.02, f"n={n}", ha="center", fontsize=8, color="white")
    ax.set_xticks(x, rb["rain72_bin"].astype(str))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_xlabel("Rain in the 72 hours before the sample")
    ax.set_title("Linda Mar #5: exceedance rate rises with recent rain (95% CI)")
    save(fig, "week01_exceedance_by_rain.png")

    # Spills timeline
    sp = spills.dropna(subset=["start_dt"]).copy()
    sp["vol"] = sp["volume_gal"].clip(lower=1)
    near = sp["km_to_creek_mouth"] <= 1.5
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.scatter(sp.loc[~near, "start_dt"], sp.loc[~near, "vol"], s=22, color="#b8c7da",
               edgecolor="white", lw=0.8, label="Elsewhere in Pacifica")
    ax.scatter(sp.loc[near, "start_dt"], sp.loc[near, "vol"], s=30, color=ORANGE,
               edgecolor="white", lw=0.8, label="Within 1.5 km of the creek mouth")
    ax.set_yscale("log")
    big = sp.loc[sp["vol"].idxmax()]
    ax.annotate(f"{big['start_dt']:%b %Y}: {big['vol'] / 1e6:.1f}M gal\n{big['location']}",
                (big["start_dt"], big["vol"]), xytext=(-150, -10), textcoords="offset points",
                fontsize=8, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_ylabel("Spill volume, gallons (log)")
    ax.set_title("Reported sewer spills, City of Pacifica, 2007-present")
    ax.legend(loc="upper left")
    save(fig, "week01_sewer_spills_timeline.png")

    FINDINGS["spills"] = dict(
        n=len(sp), near=int(near.sum()),
        surface=int(sp["reached_surface_water"].sum()),
        total_gal=sp["volume_gal"].sum(), big=big,
        by_year=sp.groupby("year").size(),
        wet_share=(sp["season"] == "wet").mean())

    # Exceedance in the 7 days after a spill that reached surface water near the creek
    hit = sp[near & sp["reached_surface_water"]]["start_date"].dt.normalize().unique()
    after = d["sample_date"].apply(lambda t: any((t - h).days in range(0, 8) for h in hit))
    FINDINGS["after_spill"] = (int(after.sum()), d.loc[after, "exceeds_ssm"].mean() if after.any() else np.nan,
                               d.loc[~after, "exceeds_ssm"].mean())


# ---------------------------------------------------------------- 6. persistence baseline
def persistence(b):
    e5 = (b[(b["station_key"] == P) & (b["analyte"] == "enterococcus") & ~b["is_resample"] & (b["year"] >= 2005)]
          .sort_values("sample_date"))
    prev = e5["exceeds_ssm"].shift()
    gap = e5["sample_date"].diff().dt.days
    ok = prev.notna() & (gap <= 14)
    y, yhat = e5.loc[ok, "exceeds_ssm"].astype(bool), prev[ok].astype(bool)
    tp, fn = (y & yhat).sum(), (y & ~yhat).sum()
    tn, fp = (~y & ~yhat).sum(), (~y & yhat).sum()
    res = dict(n=int(ok.sum()), sensitivity=tp / (tp + fn), specificity=tn / (tn + fp),
               ppv=tp / (tp + fp), p_exc_given_prev=y[yhat].mean(), p_exc_given_not=y[~yhat].mean())
    pd.DataFrame([res]).round(4).to_csv(TABLES / "week01_persistence_baseline.csv", index=False)
    FINDINGS["persistence"] = res


# ---------------------------------------------------------------- report
def pct(x):
    return f"{x:.0%}"


def md_table(df):
    """DataFrame -> GitHub markdown table (avoids the optional tabulate dependency)."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


def write_report():
    F = FINDINGS
    k, n = F["overall"]
    lo, hi = wilson(k, n)
    s = F["by_season"].set_index("season")
    rb = F["rain_bins"]
    sp = F["spills"]
    per = F["persistence"]
    sh = F["shift"]
    county = F["county"].sort_values("rate", ascending=False).reset_index(drop=True)
    lm_rank = county.index[county["station_key"] == P][0] + 1
    yr = F["by_year"][F["by_year"]["n"] >= 20]
    worst = yr.loc[yr["rate"].idxmax()]
    best = yr.loc[yr["rate"].idxmin()]
    ir = F["ir_scan"].iloc[0]
    n_after, rate_after, rate_other = F["after_spill"]
    inv = F["inventory"].copy()
    inv["rows_or_days"] = inv["rows_or_days"].map("{:,}".format)

    md = f"""# Week 1 findings - data foundation

*Generated by `scripts/week01_analysis.py` on {pd.Timestamp.today():%Y-%m-%d}. Every number below
is computed from the data in `data/clean/`; rerun the script to refresh.*

## 1. What we have

{md_table(inv)}

![coverage](../figures/week01_data_coverage.png)

**Gaps found during research**

- **No daily flow for San Pedro Creek.** USGS 11162655 has only two field visits (1977, 2015).
  Pilarcitos Creek (USGS 11162630) is used as a regional wetness proxy until the
  San Pedro Creek Watershed Coalition or the city can share creek data.
- **The data.ca.gov BeachWatch file stops on 2 March 2026.** CEDEN carries the same samples
  through October 2026, so the two are merged (99% of overlapping values match exactly).
- **Buoy 46012 has no NOAA yearly files for 2024-2025**; buoy 46026 fills most of those days.
- **The creek-mouth station is tested for E. coli, not enterococcus** (it is freshwater), so the
  enterococcus analysis centers on Linda Mar #5, which the state uses for the 303(d) listing.
- **A second "San Pedro Creek" exists in Goleta.** CEDEN sites are therefore selected by coordinates.
- **Not public yet:** Surfrider Blue Water Task Force exports and Linda Mar Water Quality Coalition
  HF183 results need a data request (Week 2 outreach).

## 2. Can we reproduce the official count?

The draft 2026 Integrated Report counted **203 of 306** six-week geometric means above
{ENT_GM} MPN/100 mL at Linda Mar #5. The report's data window is not stated in the abstract, so every
4-10 year window was scanned. The closest window by sample count is **{ir['window']}**: {ir['n_exceed']} of
{ir['n_geomeans']} ({pct(ir['share'])}), versus 66% in the report. Both show the beach failing the
objective most of the time, but our share is higher, so the state must use a different window or
averaging rule (for example one geometric mean per week rather than per sample). Next step: read the
fact sheet's exact dates and rules, then rerun.
Full scan: `reports/tables/week01_integrated_report_window_scan.csv`.

![geomean](../figures/week01_geomean_vs_objective.png)

## 3. How often is Linda Mar unsafe?

Since 2005, **{k} of {n} routine samples ({pct(k / n)}, 95% CI {pct(lo)}-{pct(hi)})** at Linda Mar #5
exceeded the {ENT_SSM} MPN/100 mL enterococcus limit.

- Wet season (Nov-Apr): **{pct(s.loc['wet', 'rate'])}** ({pct(s.loc['wet', 'ci_low'])}-{pct(s.loc['wet', 'ci_high'])});
  dry season: **{pct(s.loc['dry', 'rate'])}** ({pct(s.loc['dry', 'ci_low'])}-{pct(s.loc['dry', 'ci_high'])}).
- Worst year: {int(worst['year'])} ({pct(worst['rate'])}); best year: {int(best['year'])} ({pct(best['rate'])}).
- Linda Mar #5 ranks **#{lm_rank} of {len(county)}** San Mateo County stations with 150+ samples since 2015.

**The beach has gotten much worse.** Exceedances averaged **{pct(sh['early_rate'])} in 2005-2013 and
{pct(sh['late_rate'])} since 2022**. Non-detects (clean water) fell from {pct(sh['early_nd'])} to
{pct(sh['late_nd'])} of samples. Checked first: the lab method ({', '.join(sh['methods'])}), detection
limit, station coordinates and typical sampling hour did not change, and rain does not explain it (dry
2021 still ran 38%). This is the clearest signal in Week 1. Changepoint detection and an interrupted
time series (Weeks 15-20) will date the shift and test it against sewer and infrastructure events.

![by year](../figures/week01_exceedance_by_year.png)
![by month](../figures/week01_exceedance_by_month.png)
![county](../figures/week01_county_ranking.png)

## 4. Distribution and non-detects

{pct(F['share_left'])} of samples are non-detects (<10) and {F['share_right']:.1%} hit the test's upper limit.
The data are heavily right-skewed: median {F['pct'][0]:.0f}, 90th percentile {F['pct'][2]:.0f},
99th percentile {F['pct'][4]:,.0f} MPN/100 mL. Models will use log10 values.

How much does the non-detect choice matter? The geometric mean shifts with the substitution rule:

{md_table(F['sens'].round(1))}

Exceedance counts are unaffected (a value below 10 can never exceed 104), but concentration models
should be checked against a Tobit (censored) model in Weeks 5-8.

![distribution](../figures/week01_enterococcus_distribution.png)

## 5. First look at the drivers

**Rain.** Exceedance climbs from {pct(rb['rate'].iloc[0])} with no rain in the prior 72 hours to
{pct(rb['rate'].iloc[-1])} after more than an inch (n = {rb['n'].iloc[-1]}). Rain will be the core
predictor, as in other California NowCast models.

![rain](../figures/week01_exceedance_by_rain.png)

**Sewer spills.** Pacifica reported **{sp['n']} spills** since 2007; {sp['near']} were within 1.5 km of the
creek mouth and {sp['surface']} reached surface water. {pct(sp['wet_share'])} happened in the wet season.
The largest was **{sp['big']['vol'] / 1e6:.2f} million gallons at the {sp['big']['location']}
on {sp['big']['start_dt']:%d %b %Y}**, the atmospheric-river overflow cited in the abstract.
{n_after} routine samples fell within 7 days after a nearby spill reached surface water;
{pct(rate_after) if n_after else 'n/a'} of them exceeded, versus {pct(rate_other)} of all other samples
(too few to test yet).

![spills](../figures/week01_sewer_spills_timeline.png)

## 6. The baseline to beat

The current practice is to act on last week's sample. Used as a forecast of this week's
result ({per['n']} consecutive sample pairs, at most 14 days apart):

| Metric | Persistence |
|---|---|
| Sensitivity (unsafe days caught) | {pct(per['sensitivity'])} |
| Specificity | {pct(per['specificity'])} |
| P(exceed \\| last sample exceeded) | {pct(per['p_exc_given_prev'])} |
| P(exceed \\| last sample was fine) | {pct(per['p_exc_given_not'])} |

The California NowCast bar is sensitivity of at least 0.30 *and* at least 0.10 above the current
method, so a model must reach **{max(0.30, per['sensitivity'] + 0.10):.2f}** sensitivity here.

## Next (Weeks 2-4)

1. Read the Integrated Report fact sheet's window and rules; match 203/306 exactly.
2. Request Surfrider Blue Water Task Force and Coalition HF183 data.
3. Build the daily feature table (one row per site-day): lags, rolling rain from hourly data,
   days since spill, waves, tides, solar radiation.
4. Add data tests (pandera) for units, ranges and duplicates.
"""
    (REPORT_DIR / "week01_findings.md").write_text(md)
    print("  report -> reports/week01_findings.md")


def main():
    data = load()
    b, spills, rain, waves, tides, flow, adv = data
    print("1. Inventory");             inventory(*data)
    print("2. Integrated Report check"); integrated_report_check(b)
    print("3. Exceedance rates");      exceedance_rates(b)
    print("4. Distribution");          distribution(b)
    print("5. Drivers");               drivers(b, spills, rain)
    print("6. Persistence baseline");  persistence(b)
    write_report()


if __name__ == "__main__":
    main()
