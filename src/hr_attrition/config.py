"""Central configuration, paths, and analytical constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_PATH = DATA_DIR / "raw" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
PROCESSED_DIR = DATA_DIR / "processed"

SQL_DIR = PROJECT_ROOT / "sql"
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_ARTIFACT_PATH = MODELS_DIR / "logistic_attrition_model.joblib"

REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_JSON_PATH = REPORTS_DIR / "model_metrics.json"
REPORT_MD_PATH = REPORTS_DIR / "attrition_analysis_report.md"

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
DASHBOARD_DATA_JS_PATH = DASHBOARD_DIR / "data.js"

# Modeling configuration
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5
MODEL_VERSION = "logreg_balanced_v1.0"

CONSTANT_AND_ID_COLS = [
    "Attrition",
    "EmployeeCount",
    "Over18",
    "StandardHours",
    "EmployeeNumber",
]

# Risk tier probability thresholds
RISK_TIER_BINS = [
    (0.70, "Critical"),
    (0.50, "High"),
    (0.30, "Medium"),
    (0.00, "Low"),
]

# Conservative HR replacement cost benchmark (multiple of annual salary)
REPLACEMENT_COST_ANNUAL_MULTIPLIER = 0.50

INCOME_QUARTILE_LABELS = [
    "Q1 (Lowest)",
    "Q2 (Lower-Mid)",
    "Q3 (Upper-Mid)",
    "Q4 (Highest)",
]
