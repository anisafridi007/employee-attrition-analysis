-- ============================================================================
-- 01_schema.sql
-- PostgreSQL Schema, Indexes, and Enriched Analytical Views
-- Dataset: IBM HR Analytics Employee Attrition & Performance (1,470 records)
-- ============================================================================

CREATE TABLE IF NOT EXISTS hr_employees (
    employee_number            INTEGER PRIMARY KEY,
    age                        INTEGER NOT NULL CHECK (age >= 18),
    attrition                  VARCHAR(3) NOT NULL CHECK (attrition IN ('Yes', 'No')),
    business_travel            VARCHAR(32) NOT NULL,
    daily_rate                 INTEGER NOT NULL,
    department                 VARCHAR(64) NOT NULL,
    distance_from_home         INTEGER NOT NULL,
    education                  INTEGER NOT NULL CHECK (education BETWEEN 1 AND 5),
    education_field            VARCHAR(64) NOT NULL,
    employee_count             INTEGER NOT NULL DEFAULT 1,
    environment_satisfaction   INTEGER NOT NULL CHECK (environment_satisfaction BETWEEN 1 AND 4),
    gender                     VARCHAR(16) NOT NULL,
    hourly_rate                INTEGER NOT NULL,
    job_involvement            INTEGER NOT NULL CHECK (job_involvement BETWEEN 1 AND 4),
    job_level                  INTEGER NOT NULL CHECK (job_level BETWEEN 1 AND 5),
    job_role                   VARCHAR(64) NOT NULL,
    job_satisfaction           INTEGER NOT NULL CHECK (job_satisfaction BETWEEN 1 AND 4),
    marital_status             VARCHAR(16) NOT NULL,
    monthly_income             INTEGER NOT NULL CHECK (monthly_income > 0),
    monthly_rate               INTEGER NOT NULL,
    num_companies_worked       INTEGER NOT NULL,
    over_18                    VARCHAR(3) NOT NULL,
    over_time                  VARCHAR(3) NOT NULL CHECK (over_time IN ('Yes', 'No')),
    percent_salary_hike        INTEGER NOT NULL,
    performance_rating         INTEGER NOT NULL CHECK (performance_rating BETWEEN 1 AND 4),
    relationship_satisfaction  INTEGER NOT NULL CHECK (relationship_satisfaction BETWEEN 1 AND 4),
    standard_hours             INTEGER NOT NULL DEFAULT 80,
    stock_option_level         INTEGER NOT NULL CHECK (stock_option_level BETWEEN 0 AND 3),
    total_working_years        INTEGER NOT NULL,
    training_times_last_year   INTEGER NOT NULL,
    work_life_balance          INTEGER NOT NULL CHECK (work_life_balance BETWEEN 1 AND 4),
    years_at_company           INTEGER NOT NULL,
    years_in_current_role      INTEGER NOT NULL,
    years_since_last_promotion INTEGER NOT NULL,
    years_with_curr_manager    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS attrition_risk_scores (
    employee_number      INTEGER PRIMARY KEY REFERENCES hr_employees(employee_number) ON DELETE CASCADE,
    attrition_prob       NUMERIC(6, 4) NOT NULL CHECK (attrition_prob BETWEEN 0 AND 1),
    predicted_leaver     BOOLEAN NOT NULL,
    risk_tier            VARCHAR(16) NOT NULL CHECK (risk_tier IN ('Low', 'Medium', 'High', 'Critical')),
    model_version        VARCHAR(64) NOT NULL,
    scored_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_hr_employees_dept_role
    ON hr_employees (department, job_role);

CREATE INDEX IF NOT EXISTS idx_hr_employees_overtime_income
    ON hr_employees (over_time, monthly_income);

CREATE INDEX IF NOT EXISTS idx_hr_employees_attrition
    ON hr_employees (attrition);

CREATE INDEX IF NOT EXISTS idx_risk_scores_tier_prob
    ON attrition_risk_scores (risk_tier, attrition_prob DESC);

-- ============================================================================
-- Enriched Analytical View (consumed directly by Power BI & downstream SQL)
-- Dynamically computes income quartile boundaries via PERCENTILE_CONT so
-- SQL quartiles align exactly with pandas.qcut(MonthlyIncome, 4).
-- ============================================================================
CREATE OR REPLACE VIEW v_employees_enriched AS
WITH income_bounds AS (
    SELECT
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY monthly_income) AS q25,
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY monthly_income) AS q50,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY monthly_income) AS q75
    FROM hr_employees
)
SELECT
    e.*,
    (e.attrition = 'Yes')::INTEGER AS attrition_flag,
    (e.over_time = 'Yes')::INTEGER AS overtime_flag,
    CASE
        WHEN e.monthly_income <= b.q25 THEN 'Q1 (Lowest)'
        WHEN e.monthly_income <= b.q50 THEN 'Q2 (Lower-Mid)'
        WHEN e.monthly_income <= b.q75 THEN 'Q3 (Upper-Mid)'
        ELSE 'Q4 (Highest)'
    END AS income_quartile,
    CASE
        WHEN e.monthly_income <= b.q25 THEN 1
        WHEN e.monthly_income <= b.q50 THEN 2
        WHEN e.monthly_income <= b.q75 THEN 3
        ELSE 4
    END AS income_quartile_num,
    CASE
        WHEN e.age <= 25 THEN '18-25'
        WHEN e.age <= 35 THEN '26-35'
        WHEN e.age <= 45 THEN '36-45'
        ELSE '46-60'
    END AS age_band,
    CASE
        WHEN e.years_at_company <= 1 THEN '0-1 yr'
        WHEN e.years_at_company <= 3 THEN '2-3 yrs'
        WHEN e.years_at_company <= 5 THEN '4-5 yrs'
        WHEN e.years_at_company <= 10 THEN '6-10 yrs'
        ELSE '11+ yrs'
    END AS tenure_band,
    ROUND(
        (e.job_satisfaction + e.environment_satisfaction + e.relationship_satisfaction + e.work_life_balance) / 4.0,
        2
    ) AS avg_satisfaction_score,
    (e.monthly_income * 12) AS annual_income,
    r.attrition_prob,
    r.predicted_leaver,
    r.risk_tier
FROM hr_employees e
CROSS JOIN income_bounds b
LEFT JOIN attrition_risk_scores r
    ON e.employee_number = r.employee_number;

-- ============================================================================
-- Power BI Ready Summary Views
-- ============================================================================
CREATE OR REPLACE VIEW v_overtime_income_matrix AS
SELECT
    income_quartile,
    income_quartile_num,
    over_time,
    COUNT(*) AS total_employees,
    SUM(attrition_flag) AS leavers,
    COUNT(*) - SUM(attrition_flag) AS retained,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income
FROM v_employees_enriched
GROUP BY income_quartile, income_quartile_num, over_time
ORDER BY income_quartile_num, over_time;

CREATE OR REPLACE VIEW v_department_role_heatmap AS
SELECT
    department,
    job_role,
    COUNT(*) AS total_employees,
    SUM(attrition_flag) AS leavers,
    ROUND(100.0 * AVG(attrition_flag), 1) AS attrition_rate_pct,
    ROUND(100.0 * AVG(overtime_flag), 1) AS overtime_share_pct,
    ROUND(AVG(monthly_income), 0) AS avg_monthly_income,
    ROUND(AVG(years_at_company), 1) AS avg_tenure_years
FROM v_employees_enriched
GROUP BY department, job_role
ORDER BY attrition_rate_pct DESC, total_employees DESC;
