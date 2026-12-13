"""
Real data profiling - no assumptions about the dataset's shape are baked
in; every value here is computed directly from whatever DataFrame is
passed in.
"""

import numpy as np


def profile_dataset(df, label_column: str = "Label") -> dict:
    profile = {
        "n_rows": int(len(df)),
        "n_columns": int(df.shape[1]),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(n) for col, n in df.isna().sum().items() if n > 0},
        "duplicate_rows": int(df.duplicated().sum()),
    }

    numeric_df = df.select_dtypes(include=[np.number])
    infinite_counts = {}
    for col in numeric_df.columns:
        n_inf = int(np.isinf(numeric_df[col]).sum())
        if n_inf > 0:
            infinite_counts[col] = n_inf
    profile["infinite_values"] = infinite_counts

    if label_column in df.columns:
        counts = df[label_column].value_counts()
        profile["label_distribution"] = {str(k): int(v) for k, v in counts.items()}
    else:
        profile["label_distribution"] = None

    return profile
