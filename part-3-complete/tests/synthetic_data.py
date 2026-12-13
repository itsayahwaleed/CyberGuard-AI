"""
Shared synthetic-data builder for tests ONLY.

NOT real CIC-IDS2017 data - shaped like it (same kind of columns,
including its known quirks) purely so pipeline/API code can be exercised
end-to-end without the real dataset. Never used to produce numbers
presented as real ML results.
"""

import numpy as np
import pandas as pd


def build_synthetic_cic_like_csv(path, n_benign=150, n_dos=30, n_portscan=20, seed=42):
    rng = np.random.default_rng(seed)
    n = n_benign + n_dos + n_portscan
    labels = ["BENIGN"] * n_benign + ["DoS"] * n_dos + ["PortScan"] * n_portscan

    df = pd.DataFrame(
        {
            "Flow ID": [f"flow-{i}" for i in range(n)],
            "Source IP": [f"10.0.0.{i % 250}" for i in range(n)],
            "Destination IP": [f"10.0.1.{i % 250}" for i in range(n)],
            "Timestamp": pd.date_range("2017-07-03", periods=n, freq="s").astype(str),
            " Destination Port": rng.integers(1, 65535, size=n),
            " Flow Duration": rng.integers(1, 1_000_000, size=n),
            " Total Fwd Packets": rng.integers(1, 100, size=n),
            " Total Backward Packets": rng.integers(0, 100, size=n),
            "Flow Bytes/s": rng.random(size=n) * 1000,
            " Flow Packets/s": rng.random(size=n) * 100,
            " Protocol": rng.choice([6, 17], size=n),
            "Label": labels,
        }
    )

    df.loc[0, "Flow Bytes/s"] = np.inf
    df.loc[1, " Flow Packets/s"] = -np.inf
    df = pd.concat([df, df.iloc[[2, 3]]], ignore_index=True)

    df.to_csv(path, index=False)
    return df
