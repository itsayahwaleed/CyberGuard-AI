"""
Real-Time Detection Simulation (section 18 - explicitly NOT Live Network
Monitoring). Replays real CIC-IDS2017 rows, one batch at a time, through
the exact same prediction pipeline used by POST /api/detection/predict -
every Detection/Alert it creates is real, produced by the real model.

Design note on "real-time": the Flask dev server used by this academic
project is single-threaded/synchronous, so instead of a background
thread silently advancing state, each call to start() processes one
bounded batch (SIMULATION_BATCH_SIZE rows) and returns immediately. The
frontend (PHASE 10/12) polls status()/calls start() repeatedly to keep
advancing - simpler, fully deterministic, and easy to test, at the cost
of needing repeated client calls instead of one "fire and forget" start.
This is a documented, explainable trade-off, not a hidden shortcut.

State is process-wide (class-level), matching the single-process
deployment this project runs as. A multi-worker production deployment
would need this moved to shared storage - out of scope here.
"""

from backend.services.detection_service import DetectionService
import backend.services.prediction_service as prediction_service_module
from backend.utils.exceptions import ServiceUnavailableError, ValidationError

SIMULATION_BATCH_SIZE = 25


class SimulationService:
    _status = "stopped"  # stopped | running | paused
    _processed = 0
    _total = 0
    _records = None  # cached list[dict] of feature rows, loaded once

    # ---- lifecycle -------------------------------------------------

    @classmethod
    def _ensure_loaded(cls):
        if cls._records is not None:
            return

        service = prediction_service_module.default_prediction_service
        if not service.is_available():
            raise ServiceUnavailableError(
                "Cannot run the simulation: no trained ML model available yet. "
                "Run ml/training/train.py once the CIC-IDS2017 dataset is available."
            )

        from ml.data.loader import find_csv_files, load_dataset_capped
        from ml.preprocessing.cleaning import clean_dataset

        if not find_csv_files():
            raise ServiceUnavailableError(
                "Cannot run the simulation: no CIC-IDS2017 CSV files found in ml/data/raw/."
            )

        # Capped, file-by-file loader (not the full load_dataset() used for
        # training) - the simulation only needs a representative sample of
        # real rows to replay, and loading the entire multi-GB dataset into
        # a Python list of dicts on every run is both slow and memory-heavy
        # regardless of dataset size.
        df = load_dataset_capped()
        df_clean, _ = clean_dataset(df)
        feature_columns = service.metadata()["feature_columns"]
        cls._records = df_clean[feature_columns].to_dict(orient="records")
        cls._total = len(cls._records)

    @classmethod
    def start(cls) -> dict:
        cls._ensure_loaded()

        if cls._status == "stopped" and cls._total > 0 and cls._processed >= cls._total:
            cls._processed = 0  # a finished run restarts from the beginning

        cls._status = "running"
        return cls._process_next_batch()

    @classmethod
    def _process_next_batch(cls) -> dict:
        if cls._status != "running":
            return cls.status()

        end = min(cls._processed + SIMULATION_BATCH_SIZE, cls._total)
        batch = cls._records[cls._processed:end]

        for record in batch:
            try:
                DetectionService.predict_and_record(features=record)
            except Exception:
                # A single malformed row must not abort the whole simulation run.
                pass
            cls._processed += 1

        if cls._processed >= cls._total:
            cls._status = "stopped"

        return cls.status()

    @classmethod
    def pause(cls) -> dict:
        if cls._status != "running":
            raise ValidationError("The simulation is not currently running.")
        cls._status = "paused"
        return cls.status()

    @classmethod
    def stop(cls) -> dict:
        cls._status = "stopped"
        return cls.status()

    @classmethod
    def reset(cls) -> dict:
        """Fully resets state - including the cached dataset, so the next
        start() re-scans ml/data/raw/ in case files changed."""
        cls._status = "stopped"
        cls._processed = 0
        cls._total = 0
        cls._records = None
        return cls.status()

    @classmethod
    def status(cls) -> dict:
        return {"status": cls._status, "processed": cls._processed, "total": cls._total}

    @classmethod
    def _reset_internal_state_for_testing(cls):
        """Test-only helper - clears cached data/counters between tests."""
        cls.reset()
