"""
Process Connecticut SAT scores from EdSight CSV exports.

Input:  ct_raw/ct_sat_YYYY.csv (2019, 2021-2025)
Output: connecticut_sat_scores.csv

Data source: https://public-edsight.ct.gov — CSV export via SAS Stored Process
endpoint. 2020-21 data does not exist (testing canceled due to COVID).

Note: CSV files have title lines before real headers. The actual header row
starts with '"District","District Code","School"'. Each school has two rows
(ELA and Math), with the District/School columns only populated on the ELA row.
"""

import os
import re

import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "ct_raw")
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "connecticut_sat_scores.csv")

YEAR_MAP = {
    2019: "2018-19",
    2021: "2020-21",
    2022: "2021-22",
    2023: "2022-23",
    2024: "2023-24",
    2025: "2024-25",
}


def process_file(filepath, file_year):
    with open(filepath) as f:
        lines = f.readlines()

    header_idx = None
    for i, line in enumerate(lines):
        if line.startswith('"District","District Code","School"'):
            header_idx = i
            break

    if header_idx is None:
        print(f"  Warning: no header found in {filepath}")
        return pd.DataFrame()

    from io import StringIO

    csv_text = "".join(lines[header_idx:])
    df = pd.read_csv(StringIO(csv_text))

    if len(df) == 0:
        return pd.DataFrame()

    df["District"] = df["District"].ffill()
    df["School"] = df["School"].ffill()

    def safe_float(val):
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    df["score"] = df["Average Score"].apply(safe_float)
    df = df.dropna(subset=["score"])

    school_year = YEAR_MAP.get(file_year, f"{file_year - 1}-{str(file_year)[-2:]}")

    pivot = df.pivot_table(index=["District", "School"], columns="Subject", values="score", aggfunc="first")
    pivot = pivot.reset_index()

    erw_col = [c for c in pivot.columns if "ELA" in str(c).upper() or "READ" in str(c).upper()]
    math_col = [c for c in pivot.columns if "MATH" in str(c).upper()]

    if not erw_col or not math_col:
        return pd.DataFrame()

    records = []
    n_col = None
    if "Number of Students" in df.columns:
        n_pivot = df.pivot_table(
            index=["District", "School"],
            columns="Subject",
            values="Number of Students",
            aggfunc="first",
        )
        n_pivot = n_pivot.reset_index()

    for _, row in pivot.iterrows():
        erw = row[erw_col[0]]
        math = row[math_col[0]]
        if pd.isna(erw) or pd.isna(math):
            continue

        n = None
        try:
            n_row = df[(df["District"] == row["District"]) & (df["School"] == row["School"])]
            if "Number of Students" in n_row.columns:
                n_vals = n_row["Number of Students"].apply(safe_float).dropna()
                if len(n_vals) > 0:
                    n = n_vals.iloc[0]
        except Exception:
            pass

        records.append(
            {
                "school_year": school_year,
                "district": row["District"],
                "school_name": row["School"],
                "erw_score": erw,
                "math_score": math,
                "composite_score": erw + math,
                "n_tested": n,
            }
        )
    return pd.DataFrame(records)


def main():
    frames = []
    for filename in sorted(os.listdir(RAW_DIR)):
        if not filename.endswith(".csv"):
            continue
        filepath = os.path.join(RAW_DIR, filename)
        file_year = int(re.search(r"(\d{4})", filename).group(1))

        df = process_file(filepath, file_year)
        if len(df) > 0:
            print(f"  {filename}: {len(df)} schools")
            frames.append(df)
        else:
            print(f"  {filename}: no data (testing canceled)")

    if frames:
        result = pd.concat(frames, ignore_index=True)
        result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
        result.to_csv(OUTPUT, index=False)
        print(f"\nWrote {len(result)} rows to {OUTPUT}")
    else:
        print("No data found")


if __name__ == "__main__":
    main()
