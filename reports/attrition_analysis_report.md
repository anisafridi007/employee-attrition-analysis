# Employee Attrition Analysis & Retention Recommendations

## 1. Executive Summary
Analysis of **1,470 employee records** (237 leavers, **16.1%** overall attrition) across PostgreSQL and pandas reveals that attrition is heavily concentrated around **uncompensated workload strain** and **entry-tier pay compression**:

- **Overtime Multiplier (`30.5%` vs `10.4%`)**: Employees working overtime leave at **30.5%** (127/416) compared to **10.4%** (110/1,054) for non-overtime staff — nearly a **2.9x higher exit rate**, accounting for **53.6%** of all company departures while representing only **28.3%** of headcount.
- **Low-Income Overtime Burnout (`58.5%`)**: Within the lowest-paid income quartile (Q1: `MonthlyIncome <= $2,911`), employees working overtime leave at **58.5%** (62/106) vs **17.5%** for Q1 peers without overtime. Although Q1 + Overtime represents just **7.2%** of the workforce, it drives **26.2%** of all attrition across the company.
- **Predictive Risk Model (`ROC-AUC 0.80`, `64%` Recall on Leavers)**: A class-balanced `LogisticRegression` pipeline identifies **296 currently active employees** in the High/Critical risk tiers (`p >= 0.50`) for proactive retention outreach.

## 2. Key Drivers & Segmentation
| Segment | Headcount | Leavers | Attrition Rate |
|---|---:|---:|---:|
| Overall Workforce | 1,470 | 237 | 16.1% |
| OverTime = Yes | 416 | 127 | 30.5% |
| OverTime = No | 1,054 | 110 | 10.4% |
| Q1 (<= $2,911) + OverTime = Yes | 106 | 62 | 58.5% |
| Q1 (<= $2,911) + OverTime = No | 263 | 46 | 17.5% |

Additional high-attrition cohorts identified in SQL & EDA:
- **Job Roles**: Sales Representatives (**39.8%**), Laboratory Technicians (**23.9%**), and Human Resources (**23.1%**) vs Research Directors (**2.5%**) and Managers (**4.9%**).
- **Early Tenure**: Employees in their first year (`0-1 yr`) leave at **34.9%** (75/215), dropping to **8.1%** for `11+ yrs`.
- **Business Travel & Work-Life Balance**: Frequent travelers leave at **24.9%** vs **8.0%** for non-travelers; employees reporting Work-Life Balance = 1 leave at **31.2%**.

## 3. Predictive Modeling Results (`scikit-learn`)
- **Architecture**: `ColumnTransformer` (`StandardScaler` for numeric features + `OneHotEncoder` for categorical features) -> `LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)`.
- **Holdout Evaluation (20% Stratified Split, n = 294, 47 leavers)**:
  - **ROC-AUC**: `0.8032` (**0.80**)
  - **Recall (Leavers)**: `63.8%` (**64%**, catching 30 of 47 actual leavers)
  - **Precision (Leavers)**: `34.9%`
  - **Specificity (Retained)**: `77.3%`
  - **Confusion Matrix**: `TN=191, FP=56, FN=17, TP=30`
- **5-Fold Stratified Cross-Validation**: Mean ROC-AUC = `0.8243` (+/- `0.0231`), Mean Recall = `71.3%`.

## 4. Retention Recommendations & Projected Impact
1. **Enforce Overtime Caps & Rebalance Workloads**
   - Cap consecutive overtime months and trigger mandatory manager workload reviews whenever overtime exceeds threshold hours — prioritizing the **44 active Q1 + Overtime employees** and early-tenure (`0-3 yr`) teams in Sales & R&D Labs.
2. **Conduct a Targeted Pay Review for the Lowest-Paid Quartile (Q1 <= $2,911/mo)**
   - Benchmark base pay for the **261 active Q1 employees** (concentrated in Sales Representatives, Laboratory Technicians, and Research Scientists) and tie overtime eligibility to either comp-time recovery or base-band progression.
3. **Deploy Monthly Risk Watchlists via Power BI + Logistic Regression**
   - Monitor the **296 active High/Critical-risk employees** (`AttritionProb >= 0.50`) through structured stay interviews, travel load adjustments, and manager check-ins.

### Simulated Policy Impact (Conservative Benchmark: 50% of Annual Salary Replacement Cost)
- **Projected Annual Exits Avoided**: **~34.5 employees/year**
- **Estimated Gross Replacement Cost Savings**: **~$1,075,609/year**
