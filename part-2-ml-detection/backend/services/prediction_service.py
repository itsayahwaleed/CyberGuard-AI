"""
Prediction service.

Loads a model trained offline by ml/training/train.py (joblib pipeline +
metadata.json) and performs predictions from it. Never trains or
retrains a model as part of handling a request (section 33/46 of spec).

Instantiable (not a bare set of classmethods on hardcoded paths) so
tests can point a separate instance at a temporary directory containing
a small test-only model, without touching the real ml/models/ directory
or any global state.
"""

import json
import os

import joblib
import pandas as pd

from backend.core.config import Config
from backend.utils.exceptions import ServiceUnavailableError, ValidationError

MODEL_FILENAME = "random_forest_pipeline.joblib"
METADATA_FILENAME = "metadata.json"


class PredictionService:
    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or Config.ML_MODEL_DIR
        self._pipeline = None
        self._metadata = None

    @property
    def model_path(self) -> str:
        return os.path.join(self.model_dir, MODEL_FILENAME)

    @property
    def metadata_path(self) -> str:
        return os.path.join(self.model_dir, METADATA_FILENAME)

    def is_available(self) -> bool:
        return os.path.exists(self.model_path) and os.path.exists(self.metadata_path)

    def _load(self):
        if self._pipeline is not None:
            return
        if not self.is_available():
            raise ServiceUnavailableError(
                "The ML model has not been trained yet. Run "
                "ml/training/train.py once the CIC-IDS2017 dataset is "
                "available, then restart the backend."
            )
        self._pipeline = joblib.load(self.model_path)
        with open(self.metadata_path) as f:
            self._metadata = json.load(f)

    def reload(self):
        """Forces the next call to re-read the model/metadata from disk."""
        self._pipeline = None
        self._metadata = None
        self._load()

    def metadata(self) -> dict:
        self._load()
        return self._metadata

    def predict(self, feature_dict: dict) -> dict:
        """
        feature_dict must contain every column the model was trained on
        (metadata()["feature_columns"]). Raises ValidationError listing
        exactly which features are missing, ServiceUnavailableError if
        no model has been trained yet.
        """
        self._load()

        expected_columns = self._metadata["feature_columns"]
        missing = [c for c in expected_columns if c not in feature_dict]
        if missing:
            raise ValidationError(
                "Missing required feature value(s) for prediction.",
                errors={c: "This feature is required by the trained model." for c in missing},
            )

        row = pd.DataFrame([{c: feature_dict[c] for c in expected_columns}])
        prediction = str(self._pipeline.predict(row)[0])

        confidence = None
        if hasattr(self._pipeline, "predict_proba"):
            proba = self._pipeline.predict_proba(row)[0]
            confidence = float(max(proba))

        return {
            "prediction": prediction,
            "confidence": confidence,
            "model_name": self._metadata.get("model_name"),
            "explanation": self._explain(row, expected_columns),
        }

    def _explain(self, row: "pd.DataFrame", expected_columns: list, top_n: int = 5) -> list:
        """
        Simple, real explainability (section 5 of the upgrade spec):
        Random Forest's own `feature_importances_` (a genuine property of
        the trained model, not invented) combined with this specific
        input row's actual values for those features. Returns the top_n
        globally most important features the classifier relies on,
        paired with the value seen in this request - not a per-sample
        SHAP attribution, but every number in it is real. Returns []
        rather than fabricating anything if the fitted estimator doesn't
        expose feature_importances_ (e.g. a different model type later).
        """
        try:
            classifier = self._pipeline.named_steps.get("classifier")
            preprocessor = self._pipeline.named_steps.get("preprocessor")
            if classifier is None or not hasattr(classifier, "feature_importances_"):
                return []

            # Recover post-preprocessing feature names (OneHotEncoder can
            # expand "Protocol" into multiple columns) so importances line
            # up with the values actually fed to the classifier.
            try:
                transformed_names = list(preprocessor.get_feature_names_out())
            except Exception:
                transformed_names = [f"feature_{i}" for i in range(len(classifier.feature_importances_))]

            importances = classifier.feature_importances_
            ranked_idx = importances.argsort()[::-1][:top_n]

            explanation = []
            for idx in ranked_idx:
                if idx >= len(transformed_names):
                    continue
                raw_name = transformed_names[idx]
                # ColumnTransformer prefixes names like "remainder__Flow Duration"
                # or "categorical__Protocol_6" - strip the prefix for readability,
                # then map back to the original (pre-encoding) column when possible.
                display_name = raw_name.split("__", 1)[-1]
                original_column = display_name.split("_")[0] if "_" in display_name and display_name.split("_")[0] in expected_columns else display_name
                original_column = original_column if original_column in expected_columns else display_name

                raw_value = None
                if original_column in row.columns:
                    raw_value = row.iloc[0][original_column]
                elif display_name in row.columns:
                    raw_value = row.iloc[0][display_name]
                # Cast numpy scalar types (int64/float64/bool_) to plain
                # Python types so this is always JSON-serializable.
                value = raw_value.item() if hasattr(raw_value, "item") else raw_value

                explanation.append(
                    {
                        "feature": display_name,
                        "importance": round(float(importances[idx]), 4),
                        "value": value,
                    }
                )
            return explanation
        except Exception:
            # Explainability is a helpful add-on, never a reason to fail
            # a real prediction that already succeeded.
            return []


def get_default_prediction_service():
    return default_prediction_service


# Default instance used by the rest of the app (real ml/models/ directory).
# Routes/services should access this via the `backend.services.prediction_service`
# module attribute at call time (not a plain `from ... import default_prediction_service`
# name binding), so tests can monkeypatch it in one place and every consumer
# picks up the patched instance for the duration of the test.
default_prediction_service = PredictionService()
