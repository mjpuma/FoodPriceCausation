# Haiti food prices: data audit

Audit of the inputs and models used in the Haiti food price work, run with `haiti/scripts/audit.py` (tables in `haiti/results/audit/`), `haiti/scripts/model_ab.py` (`haiti/results/persistence/`) and `haiti/scripts/v2_model_check.py` (`haiti/results/v2_model_check/`). Figures below come from those scripts.

## Summary

The core WFP price series are in good order. They have no duplicates, no flagged or forecast prices, and only one row with a bad US dollar value. The earlier persistence results reproduce exactly from the cleaned file. Four problems matter more for the next stage of modelling.

1. **WFP US dollar prices before 2014 use an almost fixed exchange rate.** The rate implied by WFP's `usdprice` sits near 42.5 HTG per USD from 2005 to 2013, between 2% and 21% above the rate in the FEWS NET panel and the BRH reference. Any analysis in US dollars should use HTG prices converted with a reliable rate, or start in 2014.
2. **A monthly exchange rate back to 2005 already exists.** The FEWS NET/CNSA panel carries both HTG and USD prices, and the implied rate is identical across rows in a month. Over the 36 months that overlap with the BRH series parsed from PDFs, it differs from BRH by 0.26% on average (range -1.2% to +1.9%). The project has treated exchange-rate pass-through as limited to October 2022 onward, but this series makes a full 2005-2026 analysis possible. It is saved as `data/fx_htg_per_usd_monthly_fewsnet_implied.csv`.
3. **The CHIRPS rainfall levels are wrong at coastal markets, but the z-scores are usable.** Seven of the twelve market buffers return negative monthly totals, because ocean cells coded as no-data enter the buffer average. Because the share of such cells is fixed for each buffer, levels are shifted and scaled while standardized anomalies are not. The z-scores at affected buffers still track their clean neighbours closely (Jacmel and Port-au-Prince 0.91; Jeremie and Cayes 0.85; Cap-Haitien and Ouanaminthe 0.86). Rainfall totals in millimetres should not be used until the extraction is rerun with no-data masked. Separately, dry-season months with very small climatological spread produce extreme z-scores (up to 13.3), so a seasonal or SPI-type index would be more robust.
4. **The FEWS NET panel mixes product variants within a cell.** In 4,198 of 25,774 market-commodity-months, more than one product (for example local and branded maize meal) maps to the same model commodity, and the panel keeps their median. The prices of these variants differ by a median factor of 1.25, and up to 5 for maize meal. Changes in which variants are reported can therefore look like price changes. This affects maize meal, other pulses and imported rice.

## The two price sources

| Source | File | Markets | Period | Notes |
| --- | --- | --- | --- | --- |
| WFP retail prices (HDX) | `data/wfp_haiti_retail_prices.csv` | 9 long-running markets, plus 3 Jeremie-area markets with one month each (July 2025) | Jan 2005 to Jul 2025 | 16,444 rows; all `actual`, `Retail`, HTG. No prices in Sep 2024 or Jan-Jun 2025. |
| FEWS NET/CNSA monthly market prices | `data/fewsnet_cnsa_market_panel.csv.gz` | 10 markets, one per department (adds Fond-des-Negres) | Jan 2005 to Feb 2026 | 29,972 rows; prices converted to HTG and USD per kg (per litre for oil). |

These are not independent sources. Where both report the same market, commodity and month (8,165 cases), half have identical prices once units are converted, and monthly changes correlate at 0.71. Agreement is close for black beans, sorghum and wheat flour, and weaker for maize meal, sugar and vegetable oil, where product definitions differ. One source should not be used to validate the other.

| Commodity | Overlapping months | Median WFP/FEWS NET ratio | Share identical | Correlation of monthly changes |
| --- | --- | --- | --- | --- |
| Wheat flour | 2,042 | 1.00 | 0.89 | 0.87 |
| Maize meal | 2,027 | 0.80 | 0.04 | 0.63 |
| Black beans | 1,277 | 1.00 | 0.81 | 0.88 |
| Vegetable oil | 1,166 | 1.04 | 0.36 | 0.44 |
| Sugar | 825 | 1.10 | 0.11 | 0.61 |
| Sorghum | 816 | 1.00 | 0.81 | 0.70 |

## Other findings

- **One bad US dollar value.** Jeremie, red beans, April 2023: `usdprice` is 1.0 against an HTG price of 1,540.6. The HTG price is plausible. Models in HTG are unaffected.
- **Large monthly moves.** Of 15,570 consecutive-month price changes in the WFP series, 58 exceed 0.5 in log terms and none exceed 1.0. Only three look like a spike followed by a reversal (Cayes sugar, Aug 2018; Port-de-Paix oil, Jun 2022 and Mar 2024). These are worth checking against source bulletins but do not look like systematic errors (`results/audit/wfp_large_monthly_changes.csv`).
- **Units.** The FEWS NET panel converts every marmite price at 2.722 kg, whatever the commodity. A marmite is a volume measure, so this is fine for changes within a commodity but not for comparing price levels across commodities.
- **Price maps.** The maps in `haiti/maps/` show an all-period average of nominal prices. Series start at different dates (Fond-des-Negres in October 2010; most maize grain and wheat series after 2012), so markets with shorter histories look more expensive. A common reference period, or prices deflated to a single year, would make the average map comparable across markets.
- **Spatial covariates.** The FEWS NET panel's travel times are straight-line distances at 40 km/h, and its agro-ecological zones are proxies based on administrative units. The V2 model's market-access variables are also straight-line fallbacks: the downloader stopped at the BRH step, so the OSM routing module never ran.
- **Rainfall in the FEWS NET panel** was never joined; those columns are empty and have been removed from the cleaned file.

## Reproduced results

`haiti/scripts/model_ab.py` re-estimates Model B on the cleaned WFP file. The results match the project memos.

| Result | Memo | This repository |
| --- | --- | --- |
| rho, full sample to Dec 2024 (N = 15,570) | 0.988578 (SE 0.001763) | 0.988578 (SE 0.001763) |
| rho, pre-2019 (N = 10,761) | 0.931218 (SE 0.004533) | 0.931218 (SE 0.004533) |
| Fixed 60-month windows | 181 windows; e.g. 0.884 (2018), 0.993 (2022), 0.954 (2024) | Identical, including N and within R-squared |
| Model A holdout, 2019-2021 | MAPE 6.45%, MAE 23.24 HTG, RMSE 58.58 HTG | Identical |
| Model B holdout, 2019-2021 | MAPE 8.09%, MAE 29.18 HTG | MAPE 8.30%, MAE 29.90 HTG |

The small gap for Model B probably reflects how series first observed after 2018 were handled in the original test. The direction and size of the result are unchanged: Model B under-predicts by about 5% in log terms because its pre-2019 rho is too low for the crisis years.

## Errors in the V2 shock model

`haiti/scripts/v2_model_check.py` reproduces the reported V2 models exactly (same N, R-squared and AIC) and then tests the specification. Three errors and one classification problem were found. Results are in `results/v2_model_check/`.

1. **Travel time is not identified.** `log_travel_time_to_nearest_port_hours` takes a single value per market, and the models also include market fixed effects. The design matrix has 39 columns but rank 38. The reported coefficient (-0.0074, p < 0.001) is an arbitrary split between the travel-time term and the market effects and should not be reported.
2. **The "one-month" lag is often not one month.** `lag1_log_price_usd` is the previous observation in the series, not the previous month. In 482 of 6,336 rows (7.6%) it comes from 2 to 43 months earlier.
3. **One bad dollar price enters the sample twice.** Jeremie red beans, April 2023, has `usdprice` = 1.0, so `log_price_usd` = 0 for that month and the lagged value for May 2023.
4. **Two imported foods are classed as mixed.** Tchako rice, an imported brand, and white sugar, which is mostly imported, are labelled "Mixed / uncertain", although the first-stage supply mapping scores both as import-dependent. The new price panel classes them as imported.

**Corrected re-estimation.** Dollar prices are recomputed from gourde prices with a consistent monthly rate, only true one-month transitions are kept (5,740 rows), and travel time is dropped where market fixed effects are present.

| Test, 2022-2024 (trained on 2018-2021) | Original MAPE | Corrected MAPE | Corrected mean log error |
| --- | --- | --- | --- |
| Model A, last month's price | 7.47% | 7.04% | +0.011 |
| M1, lagged price with fixed effects | 9.08% | 8.52% | +0.051 |
| M2, plus rainfall and conflict | 8.87% | 8.39% | +0.045 |
| M3, plus interactions | 8.89% | 8.39% | +0.044 |

The V2 results were never compared with Model A, and Model A beats every V2 model in both versions. The V2 models under-predict 2022-2024 prices by about 4-5%, the same stale mean reversion found in Model B. Adding rainfall and conflict still improves on M1, by about 0.1 percentage points.

Of the driver coefficients, conflict over the previous three months remains positive and robust (0.022, p < 0.001 with errors clustered by market). Same-month conflict is no longer significant (0.005, p = 0.18 clustered by market), and none of the interaction terms is. Lagged rainfall anomalies are negative and the three-month rainfall mean positive; these two terms are strongly correlated, so their signs should not be read separately. In the leave-one-market-out test, where travel time can be identified because market effects are removed, the driver model does not beat Model A in any market (ties in Cap-Haitien and Port-de-Paix).

These corrections do not overturn the main finding that prices are highly persistent, but they do change one conclusion: so far, the external drivers help explain price movements, not forecast them better than last month's price.

## What is not in this repository

- Conflict variables derived from ACLED, and the V2 panel and model sample that contain them. ACLED's terms restrict redistribution; rebuild them from an ACLED export.
- The original BRH PDFs (download links in `data/brh_htg_per_usd_monthly.csv`, column `source_pdf`, from `https://www.brh.ht/wp-content/uploads/`).
- Internal memos, the Bonilla Cedrez et al. article PDF, and the 180 time-series PNGs, which `scripts/plots_timeseries.R` regenerates.
