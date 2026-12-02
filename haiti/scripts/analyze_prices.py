"""Analysis of Haiti retail food prices, 2005-2025, from haiti/data/haiti_price_panel.csv.

1. Price indices for imported and domestic staples, in HTG and in US dollars. Indices are
   time-dummy (fixed-effects) indices: log price on series and month dummies, so gaps and
   changing coverage do not distort them.
2. Decomposition of HTG price changes into the exchange rate and the change in dollar prices.
3. Exchange-rate pass-through: monthly change in log HTG price on the current and three
   lagged monthly changes in log HTG/USD, separately for imported and domestic staples,
   with series and calendar-month fixed effects. Standard errors clustered two ways,
   by series and by month.
4. Seasonal profile: average monthly price change by calendar month, net of the exchange rate.
5. Spatial dispersion: standard deviation of log prices across markets for the same
   commodity and unit, by month.

All results are associations in observational data. Nine core markets only.

Usage:  python haiti/scripts/analyze_prices.py
"""

import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import DATA, RESULTS

warnings.filterwarnings("ignore")
OUT = RESULTS / "price_analysis"
COLORS = {"imported": "#08519c", "domestic": "#e6550d"}


def two_way(d: pd.DataFrame) -> np.ndarray:
    """Cluster groups for two-way clustering by series and by month.

    The exchange rate and the calendar-month effects are the same for every series in a
    month, so errors are correlated across series within a month. Clustering by series
    alone understates the standard errors of these terms by about half.
    """
    return np.column_stack([pd.factorize(d["series"])[0], pd.factorize(d["month"])[0]])


def load() -> pd.DataFrame:
    p = pd.read_csv(DATA / "haiti_price_panel.csv")
    p = p[p["core_market"] & (p["month"] <= "2024-12")].copy()
    p["per"] = pd.PeriodIndex(p["month"], freq="M")
    p["log_htg"] = np.log(p["price_htg"])
    fx = p.groupby("per")["fx_htg_per_usd"].first().sort_index()
    full = pd.Series(np.log(fx.values), index=fx.index).reindex(pd.period_range(fx.index.min(), fx.index.max(), freq="M"))
    dfx = full.diff()
    for k in range(4):
        p[f"dfx{k}"] = p["per"].map(dfx.shift(k))
    p["moy"] = p["per"].dt.month
    return p


def time_dummy_index(p: pd.DataFrame, value: str) -> pd.DataFrame:
    rows = []
    for grp, d in p.groupby("supply_group"):
        months = sorted(d["per"].unique())
        X = np.column_stack([
            pd.get_dummies(d["series"]).to_numpy(float),
            pd.get_dummies(pd.Categorical(d["per"], categories=months)).to_numpy(float)[:, 1:],
        ])
        beta, *_ = np.linalg.lstsq(X, d[value].to_numpy(float), rcond=None)
        eff = np.r_[0.0, beta[-(len(months) - 1):]]
        rows.append(pd.DataFrame({"month": [str(m) for m in months], "supply_group": grp, "log_index": eff}))
    out = pd.concat(rows)
    base = out[out["month"].str.startswith("2018")].groupby("supply_group")["log_index"].mean()
    out["log_index"] -= out["supply_group"].map(base)          # 2018 average = 0
    out["index_2018_100"] = 100 * np.exp(out["log_index"])
    return out


def indices(p: pd.DataFrame) -> pd.DataFrame:
    p = p.assign(log_usd=np.log(p["price_usd"]))
    htg = time_dummy_index(p, "log_htg").rename(columns={"log_index": "log_htg", "index_2018_100": "htg_2018_100"})
    usd = time_dummy_index(p, "log_usd").rename(columns={"log_index": "log_usd", "index_2018_100": "usd_2018_100"})
    idx = htg.merge(usd, on=["month", "supply_group"])
    idx.to_csv(OUT / "price_index_by_group.csv", index=False, float_format="%.5f")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, col, title in [(axes[0], "htg_2018_100", "In gourdes (HTG)"), (axes[1], "usd_2018_100", "In US dollars")]:
        for grp, d in idx.groupby("supply_group"):
            ax.plot(pd.PeriodIndex(d["month"], freq="M").to_timestamp(), d[col], color=COLORS[grp], lw=1.6, label=f"{grp.capitalize()} staples")
        ax.set_yscale("log")
        ax.axhline(100, color="0.6", lw=0.7)
        ax.set_title(title)
        ax.set_yticks([25, 50, 100, 200, 400])
        ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    axes[0].set_ylabel("Price index, 2018 average = 100 (log scale)")
    axes[0].legend(frameon=False, loc="upper left")
    fig.suptitle("Retail staple prices in nine Haitian markets", y=1.0)
    fig.tight_layout()
    fig.savefig(OUT / "price_index_htg_vs_usd.png", dpi=200, bbox_inches="tight")
    return idx


def decomposition(idx: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    fx = p.groupby("month")["fx_htg_per_usd"].first()
    yr = lambda s, y: s[s.index.str.startswith(y)]
    rows = []
    for a, b in [("2005", "2017"), ("2017", "2024"), ("2018", "2024"), ("2005", "2024")]:
        dfx = np.log(yr(fx, b).mean()) - np.log(yr(fx, a).mean())
        for grp, d in idx.groupby("supply_group"):
            d = d.set_index("month")
            dh = yr(d["log_htg"], b).mean() - yr(d["log_htg"], a).mean()
            du = yr(d["log_usd"], b).mean() - yr(d["log_usd"], a).mean()
            rows.append({"from_year": a, "to_year": b, "supply_group": grp,
                         "htg_price_change_pct": 100 * np.expm1(dh), "usd_price_change_pct": 100 * np.expm1(du),
                         "htg_per_usd_change_pct": 100 * np.expm1(dfx),
                         "share_of_log_htg_change_from_exchange_rate": dfx / dh if dh else np.nan})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "decomposition_htg_change.csv", index=False, float_format="%.3f")
    return out


def pass_through(p: pd.DataFrame) -> pd.DataFrame:
    d = p.dropna(subset=["dlog_htg", "dfx0", "dfx1", "dfx2", "dfx3"]).copy()
    d["imp"] = (d["supply_group"] == "imported").astype(int)
    d["dom"] = 1 - d["imp"]
    terms = " + ".join(f"{g}:dfx{k}" for g in ["imp", "dom"] for k in range(4))
    rows = []
    for label, sub in [("2005-2024", d), ("2005-2017", d[d["per"] <= pd.Period("2017-12", "M")]),
                       ("2018-2024", d[d["per"] >= pd.Period("2018-01", "M")])]:
        m = smf.ols(f"dlog_htg ~ {terms} + C(series) + C(moy)", sub).fit(
            cov_type="cluster", cov_kwds={"groups": two_way(sub)})
        for g, name in [("imp", "imported"), ("dom", "domestic")]:
            names = [f"{g}:dfx{k}" for k in range(4)]
            w = np.zeros(len(m.params))
            for n in names:
                w[list(m.params.index).index(n)] = 1
            cum = float(w @ m.params.values)
            se = float(np.sqrt(w @ m.cov_params().values @ w))
            row = {"period": label, "supply_group": name, "n": int(m.nobs),
                   "cumulative_0_3": cum, "cumulative_se": se, "cum_ci_low": cum - 1.96 * se, "cum_ci_high": cum + 1.96 * se}
            for k, n in enumerate(names):
                row[f"lag{k}"] = m.params[n]
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "exchange_rate_pass_through.csv", index=False, float_format="%.4f")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    periods = out["period"].unique()
    x = np.arange(len(periods))
    for i, g in enumerate(["imported", "domestic"]):
        s = out[out["supply_group"] == g].set_index("period").loc[periods]
        ax.errorbar(x + (i - 0.5) * 0.25, s["cumulative_0_3"], yerr=1.96 * s["cumulative_se"], fmt="o", ms=6, capsize=4,
                    color=COLORS[g], label=f"{g.capitalize()} staples")
    ax.set_xticks(x, periods)
    ax.axhline(0, color="0.6", lw=0.7)
    ax.axhline(1, color="0.6", lw=0.7, ls="--")
    ax.set_ylabel("Cumulative pass-through, months 0-3")
    ax.set_title("Share of a gourde depreciation passed to retail prices within 3 months")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "exchange_rate_pass_through.png", dpi=200)
    return out


def seasonality(p: pd.DataFrame) -> pd.DataFrame:
    d = p.dropna(subset=["dlog_htg", "dfx0", "dfx1", "dfx2", "dfx3"])
    rows = []
    for grp, sub in d.groupby("supply_group"):
        m = smf.ols("dlog_htg ~ 0 + C(moy) + dfx0 + dfx1 + dfx2 + dfx3", sub).fit(
            cov_type="cluster", cov_kwds={"groups": two_way(sub)})
        eff = m.params.filter(like="C(moy)")
        se = m.bse.filter(like="C(moy)")
        demeaned = eff - eff.mean()
        for k, (v, s) in enumerate(zip(demeaned, se), start=1):
            rows.append({"supply_group": grp, "calendar_month": k, "monthly_change_pct": 100 * v, "se_pct": 100 * s})
    out = pd.DataFrame(rows)
    out["cumulative_profile_pct"] = out.groupby("supply_group")["monthly_change_pct"].cumsum()
    out.to_csv(OUT / "seasonal_profile.csv", index=False, float_format="%.3f")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    for g, s in out.groupby("supply_group"):
        prof = s["cumulative_profile_pct"] - s["cumulative_profile_pct"].mean()
        ax.plot(s["calendar_month"], prof, marker="o", color=COLORS[g], label=f"{g.capitalize()} staples")
    ax.set_xticks(range(1, 13), list("JFMAMJJASOND"))
    ax.axhline(0, color="0.6", lw=0.7)
    ax.set_ylabel("Price relative to annual mean (%)")
    ax.set_title("Seasonal price profile, net of exchange-rate movements")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "seasonal_profile.png", dpi=200)
    return out


def dispersion(p: pd.DataFrame) -> pd.DataFrame:
    p = p.assign(cu=p["commodity"] + " | " + p["unit"])
    sd = p.groupby(["cu", "supply_group", "per"]).agg(n=("log_htg", "size"), sd=("log_htg", "std")).reset_index()
    sd = sd[sd["n"] >= 5]
    m = sd.groupby(["supply_group", "per"])["sd"].mean().unstack(0).sort_index()
    m = m.reindex(pd.period_range(m.index.min(), m.index.max(), freq="M"))
    roll = m.rolling(12, min_periods=6).mean()
    out = pd.concat([m.add_suffix("_monthly"), roll.add_suffix("_12m_mean")], axis=1)
    out.index = out.index.astype(str)
    out.index.name = "month"
    out.to_csv(OUT / "cross_market_dispersion.csv", float_format="%.4f")

    fig, ax = plt.subplots(figsize=(8, 3.8))
    for g in ["imported", "domestic"]:
        ax.plot(m.index.to_timestamp(), m[g], color=COLORS[g], lw=0.6, alpha=0.35)
        ax.plot(roll.index.to_timestamp(), roll[g], color=COLORS[g], lw=1.8, label=f"{g.capitalize()} staples, 12-month mean")
    ax.set_ylabel("SD of log price across markets")
    ax.set_title("Price gaps between markets for the same food")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "cross_market_dispersion.png", dpi=200)
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = load()
    idx = indices(p)
    dec = decomposition(idx, p)
    pt = pass_through(p)
    se = seasonality(p)
    dsp = dispersion(p)
    pd.set_option("display.width", 200)
    print(dec.round(2).to_string(index=False), "\n")
    print(pt.round(3).to_string(index=False), "\n")
    print(se.pivot(index="calendar_month", columns="supply_group", values="cumulative_profile_pct").round(1).T.to_string(), "\n")
    yearly = dsp.filter(like="_monthly").groupby(dsp.index.str[:4]).mean()
    print(yearly.round(3).to_string())


if __name__ == "__main__":
    main()
