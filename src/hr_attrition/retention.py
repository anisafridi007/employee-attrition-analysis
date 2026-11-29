"""Retention policy simulation and ROI analysis for Overtime Caps and Q1 Pay Review."""

from __future__ import annotations

import pandas as pd

from hr_attrition.config import REPLACEMENT_COST_ANNUAL_MULTIPLIER


def _assign_intervention_segment(row: pd.Series) -> str:
    """Assign actionable retention intervention segment based on pay quartile & overtime."""
    is_q1 = row["IncomeQuartileNum"] == 1
    is_ot = row["OverTime"] == "Yes"
    if is_q1 and is_ot:
        return "Priority 1: Q1 Pay Review + Overtime Cap"
    if is_q1:
        return "Priority 2: Q1 Pay Review Only"
    if is_ot:
        return "Priority 3: Overtime Cap & Workload Rebalance"
    return "Baseline: Non-Q1 & No Overtime"


def build_retention_impact_table(scored_df: pd.DataFrame) -> pd.DataFrame:
    """Quantify workforce exposure, ML risk profile, and avoidable attrition by policy segment."""
    df = scored_df.copy()
    df["InterventionSegment"] = df.apply(_assign_intervention_segment, axis=1)

    summary = (
        df.groupby("InterventionSegment", as_index=False)
        .agg(
            total_employees=("EmployeeNumber", "count"),
            active_employees=("AttritionFlag", lambda s: int((s == 0).sum())),
            historical_leavers=("AttritionFlag", "sum"),
            historical_attrition_pct=("AttritionFlag", lambda s: round(float(s.mean()) * 100, 1)),
            active_high_or_critical=("EmployeeNumber", "count"),
            avg_monthly_income=("MonthlyIncome", lambda s: round(float(s.mean()), 0)),
        )
    )

    # Calculate active high/critical counts accurately per segment
    high_risk_counts = (
        df[(df["Attrition"] == "No") & (df["RiskTier"].isin(["High", "Critical"]))]
        .groupby("InterventionSegment")["EmployeeNumber"]
        .count()
        .to_dict()
    )
    summary["active_high_or_critical"] = (
        summary["InterventionSegment"].map(high_risk_counts).fillna(0).astype(int)
    )

    # Baseline non-overtime attrition benchmarks from observed data
    q1_no_ot_rate = float(
        df.loc[(df["IncomeQuartileNum"] == 1) & (df["OverTime"] == "No"), "AttritionFlag"].mean()
    )
    non_q1_no_ot_rate = float(
        df.loc[(df["IncomeQuartileNum"] > 1) & (df["OverTime"] == "No"), "AttritionFlag"].mean()
    )

    # Conservative expected annual attrition reduction on active staff under recommended policies:
    # - Priority 1 (Q1 + OT): Overtime cap + Q1 pay lift cuts risk from ~58.5% toward Q1 No-OT (~17.5%)
    # - Priority 2 (Q1 only): Targeted Q1 pay parity review trims excess Q1 gap (~17.5% -> ~12.5%, 5 pp lift)
    # - Priority 3 (Q2-Q4 + OT): Overtime cap brings ~21.0% OT rate toward ~8.1% Non-Q1 No-OT rate
    # We evaluate a realistic 50% policy effectiveness (conservative) and 75% (target) on active staff.
    projected_rows = []
    for _, row in summary.iterrows():
        seg = row["InterventionSegment"]
        active = int(row["active_employees"])
        avg_annual_pay = float(row["avg_monthly_income"]) * 12
        rep_cost = avg_annual_pay * REPLACEMENT_COST_ANNUAL_MULTIPLIER

        if seg.startswith("Priority 1"):
            current_rate = float(row["historical_attrition_pct"]) / 100.0
            target_rate = q1_no_ot_rate
            eff = 0.65  # Dual intervention (OT cap + Q1 pay review)
        elif seg.startswith("Priority 2"):
            current_rate = float(row["historical_attrition_pct"]) / 100.0
            target_rate = max(non_q1_no_ot_rate, current_rate - 0.05)
            eff = 0.50
        elif seg.startswith("Priority 3"):
            current_rate = float(row["historical_attrition_pct"]) / 100.0
            target_rate = non_q1_no_ot_rate
            eff = 0.55
        else:
            current_rate = float(row["historical_attrition_pct"]) / 100.0
            target_rate = current_rate
            eff = 0.0

        baseline_expected_leavers = active * current_rate
        achievable_reduction = active * max(0.0, current_rate - target_rate) * eff
        estimated_savings_usd = achievable_reduction * rep_cost

        projected_rows.append(
            {
                **row.to_dict(),
                "replacement_cost_per_exit_usd": round(rep_cost, 0),
                "baseline_expected_active_exits": round(baseline_expected_leavers, 1),
                "projected_avoided_exits": round(achievable_reduction, 1),
                "projected_gross_savings_usd": round(estimated_savings_usd, 0),
            }
        )

    order = [
        "Priority 1: Q1 Pay Review + Overtime Cap",
        "Priority 3: Overtime Cap & Workload Rebalance",
        "Priority 2: Q1 Pay Review Only",
        "Baseline: Non-Q1 & No Overtime",
    ]
    result = pd.DataFrame(projected_rows)
    result["sort_key"] = result["InterventionSegment"].map({k: i for i, k in enumerate(order)})
    return result.sort_values("sort_key").drop(columns=["sort_key"]).reset_index(drop=True)
