"""Model wrapper for saving, loading, and inspecting the trained Random Forest classifier."""

from pathlib import Path
from typing import Any, Dict, Optional

# pyrefly: ignore[missing-import]
import joblib

from config import TRAINED_MODEL_PATH


class RecommendationModel:
    """Stores the trained Random Forest model alongside its evaluation metadata."""

    def __init__(
        self,
        classifier: Any,
        feature_columns: list,
        metrics: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.classifier = classifier
        self.feature_columns = list(feature_columns)
        self.metrics = metrics or {}

    def save(self, model_path: Path = TRAINED_MODEL_PATH) -> Path:
        """Save the trained model bundle to disk using joblib."""
        path = Path(model_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "classifier": self.classifier,
            "feature_columns": self.feature_columns,
            "metrics": self.metrics,
        }
        joblib.dump(payload, path)
        return path

    @classmethod
    def load(cls, model_path: Path = TRAINED_MODEL_PATH) -> "RecommendationModel":
        """Load a previously saved model bundle from disk."""
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"Saved model not found at {path}")
        payload = joblib.load(path)
        return cls(
            classifier=payload["classifier"],
            feature_columns=payload["feature_columns"],
            metrics=payload.get("metrics", {}),
        )
