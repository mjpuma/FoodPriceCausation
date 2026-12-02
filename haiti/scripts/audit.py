"""Data audit for the Haiti food price inputs. Writes tables to haiti/results/audit/.

Checks:
  WFP retail prices      coverage, gaps, duplicates, implied exchange rate, large monthly moves
  FEWS NET/CNSA panel    implied exchange rate, mixing of product variants within a cell
  Cross-source           agreement of FEWS NET and WFP prices where both exist
  Exchange rate          FEWS NET and WFP implied rates against the BRH reference rate
  CHIRPS rainfall        negative levels, and whether z-scores survive the extraction error
  Price maps             unequal time coverage behind the "average price" map

Also writes haiti/data/fx_htg_per_usd_monthly_fewsnet_implied.csv, a monthly HTG/USD
series for 2005 onward recovered from the FEWS NET panel.

Usage:  python haiti/scripts/audit.py
"""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import DATA, RESULTS, load_wfp

OUT = RESULTS / "audit"
MARKET_MAP = {"Cap-Haitien": "Cap Haitien", "Port-au-Prince": "Port-au-Prince, Croix-de-Bossales"}
COMMODITY_MAP = {
    "Beans (black)": "black_beans", "Maize meal (local)": "maize_meal", "Rice (imported)": "rice_imported_general",
    "Sorghum": "sorghum", "Sugar (white)": "sugar", "Wheat flour (imported)": "wheat_flour",
    "Oil (vegetable, imported)": "vegetable_oil",
}
MARMITE_KG = 2.722   # conversion used throughout the FEWS NET/CNSA panel
GALLON_L = 3.785


def log(msg: str) -> None:
    print(msg)


def audit_wfp(w: pd.DataFrame) -> pd.DataFrame:
    cov = w.groupby("market").agg(rows=("price", "size"), first=("month", "min"), last=("month", "max"),
                                  commodity_units=("commodity", lambda s: s.nunique()))
    cov.to_csv(OUT / "wfp_coverage_by_market.csv")
    allm = pd.period_range(w["month"].min(), w["month"].max(), freq="M")
    missing = sorted(set(allm) - set(w["month"]))
    pd.DataFrame({"month_with_no_wfp_prices": [str(m) for m in missing]}).to_csv(OUT / "wfp_missing_months.csv", index=False)
    dups = w.duplicated(["market", "commodity", "unit", "pricetype", "month"]).sum()
    log(f"WFP: {len(w):,} rows, {w['market'].nunique()} markets, {w['month'].min()} to {w['month'].max()}; "
        f"duplicates {dups}; months with no prices: {', '.join(str(m) for m in missing)}")

    w = w.assign(fx=w["price"] / w["usdprice"])
    med = w.groupby("month")["fx"].transform("median")
    bad = w[(w["fx"] / med - 1).abs() > 0.05]
    bad.assign(month_median_fx=med[bad.index]).to_csv(OUT / "wfp_usdprice_inconsistent_rows.csv", index=False)
    log(f"WFP: {len(bad)} row(s) whose usdprice implies a rate >5% from that month's median")

    s = w.sort_values(["market", "commodity", "unit", "month"]).copy()
    g = s.groupby(["market", "commodity", "unit"])
    s["dlog"] = np.log(s["price"]) - np.log(g["price"].shift())
    s["consecutive"] = (s["month"] - g["month"].shift()).map(lambda x: x.n if pd.notna(x) else np.nan) == 1
    big = s[s["consecutive"] & (s["dlog"].abs() > 0.5)]
    big[["market", "commodity", "unit", "month", "price", "dlog"]].to_csv(OUT / "wfp_large_monthly_changes.csv", index=False)
    log(f"WFP: {int(s['consecutive'].sum()):,} consecutive-month moves; {len(big)} exceed 0.5 in log terms; none exceed 1.0"
        if (s.loc[s['consecutive'], 'dlog'].abs() <= 1).all() else f"WFP: {len(big)} moves exceed 0.5 in log terms")
    return w


def implied_fx(w: pd.DataFrame, f: pd.DataFrame, brh: pd.DataFrame) -> None:
    f = f.assign(fx=f["median_price_htg_per_common_unit"] / f["median_price_usd_per_common_unit"],
                 month=f["period_month"].str[:7])
    fx_f = f.groupby("month")["fx"].agg(["median", "min", "max"])
    spread = (fx_f["max"] / fx_f["min"] - 1).max() * 100
    fx_w = w.groupby(w["month"].astype(str))["fx"].median()
    j = pd.concat([fx_f["median"].rename("fewsnet_implied"), fx_w.rename("wfp_implied"),
                   brh.set_index("month")["htg_per_usd_monthly"].rename("brh_reference")], axis=1).sort_index()
    j["wfp_vs_fewsnet_pct"] = 100 * (j["wfp_implied"] / j["fewsnet_implied"] - 1)
    j["fewsnet_vs_brh_pct"] = 100 * (j["fewsnet_implied"] / j["brh_reference"] - 1)
    j.index.name = "month"
    j.to_csv(OUT / "fx_comparison_monthly.csv", float_format="%.4f")
    fx_f["median"].rename("htg_per_usd").rename_axis("month").to_csv(
        DATA / "fx_htg_per_usd_monthly_fewsnet_implied.csv", float_format="%.4f")
    ov = j.dropna(subset=["fewsnet_implied", "brh_reference"])
    log(f"FX: FEWS NET implied rate is identical across rows within each month (max spread {spread:.4f}%); "
        f"vs BRH over {len(ov)} overlapping months, mean difference {ov['fewsnet_vs_brh_pct'].mean():+.2f}% "
        f"(range {ov['fewsnet_vs_brh_pct'].min():+.2f}% to {ov['fewsnet_vs_brh_pct'].max():+.2f}%)")
    yr = j["wfp_vs_fewsnet_pct"].groupby(j.index.str[:4]).mean()
    log("FX: WFP usdprice implies a rate above FEWS NET by year: "
        + ", ".join(f"{y} {v:+.0f}%" for y, v in yr.items() if pd.notna(v) and y <= "2016"))

    x = pd.PeriodIndex(j.index, freq="M").to_timestamp()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(x, j["fewsnet_implied"], color="#08519c", lw=1.8, label="FEWS NET implied")
    ax.plot(x, j["wfp_implied"], color="#e6550d", lw=1.2, label="WFP implied (price / usdprice)")
    ax.plot(x, j["brh_reference"], color="black", lw=0, marker="o", ms=2.5, label="BRH reference rate")
    ax.set_ylabel("HTG per USD")
    ax.set_title("Monthly exchange rate implied by each price source")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fx_comparison.png", dpi=200)


def audit_fews(f: pd.DataFrame) -> None:
    k = ["market_name", "model_commodity", "period_month"]
    n = f.groupby(k).size()
    multi = f[f.groupby(k)["model_commodity"].transform("size") > 1]
    ratio = multi.groupby(k)["median_price_htg_per_common_unit"].agg(lambda s: s.max() / s.min()).rename("max_over_min")
    ratio.reset_index().to_csv(OUT / "fewsnet_cells_with_several_variants.csv", index=False, float_format="%.4f")
    by = ratio.reset_index().groupby("model_commodity")["max_over_min"].agg(["count", "median", "max"])
    by.to_csv(OUT / "fewsnet_variant_mixing_by_commodity.csv", float_format="%.3f")
    log(f"FEWS NET: {len(f):,} rows, {f['market_name'].nunique()} markets, {f['period_month'].min()[:7]} to "
        f"{f['period_month'].max()[:7]}; {int((n > 1).sum()):,} of {len(n):,} market-commodity-months hold more than "
        f"one product variant (median max/min price ratio {ratio.median():.2f}); affected: {', '.join(by.index)}")
    conv = (f["median_raw_price_value"] / f["median_price_htg_per_common_unit"]).round(3)
    share_marmite = (conv == MARMITE_KG).mean()
    log(f"FEWS NET: {100 * share_marmite:.0f}% of rows use {MARMITE_KG} kg per marmite, the same factor for every commodity "
        f"(a marmite is a volume measure, so true weight differs by commodity); oil uses {GALLON_L} L per gallon; "
        f"pasta uses packet weights of 175-350 g")

    cov = f.groupby(["market_name", "model_commodity_label"])["period_month"].agg(["min", "max", "nunique"])
    cov.columns = ["first_month", "last_month", "months"]
    cov.to_csv(OUT / "fewsnet_coverage_market_commodity.csv")
    late = cov[cov["first_month"] > "2008-01-01"]
    log(f"Maps: {len(late)} market-commodity series start after 2008, so a nominal all-period average is not "
        f"comparable across markets (e.g. Fond-des-Negres starts {cov.loc['Fond-des-Negres', 'first_month'].min()[:7]})")


def cross_source(w: pd.DataFrame, f: pd.DataFrame) -> None:
    x = w[w["commodity"].isin(COMMODITY_MAP) & w["unit"].isin(["Marmite", "Gallon"])].copy()
    x["mk"] = x["market"].replace(MARKET_MAP)
    x["mc"] = x["commodity"].map(COMMODITY_MAP)
    x["wfp_per_unit"] = np.where(x["unit"] == "Marmite", x["price"] / MARMITE_KG, x["price"] / GALLON_L)
    x["m"] = x["month"].astype(str)
    fm = (f.assign(m=f["period_month"].str[:7])
          .groupby(["market_name", "model_commodity", "m"])["median_price_htg_per_common_unit"].median()
          .rename("fewsnet").reset_index())
    y = x.merge(fm, left_on=["mk", "mc", "m"], right_on=["market_name", "model_commodity", "m"])
    y["ratio"] = y["wfp_per_unit"] / y["fewsnet"]
    y = y.sort_values(["mk", "mc", "month"])
    g = y.groupby(["mk", "mc"])
    for c in ["wfp_per_unit", "fewsnet"]:
        y["d_" + c] = np.log(y[c]) - np.log(g[c].shift())
    y["consec"] = (y["month"] - g["month"].shift()).map(lambda v: v.n if pd.notna(v) else np.nan) == 1
    c = y[y["consec"]]
    summ = y.groupby("mc").agg(overlap_rows=("ratio", "size"), median_ratio=("ratio", "median"),
                               share_identical=("ratio", lambda r: (r.sub(1).abs() < 0.01).mean()))
    summ["corr_monthly_change"] = c.groupby("mc").apply(lambda t: t["d_wfp_per_unit"].corr(t["d_fewsnet"]))
    summ.to_csv(OUT / "fewsnet_vs_wfp_agreement.csv", float_format="%.3f")
    log(f"Cross-source: {len(y):,} overlapping market-commodity-months; {100 * (y['ratio'].sub(1).abs() < 0.01).mean():.0f}% "
        f"have identical levels after unit conversion; correlation of monthly changes {c['d_wfp_per_unit'].corr(c['d_fewsnet']):.2f}")


def audit_chirps(r: pd.DataFrame) -> None:
    s = r.groupby("market").agg(share_negative=("rainfall_mm_month", lambda v: (v < 0).mean()),
                                min_mm=("rainfall_mm_month", "min"), max_mm=("rainfall_mm_month", "max"),
                                sd_mm=("rainfall_mm_month", "std"), max_z=("rainfall_zscore_1981_2010", "max"))
    s.to_csv(OUT / "chirps_by_market.csv", float_format="%.3f")
    bad = s[s["share_negative"] > 0].index.tolist()
    log(f"CHIRPS: negative monthly totals at {len(bad)} of {len(s)} market buffers ({', '.join(bad)}); "
        f"the other {len(s) - len(bad)} are clean. Largest z-score {r['rainfall_zscore_1981_2010'].max():.1f}")
    # If ocean no-data cells enter the buffer mean at a fixed share, levels are shifted and
    # scaled but z-scores are unchanged. Test: affected buffers should still track clean neighbours.
    z = r.pivot_table(index="date", columns="market", values="rainfall_zscore_1981_2010")
    pairs = [("Jacmel", "Port-au-Prince"), ("Cap-Haitien", "Ouanaminthe"), ("Cap-Haitien", "Port-de-Paix"),
             ("Jeremie", "Cayes"), ("Gonaives", "Port-de-Paix"), ("Hinche", "Ouanaminthe"), ("Cayes", "Port-au-Prince")]
    pc = pd.DataFrame([{"market": a, "neighbour": b, "affected": a in bad, "corr_z": z[a].corr(z[b])} for a, b in pairs])
    pc.to_csv(OUT / "chirps_zscore_neighbour_correlation.csv", index=False, float_format="%.3f")
    log("CHIRPS: z-score correlation with a neighbouring buffer: "
        + "; ".join(f"{a}-{b} {c:.2f}{' (affected)' if aff else ''}" for a, b, aff, c in pc.itertuples(index=False)))
    dry = r[(r["clim_sd_mm"] < 15)]
    log(f"CHIRPS: {len(dry)} market-months have a climatological SD under 15 mm, where small totals produce very large z-scores")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    w = load_wfp()
    f = pd.read_csv(DATA / "fewsnet_cnsa_market_panel.csv.gz")
    brh = pd.read_csv(DATA / "brh_htg_per_usd_monthly.csv")
    chirps = pd.read_csv(DATA / "chirps_v3_market_monthly.csv")
    w = audit_wfp(w)
    implied_fx(w, f, brh)
    audit_fews(f)
    cross_source(w, f)
    audit_chirps(chirps)


if __name__ == "__main__":
    main()
