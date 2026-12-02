# Haiti food prices: modelling plan and status

The work follows a staged set of five models, each with one job. Prices are modelled in logs, so differences read approximately as percentage changes. Coefficients describe associations, not causal effects.

| Model | Job | Form | Status |
| --- | --- | --- | --- |
| A. Benchmark | The score every other model must beat | Next month's log price equals this month's | Done; reproduced here |
| B. Persistence | Interpretable monthly forecast | Log price on its lag, with series and month-of-year fixed effects | Done; reproduced here |
| C. Drivers | Explain monthly changes | Change in log price on rainfall, conflict, exchange rate, world prices and fuel, with exchange rate x import dependence and rainfall x domestic production interactions | Partly validated (see below) |
| D. Early warning | Flag abnormal prices | Anomaly against a past-only seasonal baseline, then a spike indicator | Not started |
| E. Map | Prices at unmonitored places | Mixed-effects level model with transferable covariates, plus a residual spatial surface | Not started |

## Model B

```latex
\log P_{s,t} = \alpha_s + \rho \log P_{s,t-1} + \delta_{m(t)} + \varepsilon_{s,t}
```

Here s is a market, commodity and unit series and m(t) is the calendar month. On the nine long-running WFP markets, rho is 0.989 over 2005-2024 but only 0.931 before 2019. In fixed 60-month windows it rises from 0.884 (window ending 2018) to 0.993 (ending 2022), then eases to 0.954 (ending 2024). The Step 1 memo reports the same pattern in the 14 series observed throughout, so changing sample composition does not explain it. Prices became more persistent during the crisis years, so a Model B fitted before 2019 pulls forecasts back toward old levels and under-predicts. See `results/persistence/rho_fixed_window.png`.

In the 2019-2021 holdout, Model A has a MAPE of 6.45% and Model B, fitted before 2019, 8.30%. The project memos report that re-fitting Model B each year moves rho back toward one and its forecasts toward Model A.

## Model C and the V2 shock model

The V2 model (`results/v2_model/`) adds CHIRPS rainfall anomalies, ACLED conflict exposure within 50 km, straight-line market access, and, for 2022 onward, BRH exchange rates. Trained on 2018-2021 and tested on 2022-2025, the lagged-price model has a test MAPE of 9.1% and the full shock model 8.9%. Conflict exposure over the previous three months is positively associated with prices. In the exploratory pass-through model for October 2022 onward, the exchange rate interacted with an imported-staple indicator is positive (0.50, SE 0.17).

Current assessment: the external drivers add real but modest information. The main reason Model B under-performed is stale persistence and mean reversion, not omitted shocks. The direct test of this, regressing Model B's holdout errors on the exogenous shock component, has not yet been run.

## Next steps

1. Rebuild exchange-rate pass-through on the full 2005-2026 period using the FEWS NET implied rate (`data/fx_htg_per_usd_monthly_fewsnet_implied.csv`), with 0-3 month lags and separate effects for imported and domestic staples.
2. Rerun the CHIRPS extraction with no-data masked; in the meantime use z-scores only.
3. Run the residual-attribution test of Model C against Model B's strict holdout errors, and compare it with the gain from simply re-fitting Model B.
4. Build Model D with a baseline computed only from past data, and judge it by hit rate, false alarms and lead time.
5. Treat Model E as a stretch goal. Ten markets are very sparse for a national surface, so validate by leaving out one market at a time and replace straight-line access with road-network travel times first.

Reference: Bonilla Cedrez, C., Chamberlin, J. and Hijmans, R. J. (2020). Seasonal, annual, and spatial variation in cereal prices in Sub-Saharan Africa. *Global Food Security* 26, 100438.
