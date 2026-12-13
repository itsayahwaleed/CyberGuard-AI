"""Real details of the trained model, read from its metadata.json and the saved pipeline."""

import re

import backend.services.prediction_service as prediction_service_module


class ModelInfoService:
    @staticmethod
    def get(service=None) -> dict:
        svc = service or prediction_service_module.default_prediction_service
        if not svc.is_available():
            return {"available": False}

        meta = svc.metadata()
        metrics = meta.get("metrics", {})
        report = metrics.get("classification_report", {})
        per_class = {
            label: {"precision": v.get("precision"), "recall": v.get("recall"),
                    "f1": v.get("f1-score"), "support": v.get("support")}
            for label, v in report.items() if isinstance(v, dict) and label in meta.get("classes", [])
        }
        version = re.search(r"_v(\d+)$", meta.get("model_name", ""))
        return {
            "available": True,
            "model_name": meta.get("model_name"),
            "model_type": meta.get("model_type"),
            "version": f"v{version.group(1)}" if version else None,
            "target_type": meta.get("target_type"),
            "trained_at": meta.get("trained_at"),
            "dataset_source": meta.get("dataset_source"),
            "dataset_files_used": len(meta.get("dataset_files_used", [])),
            "feature_count": len(meta.get("feature_columns", [])),
            "rows_before_cleaning": meta.get("rows_before_cleaning"),
            "rows_after_cleaning": meta.get("rows_after_cleaning"),
            "train_size": meta.get("train_size"),
            "test_size": meta.get("test_size"),
            "class_weight": meta.get("class_weight"),
            "metrics": {k: metrics.get(k) for k in ("accuracy", "precision", "recall", "f1")},
            "confusion_matrix": metrics.get("confusion_matrix"),
            "confusion_matrix_labels": metrics.get("confusion_matrix_labels"),
            "per_class": per_class,
            "training_label_distribution": meta.get("original_label_distribution"),
            "top_features": ModelInfoService._top_features(svc),
        }

    @staticmethod
    def _top_features(svc, top_n: int = 10) -> list:
        try:
            pipeline = svc._pipeline
            classifier = pipeline.named_steps["classifier"]
            names = list(pipeline.named_steps["preprocessor"].get_feature_names_out())
            ranked = sorted(zip(names, classifier.feature_importances_), key=lambda x: -x[1])[:top_n]
            return [{"feature": n.split("__", 1)[-1], "importance": round(float(i), 4)} for n, i in ranked]
        except Exception:
            return []
