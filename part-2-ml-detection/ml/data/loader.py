"""
Loads CIC-IDS2017 CSV files from ml/data/raw/.

Official source (must be used - see PHASE 0/5 rules): Canadian Institute
for Cybersecurity, https://www.unb.ca/cic/datasets/ids-2017.html
(the "MachineLearningCSV" / MachineLearningCVE set - 8 CSV files).

This sandboxed development environment's network access does not reach
unb.ca or the dataset's official mirror, so the real dataset could not be
downloaded here. This loader is fully functional and dataset-agnostic:
placing the official CSV files in ml/data/raw/ and re-running
ml/training/train.py performs real training on them - no code changes
needed.
"""

import glob
import os

import pandas as pd

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DATA_DIR = os.path.join(_THIS_DIR, "raw")

EXPECTED_FILENAMES = [
    "Monday-WorkingHours.pcap_ISCX.csv",
    "Tuesday-WorkingHours.pcap_ISCX.csv",
    "Wednesday-workingHours.pcap_ISCX.csv",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    "Friday-WorkingHours-Morning.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
]


def find_csv_files(raw_dir: str = None) -> list:
    raw_dir = raw_dir or RAW_DATA_DIR
    return sorted(glob.glob(os.path.join(raw_dir, "*.csv")))


def load_dataset_capped(raw_dir: str = None, max_rows_per_file: int = 1500, random_state: int = 42) -> pd.DataFrame:
    """
    Like load_dataset(), but processes one CSV file at a time and keeps
    only a random sample of up to `max_rows_per_file` rows from each file
    before moving to the next - so peak memory is bounded by the single
    largest file (~1.2GB for the real CIC-IDS2017 set) rather than by the
    full concatenated dataset (which can be several GB once loaded,
    cleaned, and converted to records). Used by the Simulation feature
    (replaying real traffic), which only needs a representative sample of
    real rows, not the entire dataset, to demonstrate the real detection
    pipeline - training (train.py) still uses the full load_dataset().
    Raises FileNotFoundError with the same message as load_dataset() if no
    CSV files are present - never substitutes synthetic data.
    """
    raw_dir = raw_dir or RAW_DATA_DIR
    files = find_csv_files(raw_dir)
    if not files:
        raise FileNotFoundError(
            f"No CIC-IDS2017 CSV files found in '{raw_dir}'.\n"
            "Download the official MachineLearningCSV set from the Canadian "
            "Institute for Cybersecurity: https://www.unb.ca/cic/datasets/ids-2017.html "
            f"and place the CSV files there. Expected files:\n  "
            + "\n  ".join(EXPECTED_FILENAMES)
        )

    sampled_frames = []
    for path in files:
        df = pd.read_csv(path, low_memory=False)
        df.columns = [c.strip() for c in df.columns]
        if len(df) > max_rows_per_file:
            df = df.sample(n=max_rows_per_file, random_state=random_state)
        sampled_frames.append(df)
        del df  # release the full per-file DataFrame before the next read

    return pd.concat(sampled_frames, ignore_index=True)


def load_dataset(raw_dir: str = None) -> pd.DataFrame:
    """
    Loads and concatenates every CSV file found in raw_dir. Raises
    FileNotFoundError (with clear instructions) if none are present -
    never silently substitutes synthetic or invented data.
    """
    raw_dir = raw_dir or RAW_DATA_DIR
    files = find_csv_files(raw_dir)
    if not files:
        raise FileNotFoundError(
            f"No CIC-IDS2017 CSV files found in '{raw_dir}'.\n"
            "Download the official MachineLearningCSV set from the Canadian "
            "Institute for Cybersecurity: https://www.unb.ca/cic/datasets/ids-2017.html "
            f"and place the CSV files there. Expected files:\n  "
            + "\n  ".join(EXPECTED_FILENAMES)
        )

    frames = []
    for path in files:
        df = pd.read_csv(path, low_memory=False)
        # CIC-IDS2017's official CSVs have stray leading spaces on most
        # column names (e.g. " Flow Duration") - normalize them here so
        # every downstream step can rely on clean column names.
        df.columns = [c.strip() for c in df.columns]
        frames.append(df)

    return pd.concat(frames, ignore_index=True)
