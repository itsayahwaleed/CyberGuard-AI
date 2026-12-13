"""
PHASE 6 tests: PredictionService loads a saved model and predicts from
it - never retrains. Uses the session-scoped synthetic model (see
conftest.py) - not real CIC-IDS2017 results.
"""

import pytest

from backend.services.prediction_service import PredictionService
from backend.utils.exceptions import ServiceUnavailableError, ValidationError


def test_is_available_false_when_no_model_present(tmp_path):
    service = PredictionService(model_dir=str(tmp_path))
    assert service.is_available() is False


def test_predict_raises_service_unavailable_when_no_model(tmp_path):
    service = PredictionService(model_dir=str(tmp_path))
    with pytest.raises(ServiceUnavailableError):
        service.predict({"Protocol": 6})


def test_is_available_true_for_trained_synthetic_model(test_prediction_service):
    assert test_prediction_service.is_available() is True


def test_metadata_reports_binary_classes(test_prediction_service):
    metadata = test_prediction_service.metadata()
    assert set(metadata["classes"]) == {"BENIGN", "ATTACK"}
    assert metadata["model_type"] == "RandomForestClassifier"


def test_predict_returns_valid_prediction_and_confidence(test_prediction_service, sample_features):
    result = test_prediction_service.predict(sample_features)

    assert result["prediction"] in ("BENIGN", "ATTACK")
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["model_name"] == "RandomForest_Binary_v1"


def test_predict_raises_validation_error_for_missing_features(test_prediction_service, sample_features):
    incomplete = dict(sample_features)
    incomplete.pop("Protocol")

    with pytest.raises(ValidationError) as exc_info:
        test_prediction_service.predict(incomplete)
    assert "Protocol" in exc_info.value.errors


def test_predict_includes_real_feature_importance_explanation(test_prediction_service, sample_features):
    """Section 5: explanation must come from the model's real
    feature_importances_ + this request's actual values - never invented."""
    result = test_prediction_service.predict(sample_features)

    assert "explanation" in result
    explanation = result["explanation"]
    assert isinstance(explanation, list)
    assert len(explanation) > 0

    classifier = test_prediction_service._pipeline.named_steps["classifier"]
    real_importances = set(round(float(v), 4) for v in classifier.feature_importances_)

    for item in explanation:
        assert set(item.keys()) == {"feature", "importance", "value"}
        assert 0.0 <= item["importance"] <= 1.0
        # Every importance value must trace back to the real fitted classifier.
        assert item["importance"] in real_importances

    # Sorted descending by importance (most influential feature first).
    importances_seen = [item["importance"] for item in explanation]
    assert importances_seen == sorted(importances_seen, reverse=True)


def test_explanation_is_empty_list_not_error_when_unavailable(tmp_path):
    """If the fitted estimator has no feature_importances_, explanation
    degrades to [] rather than raising - it must never block a real prediction."""
    service = PredictionService(model_dir=str(tmp_path))

    class _NoImportanceClassifier:
        pass

    class _StubPipeline:
        named_steps = {"classifier": _NoImportanceClassifier(), "preprocessor": None}

    service._pipeline = _StubPipeline()
    import pandas as pd

    row = pd.DataFrame([{"Protocol": 6}])
    assert service._explain(row, ["Protocol"]) == []
