-- ============================================================================
-- 02_exploratory_analysis.sql
-- Workforce Baseline KPIs and Core Attrition Drivers (1,470 Employee Records)
-- ============================================================================

-- 1. Executive Headline KPIs
SELECT
    COUNT(*) AS total_employees,
    SUM(attrition_flag) AS total_leavers,
    COUNT(*) - SUM(attrition_flag) AS active_employees,
    ROUND(100.0 * AVG(attrition_flag), 1) AS overall_attrition_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income,
    ROUND(AVG(age), 1) AS avg_age,
    ROUND(AVG(years_at_company), 1) AS avg_tenure_years,
    ROUND(100.0 * AVG(overtime_flag), 1) AS workforce_overtime_pct
FROM v_employees_enriched;

-- 2. Attrition by Department
SELECT
    department,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income,
    ROUND(100.0 * AVG(overtime_flag), 1) AS overtime_pct
FROM v_employees_enriched
GROUP BY department
ORDER BY attrition_rate_pct DESC;

-- 3. Attrition by Job Role (identifies Sales Rep 39.8%, Lab Tech 23.9%, HR 23.1%)
SELECT
    job_role,
    department,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income,
    ROUND(100.0 * AVG(overtime_flag), 1) AS overtime_pct
FROM v_employees_enriched
GROUP BY job_role, department
ORDER BY attrition_rate_pct DESC, headcount DESC;

-- 4. Attrition by Tenure Band & Age Band
SELECT
    tenure_band,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY tenure_band
ORDER BY MIN(years_at_company);

SELECT
    age_band,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY age_band
ORDER BY age_band;

-- 5. Business Travel, Marital Status, and Stock Option Level Drivers
SELECT
    business_travel,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY business_travel
ORDER BY attrition_rate_pct DESC;

SELECT
    marital_status,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY marital_status
ORDER BY attrition_rate_pct DESC;

SELECT
    stock_option_level,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY stock_option_level
ORDER BY stock_option_level;

-- 6. Work-Life Balance & Job Satisfaction Breakdown
SELECT
    work_life_balance,
    CASE work_life_balance
        WHEN 1 THEN '1 - Bad'
        WHEN 2 THEN '2 - Good'
        WHEN 3 THEN '3 - Better'
        WHEN 4 THEN '4 - Best'
    END AS wlb_label,
    COUNT(*) AS headcount,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct
FROM v_employees_enriched
GROUP BY work_life_balance
ORDER BY work_life_balance;
