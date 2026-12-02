# Haiti food prices

Monthly retail food prices for Haiti's main markets, 2005 to 2026, with the scripts used to audit them and to estimate price persistence. This work supports the Rethinking Early Warning initiative at Columbia University's Center for Climate Systems Research.

**Status: exploratory research code. Results are not validated for operational use.**

- [`docs/DATA_AUDIT.md`](docs/DATA_AUDIT.md): what is in the data, what is wrong with it, and which earlier results reproduce.
- [`docs/PRICE_ANALYSIS.md`](docs/PRICE_ANALYSIS.md): what moved prices from 2005 to 2024 (exchange rate, dollar prices, seasonality, gaps between markets).
- [`docs/MODELS.md`](docs/MODELS.md): the staged modelling plan (Models A to E) and where each stands.

## Layout

```text
data/
  haiti_price_panel.csv                     Analysis-ready panel: 12 staples, HTG and corrected USD prices
  wfp_haiti_retail_prices.csv               WFP retail prices, original columns (HTG)
  fewsnet_cnsa_market_panel.csv.gz          FEWS NET/CNSA panel, HTG and USD per kg or litre
  fx_htg_per_usd_monthly_fewsnet_implied.csv  Monthly HTG/USD, 2005-2026, implied by the FEWS NET panel
  brh_htg_per_usd_monthly.csv               BRH reference rate, Oct 2022 to Jun 2026, parsed from BRH PDFs
  chirps_v3_market_monthly.csv              CHIRPS v3 rainfall in 25 km market buffers (use z-scores only)
  markets_wfp.csv                           WFP market coordinates
  commodity_classification.csv              Imported or domestic classification of WFP series
scripts/
  prepare_data.py       Builds data/ from the project working folder (not needed to run the rest)
  audit.py              Data checks; writes results/audit/
  model_ab.py           Models A and B: persistence, fixed windows, 2019-2021 holdout; writes results/persistence/
  build_price_panel.py  Builds data/haiti_price_panel.csv
  analyze_prices.py     Indices, decomposition, pass-through, seasonality, dispersion; writes results/price_analysis/
  v2_model_check.py     Reproduces and corrects the V2 shock model; needs the local V2 panel (not included)
  plots_timeseries.R    Time-series plots from the FEWS NET panel; writes results/timeseries_plots/
results/
  audit/                Audit tables and the exchange-rate comparison figure
  persistence/          rho estimates, fixed-window path and figure, holdout metrics
  price_analysis/       Price indices, pass-through, seasonal profile, dispersion (tables and figures)
  v2_model/             Summary outputs of the V2 shock model as originally reported (contains errors; see docs/DATA_AUDIT.md)
  v2_model_check/       Reproduction and corrected re-estimation of the V2 model
maps/                   Interactive maps of average and latest prices by food and market
```

## Running

Python 3.10 or newer with pandas, numpy, matplotlib and statsmodels. From this folder:

```bash
cd scripts
python audit.py
python model_ab.py
python build_price_panel.py
python analyze_prices.py
python v2_model_check.py --panel /path/to/haiti_food_price_v2_final_model_sample.csv   # optional
```

The R plotting script needs readr, dplyr, ggplot2, stringr, lubridate and scales, and runs from the repository root: `Rscript haiti/scripts/plots_timeseries.R`.

## Sources and terms

| Data | Source | Terms |
| --- | --- | --- |
| Retail prices | WFP Food Prices for Haiti, Humanitarian Data Exchange (HDX) | CC BY-IGO; cite WFP |
| Market prices | FEWS NET and CNSA monthly market price data | Public; cite FEWS NET |
| Exchange rate | Banque de la République d'Haïti, `Série taux` PDFs | Public |
| Rainfall | CHIRPS v3, Climate Hazards Center, UC Santa Barbara | Public domain; cite Funk et al. |

Conflict variables from ACLED were used in the V2 model but are not included here, because ACLED's terms restrict redistribution. Only aggregate model outputs that use them are in `results/v2_model/`.
