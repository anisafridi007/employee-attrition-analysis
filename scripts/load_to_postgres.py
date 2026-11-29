"""Load raw IBM HR attrition data and ML risk scores into PostgreSQL and verify SQL views."""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import psycopg

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
SCORES_CSV = PROJECT_ROOT / "data" / "processed" / "employee_risk_scores.csv"
SCHEMA_SQL = PROJECT_ROOT / "sql" / "01_schema.sql"

CSV_TO_DB_COLUMNS = [
    ("EmployeeNumber", "employee_number", int),
    ("Age", "age", int),
    ("Attrition", "attrition", str),
    ("BusinessTravel", "business_travel", str),
    ("DailyRate", "daily_rate", int),
    ("Department", "department", str),
    ("DistanceFromHome", "distance_from_home", int),
    ("Education", "education", int),
    ("EducationField", "education_field", str),
    ("EmployeeCount", "employee_count", int),
    ("EnvironmentSatisfaction", "environment_satisfaction", int),
    ("Gender", "gender", str),
    ("HourlyRate", "hourly_rate", int),
    ("JobInvolvement", "job_involvement", int),
    ("JobLevel", "job_level", int),
    ("JobRole", "job_role", str),
    ("JobSatisfaction", "job_satisfaction", int),
    ("MaritalStatus", "marital_status", str),
    ("MonthlyIncome", "monthly_income", int),
    ("MonthlyRate", "monthly_rate", int),
    ("NumCompaniesWorked", "num_companies_worked", int),
    ("Over18", "over_18", str),
    ("OverTime", "over_time", str),
    ("PercentSalaryHike", "percent_salary_hike", int),
    ("PerformanceRating", "performance_rating", int),
    ("RelationshipSatisfaction", "relationship_satisfaction", int),
    ("StandardHours", "standard_hours", int),
    ("StockOptionLevel", "stock_option_level", int),
    ("TotalWorkingYears", "total_working_years", int),
    ("TrainingTimesLastYear", "training_times_last_year", int),
    ("WorkLifeBalance", "work_life_balance", int),
    ("YearsAtCompany", "years_at_company", int),
    ("YearsInCurrentRole", "years_in_current_role", int),
    ("YearsSinceLastPromotion", "years_since_last_promotion", int),
    ("YearsWithCurrManager", "years_with_curr_manager", int),
]


def get_connection_dsn() -> str:
    """Resolve PostgreSQL connection URI from DATABASE_URL or standard PG* environment vars."""
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    dbname = os.getenv("PGDATABASE", "hr_analytics")
    user = os.getenv("PGUSER", "postgres")
    password = os.getenv("PGPASSWORD", "postgres")
    return f"postgresql://{user}:{password}@{host}:{port}/{dbname}"


def load_employees(conn: psycopg.Connection, csv_path: Path = RAW_CSV) -> int:
    """Upsert all 1,470 employee records into hr_employees."""
    db_cols = [col for _, col, _ in CSV_TO_DB_COLUMNS]
    placeholders = ", ".join(["%s"] * len(db_cols))
    col_list = ", ".join(db_cols)
    update_cols = ", ".join(
        f"{col} = EXCLUDED.{col}" for col in db_cols if col != "employee_number"
    )
    sql = (
        f"INSERT INTO hr_employees ({col_list}) VALUES ({placeholders}) "
        f"ON CONFLICT (employee_number) DO UPDATE SET {update_cols};"
    )

    rows = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for record in csv.DictReader(f):
            rows.append(tuple(caster(record[src]) for src, _, caster in CSV_TO_DB_COLUMNS))

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    return len(rows)


def load_risk_scores(conn: psycopg.Connection, scores_path: Path = SCORES_CSV) -> int:
    """Upsert logistic regression attrition probabilities into attrition_risk_scores."""
    if not scores_path.exists():
        print(f"Skipping risk scores ({scores_path} not found; run scripts/run_pipeline.py first).")
        return 0

    sql = """
        INSERT INTO attrition_risk_scores (
            employee_number, attrition_prob, predicted_leaver, risk_tier, model_version
        ) VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (employee_number) DO UPDATE SET
            attrition_prob = EXCLUDED.attrition_prob,
            predicted_leaver = EXCLUDED.predicted_leaver,
            risk_tier = EXCLUDED.risk_tier,
            model_version = EXCLUDED.model_version,
            scored_at = NOW();
    """
    rows = []
    with scores_path.open("r", encoding="utf-8", newline="") as f:
        for record in csv.DictReader(f):
            rows.append(
                (
                    int(record["EmployeeNumber"]),
                    float(record["AttritionProb"]),
                    record["PredictedLeaver"].strip().lower() == "true",
                    record["RiskTier"],
                    record["ModelVersion"],
                )
            )

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    return len(rows)


def main() -> int:
    dsn = get_connection_dsn()
    try:
        with psycopg.connect(dsn) as conn:
            conn.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
            emp_count = load_employees(conn)
            score_count = load_risk_scores(conn)
            conn.commit()

            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    ROUND(100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'Yes'), 1) AS ot_pct,
                    ROUND(100.0 * AVG(attrition_flag) FILTER (WHERE over_time = 'No'), 1) AS no_ot_pct,
                    ROUND(100.0 * AVG(attrition_flag) FILTER (WHERE income_quartile_num = 1 AND over_time = 'Yes'), 1) AS q1_ot_pct
                FROM v_employees_enriched;
                """
            ).fetchone()
            print(
                f"Loaded {emp_count} employees and {score_count} risk scores into PostgreSQL.\n"
                f"Verified SQL view -> Total: {row[0]}, OT: {row[1]}%, Non-OT: {row[2]}%, Q1+OT: {row[3]}%"
            )
            return 0
    except psycopg.OperationalError as exc:
        print(f"Could not connect to PostgreSQL ({exc}).")
        print("Start PostgreSQL (e.g. `docker compose up -d`) or check .env settings.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
