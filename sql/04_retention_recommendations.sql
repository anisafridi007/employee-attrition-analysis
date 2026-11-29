-- ============================================================================
-- 04_retention_recommendations.sql
-- Policy Sizing: (1) Overtime Caps & (2) Lowest-Paid Quartile Pay Review,
-- plus Active High-Risk Employee Watchlist Combining SQL + Logistic Regression
-- ============================================================================

-- 1. Policy Target Population Sizing (Current Active Workforce, n = 1,233)
SELECT
    CASE
        WHEN income_quartile_num = 1 AND over_time = 'Yes'
            THEN 'Priority 1: Q1 Pay + Overtime Cap'
        WHEN income_quartile_num = 1 AND over_time = 'No'
            THEN 'Priority 2: Q1 Pay Review Only'
        WHEN income_quartile_num > 1 AND over_time = 'Yes'
            THEN 'Priority 3: Overtime Cap / Workload Balance'
        ELSE 'Baseline: Non-Q1 & No Overtime'
    END AS intervention_segment,
    COUNT(*) FILTER (WHERE attrition = 'No') AS active_employees,
    COUNT(*) FILTER (WHERE attrition = 'Yes') AS historical_leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS historical_attrition_pct,
    ROUND(AVG(monthly_income) FILTER (WHERE attrition = 'No'), 0) AS active_avg_monthly_income
FROM v_employees_enriched
GROUP BY 1
ORDER BY historical_attrition_pct DESC;

-- 2. Historical Preventable Attrition Estimate Under Recommended Policies
-- Conservative Scenario:
--   - Overtime cap reduces Q1+OT attrition from 58.5% toward Q1 No-OT baseline (17.5%)
--   - Combined Q1 pay review + OT cap brings Q2-Q4 OT attrition (21.0%) toward No-OT baseline (8.1%)
WITH rates AS (
    SELECT
        COUNT(*) FILTER (WHERE over_time = 'Yes') AS total_ot_employees,
        SUM(attrition_flag) FILTER (WHERE over_time = 'Yes') AS total_ot_leavers,
        COUNT(*) FILTER (WHERE income_quartile_num = 1 AND over_time = 'Yes') AS q1_ot_employees,
        SUM(attrition_flag) FILTER (WHERE income_quartile_num = 1 AND over_time = 'Yes') AS q1_ot_leavers,
        AVG(attrition_flag) FILTER (WHERE income_quartile_num = 1 AND over_time = 'No') AS q1_no_ot_rate,
        AVG(attrition_flag) FILTER (WHERE income_quartile_num > 1 AND over_time = 'No') AS non_q1_no_ot_rate,
        COUNT(*) FILTER (WHERE income_quartile_num > 1 AND over_time = 'Yes') AS non_q1_ot_employees,
        SUM(attrition_flag) FILTER (WHERE income_quartile_num > 1 AND over_time = 'Yes') AS non_q1_ot_leavers
    FROM v_employees_enriched
)
SELECT
    q1_ot_employees,
    q1_ot_leavers,
    ROUND(q1_ot_employees * q1_no_ot_rate, 1) AS projected_q1_leavers_if_ot_capped,
    ROUND(q1_ot_leavers - (q1_ot_employees * q1_no_ot_rate), 1) AS q1_avoidable_leavers_at_q1_no_ot_rate,
    non_q1_ot_employees,
    non_q1_ot_leavers,
    ROUND(non_q1_ot_employees * non_q1_no_ot_rate, 1) AS projected_non_q1_leavers_if_ot_capped,
    ROUND(
        (q1_ot_leavers - (q1_ot_employees * q1_no_ot_rate))
        + (non_q1_ot_leavers - (non_q1_ot_employees * non_q1_no_ot_rate)),
        1
    ) AS total_avoidable_leavers_full_ot_elimination
FROM rates;

-- 3. Active High-Risk Employee Watchlist (Requires attrition_risk_scores populated)
SELECT
    employee_number,
    department,
    job_role,
    income_quartile,
    monthly_income,
    over_time,
    years_at_company,
    work_life_balance,
    job_satisfaction,
    attrition_prob,
    risk_tier,
    CASE
        WHEN income_quartile_num = 1 AND over_time = 'Yes'
            THEN 'Immediate Pay Review + Overtime Cap'
        WHEN over_time = 'Yes'
            THEN 'Overtime Cap & Workload Rebalance'
        WHEN income_quartile_num = 1
            THEN 'Lowest-Quartile Compensation Review'
        ELSE 'Manager Stay Interview & Career Check-In'
    END AS recommended_action
FROM v_employees_enriched
WHERE attrition = 'No'
  AND risk_tier IN ('Critical', 'High')
ORDER BY attrition_prob DESC, monthly_income ASC
LIMIT 50;
