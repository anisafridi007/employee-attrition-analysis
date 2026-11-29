-- ============================================================================
-- 03_overtime_and_income_drivers.sql
-- Deep-Dive: Overtime Multiplier (30.5% vs 10.4%) and Low-Income Overtime
-- Burnout Hotspot (58.5% attrition in Lowest-Paid Quartile + Overtime)
-- ============================================================================

-- 1. Core Overtime Attrition Gap: 30.5% (OverTime=Yes) vs 10.4% (OverTime=No)
SELECT
    over_time,
    COUNT(*) AS total_employees,
    SUM(attrition_flag) AS leavers,
    COUNT(*) - SUM(attrition_flag) AS retained,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(100.0 * SUM(attrition_flag) / SUM(SUM(attrition_flag)) OVER (), 1) AS share_of_all_leavers_pct
FROM v_employees_enriched
GROUP BY over_time
ORDER BY over_time DESC;

-- 2. Monthly Income Quartiles Overall
SELECT
    income_quartile,
    MIN(monthly_income) AS min_income,
    MAX(monthly_income) AS max_income,
    COUNT(*) AS total_employees,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY income_quartile, income_quartile_num
ORDER BY income_quartile_num;

-- 3. Income Quartile x Overtime Matrix (Identifies 58.5% Q1 + Overtime Hotspot)
SELECT
    income_quartile,
    over_time,
    total_employees,
    leavers,
    retained,
    attrition_rate_pct,
    avg_monthly_income,
    ROUND(100.0 * leavers / SUM(leavers) OVER (), 1) AS share_of_company_attrition_pct
FROM v_overtime_income_matrix
ORDER BY income_quartile_num, over_time DESC;

-- 4. Pivoted Side-by-Side Comparison per Income Quartile (Overtime Penalty)
SELECT
    income_quartile,
    COUNT(*) FILTER (WHERE over_time = 'No') AS no_ot_headcount,
    ROUND(100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'No'), 1) AS no_ot_attrition_pct,
    COUNT(*) FILTER (WHERE over_time = 'Yes') AS ot_headcount,
    ROUND(100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'Yes'), 1) AS ot_attrition_pct,
    ROUND(
        100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'Yes')
        - 100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'No'),
        1
    ) AS overtime_penalty_pp
FROM v_employees_enriched
GROUP BY income_quartile, income_quartile_num
ORDER BY income_quartile_num;

-- 5. Which Job Roles Concentrate in the Q1 + Overtime High-Attrition Hotspot?
SELECT
    job_role,
    department,
    COUNT(*) AS q1_ot_employees,
    SUM(attrition_flag) AS q1_ot_leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income
FROM v_employees_enriched
WHERE income_quartile_num = 1
  AND over_time = 'Yes'
GROUP BY job_role, department
ORDER BY q1_ot_leavers DESC, attrition_rate_pct DESC;
