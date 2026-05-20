"""
Combine per-state SAT score files and compute percentile rankings.

Input:  colorado_sat_scores.csv, connecticut_sat_scores.csv,
        illinois_sat_scores.csv, michigan_sat_scores.csv
Output: all_states_sat_scores.csv

Percentile ranking is computed within each (state, school_year) group using
average-rank method: ((rank - 0.5) / n * 100), where rank is ascending by
composite_score.
"""

import os

import pandas as pd

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
OUTPUT = os.path.join(BASE_DIR, "all_states_sat_scores.csv")

STATE_FILES = {
    "CO": "colorado_sat_scores.csv",
    "CT": "connecticut_sat_scores.csv",
    "IL": "illinois_sat_scores.csv",
    "MI": "michigan_sat_scores.csv",
}

COMMON_COLS = ["school_year", "district", "school_name", "erw_score", "math_score", "composite_score", "n_tested"]


def main():
    frames = []
    for state, filename in STATE_FILES.items():
        filepath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(filepath):
            print(f"  {filename}: not found, skipping")
            continue
        df = pd.read_csv(filepath)
        available_cols = [c for c in COMMON_COLS if c in df.columns]
        df = df[available_cols].copy()
        if "n_tested" not in df.columns:
            df["n_tested"] = None
        df["state"] = state
        print(f"  {state}: {len(df)} rows from {filename}")
        frames.append(df)

    result = pd.concat(frames, ignore_index=True)

    def percentile_rank(group):
        ranks = group["composite_score"].rank(method="average")
        n = len(group)
        group["percentile_rank"] = ((ranks - 0.5) / n * 100).round(1)
        return group

    result = result.groupby(["state", "school_year"], group_keys=False).apply(percentile_rank)
    result = result.sort_values(["state", "school_year", "composite_score"], ascending=[True, True, False])
    result = result[
        ["state", "school_year", "district", "school_name", "erw_score", "math_score", "composite_score", "n_tested", "percentile_rank"]
    ]
    result.to_csv(OUTPUT, index=False)
    print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
