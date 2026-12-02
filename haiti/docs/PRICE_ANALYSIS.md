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

The monthly change in each series' log gourde price is regressed on the current and three previous monthly changes in the exchange rate, separately for imported and domestic staples, with series and calendar-month fixed effects. Standard errors are clustered two ways, by series and by month: the exchange rate is the same for every series in a month, and clustering by series alone would understate the uncertainty by about half.

![Pass-through](../results/price_analysis/exchange_rate_pass_through.png)

| Period | Group | Pass-through within 3 months | 95% interval | Same month |
| --- | --- | --- | --- | --- |
| 2005-2024 | Imported | 0.56 | 0.43 to 0.70 | 0.51 |
| 2005-2024 | Domestic | 0.49 | 0.36 to 0.62 | 0.35 |
| 2005-2017 | Imported | 0.39 | 0.04 to 0.75 | 0.23 |
| 2005-2017 | Domestic | 0.49 | 0.18 to 0.81 | 0.30 |
| 2018-2024 | Imported | 0.64 | 0.50 to 0.78 | 0.58 |
| 2018-2024 | Domestic | 0.53 | 0.37 to 0.69 | 0.39 |

A 10% depreciation of the gourde is associated with roughly a 5-6% rise in imported staple prices within three months, most of it in the same month. Pass-through appears faster and larger since 2018, although the intervals for the two periods overlap. Domestic staples respond almost as strongly as imported ones, which suggests that the exchange rate also works through fuel, transport and general inflation and not only through import costs. The earlier V2 estimate, based only on October 2022 onward, found a response for imported staples alone. With the full exchange-rate history, that distinction largely disappears.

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

## Uncertainties in the price data

The findings above rest on a single price record collected under difficult conditions, and several sources of uncertainty should be kept in mind.

- **Coverage.** The nine markets are departmental centres. Rural markets, and neighbourhoods controlled by armed groups, are not represented. This is a common limitation of food price data: Bonilla Cedrez et al. (2020) note that available price data are typically sparse and may not reflect the spatial and temporal variation in prices that producers and consumers actually face.
- **Gaps.** There are no prices for September 2024 or January to June 2025. FEWS NET paused operations in early 2025 and has said that the missing months cannot be backfilled (FEWS NET, n.d.). Machine-learning imputation of WFP price surveys in fragile countries has been developed (Andrée, 2021), but it would add model uncertainty, and no imputation is used here.
- **One underlying collection.** HDX lists CNSA and FEWS NET, through FAO GIEWS, as the sources behind the WFP series for Haiti (WFP, HDX). The WFP and FEWS NET files therefore share the same field collection, and errors in it would appear in both.
- **Units.** Prices are reported in local units (marmite, pound, gallon). The marmite is a volume measure, and its weight differs by commodity. Converting non-standard units is a recognised source of measurement error in food data (Oseni, Durazo and McGee, 2017). This analysis compares price levels only within a commodity and unit.
- **Exchange rate.** Since the 2020 exchange-rate episode, Haiti has had a bank rate and an informal rate, and the BRH reference rate is a weighted blend of the two (60% bank, 40% informal). The gap between the bank and informal rates ranged from 5 to 25 percent after late 2020 (IMF, 2022). Dollar prices here use the reference rate; converting at the informal rate would lower dollar prices in those years and reduce the estimated real increase.
- **Insecurity.** Violence affects both prices and how they are measured. FEWS NET reported food inflation of around 40 percent in mid-2024, with gang extortion on main roads disrupting market supply (FEWS NET, 2024). Prices in departmental centres may understate conditions in blockaded areas, and a market with no stock records no price at all.
- **Statistical uncertainty.** Intervals reflect sampling variation only. Pass-through and seasonal estimates are associations: the exchange rate, conflict and prices influence one another, and none of the estimates should be read as causal.

Prices are also nominal. Dollar prices remove gourde depreciation but include US inflation of about 2-3% a year. The import and domestic grouping is coarse: local rice competes closely with imported rice, and imported maize meal with local maize meal.

## References

- Andrée, B. P. J. (2021). *Estimating Food Price Inflation from Partial Surveys.* Policy Research Working Paper 9886. World Bank, Washington, DC. http://hdl.handle.net/10986/36778
- Bonilla Cedrez, C., Chamberlin, J. and Hijmans, R. J. (2020). Seasonal, annual, and spatial variation in cereal prices in Sub-Saharan Africa. *Global Food Security* 26, 100438. https://doi.org/10.1016/j.gfs.2020.100438
- FEWS NET (2024). Haiti Food Security Outlook, June 2024. https://fews.net/latin-america-and-caribbean/haiti/food-security-outlook/june-2024
- FEWS NET (n.d.). Markets and trade data. https://fews.net/data/markets-and-trade (accessed December 2026)
- IMF (2022). *Lessons from Haiti's Recent Exchange Rate Developments.* IMF Working Paper 2022/225. International Monetary Fund, Washington, DC.
- Oseni, G., Durazo, J. and McGee, K. (2017). *The Use of Non-Standard Units for the Collection of Food Quantity: A Guidebook for Improving the Measurement of Food Consumption and Agricultural Production in Living Standards Surveys.* World Bank LSMS, Washington, DC.
- WFP. Haiti - Food Prices. Humanitarian Data Exchange. https://data.humdata.org/dataset/wfp-food-prices-for-haiti
