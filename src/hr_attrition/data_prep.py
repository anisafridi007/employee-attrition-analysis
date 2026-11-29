"""Data loading, validation, feature engineering, and summary aggregations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from hr_attrition.config import INCOME_QUARTILE_LABELS, RAW_DATA_PATH

EXPECTED_ROW_COUNT = 1470
EXPECTED_COLUMN_COUNT = 35


@dataclass(frozen=True)
class PreparedData:
    """Container for enriched employee records and analytical summary tables."""

    employees: pd.DataFrame
    income_thresholds: dict[str, float]
    headline_kpis: dict[str, float | int]
    overtime_summary: pd.DataFrame
    overtime_income_matrix: pd.DataFrame
    department_role_heatmap: pd.DataFrame


def load_raw_data(path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Load and validate the raw IBM HR Analytics employee attrition CSV."""
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {path}")

    df = pd.read_csv(path)
    if df.shape != (EXPECTED_ROW_COUNT, EXPECTED_COLUMN_COUNT):
        raise ValueError(
            f"Expected shape ({EXPECTED_ROW_COUNT}, {EXPECTED_COLUMN_COUNT}), got {df.shape}"
        )
    if df.isna().any().any():
        raise ValueError("Unexpected missing values found in raw dataset")
    if df["EmployeeNumber"].nunique() != EXPECTED_ROW_COUNT:
        raise ValueError("EmployeeNumber must uniquely identify every record")
    return df


def enrich_employee_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    """Engineer analytical segments aligned with the PostgreSQL v_employees_enriched view."""
    enriched = df.copy()

    enriched["AttritionFlag"] = (enriched["Attrition"] == "Yes").astype(int)
    enriched["OverTimeFlag"] = (enriched["OverTime"] == "Yes").astype(int)

    q25 = float(enriched["MonthlyIncome"].quantile(0.25))
    q50 = float(enriched["MonthlyIncome"].quantile(0.50))
    q75 = float(enriched["MonthlyIncome"].quantile(0.75))

    enriched["IncomeQuartile"] = pd.cut(
        enriched["MonthlyIncome"],
        bins=[-np.inf, q25, q50, q75, np.inf],
        labels=INCOME_QUARTILE_LABELS,
    ).astype(str)

    quartile_map = {label: idx + 1 for idx, label in enumerate(INCOME_QUARTILE_LABELS)}
    enriched["IncomeQuartileNum"] = enriched["IncomeQuartile"].map(quartile_map)

    enriched["AgeBand"] = pd.cut(
        enriched["Age"],
        bins=[0, 25, 35, 45, 100],
        labels=["18-25", "26-35", "36-45", "46-60"],
    ).astype(str)

    enriched["TenureBand"] = pd.cut(
        enriched["YearsAtCompany"],
        bins=[-1, 1, 3, 5, 10, 100],
        labels=["0-1 yr", "2-3 yrs", "4-5 yrs", "6-10 yrs", "11+ yrs"],
    ).astype(str)

    enriched["AvgSatisfactionScore"] = (
        enriched[
            [
                "JobSatisfaction",
                "EnvironmentSatisfaction",
                "RelationshipSatisfaction",
                "WorkLifeBalance",
            ]
        ]
        .mean(axis=1)
        .round(2)
    )
    enriched["AnnualIncome"] = enriched["MonthlyIncome"] * 12

    thresholds = {"q25": q25, "q50": q50, "q75": q75}
    return enriched, thresholds


def build_summary_tables(df: pd.DataFrame, thresholds: dict[str, float]) -> PreparedData:
    """Compute core KPIs, overtime drivers, quartile x overtime matrix, and dept/role heatmap."""
    total_employees = int(len(df))
    total_leavers = int(df["AttritionFlag"].sum())
    active_employees = total_employees - total_leavers

    overtime_summary = (
        df.groupby("OverTime", as_index=False)
        .agg(
            total_employees=("EmployeeNumber", "count"),
            leavers=("AttritionFlag", "sum"),
            attrition_rate=("AttritionFlag", "mean"),
            avg_monthly_income=("MonthlyIncome", "mean"),
        )
        .sort_values("OverTime", ascending=False)
        .reset_index(drop=True)
    )
    overtime_summary["retained"] = (
        overtime_summary["total_employees"] - overtime_summary["leavers"]
    )
    overtime_summary["attrition_rate_pct"] = (
        overtime_summary["attrition_rate"] * 100
    ).round(1)
    overtime_summary["share_of_leavers_pct"] = (
        overtime_summary["leavers"] / total_leavers * 100
    ).round(1)
    overtime_summary["avg_monthly_income"] = overtime_summary["avg_monthly_income"].round(0)

    overtime_income_matrix = (
        df.groupby(["IncomeQuartile", "IncomeQuartileNum", "OverTime"], as_index=False)
        .agg(
            total_employees=("EmployeeNumber", "count"),
            leavers=("AttritionFlag", "sum"),
            attrition_rate=("AttritionFlag", "mean"),
            avg_monthly_income=("MonthlyIncome", "mean"),
        )
        .sort_values(["IncomeQuartileNum", "OverTime"])
        .reset_index(drop=True)
    )
    overtime_income_matrix["retained"] = (
        overtime_income_matrix["total_employees"] - overtime_income_matrix["leavers"]
    )
    overtime_income_matrix["attrition_rate_pct"] = (
        overtime_income_matrix["attrition_rate"] * 100
    ).round(1)
    overtime_income_matrix["share_of_company_attrition_pct"] = (
        overtime_income_matrix["leavers"] / total_leavers * 100
    ).round(1)
    overtime_income_matrix["avg_monthly_income"] = (
        overtime_income_matrix["avg_monthly_income"].round(0)
    )

    department_role_heatmap = (
        df.groupby(["Department", "JobRole"], as_index=False)
        .agg(
            total_employees=("EmployeeNumber", "count"),
            leavers=("AttritionFlag", "sum"),
            attrition_rate=("AttritionFlag", "mean"),
            overtime_share=("OverTimeFlag", "mean"),
            avg_monthly_income=("MonthlyIncome", "mean"),
            avg_tenure_years=("YearsAtCompany", "mean"),
        )
        .sort_values(["attrition_rate", "total_employees"], ascending=[False, False])
        .reset_index(drop=True)
    )
    department_role_heatmap["attrition_rate_pct"] = (
        department_role_heatmap["attrition_rate"] * 100
    ).round(1)
    department_role_heatmap["overtime_share_pct"] = (
        department_role_heatmap["overtime_share"] * 100
    ).round(1)
    department_role_heatmap["avg_monthly_income"] = (
        department_role_heatmap["avg_monthly_income"].round(0)
    )
    department_role_heatmap["avg_tenure_years"] = (
        department_role_heatmap["avg_tenure_years"].round(1)
    )

    ot_yes_rate = float(
        overtime_summary.loc[overtime_summary["OverTime"] == "Yes", "attrition_rate_pct"].iloc[0]
    )
    ot_no_rate = float(
        overtime_summary.loc[overtime_summary["OverTime"] == "No", "attrition_rate_pct"].iloc[0]
    )
    q1_ot_rate = float(
        overtime_income_matrix.loc[
            (overtime_income_matrix["IncomeQuartileNum"] == 1)
            & (overtime_income_matrix["OverTime"] == "Yes"),
            "attrition_rate_pct",
        ].iloc[0]
    )
    q1_no_ot_rate = float(
        overtime_income_matrix.loc[
            (overtime_income_matrix["IncomeQuartileNum"] == 1)
            & (overtime_income_matrix["OverTime"] == "No"),
            "attrition_rate_pct",
        ].iloc[0]
    )

    headline_kpis: dict[str, float | int] = {
        "total_employees": total_employees,
        "total_leavers": total_leavers,
        "active_employees": active_employees,
        "overall_attrition_pct": round(total_leavers / total_employees * 100, 1),
        "overtime_attrition_pct": ot_yes_rate,
        "non_overtime_attrition_pct": ot_no_rate,
        "q1_overtime_attrition_pct": q1_ot_rate,
        "q1_non_overtime_attrition_pct": q1_no_ot_rate,
        "q1_income_cutoff": round(thresholds["q25"], 0),
        "avg_monthly_income": round(float(df["MonthlyIncome"].mean()), 0),
        "avg_age": round(float(df["Age"].mean()), 1),
        "avg_tenure_years": round(float(df["YearsAtCompany"].mean()), 1),
        "workforce_overtime_pct": round(float(df["OverTimeFlag"].mean()) * 100, 1),
    }

    return PreparedData(
        employees=df,
        income_thresholds=thresholds,
        headline_kpis=headline_kpis,
        overtime_summary=overtime_summary,
        overtime_income_matrix=overtime_income_matrix,
        department_role_heatmap=department_role_heatmap,
    )


def prepare_all_data(path: Path = RAW_DATA_PATH) -> PreparedData:
    """Load, validate, enrich, and aggregate all HR attrition tables."""
    raw = load_raw_data(path)
    enriched, thresholds = enrich_employee_data(raw)
    return build_summary_tables(enriched, thresholds)
