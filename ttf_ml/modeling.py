from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer


@dataclass(frozen=True)
class FitResult:
    model: Pipeline
    cv_auc_mean: float
    cv_auc_std: float


def make_logreg_pipeline() -> Pipeline:
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler(with_mean=True, with_std=True)),
            (
                "clf",
                LogisticRegression(
                    max_iter=4000,
                    class_weight="balanced",
                    solver="lbfgs",
                ),
            ),
        ]
    )


def fit_classifier(X: pd.DataFrame, y: pd.Series, n_splits: int = 5) -> FitResult:
    pipe = make_logreg_pipeline()
    tscv = TimeSeriesSplit(n_splits=n_splits)

    aucs: list[float] = []
    for tr, va in tscv.split(X):
        pipe.fit(X.iloc[tr], y.iloc[tr])
        p = pipe.predict_proba(X.iloc[va])[:, 1]
        aucs.append(roc_auc_score(y.iloc[va], p))

    pipe.fit(X, y)
    return FitResult(model=pipe, cv_auc_mean=float(np.mean(aucs)), cv_auc_std=float(np.std(aucs)))


def walk_forward_proba(
    *,
    X: pd.DataFrame,
    y: pd.Series,
    start_idx: int,
    retrain_every: int = 20,
) -> tuple[pd.Series, Pipeline]:
    """
    Expanding-window walk-forward probabilities on [start_idx:].

    Trains on all data strictly before each prediction block.
    Returns (p_up_series, last_fitted_model).
    """
    if retrain_every <= 0:
        raise ValueError("retrain_every must be positive")
    if start_idx <= 0 or start_idx >= len(X):
        raise ValueError("start_idx must be within (0, len(X))")

    p = pd.Series(index=X.index[start_idx:], dtype=float, name="p_up")
    last_model: Pipeline | None = None

    i = start_idx
    while i < len(X):
        j = min(i + retrain_every, len(X))
        model = make_logreg_pipeline()
        model.fit(X.iloc[:i], y.iloc[:i])
        p.iloc[i - start_idx : j - start_idx] = model.predict_proba(X.iloc[i:j])[:, 1]
        last_model = model
        i = j

    assert last_model is not None
    return p, last_model


def eval_classifier(model: Pipeline, X: pd.DataFrame, y: pd.Series) -> dict[str, float]:
    p = model.predict_proba(X)[:, 1]
    yhat = (p >= 0.5).astype(int)
    return {
        "auc": float(roc_auc_score(y, p)),
        "acc": float(accuracy_score(y, yhat)),
    }
