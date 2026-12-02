# Haiti food prices, 2005-2024: what moved them

Analysis of retail prices for twelve staple foods in nine Haitian markets, from `data/haiti_price_panel.csv`. Produced by `scripts/build_price_panel.py` and `scripts/analyze_prices.py`; tables and figures are in `results/price_analysis/`. All results are associations in observational data.

## Summary

Staple prices in gourdes rose roughly fourfold between 2018 and 2024. About half of that rise in log terms reflects the depreciation of the gourde, and the other half is a genuine increase in dollar prices, which roughly doubled. The post-2018 surge therefore does not disappear when prices are expressed in dollars, so the exchange rate alone cannot account for it.

Domestic staples rose as much as imported ones in dollar terms. Both groups respond quickly to the exchange rate, passing on about half of a depreciation within three months. Price gaps between markets for imported foods reached their widest point in twenty years in 2024. That is consistent with insecurity on the roads out of Port-au-Prince, though this analysis does not test the link.

## Data

The panel uses WFP retail prices in gourdes for twelve staples: imported maize meal, vegetable oil, pasta, imported and tchako rice, wheat flour and white sugar (classed as imported), and black and red beans, local maize meal, local rice and sorghum (classed as domestic). Each market, commodity and unit forms its own series. Dollar prices are recomputed from gourde prices with the monthly rate implied by the FEWS NET/CNSA panel, which tracks the BRH reference rate closely and covers the whole period. WFP's own dollar prices are not used, for the reasons given in `DATA_AUDIT.md`. Group price indices come from a regression of log price on series and month dummies, so that gaps and changes in coverage do not distort them.

![Price indices](../results/price_analysis/price_index_htg_vs_usd.png)

## Gourde prices, dollar prices and the exchange rate

| Period (annual averages) | Group | Change in HTG prices | Change in HTG per USD | Change in USD prices | Share of log change from exchange rate |
| --- | --- | --- | --- | --- | --- |
| 2005 to 2017 | Imported | +93% | +69% | +14% | 0.80 |
| 2005 to 2017 | Domestic | +121% | +69% | +30% | 0.66 |
| 2018 to 2024 | Imported | +311% | +95% | +111% | 0.47 |
| 2018 to 2024 | Domestic | +272% | +95% | +90% | 0.51 |

Before 2018, most of the rise in gourde prices tracked the exchange rate, and dollar prices moved little apart from the 2008 world food price spike. After 2018 the picture changes. Dollar prices of both groups climbed through 2020-2023 and stayed high in 2024, even though the gourde held at around 131-134 to the dollar from mid-2023. This bears directly on the modelling plan, which proposed converting prices to dollars as a first check: if the post-2022 spike had largely disappeared in dollar terms, a simple exchange-rate model would have sufficed. It does not disappear, so conflict, transport and other supply factors are needed to explain it.

## Exchange-rate pass-through

The monthly change in each series' log gourde price is regressed on the current and three previous monthly changes in the exchange rate, separately for imported and domestic staples, with series and calendar-month fixed effects. Standard errors are clustered by series.

![Pass-through](../results/price_analysis/exchange_rate_pass_through.png)

| Period | Group | Pass-through within 3 months | 95% interval | Same month |
| --- | --- | --- | --- | --- |
| 2005-2024 | Imported | 0.56 | 0.49 to 0.63 | 0.51 |
| 2005-2024 | Domestic | 0.49 | 0.39 to 0.59 | 0.35 |
| 2005-2017 | Imported | 0.39 | 0.18 to 0.60 | 0.23 |
| 2005-2017 | Domestic | 0.49 | 0.29 to 0.70 | 0.30 |
| 2018-2024 | Imported | 0.64 | 0.57 to 0.71 | 0.58 |
| 2018-2024 | Domestic | 0.53 | 0.43 to 0.63 | 0.39 |

A 10% depreciation of the gourde is associated with roughly a 5-6% rise in imported staple prices within three months, most of it in the same month. Pass-through has become faster and larger since 2018. Domestic staples respond almost as strongly as imported ones, which suggests that the exchange rate also works through fuel, transport and general inflation and not only through import costs. The earlier V2 estimate, based only on October 2022 onward, found a response for imported staples alone. With the full exchange-rate history, that distinction largely disappears.

## Seasonality

Net of exchange-rate movements, domestic staples follow a clear seasonal pattern. Prices rise from January to a peak in April, about 4% above the annual average, and fall after the spring harvest to a low between September and December. Imported staples show a weaker pattern, with a small rise in February and November. Seasonal swings are small compared with the shocks since 2018, but they matter for timing procurement of local foods.

![Seasonal profile](../results/price_analysis/seasonal_profile.png)

## Price gaps between markets

For each food and unit sold in at least five markets in a month, the standard deviation of log prices across markets measures how far prices differ from place to place.

![Dispersion](../results/price_analysis/cross_market_dispersion.png)

Domestic staples have always shown larger gaps between markets than imported ones, as expected for goods that move from many producing areas. For imported staples, gaps were stable at around 0.12-0.15 for most of the period. They rose from 2022 and in 2024 reached about 0.21, their highest level in the series. Imported food reaches most of the country through Port-au-Prince, so this widening is consistent with roads out of the capital being blocked, but other explanations, such as shifts in where importers land goods, have not been ruled out. A direct test would relate dispersion to conflict on specific corridors.

## Implications for the models

- Models of price changes should include the exchange rate for all staples, using the full 2005-2024 series, with most of the effect in the same month.
- Because a real increase in dollar prices remains after 2018, conflict and transport variables are needed to explain that period. They should be tested against Model A, which the corrected V2 shock models do not yet beat (`DATA_AUDIT.md`).
- Rising gaps between markets for imported food are a candidate early-warning signal for market fragmentation, and worth testing in Model D.
- The seasonal peak in domestic prices in March to May suggests that local procurement is cheapest from July to December.

## Caveats

Prices are nominal; dollar prices remove gourde depreciation but include US inflation (about 2-3% a year). The nine markets are departmental centres, not rural markets. The import and domestic grouping is coarse: local rice competes closely with imported rice, and imported maize meal with local maize meal.
