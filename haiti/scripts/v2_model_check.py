"""Check and re-estimate the V2 shock model (M0 to M3).

The V2 panel contains ACLED-derived conflict variables, so it is not in this repository.
Point the script at a local copy:

    python haiti/scripts/v2_model_check.py --panel "/path/to/haiti_food_price_v2_final_model_sample.csv"

Step 1 reproduces the reported models. Step 2 tests three problems found in the original
specification. Step 3 re-estimates the models with those problems fixed, with Model A
(last price) as the benchmark and standard errors clustered by series and by market.

Problems in the original specification
  1. log travel time to the nearest port takes one value per market, so it is perfectly
     collinear with the market fixed effects. Its coefficient is not identified.
  2. lag1_log_price_usd is the previous observation, not the previous month. 482 of 6,336
     rows use a "lag" from 2 to 43 months earlier.
  3. Jeremie, red beans, April 2023 has usdprice = 1.0 (HTG price 1,540.6), so
     log_price_usd = 0 for that month and the next month's lag.

Fixes
  - USD prices are recomputed as HTG price / that month's median WFP exchange rate.
  - Only transitions between consecutive months are kept.
  - Travel time is dropped where market fixed effects are present. It is kept, without
    market fixed effects, for the leave-one-market-out test, where it is identified.
"""

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from common import RESULTS

warnings.filterwarnings("ignore")

OUT = RESULTS / "v2_model_check"
FE = " + C(market) + C(commodity_unit) + C(month_num)"
DRIVERS = "rain_z_lag1 + rain_roll3 + log_conflict_50km + log_conflict_roll3"
INTERACT = " + domestic_dummy:rain_roll3 + domestic_dummy:log_conflict_50km + imported_dummy:log_conflict_50km"
KEY = ["lag1_log_price_usd", "rain_z_lag1", "rain_roll3", "log_conflict_50km", "log_conflict_roll3",
       "log_travel_time_to_nearest_port_hours", "domestic_dummy:rain_roll3",
       "domestic_dummy:log_conflict_50km", "imported_dummy:log_conflict_50km"]


def original_formulas():
    return {
        "M0_FE_baseline": "log_price_usd ~ 1" + FE,
        "M1_lagged_price": "log_price_usd ~ lag1_log_price_usd" + FE,
        "M2_climate_conflict_access": f"log_price_usd ~ lag1_log_price_usd + {DRIVERS} + log_travel_time_to_nearest_port_hours" + FE,
        "M3_mechanism_interactions": f"log_price_usd ~ lag1_log_price_usd + {DRIVERS} + log_travel_time_to_nearest_port_hours" + INTERACT + FE,
    }


def corrected_formulas():
    return {
        "M0_FE_baseline": "log_price_usd ~ 1" + FE,
        "M1_lagged_price": "log_price_usd ~ lag1_log_price_usd" + FE,
        "M2_climate_conflict": f"log_price_usd ~ lag1_log_price_usd + {DRIVERS}" + FE,
        "M3_mechanism_interactions": f"log_price_usd ~ lag1_log_price_usd + {DRIVERS}" + INTERACT + FE,
    }


def diagnostics(s: pd.DataFrame) -> dict:
    s = s.sort_values(["market", "commodity_unit", "md"])
    g = s.groupby(["market", "commodity_unit"])
    gap = (s["md"] - g["md"].shift()).map(lambda x: x.n if pd.notna(x) else np.nan)
    m2 = smf.ols(original_formulas()["M2_climate_conflict_access"], s).fit()
    X = m2.model.exog
    return {
        "rows": len(s),
        "travel_time_distinct_values_within_market_max": int(s.groupby("market")["log_travel_time_to_nearest_port_hours"].nunique().max()),
        "M2_design_rank": int(np.linalg.matrix_rank(X)),
        "M2_design_columns": int(X.shape[1]),
        "rows_with_lag_from_gap_over_1_month": int((gap > 1).sum()),
        "lag_gap_distribution": {int(k): int(v) for k, v in gap.value_counts().sort_index().items()},
        "rows_with_log_price_usd_equal_0": int((s["log_price_usd"] == 0).sum()),
        "rows_with_lag_equal_0": int((s["lag1_log_price_usd"] == 0).sum()),
    }


def corrected_sample(s: pd.DataFrame, panel_full: pd.DataFrame) -> pd.DataFrame:
    fx = (panel_full["price"] / panel_full["usdprice"]).groupby(panel_full["month"]).median()
    s = s.copy()
    s["log_price_usd"] = np.log(s["price_htg"] / s["month"].map(fx))
    s = s.sort_values(["market", "commodity_unit", "md"])
    g = s.groupby(["market", "commodity_unit"])
    s["lag1_log_price_usd"] = g["log_price_usd"].shift()
    s["gap"] = (s["md"] - g["md"].shift()).map(lambda x: x.n if pd.notna(x) else np.nan)
    return s[s["gap"] == 1].drop(columns="gap").copy()


def coef_table(fits: dict, label: str, s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, (formula, fit) in fits.items():
        cl_series = smf.ols(formula, s).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(s["market"] + s["commodity_unit"])[0]})
        cl_market = smf.ols(formula, s).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(s["market"])[0]})
        for t in KEY:
            if t in fit.params.index:
                rows.append({"version": label, "model": name, "term": t, "coef": fit.params[t],
                             "se_hc1": fit.bse[t], "p_hc1": fit.pvalues[t],
                             "se_cluster_series": cl_series.bse[t], "p_cluster_series": cl_series.pvalues[t],
                             "se_cluster_market": cl_market.bse[t], "p_cluster_market": cl_market.pvalues[t]})
    return pd.DataFrame(rows)


def fit_all(formulas: dict, s: pd.DataFrame) -> dict:
    return {k: (f, smf.ols(f, s).fit(cov_type="HC1")) for k, f in formulas.items()}


def summary(fits: dict, label: str) -> pd.DataFrame:
    return pd.DataFrame([{"version": label, "model": k, "nobs": int(m.nobs), "r2": m.rsquared, "aic": m.aic,
                          "rmse_log_in_sample": np.sqrt(np.mean(m.resid ** 2))} for k, (_, m) in fits.items()])


def validation(formulas: dict, s: pd.DataFrame, label: str) -> pd.DataFrame:
    train = s[s["md"] <= pd.Period("2021-12", "M")]
    test = s[s["md"] >= pd.Period("2022-01", "M")]
    test = test[test["commodity_unit"].isin(train["commodity_unit"]) & test["market"].isin(train["market"])]
    p = np.exp(test["log_price_usd"].to_numpy())
    rows = [{"version": label, "model": "A_last_price", "pred": test["lag1_log_price_usd"].to_numpy()}]
    for k, f in formulas.items():
        m = smf.ols(f, train).fit()
        rows.append({"version": label, "model": k, "pred": m.predict(test).to_numpy()})
    out = []
    for r in rows:
        e = test["log_price_usd"].to_numpy() - r["pred"]
        ph = np.exp(r["pred"])
        out.append({"version": label, "model": r["model"], "train_n": len(train), "test_n": len(test),
                    "test_rmse_log": np.sqrt(np.mean(e ** 2)), "test_mae_log": np.mean(np.abs(e)),
                    "test_mape_pct": 100 * np.mean(np.abs(ph - p) / p), "test_mean_log_error": np.mean(e)})
    return pd.DataFrame(out)


def leave_one_market_out(s: pd.DataFrame) -> pd.DataFrame:
    """Without market fixed effects, travel time is identified. Compare with Model A per market."""
    f = f"log_price_usd ~ lag1_log_price_usd + {DRIVERS} + log_travel_time_to_nearest_port_hours + C(commodity_unit) + C(month_num)"
    out = []
    for mk in sorted(s["market"].unique()):
        tr, te = s[s["market"] != mk], s[s["market"] == mk]
        te = te[te["commodity_unit"].isin(tr["commodity_unit"])]  # units sold only in the held-out market
        m = smf.ols(f, tr).fit()
        p = np.exp(te["log_price_usd"].to_numpy())
        for name, pred in [("A_last_price", te["lag1_log_price_usd"].to_numpy()), ("M2_no_market_FE", m.predict(te).to_numpy())]:
            out.append({"left_out_market": mk, "model": name, "test_n": len(te),
                        "mape_pct": 100 * np.mean(np.abs(np.exp(pred) - p) / p)})
    return pd.DataFrame(out).pivot(index="left_out_market", columns="model", values="mape_pct").reset_index()


def main(panel_path: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(panel_path, low_memory=False)
    s["md"] = pd.PeriodIndex(s["month"], freq="M")
    full_path = panel_path.with_name("haiti_food_price_v2_final_panel.csv")
    full = pd.read_csv(full_path, usecols=["month", "price", "usdprice"]) if full_path.exists() else s.rename(columns={"price_htg": "price", "price_usd_wfp": "usdprice"})

    diag = diagnostics(s)
    (OUT / "diagnostics.json").write_text(json.dumps(diag, indent=2))

    orig = fit_all(original_formulas(), s)
    sc = corrected_sample(s, full)
    corr = fit_all(corrected_formulas(), sc)

    pd.concat([summary(orig, "original"), summary(corr, "corrected")]).to_csv(OUT / "model_summary.csv", index=False, float_format="%.6f")
    coefs = pd.concat([coef_table(orig, "original", s), coef_table(corr, "corrected", sc)])
    coefs.to_csv(OUT / "key_coefficients.csv", index=False, float_format="%.6f")
    val = pd.concat([validation(original_formulas(), s, "original"), validation(corrected_formulas(), sc, "corrected")])
    val.to_csv(OUT / "validation_2018_21_train_2022_24_test.csv", index=False, float_format="%.6f")
    lomo = leave_one_market_out(sc)
    lomo.to_csv(OUT / "leave_one_market_out_corrected.csv", index=False, float_format="%.4f")

    pd.set_option("display.width", 200)
    print(json.dumps(diag, indent=2))
    print(pd.concat([summary(orig, "original"), summary(corr, "corrected")]).round(4).to_string(index=False))
    print(coefs[coefs["model"].str.startswith(("M2", "M3"))][["version", "model", "term", "coef", "p_hc1", "p_cluster_series", "p_cluster_market"]].round(4).to_string(index=False))
    print(val.round(4).to_string(index=False))
    print(lomo.round(2).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", required=True, type=Path, help="haiti_food_price_v2_final_model_sample.csv")
    main(ap.parse_args().panel)
