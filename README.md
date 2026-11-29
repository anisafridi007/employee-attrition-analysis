# Employee Attrition Analysis & Retention Recommendations

End-to-end people analytics project analyzing **1,470 employee records** using **PostgreSQL**, **Python (`pandas`, `NumPy`, `Matplotlib`, `scikit-learn`)**, and a **5-page Power BI dashboard** (complete DAX/Power Query/theme blueprint + self-contained interactive 5-page HTML preview).

---

## Key Findings

| Metric / Cohort | Headcount | Leavers | Attrition Rate | Insight |
|---|---:|---:|---:|---|
| **Overall Workforce** | 1,470 | 237 | **16.1%** | Company-wide attrition baseline |
| **Works Overtime (`OverTime = Yes`)** | 416 | 127 | **30.5%** | **2.9x higher exit rate**; drives 53.6% of all departures |
| **No Overtime (`OverTime = No`)** | 1,054 | 110 | **10.4%** | Baseline non-overtime retention rate |
| **Low-Income (Q1 <= $2,911/mo) + Overtime** | 106 | 62 | **58.5%** | **26.2% of all company attrition** from just 7.2% of staff |
| **Low-Income (Q1 <= $2,911/mo) + No Overtime** | 263 | 46 | **17.5%** | +41.0 percentage-point overtime penalty in Q1 |

Additional structural hotspots surfaced in SQL & EDA:
- **High-Turnover Roles**: Sales Representatives (**39.8%**; **66.7%** with overtime), Laboratory Technicians (**23.9%**; **50.0%** with overtime), and Human Resources (**23.1%**).
- **Early-Tenure Cliff**: Employees in year 0–1 leave at **34.9%** (75/215), falling to **8.1%** at 11+ years.
- **Work-Life & Travel Strain**: Frequent travelers leave at **24.9%** (vs **8.0%** non-travel); lowest work-life balance (`1`) leaves at **31.2%**.

---

## Predictive Model (`scikit-learn`)

- **Pipeline**: `ColumnTransformer` (`StandardScaler` on numerical features + `OneHotEncoder` on categorical features) + `LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)` to address the 16.1% minority class imbalance without synthetic leakage.
- **Holdout Evaluation (20% Stratified Test Split, `n = 294`, 47 leavers)**:
  - **ROC-AUC**: **0.80** (`0.8032`)
  - **Recall on Leavers**: **64%** (`63.8%`, catching 30 of 47 actual leavers)
  - **Specificity**: `77.3%`
- **5-Fold Stratified Cross-Validation**: Mean ROC-AUC `0.8243` (+/- `0.0231`), Mean Recall `71.3%`.
- **Active Flight-Risk Watchlist**: Out-of-fold risk probabilities identify **296 currently active employees** in `High` (`0.50–0.69`) and `Critical` (`>= 0.70`) risk tiers.

---

## Retention Recommendations & Simulated Impact

1. **Enforce Overtime Caps & Rebalance Workloads**: Cap consecutive overtime periods and trigger manager capacity reviews — prioritizing the **44 active Q1 + Overtime employees** and early-tenure Sales/Lab teams.
2. **Targeted Pay Review for the Lowest-Paid Quartile (`Q1 <= $2,911/mo`)**: Benchmark entry pay bands across **261 active Q1 employees** (Sales Representatives, Laboratory Technicians, Research Scientists) and pair overtime with compensatory time off or base-band progression.
3. **Operationalize Monthly Watchlists**: Route High/Critical ML watchlist alerts into Power BI for structured stay interviews and business-travel rebalancing.

Under conservative policy adoption assumptions (50% of annual salary replacement cost benchmark), combined interventions project **~34.5 avoided annual exits** and **~$1.08M/year in gross replacement cost savings**.

---

## Project Structure

```text
employee-attrition-analysis/
├── data/
│   ├── raw/WA_Fn-UseC_-HR-Employee-Attrition.csv   # Canonical 1,470-row IBM HR dataset
│   └── processed/                                  # Enriched tables & risk scores for Power BI/SQL
├── sql/
│   ├── 01_schema.sql                               # PostgreSQL DDL, indexes & v_employees_enriched view
│   ├── 02_exploratory_analysis.sql                 # Workforce KPIs, role/tenure/satisfaction queries
│   ├── 03_overtime_and_income_drivers.sql          # Overtime 30.5% vs 10.4% & Q1+OT 58.5% analysis
│   └── 04_retention_recommendations.sql            # Policy sizing & active high-risk watchlist query
├── src/hr_attrition/
│   ├── config.py                                   # Paths & analytical thresholds
│   ├── data_prep.py                                # Validation, quartile segmentation & aggregations
│   ├── modeling.py                                 # Balanced logistic regression pipeline & OOF scoring
│   ├── retention.py                                # Overtime cap & Q1 pay review ROI simulator
│   └── visualization.py                            # 6 Matplotlib analytical & model charts
├── scripts/
│   ├── run_pipeline.py                             # End-to-end build script
│   └── load_to_postgres.py                         # PostgreSQL loader & SQL verification script
├── powerbi/
│   ├── DASHBOARD_BLUEPRINT.md                      # 5-page Power BI specification & schema guide
│   ├── dax/measures.dax                            # KPIs, heatmap conditional colors & ROI DAX measures
│   ├── powerquery/load_data.pq                     # Power Query M scripts (PostgreSQL & CSV)
│   └── theme/attrition_theme.json                  # Custom Power BI executive theme
├── dashboard/
│   └── index.html                                  # Interactive 5-page dashboard (KPIs, slicers, heatmaps)
├── reports/
│   ├── attrition_analysis_report.md                # Executive findings & retention business case
│   ├── model_metrics.json                          # Structured holdout/CV metrics & odds ratios
│   └── figures/                                    # 6 high-DPI Matplotlib visualizations
└── tests/
    └── test_pipeline.py                            # Automated pytest verification suite
```

---

## Quickstart

### 1. Run the Python Pipeline & Tests
```powershell
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

.venv\Scripts\python.exe scripts\run_pipeline.py
.venv\Scripts\python.exe -m pytest -v
```

### 2. Run PostgreSQL Analytics (Optional Local DB)
```powershell
copy .env.example .env
docker compose up -d
.venv\Scripts\python.exe scripts\load_to_postgres.py
```
Then execute `sql/02_exploratory_analysis.sql`, `sql/03_overtime_and_income_drivers.sql`, and `sql/04_retention_recommendations.sql` in `psql` or pgAdmin.

### 3. Explore the 5-Page Dashboard
- **Interactive Browser Dashboard**: Open `dashboard/index.html` directly in any browser (offline-ready; includes all 5 pages, global slicers, interactive heatmaps, ML watchlist, and policy ROI sliders).
- **Power BI Desktop**: Import `data/processed/employees_enriched.csv` (or connect to PostgreSQL `v_employees_enriched`) using `powerbi/powerquery/load_data.pq`, apply `powerbi/theme/attrition_theme.json`, paste measures from `powerbi/dax/measures.dax`, and follow `powerbi/DASHBOARD_BLUEPRINT.md`.
