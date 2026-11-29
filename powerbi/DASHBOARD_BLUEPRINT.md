# 5-Page Power BI Dashboard Blueprint

This document specifies the data model, DAX measures (`powerbi/dax/measures.dax`), Power Query M scripts (`powerbi/powerquery/load_data.pq`), theme (`powerbi/theme/attrition_theme.json`), and layout for the **5-page Employee Attrition & Retention Power BI Dashboard**.

> **Live Interactive Preview:** Because `.pbix` is a proprietary binary compiled by Power BI Desktop, this repository also includes a self-contained **5-page interactive web dashboard** ([`dashboard/index.html`](../dashboard/index.html)) implementing the exact same pages, KPIs, slicers, heatmaps, ML watchlist, and retention policy simulator backed by the real 1,470 employee records.

---

## Data Model & Connectivity

Connect Power BI Desktop either to:
1. **PostgreSQL Views**: `v_employees_enriched`, `v_overtime_income_matrix`, `v_department_role_heatmap` (via `sql/01_schema.sql` + `scripts/load_to_postgres.py`), **or**
2. **Processed CSVs**: `data/processed/employees_enriched.csv` and `data/processed/retention_policy_impact.csv`.

```text
  employees_enriched (1,470 rows; grain: EmployeeNumber)
      ├── Attributes: Department, JobRole, OverTime, IncomeQuartile, AgeBand, TenureBand, RiskTier
      ├── Metrics: MonthlyIncome, AnnualIncome, AttritionFlag, AttritionProb, AvgSatisfactionScore
      └── Measures: [Total Headcount], [Attrition Rate %], [Overtime Attrition Rate %], [Q1 Overtime Attrition Rate %]

  retention_policy_impact (4 intervention cohorts)
      └── Measures: [Projected Avoided Exits], [Projected Replacement Savings ($)]
```

### Global Slicers (Synced Across Pages 1–4)
- **Department** (Dropdown / Tile Slicer: Sales, Research & Development, Human Resources)
- **JobRole** (Dropdown Multi-Select)
- **OverTime** (Tile Slicer: All / Yes / No)
- **IncomeQuartile** (Tile Slicer: Q1 Lowest through Q4 Highest)
- **Attrition Status** (Toggle: All Staff / Leavers Only / Active Staff Only)

---

## Page-by-Page Design Specification

### Page 1 — Executive Overview
**Objective:** Immediate snapshot of workforce size, attrition baseline, and structural risk concentration.
- **Top KPI Row (5 Cards):**
  1. `Total Headcount` (**1,470**)
  2. `Total Leavers` (**237**)
  3. `Attrition Rate %` (**16.1%**)
  4. `Active High/Critical Risk Staff` (**296**)
  5. `At-Risk Active Payroll Exposure ($)`
- **Visuals:**
  - *Clustered Bar Chart*: Attrition Rate % by `Department` (Sales 20.6%, HR 19.0%, R&D 13.8%)
  - *Column Chart*: Attrition Rate % by `TenureBand` (highlights 34.9% first-year cliff)
  - *Column Chart*: Attrition Rate % by `AgeBand` (18–25 at 35.8% down to 46–60 at 12.5%)
  - *Donut / Stacked Bar*: Active vs Leavers split by `BusinessTravel`

### Page 2 — Overtime & Compensation Drivers
**Objective:** Diagnose the **30.5% vs 10.4%** overtime gap and the **58.5% Q1 + Overtime** burnout hotspot.
- **Top KPI Row (4 Cards):**
  1. `Overtime Attrition Rate %` (**30.5%**)
  2. `Non-Overtime Attrition Rate %` (**10.4%**)
  3. `Overtime Risk Multiplier` (**2.9x**)
  4. `Q1 Overtime Attrition Rate %` (**58.5%**)
- **Visuals:**
  - *Matrix Heatmap*: `IncomeQuartile` (rows) × `OverTime` (columns) displaying `[Attrition Rate %]` and `[Total Leavers]` with conditional background formatting (`[Heatmap Cell Background Color]`): highlights Q1 + Overtime at **58.5% (62/106)** vs Q1 No-OT at **17.5% (46/263)**.
  - *Clustered Bar Chart*: Attrition Rate % vs Share of All Leavers % by `OverTime`
  - *Scatter / Bar Chart*: Average `MonthlyIncome` by `IncomeQuartile` & `Attrition` status

### Page 3 — Department & Role Heatmaps
**Objective:** Pinpoint exact operational teams, roles, and satisfaction combinations driving exits.
- **Visuals:**
  - *Matrix Heatmap 1*: `JobRole` × `OverTime` showing Attrition Rate % (Sales Rep + OT **66.7%**, Lab Tech + OT **50.0%**, Research Scientist + OT **34.0%**).
  - *Matrix Heatmap 2*: `JobSatisfaction` (1–4) × `WorkLifeBalance` (1–4) showing Attrition Rate % and headcount per cell.
  - *Horizontal Ranked Bar*: `JobRole` sorted by `[Attrition Rate %]` with `[Overtime Share %]` tooltip.
  - *Matrix / Table*: `BusinessTravel` × `MaritalStatus` attrition breakdown.

### Page 4 — Predictive Risk & Watchlist (Logistic Regression)
**Objective:** Operationalize the scikit-learn logistic regression model (`ROC-AUC 0.80`, `64%` recall on leavers).
- **Top Model Cards:** Holdout ROC-AUC (`0.80`), Leaver Recall (`64%`), 5-Fold CV AUC (`0.82`), Active Critical/High Watchlist (`296`).
- **Visuals:**
  - *Bar Chart*: Observed Attrition Rate % by `RiskTier` (`Low 3.9%` → `Medium 15.2%` → `High 17.0%` → `Critical 51.7%`).
  - *Tornado / Diverging Bar Chart*: Top Logistic Regression Feature Odds Ratios (`Sales Rep`, `OverTime=Yes`, `Lab Tech`, `Travel_Frequently` vs `Research Director`, `Non-Travel`, `OverTime=No`).
  - *Actionable Watchlist Table (Filtered `Attrition = "No"`)*: `EmployeeNumber`, `Department`, `JobRole`, `IncomeQuartile`, `MonthlyIncome`, `OverTime`, `YearsAtCompany`, `AttritionProb`, `RiskTier` (with `[Risk Tier Badge Color]` conditional pill formatting).

### Page 5 — Retention Recommendations & ROI Simulator
**Objective:** Quantify headcount protection and replacement cost savings from Overtime Caps and Q1 Pay Reviews.
- **Top Cards:** Q1+OT Active Priority Cohort (**44**), Total Q1 Active Staff (**261**), Projected Avoided Exits (**~34.5/yr**), Projected Replacement Savings (**~$1.08M/yr**).
- **Visuals:**
  - *Interactive What-If Sliders*: Overtime Reduction Effectiveness % and Replacement Cost % of Annual Salary.
  - *Clustered Bar Chart*: Baseline Expected Exits vs Projected Avoided Exits by `InterventionSegment`.
  - *Summary Action Matrix*: Priority cohort, active headcount, active High/Critical count, recommended policy action, and gross replacement savings.
