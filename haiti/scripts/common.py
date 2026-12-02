"""Shared loaders and the fixed-effects estimator used by the Haiti scripts."""

from pathlib import Path

import numpy as np
import pandas as pd

HAITI = Path(__file__).resolve().parents[1]
DATA = HAITI / "data"
RESULTS = HAITI / "results"

# The nine long-running WFP markets used in the Step 1 memo and the Model A/B tests.
CORE_MARKETS = [
    "Port-au-Prince", "Jacmel", "Hinche", "Cap-Haitien", "Ouanaminthe",
    "Cayes", "Jeremie", "Gonaives", "Port-de-Paix",
]


def load_wfp() -> pd.DataFrame:
    df = pd.read_csv(DATA / "wfp_haiti_retail_prices.csv")
    df["month"] = pd.PeriodIndex(df["date"].str[:7], freq="M")
    return df


def wfp_transitions(end: str = "2024-12") -> pd.DataFrame:
    """Series-month panel of log HTG prices with a lag exactly one calendar month earlier.

    A series is market x commodity x unit. Duplicates within a series-month are collapsed
    to the median (there are none in the current file). Only the nine core markets are used.
    """
    df = load_wfp()
    df = df[df["market"].isin(CORE_MARKETS) & (df["month"] <= pd.Period(end, "M")) & (df["price"] > 0)]
    df["series"] = df["market"] + " | " + df["commodity"] + " | " + df["unit"]
    df = df.groupby(["series", "month"], as_index=False)["price"].median().sort_values(["series", "month"])
    df["y"] = np.log(df["price"])
    g = df.groupby("series")
    df["ylag"] = g["y"].shift()
    gap = df["month"] - g["month"].shift()
    df["gap"] = gap.map(lambda x: x.n if pd.notna(x) else np.nan)
    out = df[df["gap"] == 1].copy()
    out["moy"] = out["month"].dt.month
    return out.drop(columns="gap").reset_index(drop=True)


def design(df: pd.DataFrame, series_levels=None) -> np.ndarray:
    """[ylag | series dummies | month-of-year dummies (January omitted)]."""
    levels = series_levels if series_levels is not None else sorted(df["series"].unique())
    s = pd.get_dummies(pd.Categorical(df["series"], categories=levels)).to_numpy(float)
    m = pd.get_dummies(pd.Categorical(df["moy"], categories=range(1, 13))).to_numpy(float)[:, 1:]
    return np.column_stack([df["ylag"].to_numpy(float), s, m])


def fit_model_b(df: pd.DataFrame):
    """OLS of log price on its lag with series and month-of-year fixed effects.

    Returns (coefficients, rho, HC1 standard error of rho, within R-squared, series levels).
    """
    levels = sorted(df["series"].unique())
    X = design(df, levels)
    y = df["y"].to_numpy(float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ beta
    n = len(y)
    k = np.linalg.matrix_rank(X)
    bread = np.linalg.pinv(X.T @ X)
    meat = (X * (e ** 2)[:, None]).T @ X
    V = bread @ meat @ bread * n / (n - k)
    # Within R-squared as reported by fixest: R-squared after removing both sets of fixed
    # effects (series and month of year), by alternating projections.
    yd = _demean_two_way(df, "y")
    within_r2 = 1 - np.sum(e ** 2) / np.sum(yd ** 2)
    return beta, beta[0], float(np.sqrt(V[0, 0])), float(within_r2), levels


def _demean_two_way(df: pd.DataFrame, col: str, iters: int = 200, tol: float = 1e-12) -> np.ndarray:
    v = df[col].to_numpy(float).copy()
    s = df["series"].to_numpy()
    m = df["moy"].to_numpy()
    for _ in range(iters):
        prev = v.copy()
        v = v - pd.Series(v).groupby(s).transform("mean").to_numpy()
        v = v - pd.Series(v).groupby(m).transform("mean").to_numpy()
        if np.max(np.abs(v - prev)) < tol:
            break
    return v
