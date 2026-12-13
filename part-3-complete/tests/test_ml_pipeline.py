"""
PHASE 5 tests: verify the ML pipeline code (loading, profiling,
cleaning, feature selection, training, evaluation, saving) actually
works mechanically.

IMPORTANT: these tests use a small SYNTHETIC fixture CSV built here in
the test file - NOT the real CIC-IDS2017 dataset (which was not
obtainable in this sandboxed environment's network - see ml/data/loader.py).
Any accuracy/precision/recall/F1 numbers produced by these tests are
pipeline correctness checks on fabricated data ONLY and must never be
read as real CIC-IDS2017 results.
"""

import numpy as np
import pandas as pd
import pytest

from ml.data.loader import load_dataset
from ml.data.profiling import profile_dataset
from ml.preprocessing.cleaning import clean_dataset
from ml.preprocessing.features import LABEL_COLUMN, select_feature_columns
from ml.training.persist import persist_metrics_to_db
from ml.training.train import run_training
from tests.synthetic_data import build_synthetic_cic_like_csv


@pytest.fixture()
def synthetic_dataset_dir(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    build_synthetic_cic_like_csv(raw_dir / "synthetic_fixture.csv")
    return str(raw_dir)


# ---- individual pipeline stages ------------------------------------


def test_load_dataset_raises_clear_error_when_no_files(tmp_path):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError) as exc_info:
        load_dataset(str(empty_dir))
    assert "unb.ca" in str(exc_info.value) or "CIC-IDS2017" in str(exc_info.value)


def test_load_dataset_strips_column_whitespace(synthetic_dataset_dir):
    df = load_dataset(synthetic_dataset_dir)
    assert all(col == col.strip() for col in df.columns)
    assert "Label" in df.columns


def test_profile_dataset_reports_real_numbers(synthetic_dataset_dir):
    df = load_dataset(synthetic_dataset_dir)
    profile = profile_dataset(df, label_column=LABEL_COLUMN)

    assert profile["n_rows"] == len(df)
    # 150 BENIGN rows were generated, plus 2 duplicate rows appended
    # (indices 2 and 3, both BENIGN) to exercise duplicate-detection -
    # so the RAW (pre-cleaning) BENIGN count is genuinely 152, not 150.
    assert profile["label_distribution"]["BENIGN"] == 152
    assert profile["label_distribution"]["DoS"] == 30
    assert profile["label_distribution"]["PortScan"] == 20
    assert profile["duplicate_rows"] >= 2
    assert any(count > 0 for count in profile["infinite_values"].values())


def test_clean_dataset_removes_infinite_and_duplicate_rows(synthetic_dataset_dir):
    df = load_dataset(synthetic_dataset_dir)
    before_rows = len(df)

    df_clean, report = clean_dataset(df, label_column=LABEL_COLUMN)

    assert report["remaining_rows"] == len(df_clean)
    assert report["dropped_rows_missing_or_infinite"] >= 2
    assert report["dropped_duplicate_rows"] >= 1
    assert len(df_clean) < before_rows

    numeric_cols = df_clean.select_dtypes(include=[np.number]).columns
    assert not np.isinf(df_clean[numeric_cols]).any().any()
    assert df_clean.duplicated().sum() == 0


def test_select_feature_columns_excludes_identifiers_and_label(synthetic_dataset_dir):
    df = load_dataset(synthetic_dataset_dir)
    features = select_feature_columns(df)

    for excluded in ("Flow ID", "Source IP", "Destination IP", "Timestamp", "Label"):
        assert excluded not in features

    assert "Protocol" in features
    assert "Flow Duration" in features


# ---- full training run on the synthetic fixture ---------------------


def test_run_training_end_to_end_on_synthetic_fixture(synthetic_dataset_dir, tmp_path):
    """
    Runs the REAL training code end-to-end (clean -> split -> fit ->
    evaluate -> save) against the synthetic fixture, purely to prove the
    pipeline works mechanically. persist_metrics=False so this never
    touches any real database.
    """
    output_dir = str(tmp_path / "models")

    metadata = run_training(
        raw_dir=synthetic_dataset_dir,
        output_dir=output_dir,
        test_size=0.3,
        random_state=42,
        persist_metrics=False,
    )

    # Artifacts were actually written to disk.
    import os

    assert os.path.exists(os.path.join(output_dir, "random_forest_pipeline.joblib"))
    assert os.path.exists(os.path.join(output_dir, "metadata.json"))

    # Metadata structure is complete and internally consistent.
    assert metadata["model_type"] == "RandomForestClassifier"
    assert metadata["target_type"] == "binary"
    assert set(metadata["classes"]) == {"BENIGN", "ATTACK"}
    assert "Flow ID" not in metadata["feature_columns"]
    assert metadata["train_size"] + metadata["test_size"] == metadata["rows_after_cleaning"]

    # Metrics are real floats in a valid range - not fabricated placeholders.
    metrics = metadata["metrics"]
    for key in ("accuracy", "precision", "recall", "f1"):
        assert 0.0 <= metrics[key] <= 1.0
    assert len(metrics["confusion_matrix"]) == 2
    assert len(metrics["confusion_matrix"][0]) == 2


def test_persist_metrics_to_db_writes_a_real_row(app, db):
    """Uses the pytest `app`/`db` fixtures (in-memory TestingConfig) - never the real database file."""
    from backend.models import ModelMetrics

    fake_but_structurally_valid_metadata = {
        "model_name": "TestModel_v0",
        "metrics": {"accuracy": 0.5, "precision": 0.5, "recall": 0.5, "f1": 0.5},
    }

    persist_metrics_to_db(fake_but_structurally_valid_metadata, app=app)

    saved = ModelMetrics.query.filter_by(model_name="TestModel_v0").first()
    assert saved is not None
    assert saved.accuracy == 0.5
