"""
Process Michigan SAT scores from mischooldata.org CollegeReadiness CSV exports.

Input:  Directory of GUID-named CSV files downloaded from mischooldata.org
        K-12 Data Files (College Readiness report type).
Output: michigan_sat_scores.csv

Data source: https://www.mischooldata.org — K-12 Data Files bulk export
(POST to /umbraco/surface/RedesignWebService/CreateK12SchoolDataFile).
School year codes: 2024-25=26, 2023-24=25, ..., 2016-17=18.
"""

import csv
import glob
import os
import sys

import pandas as pd

RAW_DIR = os.environ.get("MI_RAW_DIR", os.path.expanduser("~/Downloads/datadownloads"))
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "michigan_sat_scores.csv")

YEAR_MAP = {
    "16 - 17 School Year": "2016-17",
    "17 - 18 School Year": "2017-18",
    "18 - 19 School Year": "2018-19",
    "19 - 20 School Year": "2019-20",
    "20 - 21 School Year": "2020-21",
    "21 - 22 School Year": "2021-22",
    "22 - 23 School Year": "2022-23",
    "23 - 24 School Year": "2023-24",
    "24 - 25 School Year": "2024-25",
}


def is_college_readiness(filepath):
    with open(filepath) as f:
        reader = csv.reader(f)
        header = next(reader)
        return "EBRWScoreAverage" in header


def process_file(filepath):
    df = pd.read_csv(filepath, low_memory=False)

    mask = (
        df["EntityType"].str.contains("School", na=False)
        & (df["Subgroup"] == "All Students")
        & df["SchoolLevel"].str.contains("High", na=False)
    )
    df = df[mask].copy()

    df["erw_score"] = pd.to_numeric(df["EBRWScoreAverage"], errors="coerce")
    df["math_score"] = pd.to_numeric(df["MathScoreAverage"], errors="coerce")
    df = df.dropna(subset=["erw_score", "math_score"])
    df["composite_score"] = df["erw_score"] + df["math_score"]
    df["n_tested"] = pd.to_numeric(df["EBRWNumAssessed"], errors="coerce")

    df["school_year"] = df["SchoolYear"].map(YEAR_MAP)
    df = df.dropna(subset=["school_year"])

    return df[
        [
            "school_year",
            "ISDName",
            "DistrictName",
            "BuildingName",
            "CountyName",
            "erw_score",
            "math_score",
            "composite_score",
            "n_tested",
        ]
    ].rename(
        columns={
            "ISDName": "isd",
            "DistrictName": "district",
            "BuildingName": "school_name",
            "CountyName": "county",
        }
    )


def main():
    files = glob.glob(os.path.join(RAW_DIR, "*.csv"))
    cr_files = [f for f in files if is_college_readiness(f)]
    print(f"Found {len(cr_files)} CollegeReadiness files in {RAW_DIR}")

    if not cr_files:
        print("No CollegeReadiness files found. Set MI_RAW_DIR to the download directory.")
        sys.exit(1)

    frames = []
    for f in cr_files:
        df = process_file(f)
        yr = df["school_year"].iloc[0] if len(df) > 0 else "?"
        print(f"  {os.path.basename(f)[:36]} -> {yr}: {len(df)} schools")
        frames.append(df)

    result = pd.concat(frames, ignore_index=True)
    result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
    result = result.drop_duplicates(subset=["school_year", "school_name", "district"])
    result.to_csv(OUTPUT, index=False)
    print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
