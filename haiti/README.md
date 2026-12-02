# Haiti food prices, 2005-2025

Monthly retail prices for staple foods in Haiti's main markets, with the code used to check the data, measure price persistence, test the earlier forecasting models, and analyze what has moved prices since 2005. The work supports the Rethinking Early Warning (REW) initiative at the Center for Climate Systems Research, Columbia University.

**Status.** Exploratory research code and results. Nothing here is validated for operational use in humanitarian programming or procurement.

**Contents**

1. [Main findings](#1-main-findings)
2. [Quick start](#2-quick-start)
3. [Repository layout](#3-repository-layout)
4. [Data sources](#4-data-sources)
5. [Derived datasets](#5-derived-datasets)
6. [Methods](#6-methods)
7. [Results files](#7-results-files)
8. [Limitations](#8-limitations)
9. [What is not included](#9-what-is-not-included)
10. [References](#10-references)

Longer write-ups: [`docs/DATA_AUDIT.md`](docs/DATA_AUDIT.md) (data quality and model corrections), [`docs/PRICE_ANALYSIS.md`](docs/PRICE_ANALYSIS.md) (what moved prices), [`docs/MODELS.md`](docs/MODELS.md) (modelling plan and status).

---

## 1. Main findings

**Prices are highly persistent, and more so since 2018.** In a model of log price on its own lag with series and calendar-month effects, the monthly carryover coefficient (rho) is 0.989 over 2005-2024 but 0.931 before 2019. Estimated in moving five-year windows, it rises from 0.884 (window ending 2018) to 0.993 (ending 2022) and eases to 0.954 (ending 2024).

**No model yet beats last month's price.** Over 2019-2021, carrying the last observed price forward has a mean absolute percentage error (MAPE) of 6.45%, against 8.30% for the persistence model fitted before 2019. Over 2022-2024, it has 7.0% against 8.4% for the corrected shock model with rainfall and conflict.

**The earlier shock model (V2) had three specification errors.** Travel time was collinear with market fixed effects, 7.6% of "one-month" lags spanned longer gaps, and one bad dollar price entered the sample. After correction, conflict over the previous three months remains positively associated with prices; same-month conflict and the interaction terms do not.

**Since 2018, staple prices in gourdes have roughly quadrupled.** About half the rise in log terms reflects the depreciation of the gourde. The other half is a real increase: dollar prices roughly doubled, for domestic and imported staples alike.

**Exchange-rate pass-through is fast and broad.** About half of a depreciation reaches retail prices within three months (0.56 for imported staples, 95% interval 0.43-0.70; 0.49 for domestic, 0.36-0.62), most of it in the same month.

**The data need care.** WFP's dollar prices use a near-fixed exchange rate before 2014. CHIRPS rainfall totals are corrupted at coastal markets, although the z-scores are usable. The WFP and FEWS NET price files draw on the same underlying CNSA and FEWS NET collection, so neither can validate the other.

## 2. Quick start

Requirements: Python 3.10 or newer with `pandas`, `numpy`, `matplotlib` and `statsmodels`. The optional R plotting script needs `readr`, `dplyr`, `ggplot2`, `stringr`, `lubridate` and `scales`.

```bash
git clone https://github.com/mjpuma/FoodPriceCausation
cd FoodPriceCausation/haiti/scripts
python audit.py               # data checks              -> results/audit/
python model_ab.py            # Models A and B           -> results/persistence/
python build_price_panel.py   # analysis-ready panel     -> data/haiti_price_panel.csv
python analyze_prices.py      # price analysis           -> results/price_analysis/
```

Each script runs in under a minute and is deterministic: rerunning it reproduces the committed outputs. Two scripts need files that are not in the repository, and the R script runs from the repository root:

```bash
python v2_model_check.py --panel /path/to/haiti_food_price_v2_final_model_sample.csv   # needs the ACLED-derived panel
python prepare_data.py --source /path/to/HaitiFoodPrices                                # rebuilds data/ from the working folder
Rscript haiti/scripts/plots_timeseries.R                                                # -> results/timeseries_plots/
```

## 3. Repository layout

```text
haiti/
  README.md                 This file
  data/
    haiti_price_panel.csv                       Analysis-ready panel (Section 5)
    wfp_haiti_retail_prices.csv                 WFP retail prices, original columns
    fewsnet_cnsa_market_panel.csv.gz            FEWS NET/CNSA panel, prices per kg or litre
    fx_htg_per_usd_monthly_fewsnet_implied.csv  Monthly HTG per USD, 2005-2026
    brh_htg_per_usd_monthly.csv                 BRH reference rate, Oct 2022 to Jun 2026
    chirps_v3_market_monthly.csv                CHIRPS v3 rainfall in market buffers
    markets_wfp.csv                             WFP market coordinates
    commodity_classification.csv                V2 classification of WFP series (superseded, see Section 5)
  scripts/
    common.py               Shared loaders and the fixed-effects estimator
    prepare_data.py         Builds data/ from the project working folder
    audit.py                Data checks
    model_ab.py             Models A and B
    build_price_panel.py    Builds the analysis-ready panel
    analyze_prices.py       Indices, decomposition, pass-through, seasonality, dispersion
    v2_model_check.py       Reproduces and corrects the V2 shock model
    plots_timeseries.R      Time-series plots from the FEWS NET panel
  results/
    audit/                  Data-check tables and the exchange-rate figure
    persistence/            rho estimates, fixed-window path, holdout metrics
    price_analysis/         Price indices, decomposition, pass-through, seasonality, dispersion
    v2_model/               V2 outputs as originally reported (contain errors; kept for the record)
    v2_model_check/         Reproduction and corrected re-estimation of V2
  maps/                     Interactive maps of average and latest prices by food and market
  docs/                     DATA_AUDIT.md, PRICE_ANALYSIS.md, MODELS.md
```

## 4. Data sources

### 4.1 WFP retail food prices

| | |
| --- | --- |
| Provider | World Food Programme (WFP), via the Humanitarian Data Exchange: [Haiti - Food Prices](https://data.humdata.org/dataset/wfp-food-prices-for-haiti) |
| Underlying sources | Coordination Nationale de la Sécurité Alimentaire (CNSA) and FEWS NET, through FAO GIEWS FPMA |
| File in this repository | `data/wfp_haiti_retail_prices.csv` (16,444 rows) |
| Coverage | January 2005 to July 2025; nine long-running markets (Port-au-Prince, Cap-Haitien, Cayes, Gonaives, Hinche, Jacmel, Jeremie, Ouanaminthe, Port-de-Paix) plus three Jeremie-area markets with one month each (July 2025) |
| Commodities | 12 staples in regular use, plus sparse fruit and vegetable series with one to three observations |
| Fields | date, admin1, admin2, market, market_id, latitude, longitude, category, commodity, commodity_id, unit, priceflag, pricetype, currency, price, usdprice |
| Units | Local units: marmite, pound, gallon, 350 g packet. All prices are retail, `actual`, in HTG |
| Gaps | No prices in September 2024 or January to June 2025, consistent with the pause in FEWS NET operations in early 2025 |
| Licence | Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO) |
| Known issues | `usdprice` uses a near-fixed rate of about 42.5 HTG per USD from 2005 to 2013. One row (Jeremie, red beans, April 2023) has `usdprice` = 1.0. See Section 6.1 |

The file was taken from the V2 working panel, which holds the original WFP columns unchanged.

### 4.2 FEWS NET and CNSA market prices

| | |
| --- | --- |
| Provider | Famine Early Warning Systems Network (FEWS NET) and CNSA. Source data: [FEWS NET markets and trade data](https://fews.net/data/markets-and-trade); weekly series also on [HDX](https://data.humdata.org/dataset/fewsnet_staple_food_price_data_for_haiti_weekly_103) |
| File in this repository | `data/fewsnet_cnsa_market_panel.csv.gz` (29,972 rows), a monthly panel prepared by the project team from FEWS NET/CNSA monthly market price records |
| Coverage | January 2005 to February 2026; ten markets, one per department (adds Fond-des-Negres, from October 2010) |
| Prices | Median HTG and USD per kg (per litre for oil), median raw price, common unit. Product variants that map to the same model commodity are aggregated by their median |
| Other fields | Commodity group, import or domestic class, distance and approximate travel time to Port-au-Prince (straight line at 40 km/h), proxy agro-ecological zone |
| Licence | Public; cite FEWS NET and CNSA |
| Known issues | Variant mixing within cells; one marmite factor (2.722 kg) for all commodities; travel times and zones are proxies. Empty rainfall and travel-time placeholder columns were removed |

### 4.3 Exchange rate

| | |
| --- | --- |
| BRH reference rate | Banque de la République d'Haïti, `Série taux` PDFs for fiscal years 2022-23 to 2025-26 ([brh.ht](https://www.brh.ht/)), parsed to monthly values for October 2022 to June 2026 (45 months) in `data/brh_htg_per_usd_monthly.csv`. PDF file names are kept in `source_pdf` |
| FEWS NET implied rate | HTG price divided by USD price in the FEWS NET panel. The ratio is identical across all rows in a month (maximum spread 0.0003%), so it is the rate FEWS NET applied. Over the 36 months that overlap with BRH, it differs by -0.26% on average (range -1.2% to +1.9%). Saved for January 2005 to February 2026 in `data/fx_htg_per_usd_monthly_fewsnet_implied.csv` |
| Use | The FEWS NET implied rate is the main exchange-rate series here, because it covers the whole period and agrees with BRH |

### 4.4 Rainfall

| | |
| --- | --- |
| Provider | Climate Hazards Center, UC Santa Barbara: CHIRPS v3 monthly, Latin America tiles ([CHC](https://chc.ucsb.edu/)); Funk et al. (2026) |
| File in this repository | `data/chirps_v3_market_monthly.csv` (6,528 rows) |
| Processing | Mean of 0.05 degree cells within 25 km of each WFP market; monthly totals 1981-2026; climatological mean and standard deviation for 1981-2010; anomaly and z-score |
| Licence | Public domain |
| Known issue | Seven of twelve buffers (Cap-Haitien, Gonaives, Jacmel, Jeremie and the three Jeremie-area markets) include ocean cells coded as no-data, which enter the mean and make totals negative. Z-scores are unaffected (Section 6.1). Do not use the millimetre totals |

### 4.5 Conflict (not included)

ACLED event data were aggregated to counts within 50 km of each market by month (2018 to mid-2025) for the V2 model. ACLED's terms of use restrict redistribution, so neither the events nor the market-month aggregates are in this repository. Only aggregate model outputs that used them are included.

## 5. Derived datasets

### 5.1 `data/haiti_price_panel.csv`

The main analysis file: 16,394 rows, 136 series (market by commodity by unit), January 2005 to July 2025. Built by `scripts/build_price_panel.py` from the WFP file.

| Field | Description |
| --- | --- |
| month | Calendar month, YYYY-MM |
| market, admin1, latitude, longitude | Market and location |
| core_market | True for the nine markets with 2005-2024 coverage |
| commodity, unit, series | Commodity, local unit, and series identifier |
| supply_group | `imported` or `domestic` (below) |
| price_htg | Retail price, nominal HTG per unit |
| fx_htg_per_usd, fx_source | Monthly exchange rate and its source (FEWS NET implied for every row; BRH and WFP are fallbacks) |
| price_usd | `price_htg / fx_htg_per_usd`, replacing WFP's `usdprice` |
| dlog_htg | Change in log HTG price from the previous month; empty if the previous month is missing |

| Group | Commodities (units) |
| --- | --- |
| Imported | Imported maize meal (pound); vegetable oil (gallon); pasta (350 g); imported rice (pound, marmite); tchako rice (marmite); wheat flour (marmite); white sugar (marmite) |
| Domestic | Black beans and red beans (marmite, pound); local maize meal (marmite); local rice (marmite, pound); sorghum (marmite, pound) |

Tchako rice (an imported brand) and white sugar are classed as imported, correcting the V2 classification, which labelled them mixed. This follows the project's first-stage supply mapping based on USDA grain balances, FAO GIEWS and FEWS NET market fundamentals. Sparse fruit and vegetable series are dropped.

### 5.2 Other derived files

- `data/fx_htg_per_usd_monthly_fewsnet_implied.csv`: see Section 4.3.
- `results/price_analysis/price_index_by_group.csv`: monthly price indices for imported and domestic staples, in HTG and USD (2018 average = 100).

## 6. Methods

Notation: *s* indexes a series (market, commodity, unit), *t* a month, *m(t)* the calendar month, and *P* the nominal HTG price. All results are associations in observational data.

### 6.1 Data audit (`audit.py`)

| Check | Method | Result |
| --- | --- | --- |
| Coverage and duplicates | Rows by market and month; duplicates on market, commodity, unit, price type and month | No duplicates; months with no WFP prices listed |
| Implied exchange rate | price / usdprice, compared across rows within a month, with FEWS NET and with BRH | WFP rate near-fixed at about 42.5 in 2005-2013, 2-21% above FEWS NET; one inconsistent row |
| Large moves | Consecutive-month changes in log price above 0.5 | 58 of 15,570; none above 1.0; three spike-and-reverse cases |
| Variant mixing | FEWS NET cells with more than one product variant; max/min price ratio | 4,198 of 25,774 cells; median ratio 1.25 |
| Units | Raw price / price per common unit | 2.722 kg per marmite for all commodities |
| Cross-source agreement | WFP prices converted to per kg or litre and matched to FEWS NET by market, commodity and month | 50% identical; correlation of monthly changes 0.71 |
| CHIRPS | Share of negative totals by buffer; correlation of z-scores with a clean neighbouring buffer | Negative at 7 of 12 buffers; neighbour correlations 0.80-0.91 |
| Map comparability | First month of each FEWS NET market-commodity series | 31 series start after 2008 |

Why the CHIRPS z-scores survive: if a fixed share *f* of the cells in a buffer is coded −9999, the buffer mean is (1 − *f*) × true rainfall − 9999 *f*. The shift cancels in the anomaly and the scale factor cancels in the z-score, provided *f* is constant over time. The high correlations with clean neighbours are consistent with this.

### 6.2 Models A and B (`model_ab.py`)

Sample: the nine core markets, January 2005 to December 2024, prices above zero, one observation per series and month (median if duplicated; there are none), and only transitions between consecutive calendar months. This gives 15,570 transitions in 131 series.

Model A carries the last price forward:

$$\widehat{\log P}_{s,t} = \log P_{s,t-1}$$

Model B adds a series effect and calendar-month effects:

$$\log P_{s,t} = \alpha_s + \rho \log P_{s,t-1} + \delta_{m(t)} + \varepsilon_{s,t}$$

It is estimated by ordinary least squares with series and calendar-month dummies (January omitted). Standard errors are heteroskedasticity-robust (HC1). The within R-squared is computed after removing both sets of fixed effects by alternating projections, as in the R package `fixest`.

- **Benchmarks:** full sample and pre-2019 sample.
- **Fixed windows:** re-estimated on every 60-month window from January 2005-December 2009 to January 2020-December 2024 (181 windows). A window ending in month *E* uses transitions whose current and lagged months both fall in the 60 months ending in *E*.
- **Holdout:** Model B is fitted on transitions before January 2019, and both models predict each month of 2019-2021 one step ahead from the observed previous price. Errors are computed on price levels: MAPE, mean absolute error (MAE) and root mean squared error (RMSE) in HTG, plus the mean log error (positive values mean under-prediction).

All values reproduce the project's Step 1 memo exactly, except the Model B holdout (8.30% against 8.09%).

### 6.3 Check of the V2 shock model (`v2_model_check.py`)

The V2 model regressed log WFP USD price on its lag; CHIRPS rainfall terms (z-score lagged one month, three-month mean of z-scores); ACLED conflict terms (log of events within 50 km in the month, and of the three-month total); log straight-line travel time to the nearest port; and fixed effects for market, commodity-unit and calendar month. M3 added interactions of domestic and imported indicators with rainfall and conflict. Sample: 6,336 rows, nine markets, January 2018 to December 2024.

Step 1 reproduces M0-M3 exactly (same N, R-squared and AIC). Step 2 tests the specification:

| Problem | Test | Result |
| --- | --- | --- |
| Travel time identification | Distinct values within market; rank of the design matrix | One value per market; rank 38 of 39 columns |
| Lag definition | Gap in months between each row and the row its lag comes from | 482 rows with gaps of 2-43 months |
| Bad dollar price | Rows with log USD price or lag equal to zero | Jeremie red beans, April 2023, in outcome and lag |

Step 3 re-estimates with USD prices recomputed from HTG at a consistent monthly rate, consecutive-month transitions only (5,740 rows), and travel time dropped where market effects are present. Standard errors are reported as HC1, clustered by series, and clustered by market (only nine clusters, so read these with caution). Validation trains on 2018-2021 and tests on 2022-2024, now including Model A as the benchmark. A leave-one-market-out test drops market effects so that travel time is identified, and compares the result with Model A in each held-out market.

### 6.4 Price analysis (`analyze_prices.py`)

Sample: core markets, January 2005 to December 2024.

**Price indices.** For each supply group, log price is regressed on series dummies and month dummies:

$$\log P_{s,t} = \mu_s + \tau_t + e_{s,t}$$

The month effects form the index, normalized so that the 2018 average equals 100. This time-dummy method handles gaps and changing coverage. The dollar index uses log(price_usd); because every series is converted at the same monthly rate, it equals the HTG index minus the log exchange rate.

**Decomposition.** Between the annual averages of two years, the change in the log HTG index equals the change in the log exchange rate plus the change in the log USD index. The table reports each as a percentage change, with the share of the log HTG change due to the exchange rate.

**Exchange-rate pass-through.**

$$\Delta \log P_{s,t} = \sum_{k=0}^{3} \beta_{g,k}\, \Delta \log E_{t-k} + \mu_s + \delta_{m(t)} + u_{s,t}$$

Here *E* is HTG per USD and *g* the supply group, with separate coefficients for imported and domestic staples in one regression. Only consecutive-month price changes enter. The cumulative pass-through is the sum of the four coefficients. Standard errors are clustered two ways, by series and by month, because the exchange rate is common to all series in a month; clustering by series alone understates them by about half. Estimated for 2005-2024, 2005-2017 and 2018-2024.

**Seasonality.** For each group, the monthly change in log price is regressed on twelve calendar-month dummies (no intercept) and the four exchange-rate terms, with standard errors clustered by series and by month. The month effects are demeaned, cumulated into a seasonal profile and centred on zero.

**Dispersion between markets.** For each commodity, unit and month with prices in at least five markets, the standard deviation of log price across markets measures how much prices differ between places. Values are averaged across commodity-units in each group and smoothed with a 12-month rolling mean.

## 7. Results files

| Folder | Files |
| --- | --- |
| `results/audit/` | `wfp_coverage_by_market.csv`, `wfp_missing_months.csv`, `wfp_usdprice_inconsistent_rows.csv`, `wfp_large_monthly_changes.csv`, `fx_comparison_monthly.csv`, `fx_comparison.png`, `fewsnet_cells_with_several_variants.csv`, `fewsnet_variant_mixing_by_commodity.csv`, `fewsnet_coverage_market_commodity.csv`, `fewsnet_vs_wfp_agreement.csv`, `chirps_by_market.csv`, `chirps_zscore_neighbour_correlation.csv` |
| `results/persistence/` | `rho_benchmarks.csv`, `rho_fixed_window_all.csv`, `rho_fixed_window_december.csv`, `rho_fixed_window.png`, `holdout_2019_2021_model_a_b.csv` |
| `results/v2_model_check/` | `diagnostics.json`, `model_summary.csv`, `key_coefficients.csv`, `validation_2018_21_train_2022_24_test.csv`, `leave_one_market_out_corrected.csv` |
| `results/price_analysis/` | `price_index_by_group.csv`, `price_index_htg_vs_usd.png`, `decomposition_htg_change.csv`, `exchange_rate_pass_through.csv`, `exchange_rate_pass_through.png`, `seasonal_profile.csv`, `seasonal_profile.png`, `cross_market_dispersion.csv`, `cross_market_dispersion.png` |
| `results/v2_model/` | V2 outputs as originally reported, including the uncorrected coefficients, validation, leave-one-market-out results and the exploratory BRH pass-through model |

## 8. Limitations

Sources of uncertainty in the price data (coverage, gaps, a single underlying collection, local units, multiple exchange rates, insecurity), with references, are set out in [`docs/PRICE_ANALYSIS.md`](docs/PRICE_ANALYSIS.md#uncertainties-in-the-price-data).


- Prices are nominal. Dollar prices remove gourde depreciation but include US inflation of about 2-3% a year. No Haitian consumer price index is used.
- The nine markets are departmental centres; rural and border markets are not represented.
- The import and domestic grouping is coarse, and close substitutes (local and imported rice; local and imported maize meal) fall in different groups.
- Units are local, so price levels are compared only within a commodity and unit.
- Pass-through, seasonal and conflict estimates are associations. The exchange rate, conflict and prices move together and influence one another.
- Spatial covariates are proxies: straight-line distances, not road travel times, and agro-ecological zones based on administrative units.
- The V2 conflict results depend on ACLED data that are not included, so `v2_model_check.py` cannot be run from this repository alone.
- The R plotting script has not been run in the environment that produced this repository.

## 9. What is not included

- ACLED events and anything derived from them at the observation level, including the V2 panel and model sample.
- BRH source PDFs (download from brh.ht; file names in `data/brh_htg_per_usd_monthly.csv`).
- Internal project memos, the Bonilla Cedrez et al. article, and about 180 time-series images that `plots_timeseries.R` regenerates.

## 10. References

- Bonilla Cedrez, C., Chamberlin, J. and Hijmans, R. J. (2020). Seasonal, annual, and spatial variation in cereal prices in Sub-Saharan Africa. *Global Food Security* 26, 100438.
- FEWS NET and CNSA. Haiti staple food price data. [fews.net](https://fews.net/data/markets-and-trade).
- Funk, C. et al. (2026). The Climate Hazards Center Infrared Precipitation with Stations, version 3. *Scientific Data* 13, 718. doi:10.1038/s41597-026-07096-4.
- Gelman, A., Hill, J. and Vehtari, A. (2020). *Regression and Other Stories*. Cambridge University Press.
- Raleigh, C., Linke, A., Hegre, H. and Karlsen, J. (2010). Introducing ACLED: Armed Conflict Location and Event Data. *Journal of Peace Research* 47(5), 651-660.
- WFP. Haiti - Food Prices. Humanitarian Data Exchange, CC BY-IGO.

Please cite the data providers when using these files. Contact: Michael J. Puma, Center for Climate Systems Research, Columbia University.
