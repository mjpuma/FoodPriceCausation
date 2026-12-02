"""Build the analysis-ready Haiti price panel: haiti/data/haiti_price_panel.csv

One row per market x commodity x unit x month, from WFP retail prices (nominal HTG).

Added fields
  fx_htg_per_usd   Monthly rate implied by the FEWS NET/CNSA panel, which tracks the BRH
                   reference rate within about 0.3%. Where FEWS NET has no month, the BRH
                   rate is used, then WFP's own monthly median rate.
  fx_source        fewsnet | brh | wfp_median
  price_usd        price_htg / fx_htg_per_usd. Replaces WFP's usdprice, which uses a
                   near-fixed rate before 2014 and has one bad value (see DATA_AUDIT.md).
  supply_group     imported | domestic, corrected from the V2 classification: tchako rice
                   and white sugar are imported, consistent with the first-stage supply mapping.
  dlog_htg         Change in log HTG price from the previous month; empty if the previous
                   month is missing.
  core_market      True for the nine markets with 2005-2024 coverage.

Sparse fruit and vegetable series (one to three observations each) are dropped.

Usage:  python haiti/scripts/build_price_panel.py
"""

import numpy as np
import pandas as pd

from common import CORE_MARKETS, DATA, load_wfp

IMPORTED = {"Maize meal (imported)", "Oil (vegetable, imported)", "Pasta", "Rice (imported)",
            "Rice (tchako)", "Wheat flour (imported)", "Sugar (white)"}
DOMESTIC = {"Beans (black)", "Beans (red)", "Maize meal (local)", "Rice (local)", "Sorghum"}


def exchange_rate() -> pd.DataFrame:
    fews = pd.read_csv(DATA / "fx_htg_per_usd_monthly_fewsnet_implied.csv").set_index("month")["htg_per_usd"]
    brh = pd.read_csv(DATA / "brh_htg_per_usd_monthly.csv").set_index("month")["htg_per_usd_monthly"]
    w = load_wfp()
    wfp = (w["price"] / w["usdprice"]).groupby(w["month"].astype(str)).median()
    months = sorted(set(fews.index) | set(brh.index) | set(wfp.index))
    fx = pd.DataFrame(index=pd.Index(months, name="month"))
    fx["fx_htg_per_usd"] = fews.reindex(months)
    fx["fx_source"] = np.where(fx["fx_htg_per_usd"].notna(), "fewsnet", None)
    for src, s in [("brh", brh), ("wfp_median", wfp)]:
        fill = fx["fx_htg_per_usd"].isna() & s.reindex(months).notna()
        fx.loc[fill, "fx_htg_per_usd"] = s.reindex(months)[fill]
        fx.loc[fill, "fx_source"] = src
    return fx.reset_index()


def main() -> None:
    w = load_wfp()
    w = w[w["commodity"].isin(IMPORTED | DOMESTIC) & (w["price"] > 0)].copy()
    w["supply_group"] = np.where(w["commodity"].isin(IMPORTED), "imported", "domestic")
    w["month"] = w["month"].astype(str)
    w = w.merge(exchange_rate(), on="month", how="left")
    w = w.rename(columns={"price": "price_htg"})
    w["price_usd"] = w["price_htg"] / w["fx_htg_per_usd"]
    w["series"] = w["market"] + " | " + w["commodity"] + " | " + w["unit"]
    w["core_market"] = w["market"].isin(CORE_MARKETS)
    w = w.sort_values(["series", "month"])
    per = pd.PeriodIndex(w["month"], freq="M")
    g = w.groupby("series")
    prev_gap = pd.Series(per, index=w.index) - pd.Series(per, index=w.index).groupby(w["series"]).shift()
    consecutive = prev_gap.map(lambda x: x.n if pd.notna(x) else np.nan) == 1
    w["dlog_htg"] = np.where(consecutive, np.log(w["price_htg"]) - np.log(g["price_htg"].shift()), np.nan)
    cols = ["month", "market", "admin1", "latitude", "longitude", "core_market", "commodity", "unit", "series",
            "supply_group", "price_htg", "fx_htg_per_usd", "fx_source", "price_usd", "dlog_htg"]
    w[cols].to_csv(DATA / "haiti_price_panel.csv", index=False, float_format="%.6g")
    print(f"{len(w):,} rows, {w['series'].nunique()} series, {w['month'].min()} to {w['month'].max()}")
    print(w.groupby("supply_group")["commodity"].unique().to_string())
    print(w["fx_source"].value_counts().to_string())


if __name__ == "__main__":
    main()
