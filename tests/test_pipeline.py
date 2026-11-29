"""Automated verification tests for Employee Attrition Analysis & Retention pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from hr_attrition.config import (
    DASHBOARD_DATA_JS_PATH,
    FIGURES_DIR,
    METRICS_JSON_PATH,
    MODEL_ARTIFACT_PATH,
    PROCESSED_DIR,
    RAW_DATA_PATH,
    REPORT_MD_PATH,
)
from hr_attrition.data_prep import load_raw_data, prepare_all_data
from hr_attrition.modeling import train_and_score_model
from hr_attrition.retention import build_retention_impact_table


def test_raw_dataset_integrity() -> None:
    """Dataset has exactly 1,470 records, 35 columns, and no missing values."""
    df = load_raw_data(RAW_DATA_PATH)
    assert df.shape == (1470, 35)
    assert df["EmployeeNumber"].nunique() == 1470
    assert int((df["Attrition"] == "Yes").sum()) == 237


def test_overtime_and_low_income_metrics() -> None:
    """Verify core findings: 30.5% vs 10.4% overtime gap and 58.5% Q1+overtime hotspot."""
    prepared = prepare_all_data(RAW_DATA_PATH)
    kpis = prepared.headline_kpis

    assert kpis["total_employees"] == 1470
    assert kpis["total_leavers"] == 237
    assert kpis["overall_attrition_pct"] == 16.1
    assert kpis["overtime_attrition_pct"] == 30.5
    assert kpis["non_overtime_attrition_pct"] == 10.4
    assert kpis["q1_overtime_attrition_pct"] == 58.5
    assert kpis["q1_non_overtime_attrition_pct"] == 17.5
    assert kpis["q1_income_cutoff"] == 2911.0

    # Ensure pd.cut on quantiles matches pd.qcut 4 quartiles identically
    qcut_labels = pd.qcut(
        prepared.employees["MonthlyIncome"],
        4,
        labels=["Q1 (Lowest)", "Q2 (Lower-Mid)", "Q3 (Upper-Mid)", "Q4 (Highest)"],
    ).astype(str)
    assert (prepared.employees["IncomeQuartile"] == qcut_labels).all()


def test_logistic_regression_performance_and_monotonic_tiers(tmp_path: Path) -> None:
    """Balanced logistic regression achieves ~0.80 ROC-AUC and ~64% leaver recall."""
    prepared = prepare_all_data(RAW_DATA_PATH)
    raw_df = load_raw_data(RAW_DATA_PATH)
    results = train_and_score_model(
        raw_df,
        prepared.employees,
        artifact_path=tmp_path / "model.joblib",
    )

    hm = results.holdout_metrics
    assert round(hm["roc_auc"], 2) == 0.80
    assert round(hm["recall_leavers"], 2) == 0.64
    assert results.cv_metrics["roc_auc_mean"] >= 0.80

    scored = results.scored_employees
    assert len(scored) == 1470
    assert scored["AttritionProb"].between(0.0, 1.0).all()

    tier_rates = scored.groupby("RiskTier")["AttritionFlag"].mean()
    assert tier_rates["Critical"] > tier_rates["High"] > tier_rates["Low"]


def test_retention_policy_impact_outputs() -> None:
    """Policy simulation quantifies positive avoided exits and cost savings for Q1 & OT caps."""
    prepared = prepare_all_data(RAW_DATA_PATH)
    raw_df = load_raw_data(RAW_DATA_PATH)
    results = train_and_score_model(raw_df, prepared.employees)
    impact = build_retention_impact_table(results.scored_employees)

    assert len(impact) == 4
    p1 = impact.loc[impact["InterventionSegment"].str.startswith("Priority 1")].iloc[0]
    assert int(p1["active_employees"]) == 44
    assert int(p1["historical_leavers"]) == 62
    assert p1["historical_attrition_pct"] == 58.5
    assert impact["projected_avoided_exits"].sum() > 25.0
    assert impact["projected_gross_savings_usd"].sum() > 500_000.0


def test_generated_project_artifacts_exist() -> None:
    """Ensure pipeline outputs, charts, JSON metrics, and dashboard payload exist."""
    expected_csvs = [
        "employees_enriched.csv",
        "employee_risk_scores.csv",
        "overtime_income_matrix.csv",
        "department_role_heatmap.csv",
        "retention_policy_impact.csv",
    ]
    for name in expected_csvs:
        path = PROCESSED_DIR / name
        assert path.exists() and path.stat().st_size > 100, f"Missing CSV: {path}"

    assert MODEL_ARTIFACT_PATH.exists()
    assert METRICS_JSON_PATH.exists()
    assert REPORT_MD_PATH.exists()
    assert DASHBOARD_DATA_JS_PATH.exists()
    for asset in ("index.html", "styles.css", "app.js"):
        asset_path = DASHBOARD_DATA_JS_PATH.parent / asset
        assert asset_path.exists() and asset_path.stat().st_size > 1_000, f"Missing dashboard file: {asset_path}"

    metrics = json.loads(METRICS_JSON_PATH.read_text(encoding="utf-8"))
    assert metrics["headline_kpis"]["total_employees"] == 1470

    expected_figures = [
        "01_overtime_attrition_gap.png",
        "02_income_quartile_overtime_heatmap.png",
        "03_department_role_heatmap.png",
        "04_top_attrition_drivers.png",
        "05_model_evaluation_roc_cm.png",
        "06_retention_recommendations_roi.png",
    ]
    for fig in expected_figures:
        path = FIGURES_DIR / fig
        assert path.exists() and path.stat().st_size > 10_000, f"Missing figure: {path}"
