"""Logistic regression attrition risk modeling with class-imbalance handling."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from hr_attrition.config import (
    CONSTANT_AND_ID_COLS,
    CV_FOLDS,
    MODEL_ARTIFACT_PATH,
    MODEL_VERSION,
    RANDOM_STATE,
    RISK_TIER_BINS,
    TEST_SIZE,
)


@dataclass(frozen=True)
class ModelResults:
    """Artifacts and evaluation metrics from logistic regression training & scoring."""

    pipeline: Pipeline
    scored_employees: pd.DataFrame
    holdout_metrics: dict[str, Any]
    cv_metrics: dict[str, float]
    threshold_table: pd.DataFrame
    feature_odds: pd.DataFrame
    roc_curve_points: dict[str, list[float]]
    pr_curve_points: dict[str, list[float]]


def assign_risk_tier(prob: float) -> str:
    """Map predicted attrition probability into an actionable HR risk tier."""
    for threshold, label in RISK_TIER_BINS:
        if prob >= threshold:
            return label
    return "Low"


def get_feature_columns(raw_df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Split raw predictive columns into numeric and categorical feature lists."""
    feature_df = raw_df.drop(columns=CONSTANT_AND_ID_COLS)
    cat_cols = feature_df.select_dtypes(include=["object", "string"]).columns.tolist()
    num_cols = [c for c in feature_df.columns if c not in cat_cols]
    return num_cols, cat_cols


def build_logistic_pipeline(num_cols: list[str], cat_cols: list[str]) -> Pipeline:
    """Construct an interpretable scikit-learn pipeline with balanced class weights."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ]
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                LogisticRegression(
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )


def _compute_threshold_table(y_true: pd.Series, probs: np.ndarray) -> pd.DataFrame:
    """Evaluate precision, recall, F1, and alert volume across probability cutoffs."""
    rows = []
    for cutoff in [0.30, 0.40, 0.50, 0.60, 0.70]:
        preds = (probs >= cutoff).astype(int)
        rows.append(
            {
                "threshold": cutoff,
                "flagged_count": int(preds.sum()),
                "flagged_pct": round(float(preds.mean()) * 100, 1),
                "recall_leavers": round(float(recall_score(y_true, preds)), 4),
                "precision_leavers": round(float(precision_score(y_true, preds, zero_division=0)), 4),
                "f1_leavers": round(float(f1_score(y_true, preds, zero_division=0)), 4),
            }
        )
    return pd.DataFrame(rows)


def _extract_feature_odds(pipeline: Pipeline) -> pd.DataFrame:
    """Extract standardized logistic regression coefficients and odds ratios."""
    preprocessor: ColumnTransformer = pipeline.named_steps["preprocessor"]
    clf: LogisticRegression = pipeline.named_steps["classifier"]

    feature_names = preprocessor.get_feature_names_out()
    clean_names = [
        name.replace("num__", "").replace("cat__", "") for name in feature_names
    ]
    coefs = clf.coef_[0]
    odds_df = pd.DataFrame(
        {
            "feature": clean_names,
            "coefficient": coefs,
            "odds_ratio": np.exp(coefs),
            "abs_coef": np.abs(coefs),
        }
    ).sort_values("abs_coef", ascending=False)
    odds_df["direction"] = np.where(
        odds_df["coefficient"] >= 0, "Increases Risk", "Reduces Risk"
    )
    return odds_df.drop(columns=["abs_coef"]).reset_index(drop=True)


def train_and_score_model(
    raw_df: pd.DataFrame,
    enriched_df: pd.DataFrame,
    artifact_path: Path = MODEL_ARTIFACT_PATH,
) -> ModelResults:
    """Train logistic regression, evaluate holdout & 5-fold CV, and score all employees."""
    num_cols, cat_cols = get_feature_columns(raw_df)
    X = raw_df[num_cols + cat_cols]
    y = (raw_df["Attrition"] == "Yes").astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    holdout_pipeline = build_logistic_pipeline(num_cols, cat_cols)
    holdout_pipeline.fit(X_train, y_train)

    test_probs = holdout_pipeline.predict_proba(X_test)[:, 1]
    test_preds = holdout_pipeline.predict(X_test)
    tn, fp, fn, tp = confusion_matrix(y_test, test_preds).ravel()

    fpr, tpr, _ = roc_curve(y_test, test_probs)
    prec_curve, rec_curve, _ = precision_recall_curve(y_test, test_probs)

    holdout_metrics: dict[str, Any] = {
        "test_size_rows": int(len(y_test)),
        "test_leavers": int(y_test.sum()),
        "roc_auc": round(float(roc_auc_score(y_test, test_probs)), 4),
        "pr_auc": round(float(average_precision_score(y_test, test_probs)), 4),
        "recall_leavers": round(float(recall_score(y_test, test_preds)), 4),
        "precision_leavers": round(float(precision_score(y_test, test_preds)), 4),
        "f1_leavers": round(float(f1_score(y_test, test_preds)), 4),
        "specificity_retained": round(float(tn / (tn + fp)), 4),
        "accuracy": round(float((tp + tn) / (tp + tn + fp + fn)), 4),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }

    # 5-fold stratified cross-validation + unbiased out-of-fold risk probabilities
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    cv_pipeline = build_logistic_pipeline(num_cols, cat_cols)
    cv_scores = cross_validate(
        cv_pipeline,
        X,
        y,
        cv=cv,
        scoring=["roc_auc", "recall", "precision", "f1"],
    )
    cv_metrics = {
        "cv_folds": CV_FOLDS,
        "roc_auc_mean": round(float(cv_scores["test_roc_auc"].mean()), 4),
        "roc_auc_std": round(float(cv_scores["test_roc_auc"].std()), 4),
        "recall_mean": round(float(cv_scores["test_recall"].mean()), 4),
        "precision_mean": round(float(cv_scores["test_precision"].mean()), 4),
        "f1_mean": round(float(cv_scores["test_f1"].mean()), 4),
    }

    oof_probs = cross_val_predict(
        build_logistic_pipeline(num_cols, cat_cols),
        X,
        y,
        cv=cv,
        method="predict_proba",
    )[:, 1]

    # Fit final production pipeline on full dataset for interpretability & future scoring
    full_pipeline = build_logistic_pipeline(num_cols, cat_cols)
    full_pipeline.fit(X, y)

    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(full_pipeline, artifact_path)

    scored = enriched_df.copy()
    scored["AttritionProb"] = np.round(oof_probs, 4)
    scored["PredictedLeaver"] = scored["AttritionProb"] >= 0.50
    scored["RiskTier"] = scored["AttritionProb"].apply(assign_risk_tier)
    scored["ModelVersion"] = MODEL_VERSION

    threshold_table = _compute_threshold_table(y_test, test_probs)
    feature_odds = _extract_feature_odds(full_pipeline)

    return ModelResults(
        pipeline=full_pipeline,
        scored_employees=scored,
        holdout_metrics=holdout_metrics,
        cv_metrics=cv_metrics,
        threshold_table=threshold_table,
        feature_odds=feature_odds,
        roc_curve_points={"fpr": fpr.round(4).tolist(), "tpr": tpr.round(4).tolist()},
        pr_curve_points={
            "precision": prec_curve.round(4).tolist(),
            "recall": rec_curve.round(4).tolist(),
        },
    )
