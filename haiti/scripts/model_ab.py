"""Models A and B on WFP Haiti retail prices: persistence estimates and a strict holdout.

Reproduces three results from the project memos:
  1. rho on the full sample (2005-2024) and on the pre-2019 training sample;
  2. the fixed 60-month window path of rho (Step 1 memo);
  3. the 2019-2021 holdout comparing Model A (last price) with Model B fitted before 2019.

Model B:  log P[s,t] = alpha_s + rho * log P[s,t-1] + delta_month(t) + e[s,t]
          s = market x commodity x unit series, nominal HTG retail prices.

A fixed window ending in month E uses transitions whose current and lagged months both
fall inside the 60 calendar months ending in E (59 transition months). This rule
reproduces the memo's sample sizes exactly.

Usage:  python haiti/scripts/model_ab.py
"""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import RESULTS, design, fit_model_b, wfp_transitions

OUT = RESULTS / "persistence"


def benchmarks(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for label, sub in [("Full sample, 2005-01 to 2024-12", d),
                       ("Pre-2019 training sample", d[d["month"] < pd.Period("2019-01", "M")])]:
        _, rho, se, r2, _ = fit_model_b(sub)
        rows.append({"sample": label, "rho": rho, "hc1_se": se, "within_r2": r2,
                     "n": len(sub), "series": sub["series"].nunique()})
    return pd.DataFrame(rows)


def fixed_windows(d: pd.DataFrame, length: int = 60) -> pd.DataFrame:
    # The first price month is one month before the first transition month.
    first = (d["month"].min() - 1) + (length - 1)
    rows = []
    for end in pd.period_range(first, d["month"].max(), freq="M"):
        w = d[(d["month"] > end - (length - 1)) & (d["month"] <= end)]
        if w["series"].nunique() < 2:
            continue
        _, rho, se, r2, _ = fit_model_b(w)
        rows.append({"window_start": str(end - (length - 1)), "window_end": str(end), "rho": rho,
                     "hc1_se": se, "ci_low": rho - 1.96 * se, "ci_high": rho + 1.96 * se,
                     "n": len(w), "series": w["series"].nunique(), "within_r2": r2})
    return pd.DataFrame(rows)


def holdout(d: pd.DataFrame) -> pd.DataFrame:
    train = d[d["month"] < pd.Period("2019-01", "M")]
    test = d[(d["month"] >= pd.Period("2019-01", "M")) & (d["month"] <= pd.Period("2021-12", "M"))]
    test = test[test["series"].isin(train["series"])]
    beta, rho, *_, levels = fit_model_b(train)
    preds = {"Model A (last price)": test["ylag"].to_numpy(),
             "Model B (fitted before 2019)": design(test, levels) @ beta}
    p = test["price"].to_numpy()
    rows = []
    for name, yhat in preds.items():
        ph = np.exp(yhat)
        rows.append({"model": name, "mape_pct": 100 * np.mean(np.abs(ph - p) / p),
                     "mae_htg": np.mean(np.abs(ph - p)), "rmse_htg": np.sqrt(np.mean((ph - p) ** 2)),
                     "mean_log_error": np.mean(np.log(p) - yhat), "n_test": len(p), "rho_used": 1.0 if "A" in name else rho})
    return pd.DataFrame(rows)


def plot(fw: pd.DataFrame) -> None:
    x = pd.PeriodIndex(fw["window_end"], freq="M").to_timestamp()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.fill_between(x, fw["ci_low"], fw["ci_high"], color="#9ecae1", alpha=0.6, label="95% interval (HC1)")
    ax.plot(x, fw["rho"], color="#08519c", lw=1.8, label="rho, 60-month window")
    ax.axhline(1, color="0.4", lw=0.8, ls="--")
    ax.set_ylabel("rho (monthly carryover)")
    ax.set_xlabel("Window end month")
    ax.set_title("Persistence of Haiti retail food prices, Model B")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "rho_fixed_window.png", dpi=200)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = wfp_transitions()
    b = benchmarks(d)
    fw = fixed_windows(d)
    ho = holdout(d)
    b.to_csv(OUT / "rho_benchmarks.csv", index=False, float_format="%.6f")
    fw.to_csv(OUT / "rho_fixed_window_all.csv", index=False, float_format="%.6f")
    dec = fw[fw["window_end"].str.endswith("-12")]
    dec.to_csv(OUT / "rho_fixed_window_december.csv", index=False, float_format="%.6f")
    ho.to_csv(OUT / "holdout_2019_2021_model_a_b.csv", index=False, float_format="%.4f")
    plot(fw)
    pd.set_option("display.width", 160)
    print(b.round(6).to_string(index=False), "\n")
    print(dec[["window_start", "window_end", "rho", "hc1_se", "n", "within_r2"]].round(3).to_string(index=False), "\n")
    print(ho.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
