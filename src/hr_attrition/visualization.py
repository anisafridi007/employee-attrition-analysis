"""Publication-grade Matplotlib visualizations for HR attrition analysis & ML evaluation."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from hr_attrition.config import FIGURES_DIR
from hr_attrition.data_prep import PreparedData
from hr_attrition.modeling import ModelResults

NAVY = "#1E3A5F"
SLATE = "#64748B"
TEAL = "#0D9488"
AMBER = "#D97706"
CRIMSON = "#DC2626"
LIGHT_BG = "#F8FAFC"
GRID_COLOR = "#E2E8F0"


def _apply_style() -> None:
    """Apply consistent clean styling across all Matplotlib figures."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "font.family": "sans-serif",
            "text.parse_math": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def plot_overtime_attrition_gap(prepared: PreparedData, out_dir: Path) -> Path:
    """Chart 1: Overtime workers leave at 30.5% vs 10.4% (nearly 3x risk)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.2))
    ot_df = prepared.overtime_summary.sort_values("OverTime")  # No, Yes

    labels = ["No Overtime\n(n = 1,054)", "Works Overtime\n(n = 416)"]
    rates = ot_df["attrition_rate_pct"].tolist()
    leavers = ot_df["leavers"].tolist()
    totals = ot_df["total_employees"].tolist()
    colors = [NAVY, CRIMSON]

    bars = ax1.bar(labels, rates, color=colors, width=0.52, edgecolor="none", zorder=3)
    ax1.axhline(
        prepared.headline_kpis["overall_attrition_pct"],
        color=SLATE,
        linestyle="--",
        linewidth=1.2,
        zorder=2,
        label=f"Company Baseline ({prepared.headline_kpis['overall_attrition_pct']}%)",
    )
    ax1.set_ylim(0, 38)
    ax1.set_ylabel("Attrition Rate (%)")
    ax1.set_title("Attrition Rate by Overtime Status")
    ax1.grid(axis="y", color=GRID_COLOR, linestyle="-", linewidth=0.7, zorder=0)
    ax1.legend(frameon=False, loc="upper left", fontsize=9.5)

    for bar, rate, l_cnt, t_cnt in zip(bars, rates, leavers, totals):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.9,
            f"{rate:.1f}%\n({l_cnt}/{t_cnt})",
            ha="center",
            va="bottom",
            fontsize=10.5,
            fontweight="bold",
            color="#0F172A",
        )

    ax1.annotate(
        "2.9x Higher\nAttrition Risk",
        xy=(0.95, 30.2),
        xytext=(0.45, 25.0),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.6),
        fontsize=10,
        fontweight="bold",
        color=CRIMSON,
        ha="center",
    )

    # Right panel: Workforce share vs share of total attrition
    workforce_share = [
        round(t / prepared.headline_kpis["total_employees"] * 100, 1) for t in totals
    ]
    leaver_share = ot_df["share_of_leavers_pct"].tolist()

    x = np.arange(2)
    w = 0.34
    b1 = ax2.bar(x - w / 2, workforce_share, width=w, color=SLATE, label="% of Total Workforce", zorder=3)
    b2 = ax2.bar(x + w / 2, leaver_share, width=w, color=AMBER, label="% of Total Leavers (237)", zorder=3)

    ax2.set_xticks(x)
    ax2.set_xticklabels(["No Overtime", "Works Overtime"])
    ax2.set_ylim(0, 85)
    ax2.set_ylabel("Share (%)")
    ax2.set_title("Disproportionate Contribution to Company Leavers")
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="-", linewidth=0.7, zorder=0)
    ax2.legend(frameon=False, loc="upper right", fontsize=9.5)

    for b in list(b1) + list(b2):
        ax2.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 1.4,
            f"{b.get_height():.1f}%",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )

    fig.suptitle(
        "Overtime Is the #1 Operational Driver of Employee Attrition (n = 1,470)",
        fontsize=14.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = out_dir / "01_overtime_attrition_gap.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_income_quartile_overtime_heatmap(prepared: PreparedData, out_dir: Path) -> Path:
    """Chart 2: Income Quartile x Overtime heatmap showing the 58.5% Q1 + Overtime hotspot."""
    mat = prepared.overtime_income_matrix.copy()
    pivot_rate = mat.pivot(index="IncomeQuartile", columns="OverTime", values="attrition_rate_pct")
    pivot_cnt = mat.pivot(index="IncomeQuartile", columns="OverTime", values="total_employees")
    pivot_leav = mat.pivot(index="IncomeQuartile", columns="OverTime", values="leavers")

    order = ["Q1 (Lowest)", "Q2 (Lower-Mid)", "Q3 (Upper-Mid)", "Q4 (Highest)"]
    pivot_rate = pivot_rate.loc[order, ["No", "Yes"]]
    pivot_cnt = pivot_cnt.loc[order, ["No", "Yes"]]
    pivot_leav = pivot_leav.loc[order, ["No", "Yes"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), gridspec_kw={"width_ratios": [1.05, 1.15]})

    im = ax1.imshow(pivot_rate.values, cmap="YlOrRd", aspect="auto", vmin=5, vmax=62)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["OverTime: No", "OverTime: Yes"], fontweight="bold")
    ax1.set_yticks(range(len(order)))
    ax1.set_yticklabels(
        [
            "Q1 (≤ $2,911/mo)",
            "Q2 ($2,926–$4,908)",
            "Q3 ($4,930–$8,376)",
            "Q4 (≥ $8,380/mo)",
        ]
    )
    ax1.set_title("Attrition Heatmap: Income Quartile × Overtime")

    for i in range(len(order)):
        for j in range(2):
            val = pivot_rate.iloc[i, j]
            leav = int(pivot_leav.iloc[i, j])
            cnt = int(pivot_cnt.iloc[i, j])
            txt_color = "white" if val >= 35 else "#0F172A"
            ax1.text(
                j,
                i,
                f"{val:.1f}%\n({leav}/{cnt})",
                ha="center",
                va="center",
                color=txt_color,
                fontsize=10.5,
                fontweight="bold",
            )

    cbar = fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)
    cbar.set_label("Attrition Rate (%)", fontsize=9.5)

    # Right panel: Overtime penalty across quartiles
    y_pos = np.arange(len(order))[::-1]
    no_vals = pivot_rate["No"].values
    yes_vals = pivot_rate["Yes"].values

    for idx, y in enumerate(y_pos):
        ax2.plot([no_vals[idx], yes_vals[idx]], [y, y], color="#94A3B8", linewidth=2.5, zorder=2)
        diff = yes_vals[idx] - no_vals[idx]
        mid = (no_vals[idx] + yes_vals[idx]) / 2
        ax2.text(
            mid,
            y + 0.14,
            f"+{diff:.1f} pp",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color=CRIMSON if idx == 0 else "#334155",
        )

    ax2.scatter(no_vals, y_pos, color=NAVY, s=110, zorder=3, label="OverTime = No")
    ax2.scatter(yes_vals, y_pos, color=CRIMSON, s=110, zorder=3, label="OverTime = Yes")

    for idx, y in enumerate(y_pos):
        ax2.text(no_vals[idx] - 1.5, y, f"{no_vals[idx]:.1f}%", ha="right", va="center", fontsize=9.5, color=NAVY, fontweight="bold")
        ax2.text(yes_vals[idx] + 1.5, y, f"{yes_vals[idx]:.1f}%", ha="left", va="center", fontsize=9.5, color=CRIMSON, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(["Q1 (Lowest)", "Q2 (Lower-Mid)", "Q3 (Upper-Mid)", "Q4 (Highest)"])
    ax2.set_ylim(-0.45, 3.65)
    ax2.set_xlim(0, 69)
    ax2.set_xlabel("Attrition Rate (%)")
    ax2.set_title("Overtime Penalty by Income Quartile")
    ax2.grid(axis="x", color=GRID_COLOR, linewidth=0.7, zorder=0)
    ax2.legend(frameon=False, loc="lower right", fontsize=9.5)

    fig.suptitle(
        "Low-Income Employees on Overtime Leave at 58.5% (26.2% of All Company Attrition)",
        fontsize=14,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = out_dir / "02_income_quartile_overtime_heatmap.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_department_role_heatmap(prepared: PreparedData, out_dir: Path) -> Path:
    """Chart 3: Unique JobRole attrition ranking + JobRole x Overtime heatmap."""
    df = prepared.employees
    role_df = (
        df.groupby("JobRole", as_index=False)
        .agg(
            total_employees=("EmployeeNumber", "count"),
            leavers=("AttritionFlag", "sum"),
            attrition_rate=("AttritionFlag", "mean"),
        )
        .assign(attrition_rate_pct=lambda d: (d["attrition_rate"] * 100).round(1))
        .sort_values("attrition_rate_pct", ascending=True)
        .reset_index(drop=True)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.8), gridspec_kw={"width_ratios": [1.05, 1.15]})

    colors = [
        CRIMSON if r >= 23 else (AMBER if r >= 15 else TEAL)
        for r in role_df["attrition_rate_pct"]
    ]
    bars = ax1.barh(role_df["JobRole"], role_df["attrition_rate_pct"], color=colors, height=0.62, zorder=3)
    ax1.axvline(prepared.headline_kpis["overall_attrition_pct"], color=SLATE, linestyle="--", linewidth=1.1, zorder=2)
    ax1.set_xlim(0, 48)
    ax1.set_xlabel("Attrition Rate (%)")
    ax1.set_title("Attrition Rate by Job Role")
    ax1.grid(axis="x", color=GRID_COLOR, linewidth=0.7, zorder=0)

    for bar, (_, row) in zip(bars, role_df.iterrows()):
        ax1.text(
            bar.get_width() + 0.7,
            bar.get_y() + bar.get_height() / 2,
            f"{row['attrition_rate_pct']:.1f}% ({int(row['leavers'])}/{int(row['total_employees'])})",
            va="center",
            fontsize=8.8,
            fontweight="bold",
            color="#1E293B",
        )

    # Right panel: JobRole x OverTime attrition heatmap
    heat = (
        df.groupby(["JobRole", "OverTime"], as_index=False)["AttritionFlag"]
        .mean()
        .pivot(index="JobRole", columns="OverTime", values="AttritionFlag")
        .mul(100)
        .round(1)
    )
    ordered_roles = role_df["JobRole"].tolist()[::-1]
    heat = heat.loc[ordered_roles, ["No", "Yes"]]

    im = ax2.imshow(heat.values, cmap="YlOrRd", aspect="auto", vmin=0, vmax=68)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["OverTime: No", "OverTime: Yes"], fontweight="bold")
    ax2.set_yticks(range(len(ordered_roles)))
    ax2.set_yticklabels(ordered_roles)
    ax2.set_title("Job Role × Overtime Attrition Heatmap (%)")

    for i in range(len(ordered_roles)):
        for j in range(2):
            val = heat.iloc[i, j]
            ax2.text(
                j,
                i,
                f"{val:.1f}%",
                ha="center",
                va="center",
                color="white" if val >= 36 else "#0F172A",
                fontsize=9.5,
                fontweight="bold",
            )

    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Attrition Rate (%)", fontsize=9.5)

    fig.suptitle(
        "Attrition Concentrates in Sales Representatives (39.8%) & Lab Technicians (23.9%)",
        fontsize=14,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = out_dir / "03_department_role_heatmap.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_top_attrition_drivers(
    prepared: PreparedData, model_results: ModelResults, out_dir: Path
) -> Path:
    """Chart 4: Key structural drivers (Tenure, Travel) and top Logistic Regression odds ratios."""
    df = prepared.employees
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.0, 1.25]})

    # Left: Tenure Band & Business Travel attrition
    tenure_order = ["0-1 yr", "2-3 yrs", "4-5 yrs", "6-10 yrs", "11+ yrs"]
    ten = (
        df.groupby("TenureBand", as_index=False)["AttritionFlag"]
        .agg(["count", "sum", "mean"])
        .set_index("TenureBand")
        .loc[tenure_order]
    )
    ten_rates = (ten["mean"] * 100).round(1)
    bar_colors = [CRIMSON if r >= 30 else (AMBER if r >= 16 else NAVY) for r in ten_rates]
    bars = ax1.bar(tenure_order, ten_rates.values, color=bar_colors, width=0.56, zorder=3)
    ax1.set_ylim(0, 42)
    ax1.set_ylabel("Attrition Rate (%)")
    ax1.set_title("Early-Tenure Cliff: Years at Company")
    ax1.grid(axis="y", color=GRID_COLOR, linewidth=0.7, zorder=0)
    for bar, rate, cnt in zip(bars, ten_rates.values, ten["count"].values):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.9,
            f"{rate:.1f}%\n(n={int(cnt)})",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
        )

    # Right: Top 12 Logistic Regression feature odds ratios (excluding duplicate binary mirrors)
    odds = model_results.feature_odds.copy()
    odds["log_or"] = np.log(odds["odds_ratio"])
    top_pos = odds[odds["coefficient"] > 0].head(6)
    top_neg = odds[odds["coefficient"] < 0].head(6)
    top_drivers = pd.concat([top_pos, top_neg]).sort_values("coefficient")

    bar_cols = [CRIMSON if c > 0 else TEAL for c in top_drivers["coefficient"]]
    ax2.barh(top_drivers["feature"], top_drivers["coefficient"], color=bar_cols, height=0.65, zorder=3)
    ax2.axvline(0, color="#334155", linewidth=1.0, zorder=4)
    ax2.set_xlabel("Standardized Log-Odds Coefficient (Balanced Logistic Regression)")
    ax2.set_title("Top Predictive Drivers of Attrition Risk")
    ax2.grid(axis="x", color=GRID_COLOR, linewidth=0.7, zorder=0)

    for idx, (_, row) in enumerate(top_drivers.iterrows()):
        offset = 0.03 if row["coefficient"] >= 0 else -0.03
        ha = "left" if row["coefficient"] >= 0 else "right"
        ax2.text(
            row["coefficient"] + offset,
            idx,
            f"OR {row['odds_ratio']:.2f}x",
            va="center",
            ha=ha,
            fontsize=8.3,
            fontweight="bold",
            color="#1E293B",
        )
    ax2.set_xlim(top_drivers["coefficient"].min() - 0.35, top_drivers["coefficient"].max() + 0.38)

    fig.suptitle(
        "Structural & Predictive Attrition Drivers Across 1,470 Employees",
        fontsize=14,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = out_dir / "04_top_attrition_drivers.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_model_evaluation(model_results: ModelResults, out_dir: Path) -> Path:
    """Chart 5: ROC Curve (AUC 0.80), Confusion Matrix (64% recall), and Risk Tier Validation."""
    hm = model_results.holdout_metrics
    cm = hm["confusion_matrix"]
    fpr = model_results.roc_curve_points["fpr"]
    tpr = model_results.roc_curve_points["tpr"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15, 4.8))

    # Panel 1: ROC Curve
    ax1.plot(fpr, tpr, color=NAVY, linewidth=2.4, label=f"Logistic Regression (AUC = {hm['roc_auc']:.2f})")
    ax1.plot([0, 1], [0, 1], color=SLATE, linestyle="--", linewidth=1.1, label="Random Baseline (AUC = 0.50)")
    ax1.fill_between(fpr, tpr, alpha=0.12, color=NAVY)
    ax1.set_xlabel("False Positive Rate")
    ax1.set_ylabel("True Positive Rate (Recall)")
    ax1.set_title("Holdout ROC Curve (20% Test Split)")
    ax1.grid(color=GRID_COLOR, linewidth=0.7)
    ax1.legend(frameon=False, loc="lower right", fontsize=9)

    # Panel 2: Confusion Matrix
    cm_arr = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    ax2.imshow(cm_arr, cmap="Blues", aspect="auto")
    ax2.set_xticks([0, 1])
    ax2.set_yticks([0, 1])
    ax2.set_xticklabels(["Pred: Stay", "Pred: Leave"])
    ax2.set_yticklabels(["Actual: Stay", "Actual: Leave"])
    ax2.set_title(f"Confusion Matrix (Recall = {hm['recall_leavers']*100:.0f}%)")

    labels_cm = [["TN", "FP"], ["FN", "TP"]]
    for i in range(2):
        for j in range(2):
            val = cm_arr[i, j]
            ax2.text(
                j,
                i,
                f"{labels_cm[i][j]}\n{val}",
                ha="center",
                va="center",
                fontsize=12,
                fontweight="bold",
                color="white" if val > 100 else "#0F172A",
            )

    # Panel 3: Observed Attrition by Predicted Out-of-Fold Risk Tier
    tier_order = ["Low", "Medium", "High", "Critical"]
    scored = model_results.scored_employees
    tier_stats = (
        scored.groupby("RiskTier", as_index=False)
        .agg(count=("EmployeeNumber", "count"), rate=("AttritionFlag", "mean"))
        .set_index("RiskTier")
        .reindex(tier_order)
    )
    tier_rates = (tier_stats["rate"] * 100).round(1)
    tier_colors = [TEAL, "#3B82F6", AMBER, CRIMSON]
    bars = ax3.bar(tier_order, tier_rates.values, color=tier_colors, width=0.55, zorder=3)
    ax3.set_ylim(0, max(tier_rates.values) + 12)
    ax3.set_ylabel("Observed Attrition Rate (%)")
    ax3.set_title("Observed Attrition by ML Risk Tier")
    ax3.grid(axis="y", color=GRID_COLOR, linewidth=0.7, zorder=0)

    for bar, rate, cnt in zip(bars, tier_rates.values, tier_stats["count"].values):
        ax3.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.9,
            f"{rate:.1f}%\n(n={int(cnt)})",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    fig.suptitle(
        "Class-Balanced Logistic Regression Evaluation (Holdout ROC-AUC 0.80, 64% Recall on Leavers)",
        fontsize=13.8,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = out_dir / "05_model_evaluation_roc_cm.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_retention_recommendations(retention_df: pd.DataFrame, out_dir: Path) -> Path:
    """Chart 6: Target active cohorts, attrition rates, and projected exits avoided."""
    df = retention_df.copy()
    short_labels = [
        "Q1 + Overtime\n(OT Cap + Pay Review)",
        "Q2–Q4 + Overtime\n(OT Cap / Balance)",
        "Q1 No Overtime\n(Pay Review)",
        "Q2–Q4 No Overtime\n(Baseline)",
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2))

    # Left panel: Historical attrition vs active headcount exposure
    colors = [CRIMSON, AMBER, "#3B82F6", TEAL]
    bars = ax1.bar(short_labels, df["historical_attrition_pct"], color=colors, width=0.56, zorder=3)
    ax1.set_ylim(0, 68)
    ax1.set_ylabel("Historical Attrition Rate (%)")
    ax1.set_title("Intervention Segment Attrition & Active Headcount")
    ax1.grid(axis="y", color=GRID_COLOR, linewidth=0.7, zorder=0)
    ax1.tick_params(axis="x", labelsize=8.5)

    for bar, (_, row) in zip(bars, df.iterrows()):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['historical_attrition_pct']:.1f}%\n({int(row['active_employees'])} active)",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
        )

    # Right panel: Projected avoidable active exits & replacement savings
    actionable = df[df["projected_avoided_exits"] > 0]
    act_labels = [
        "Q1 + Overtime\n(Pay Review + OT Cap)",
        "Q2–Q4 + Overtime\n(OT Cap)",
        "Q1 No Overtime\n(Pay Review)",
    ]
    bars2 = ax2.bar(act_labels, actionable["projected_avoided_exits"], color=[CRIMSON, AMBER, "#3B82F6"], width=0.52, zorder=3)
    ax2.set_ylim(0, actionable["projected_avoided_exits"].max() + 5)
    ax2.set_ylabel("Projected Annual Exits Avoided (Headcount)")
    ax2.set_title("Projected Annual Exits Avoided & Savings")
    ax2.grid(axis="y", color=GRID_COLOR, linewidth=0.7, zorder=0)
    ax2.tick_params(axis="x", labelsize=8.8)

    for bar, (_, row) in zip(bars2, actionable.iterrows()):
        savings_k = row["projected_gross_savings_usd"] / 1000.0
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{row['projected_avoided_exits']:.1f} exits\n(${savings_k:,.0f}k saved)",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    total_avoided = actionable["projected_avoided_exits"].sum()
    total_savings = actionable["projected_gross_savings_usd"].sum() / 1000.0
    fig.suptitle(
        f"Retention Policy Simulation: {total_avoided:.1f} Avoidable Annual Exits (~${total_savings:,.0f}k Replacement Savings)",
        fontsize=13.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = out_dir / "06_retention_recommendations_roi.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def generate_all_figures(
    prepared: PreparedData,
    model_results: ModelResults,
    retention_df: pd.DataFrame,
    out_dir: Path = FIGURES_DIR,
) -> list[Path]:
    """Generate and save all 6 analytical & model evaluation Matplotlib figures."""
    _apply_style()
    out_dir.mkdir(parents=True, exist_ok=True)
    return [
        plot_overtime_attrition_gap(prepared, out_dir),
        plot_income_quartile_overtime_heatmap(prepared, out_dir),
        plot_department_role_heatmap(prepared, out_dir),
        plot_top_attrition_drivers(prepared, model_results, out_dir),
        plot_model_evaluation(model_results, out_dir),
        plot_retention_recommendations(retention_df, out_dir),
    ]
