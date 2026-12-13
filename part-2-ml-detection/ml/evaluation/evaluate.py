"""
Real evaluation metrics - computed from actual predictions vs actual
labels, never hard-coded. Section 7/8 of the spec: no invented numbers.
"""

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def compute_metrics(y_true, y_pred, pos_label: str = "ATTACK", labels=("BENIGN", "ATTACK")) -> dict:
    labels = list(labels)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    report = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, pos_label=pos_label, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, pos_label=pos_label, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, pos_label=pos_label, zero_division=0)),
        "confusion_matrix": cm.tolist(),
        "confusion_matrix_labels": labels,
        "positive_class": pos_label,
        # Full per-class precision/recall/f1/support, section 5 item 23
        # ("classification report") - kept alongside the top-level
        # binary metrics above rather than replacing them, since routes/
        # tests already depend on the flat accuracy/precision/recall/f1 keys.
        "classification_report": report,
    }
