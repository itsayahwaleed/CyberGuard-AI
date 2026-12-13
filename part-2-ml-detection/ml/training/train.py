"""
CyberGuard AI - baseline model training.

Runs the full, real pipeline: load -> profile -> clean -> profile again
-> select features -> binary target -> stratified split -> train Random
Forest -> evaluate -> save model + metadata -> (optionally) persist
metrics to the database.

This is meant to be run OFFLINE, once (or whenever retraining is
needed) - never inside an API request (section 33 of the spec).

Usage:
    python ml/training/train.py
    python ml/training/train.py --raw-dir /path/to/csvs --output-dir /path/to/save

If no CIC-IDS2017 CSV files are found in ml/data/raw/, this exits with a
clear error message instead of inventing a model or results.
"""

import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from ml.data.loader import RAW_DATA_DIR, find_csv_files, load_dataset
from ml.data.profiling import profile_dataset
from ml.evaluation.evaluate import compute_metrics
from ml.preprocessing.cleaning import clean_dataset
from ml.preprocessing.features import LABEL_COLUMN, build_preprocessor, select_feature_columns
from ml.training.persist import persist_metrics_to_db

DEFAULT_OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"
)
MODEL_FILENAME = "random_forest_pipeline.joblib"
METADATA_FILENAME = "metadata.json"


def _binarize_label(raw_label: str) -> str:
    return "BENIGN" if str(raw_label).strip().upper() == "BENIGN" else "ATTACK"


def run_training(
    raw_dir: str = None,
    output_dir: str = None,
    test_size: float = 0.2,
    random_state: int = 42,
    persist_metrics: bool = True,
    db_app=None,
) -> dict:
    raw_dir = raw_dir or RAW_DATA_DIR
    output_dir = output_dir or DEFAULT_OUTPUT_DIR

    # 1) Load - raises FileNotFoundError with clear instructions if empty.
    df = load_dataset(raw_dir)
    dataset_files_used = [os.path.basename(f) for f in find_csv_files(raw_dir)]

    # 2) Profile BEFORE cleaning (real numbers, straight from the raw data).
    profile_before = profile_dataset(df, label_column=LABEL_COLUMN)

    # 3) Clean (documented, reproducible steps - see ml/preprocessing/cleaning.py).
    df_clean, cleaning_report = clean_dataset(df, label_column=LABEL_COLUMN)

    # 4) Profile AFTER cleaning.
    profile_after = profile_dataset(df_clean, label_column=LABEL_COLUMN)

    # 5) Features (leakage-aware selection - see ml/preprocessing/features.py).
    feature_columns = select_feature_columns(df_clean)
    X = df_clean[feature_columns]

    # 6) Target - binary baseline (section 6 of the spec: start with
    #    binary classification; multiclass is a documented future step,
    #    revisited only once real class-distribution data justifies it).
    y = df_clean[LABEL_COLUMN].apply(_binarize_label)
    binary_label_distribution = y.value_counts().to_dict()

    # 7) Stratified train/test split - preserves the (likely imbalanced)
    #    BENIGN/ATTACK ratio in both sets.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    # 8) Class imbalance handling: class_weight="balanced" instead of
    #    oversampling/SMOTE, since imbalanced-learn is not in the locked
    #    stack - this reweights the loss without adding a new dependency
    #    or synthetic rows. Revisit with imblearn only if explicitly approved.
    preprocessor = build_preprocessor(feature_columns)
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=100,
                    random_state=random_state,
                    class_weight="balanced",
                    n_jobs=-1,
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)

    # 9) Evaluate - real predictions on the held-out test set.
    y_pred = pipeline.predict(X_test)
    metrics = compute_metrics(y_test, y_pred, pos_label="ATTACK", labels=("BENIGN", "ATTACK"))

    # 10) Save artifacts.
    os.makedirs(output_dir, exist_ok=True)
    model_path = os.path.join(output_dir, MODEL_FILENAME)
    joblib.dump(pipeline, model_path)

    model_name = "RandomForest_Binary_v1"
    metadata = {
        "model_name": model_name,
        "model_type": "RandomForestClassifier",
        "target_type": "binary",
        "classes": sorted(y.unique().tolist()),
        "positive_class": "ATTACK",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_source": "CIC-IDS2017 (Canadian Institute for Cybersecurity)",
        "dataset_files_used": dataset_files_used,
        "feature_columns": feature_columns,
        "categorical_columns": [c for c in ["Protocol"] if c in feature_columns],
        "scaling_applied": False,
        "scaling_reason": "Random Forest is scale-invariant; StandardScaler intentionally omitted.",
        "class_weight": "balanced",
        "class_imbalance_strategy": (
            "class_weight='balanced' on RandomForestClassifier "
            "(no oversampling library in the locked stack)"
        ),
        "rows_before_cleaning": profile_before["n_rows"],
        "rows_after_cleaning": profile_after["n_rows"],
        "cleaning_report": cleaning_report,
        "original_label_distribution": profile_before["label_distribution"],
        "binary_label_distribution": {k: int(v) for k, v in binary_label_distribution.items()},
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "metrics": metrics,
    }

    metadata_path = os.path.join(output_dir, METADATA_FILENAME)
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2, default=str)

    if persist_metrics:
        try:
            persist_metrics_to_db(metadata, app=db_app)
        except Exception as db_error:  # pragma: no cover - defensive only
            print(f"Warning: could not persist metrics to model_metrics table: {db_error}")

    return metadata


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train the CyberGuard AI baseline Random Forest IDS model.")
    parser.add_argument("--raw-dir", default=None, help="Directory containing CIC-IDS2017 CSV files.")
    parser.add_argument("--output-dir", default=None, help="Where to save the trained model + metadata.")
    args = parser.parse_args()

    try:
        result = run_training(raw_dir=args.raw_dir, output_dir=args.output_dir)
        print(json.dumps(result, indent=2, default=str))
    except FileNotFoundError as exc:
        print(str(exc))
        sys.exit(1)
