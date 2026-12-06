"""
Data preprocessing and feature preparation for the Random Forest recommendation classifier.

Note on training data:
The training dataset (training_data.csv) consists of explicitly documented synthetic
examples designed to represent sensible holiday-planning trade-offs (break length vs.
leave cost vs. user balance). It does not represent real user behavioral logs.
"""

from pathlib import Path
from typing import List, Tuple

import pandas as pd

from config import TRAINING_DATA_CSV_PATH

# Exact feature order used during both model training and live prediction.
FEATURE_COLUMNS = [
    "consecutive_days",
    "leave_days_required",
    "start_weekday_index",
    "is_festival",
    "min_desired_break",
    "available_leave_balance",
]

TARGET_COLUMN = "recommendation_label"

VALID_LABELS = (
    "Highly Recommended",
    "Moderately Recommended",
    "Less Recommended",
)


def load_training_dataset(
    csv_path: Path = TRAINING_DATA_CSV_PATH,
) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Load and validate the labelled training CSV for Scikit-learn.

    Returns:
        X: DataFrame of numeric features in FEATURE_COLUMNS order.
        y: Series of recommendation class labels.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Training dataset not found at {path}")

    df = pd.read_csv(path)

    required_columns = set(FEATURE_COLUMNS + [TARGET_COLUMN])
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Training CSV is missing required columns: {sorted(missing)}")

    # Drop any completely empty rows and coerce features to integers cleanly.
    df = df.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN]).copy()
    for col in FEATURE_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="raise").astype(int)

    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(str).str.strip()
    invalid_labels = set(df[TARGET_COLUMN].unique()) - set(VALID_LABELS)
    if invalid_labels:
        raise ValueError(f"Unexpected recommendation labels in CSV: {sorted(invalid_labels)}")

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]
    return X, y


def build_feature_dataframe(
    opportunities: List[dict],
    min_desired_break: int,
    available_leave_balance: int,
) -> pd.DataFrame:
    """
    Convert calendar-generated long weekend opportunities into a DataFrame matching
    the exact feature schema expected by the trained Random Forest model.
    """
    if not opportunities:
        return pd.DataFrame(columns=FEATURE_COLUMNS)

    rows = []
    for opp in opportunities:
        rows.append(
            {
                "consecutive_days": int(opp["total_days"]),
                "leave_days_required": int(opp["leave_days_required"]),
                "start_weekday_index": int(opp["start_weekday_index"]),
                "is_festival": 1 if opp.get("has_festival") else 0,
                "min_desired_break": int(min_desired_break),
                "available_leave_balance": int(available_leave_balance),
            }
        )

    return pd.DataFrame(rows, columns=FEATURE_COLUMNS)
