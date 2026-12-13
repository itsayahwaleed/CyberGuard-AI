"""
Feature selection and preprocessing.

Data-leakage / non-generalizable-identifier columns excluded from the
feature set, and why:
  - "Flow ID"        : a synthetic identifier string built from the IP/port
                        tuple - has zero predictive meaning and can leak
                        row identity between train/test if duplicated flows exist.
  - "Source IP"       : identifies which of the ~25 simulated hosts sent
                        traffic in this specific capture - a model trained
                        on it would learn "this IP = this label" for this
                        dataset's fixed hosts, not a generalizable pattern.
  - "Destination IP"   : same reasoning as Source IP.
  - "Timestamp"        : attacks in CIC-IDS2017 were run in specific time
                        windows on specific days; keeping the exact
                        timestamp would let the model memorize "this time
                        window = this attack" instead of learning traffic
                        *behavior* - a textbook temporal leakage risk.

"Label" is the target and is obviously excluded from the feature set.

Everything else - the ~70+ numeric CICFlowMeter flow statistics (packet
counts, byte counts, flow duration, inter-arrival times, flag counts,
etc.) plus "Protocol" - are legitimate, available-at-prediction-time
features and are kept.
"""

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder

LABEL_COLUMN = "Label"
NON_FEATURE_COLUMNS = ["Flow ID", "Source IP", "Destination IP", "Timestamp"]
CATEGORICAL_FEATURE_CANDIDATES = ["Protocol"]


def select_feature_columns(df) -> list:
    excluded = set(NON_FEATURE_COLUMNS) | {LABEL_COLUMN}
    return [c for c in df.columns if c not in excluded]


def build_preprocessor(feature_columns: list) -> ColumnTransformer:
    """
    Random Forest is scale-invariant (splits are based on feature
    thresholds, not distances), so StandardScaler is intentionally
    NOT applied here - per section 5 step 5 of the spec ("don't apply
    scaling randomly, only when appropriate for the model"). If a
    scale-sensitive model (Logistic Regression, SVM) is added later,
    scaling should be added specifically for that model's pipeline.

    "Protocol" is categorical (a small set of integer codes in
    CIC-IDS2017, e.g. TCP=6/UDP=17) and is one-hot encoded; every other
    feature passes through unchanged.
    """
    categorical_columns = [c for c in CATEGORICAL_FEATURE_CANDIDATES if c in feature_columns]

    return ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical_columns),
        ],
        remainder="passthrough",
    )
