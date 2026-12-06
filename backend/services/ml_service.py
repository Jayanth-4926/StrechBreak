"""Random Forest training, evaluation, and recommendation classification service."""

from pathlib import Path
from typing import Dict, List

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from config import TRAINED_MODEL_PATH, TRAINING_DATA_CSV_PATH
from models.recommendation_model import RecommendationModel
from preprocessing.prepare_data import (
    FEATURE_COLUMNS,
    VALID_LABELS,
    build_feature_dataframe,
    load_training_dataset,
)

# Display priority when sorting ML-classified recommendations.
LABEL_PRIORITY = {
    "Highly Recommended": 0,
    "Moderately Recommended": 1,
    "Less Recommended": 2,
}


def train_and_evaluate_model(
    training_csv_path: Path = TRAINING_DATA_CSV_PATH,
    model_path: Path = TRAINED_MODEL_PATH,
    test_size: float = 0.2,
    random_state: int = 42,
) -> RecommendationModel:
    """
    Train a Random Forest Classifier on the labelled CSV and evaluate it on a hold-out test split.
    """
    X, y = load_training_dataset(training_csv_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )

    classifier = RandomForestClassifier(
        n_estimators=100,
        max_depth=6,
        random_state=random_state,
    )
    classifier.fit(X_train, y_train)

    y_pred = classifier.predict(X_test)
    accuracy = round(float(accuracy_score(y_test, y_pred)), 4)

    labels_order = list(VALID_LABELS)
    report = classification_report(
        y_test,
        y_pred,
        labels=labels_order,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(y_test, y_pred, labels=labels_order).tolist()

    # Map each feature name to its importance score so students can explain what the model learned.
    feature_importances: Dict[str, float] = {
        col: round(float(score), 4)
        for col, score in zip(FEATURE_COLUMNS, classifier.feature_importances_)
    }

    metrics = {
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "accuracy": accuracy,
        "labels": labels_order,
        "confusion_matrix": matrix,
        "classification_report": report,
        "feature_importances": feature_importances,
        "data_note": (
            "Trained on synthetic labelled examples (training_data.csv) created for "
            "this mini-project; does not represent real user behavioral logs."
        ),
    }

    model_bundle = RecommendationModel(
        classifier=classifier,
        feature_columns=FEATURE_COLUMNS,
        metrics=metrics,
    )
    model_bundle.save(model_path)
    return model_bundle


def load_or_train_model(
    model_path: Path = TRAINED_MODEL_PATH,
    training_csv_path: Path = TRAINING_DATA_CSV_PATH,
) -> RecommendationModel:
    """Load the saved Random Forest model, or train and save it if missing."""
    if Path(model_path).exists():
        return RecommendationModel.load(model_path)
    return train_and_evaluate_model(
        training_csv_path=training_csv_path,
        model_path=model_path,
    )


def classify_opportunities(
    opportunities: List[dict],
    min_desired_break: int,
    available_leave_balance: int,
    model_bundle: RecommendationModel = None,
) -> List[dict]:
    """
    Predict recommendation tiers ('Highly Recommended', 'Moderately Recommended',
    'Less Recommended') for calendar-generated long weekend opportunities.
    """
    if not opportunities:
        return []

    bundle = model_bundle or load_or_train_model()
    feature_df = build_feature_dataframe(
        opportunities=opportunities,
        min_desired_break=min_desired_break,
        available_leave_balance=available_leave_balance,
    )

    predicted_labels = bundle.classifier.predict(feature_df)
    predicted_probs = bundle.classifier.predict_proba(feature_df)
    class_names = list(bundle.classifier.classes_)

    enriched: List[dict] = []
    for opp, label, probs in zip(opportunities, predicted_labels, predicted_probs):
        class_idx = class_names.index(label)
        confidence = round(float(probs[class_idx]), 3)

        item = dict(opp)
        item["ml_recommendation"] = str(label)
        item["ml_confidence"] = confidence
        enriched.append(item)

    # Sort by ML tier first, then efficiency score and break length.
    enriched.sort(
        key=lambda item: (
            LABEL_PRIORITY.get(item["ml_recommendation"], 99),
            -item["efficiency_score"],
            -item["total_days"],
            item["leave_days_required"],
            item["start_date"],
        )
    )

    for idx, item in enumerate(enriched, start=1):
        item["rank"] = idx

    return enriched


if __name__ == "__main__":
    trained = train_and_evaluate_model()
    print("Model Accuracy:", trained.metrics["accuracy"])
    print("Feature Importances:", trained.metrics["feature_importances"])
    print("Confusion Matrix (rows=true, cols=pred):", trained.metrics["labels"])
    for row in trained.metrics["confusion_matrix"]:
        print(" ", row)
