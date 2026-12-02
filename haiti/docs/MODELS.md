# Haiti food prices: modelling plan and status

The work follows a staged set of five models, each with one job. Prices are modelled in logs, so differences read approximately as percentage changes. Coefficients describe associations, not causal effects.

| Model | Job | Form | Status |
| --- | --- | --- | --- |
| A. Benchmark | The score every other model must beat | Next month's log price equals this month's | Done; reproduced here |
| B. Persistence | Interpretable monthly forecast | Log price on its lag, with series and month-of-year fixed effects | Done; reproduced here |
| C. Drivers | Explain monthly changes | Change in log price on rainfall, conflict, exchange rate, world prices and fuel, with exchange rate x import dependence and rainfall x domestic production interactions | V2 version corrected; pass-through estimated (see below) |
| D. Early warning | Flag abnormal prices | Anomaly against a past-only seasonal baseline, then a spike indicator | Not started |
| E. Map | Prices at unmonitored places | Mixed-effects level model with transferable covariates, plus a residual spatial surface | Not started |

## Model B

```latex
\log P_{s,t} = \alpha_s + \rho \log P_{s,t-1} + \delta_{m(t)} + \varepsilon_{s,t}
```

Here s is a market, commodity and unit series and m(t) is the calendar month. On the nine long-running WFP markets, rho is 0.989 over 2005-2024 but only 0.931 before 2019. In fixed 60-month windows it rises from 0.884 (window ending 2018) to 0.993 (ending 2022), then eases to 0.954 (ending 2024). The Step 1 memo reports the same pattern in the 14 series observed throughout, so changing sample composition does not explain it. Prices became more persistent during the crisis years, so a Model B fitted before 2019 pulls forecasts back toward old levels and under-predicts. See `results/persistence/rho_fixed_window.png`.

In the 2019-2021 holdout, Model A has a MAPE of 6.45% and Model B, fitted before 2019, 8.30%. The project memos report that re-fitting Model B each year moves rho back toward one and its forecasts toward Model A.

## Model C and the V2 shock model

The V2 model adds CHIRPS rainfall anomalies, ACLED conflict exposure within 50 km and market access to Model B. Its reported results contain three specification errors: travel time is collinear with the market effects, 7.6% of "one-month" lags span longer gaps, and one bad dollar price enters the sample. Details are in `DATA_AUDIT.md`. After correction (`results/v2_model_check/`), the shock models reach a 2022-2024 test MAPE of 8.4%, against 7.0% for Model A. Conflict over the previous three months remains positively associated with prices (0.022, p < 0.001 clustered by market). Same-month conflict and the interaction terms are not significant.

Current assessment: the external drivers add information about why prices move, but none of the models yet forecasts better than last month's price. The main reason Model B and the V2 models under-perform is stale persistence and mean reversion. The direct test, regressing Model B's holdout errors on the exogenous shock component, has not yet been run.

## Exchange-rate pass-through

With the full 2005-2024 exchange-rate series, about half of a depreciation reaches retail prices within three months, for imported (0.56) and domestic (0.49) staples alike, and more since 2018 (`PRICE_ANALYSIS.md`). This replaces the exploratory V2 pass-through estimate, which used only October 2022 onward.

## Next steps

1. Add the full-period exchange rate (same month and lags) to the Model C change equation, and re-test the conflict and rainfall terms with it included.
2. Rerun the CHIRPS extraction with no-data masked; in the meantime use z-scores only.
3. Run the residual-attribution test of Model C against Model B's strict holdout errors, and compare it with the gain from simply re-fitting Model B.
4. Build Model D with a baseline computed only from past data, and judge it by hit rate, false alarms and lead time.
5. Treat Model E as a stretch goal. Ten markets are very sparse for a national surface, so validate by leaving out one market at a time and replace straight-line access with road-network travel times first.

Reference: Bonilla Cedrez, C., Chamberlin, J. and Hijmans, R. J. (2020). Seasonal, annual, and spatial variation in cereal prices in Sub-Saharan Africa. *Global Food Security* 26, 100438.
