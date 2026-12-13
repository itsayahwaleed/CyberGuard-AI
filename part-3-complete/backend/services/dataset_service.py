"""
Dataset validation for the CIC-IDS2017 CSV files.

Checks, for real (nothing is assumed): are the expected files present, can
each be read, is the Label column there, do all files share the same
columns, does the dataset contain the features the trained model needs,
and how many missing/infinite values exist.

Cost control: the row count reads every file once (fast byte counting) and
the missing-value check reads only the first SAMPLE_ROWS rows of each file,
so the result says "in the sample" - it is not a full scan. Results are
cached (in memory and on disk) until a file changes. Only file NAMES are
returned (no server paths).
"""

import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from ml.data import loader

SAMPLE_ROWS = 5000
_cache = {"key": None, "value": None}
_DISK_CACHE = os.path.join(os.path.dirname(loader.__file__), ".dataset_check.json")


def _disk_load(key):
    try:
        with open(_DISK_CACHE, encoding="utf-8") as fh:
            saved = json.load(fh)
        return saved["value"] if saved["key"] == json.loads(json.dumps(key)) else None
    except (OSError, ValueError, KeyError):
        return None


def _disk_save(key, value):
    try:
        with open(_DISK_CACHE, "w", encoding="utf-8") as fh:
            json.dump({"key": key, "value": value}, fh)
    except OSError:
        pass   # read-only install: just skip the persistent cache


def _count_lines(path: str) -> int:
    total = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            total += chunk.count(b"\n")
    return total


class DatasetService:
    @staticmethod
    def quick_status(raw_dir: str = None) -> str:
        """Cheap check (file names only): ready | incomplete | missing."""
        files = {os.path.basename(f) for f in loader.find_csv_files(raw_dir)}
        expected = set(loader.EXPECTED_FILENAMES)
        found = len(expected & files)
        if found == 0:
            return "missing"
        return "ready" if found == len(expected) else "incomplete"

    @staticmethod
    def validate(raw_dir: str = None, model_features: list = None) -> dict:
        paths = loader.find_csv_files(raw_dir)
        by_name = {os.path.basename(p): p for p in paths}
        expected = loader.EXPECTED_FILENAMES
        missing = [n for n in expected if n not in by_name]
        default_dir = bool(by_name) and os.path.dirname(paths[0]) == os.path.abspath(loader.RAW_DATA_DIR)

        cache_key = (tuple(sorted((n, os.path.getsize(p), int(os.path.getmtime(p))) for n, p in by_name.items())),
                     tuple(model_features or ()))
        if _cache["key"] == cache_key:
            return _cache["value"]
        if default_dir:
            saved = _disk_load(cache_key)
            if saved is not None:
                _cache["key"], _cache["value"] = cache_key, saved
                return saved

        errors, rows, column_sets, sample_bad, label_ok = [], 0, {}, 0, True
        for name, path in sorted(by_name.items()):
            try:
                head = pd.read_csv(path, nrows=SAMPLE_ROWS, low_memory=False)
                head.columns = [c.strip() for c in head.columns]
            except Exception as exc:
                errors.append(f"{name}: cannot be read ({type(exc).__name__}).")
                continue
            if "Label" not in head.columns:
                label_ok = False
                errors.append(f"{name}: no 'Label' column.")
            feature_cols = [c for c in head.columns if c != "Label"]
            column_sets[name] = set(feature_cols)
            numeric = head[feature_cols].select_dtypes(include=[np.number])
            sample_bad += int(np.isinf(numeric).sum().sum() + head[feature_cols].isna().sum().sum())
            rows += max(_count_lines(path) - 1, 0)

        consistent = len({frozenset(c) for c in column_sets.values()}) <= 1
        if not consistent:
            errors.append("The files do not all have the same columns.")
        features = len(next(iter(column_sets.values()))) if column_sets else 0

        matches_model, missing_for_model = None, []
        if model_features and column_sets:
            have = set.intersection(*column_sets.values())
            missing_for_model = sorted(set(model_features) - have)
            matches_model = not missing_for_model
            if not matches_model:
                errors.append(f"Dataset lacks {len(missing_for_model)} feature(s) the trained model needs.")

        if not by_name:
            status = "missing"
        elif errors:
            status = "invalid"
        elif missing:
            status = "incomplete"
        else:
            status = "ready"

        result = {
            "status": status,
            "files_expected": len(expected),
            "files_found": len(set(expected) & set(by_name)),
            "missing_files": missing,
            "rows": rows,
            "features": features,
            "label_column_present": bool(column_sets) and label_ok,
            "columns_consistent": consistent,
            "matches_model": matches_model,
            "missing_or_infinite_in_sample": sample_bad,
            "sample_rows_per_file": SAMPLE_ROWS,
            "note": "Missing/infinite values are counted on the first "
                    f"{SAMPLE_ROWS} rows of each file; the training pipeline removes such rows.",
            "errors": errors,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        _cache["key"], _cache["value"] = cache_key, result
        if default_dir:
            _disk_save(cache_key, result)
        return result
