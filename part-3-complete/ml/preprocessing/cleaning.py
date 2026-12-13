"""
Data cleaning - documented, reproducible steps:
1. Normalize column names (strip stray whitespace).
2. Replace +/-Infinity with NaN in numeric columns (CIC-IDS2017 is known
   to contain Infinity values in rate columns like "Flow Bytes/s" when
   Flow Duration is 0), then drop rows with any missing numeric value or
   missing label.
3. Drop exact duplicate rows.

Every step's effect (rows dropped, why) is returned in a report dict so
it can be included in the training metadata rather than silently lost.
"""

import numpy as np


def clean_dataset(df, label_column: str = "Label"):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    df[numeric_cols] = df[numeric_cols].replace([np.inf, -np.inf], np.nan)

    subset_cols = numeric_cols + ([label_column] if label_column in df.columns else [])

    before = len(df)
    df = df.dropna(subset=subset_cols)
    dropped_missing_or_infinite = before - len(df)

    before = len(df)
    df = df.drop_duplicates()
    dropped_duplicates = before - len(df)

    report = {
        "dropped_rows_missing_or_infinite": int(dropped_missing_or_infinite),
        "dropped_duplicate_rows": int(dropped_duplicates),
        "remaining_rows": int(len(df)),
    }
    return df, report
