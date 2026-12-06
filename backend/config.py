"""Central configuration constants and file paths for the Smart Long Weekend & Holiday Planner."""

from pathlib import Path

# Base paths
BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = BACKEND_DIR / "data"
MODELS_DIR = BACKEND_DIR / "models"

# Dataset and trained model paths
FESTIVALS_CSV_PATH = DATA_DIR / "festivals.csv"
TRAINING_DATA_CSV_PATH = DATA_DIR / "training_data.csv"
TRAINED_MODEL_PATH = MODELS_DIR / "random_forest_model.joblib"

# Default planner settings
DEFAULT_YEAR = 2027
DEFAULT_STATE = "Karnataka"
DEFAULT_WEEKLY_HOLIDAYS = ["Sunday"]
DEFAULT_SATURDAY_RULE = "even"  # 2nd and 4th Saturdays (Karnataka Govt pattern)
DEFAULT_MAX_LEAVE_DAYS = 2
DEFAULT_MIN_BREAK_DAYS = 3
DEFAULT_AVAILABLE_LEAVE_BALANCE = 10

# Supported validation constants
SATURDAY_RULES = ("all", "odd", "even", "none", "custom")
VALID_WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
MIN_SUPPORTED_YEAR = 2000
MAX_SUPPORTED_YEAR = 2100
