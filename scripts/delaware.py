"""
Process Delaware SAT scores from Socrata Open Data API.

Input:  Fetches from data.delaware.gov via SoQL API
Output: delaware_sat_scores.csv

Data source: https://data.delaware.gov/Education/Student-Assessment-Performance/ms6b-mt82
Filters to assessmentname='SAT School-Day (Spring)', organization_level='School',
pivots ELA/Math content areas into columns.
"""

import os
import sys

import pandas as pd

try:
    import requests
except ImportError:
    print("Install requests: pip install requests")
    sys.exit(1)

OUTPUT = os.path.join(os.path.dirname(__file__), "..", "delaware_sat_scores.csv")

API_URL = "https://data.delaware.gov/resource/ms6b-mt82.json"
QUERY_PARAMS = {
    "$where": "assessmentname='SAT School-Day (Spring)'",
    "$select": "schoolyear,districtname,organizationname,contentarea,meanscalescore,participationcount,organization_level",
    "$limit": 50000,
}


def fetch_data():
    resp = requests.get(API_URL, params=QUERY_PARAMS)
    resp.raise_for_status()
    return pd.DataFrame(resp.json())


def main():
    print("Fetching Delaware SAT data from Socrata API...")
    df = fetch_data()
    print(f"  Raw rows: {len(df)}")

    df = df[df["organization_level"] == "School"].copy()
    df["meanscalescore"] = pd.to_numeric(df["meanscalescore"], errors="coerce")
    df["participationcount"] = pd.to_numeric(df["participationcount"], errors="coerce")

    pivot = df.pivot_table(
        index=["schoolyear", "districtname", "organizationname"],
        columns="contentarea",
        values="meanscalescore",
        aggfunc="first",
    ).reset_index()

    n_pivot = df.pivot_table(
        index=["schoolyear", "districtname", "organizationname"],
        columns="contentarea",
        values="participationcount",
        aggfunc="first",
    ).reset_index()

    ela_col = [c for c in pivot.columns if "ELA" in str(c).upper()]
    math_col = [c for c in pivot.columns if "MATH" in str(c).upper()]

    if not ela_col or not math_col:
        print("Could not find ELA/Math columns")
        sys.exit(1)

    records = []
    for _, row in pivot.iterrows():
        erw = row[ela_col[0]]
        math = row[math_col[0]]
        if pd.isna(erw) or pd.isna(math):
            continue

        yr = str(row["schoolyear"])
        if "-" not in yr and len(yr) == 4:
            yr_int = int(yr)
            yr = f"{yr_int - 1}-{str(yr_int)[-2:]}"

        n = None
        try:
            n_row = n_pivot[
                (n_pivot["schoolyear"] == row["schoolyear"])
                & (n_pivot["districtname"] == row["districtname"])
                & (n_pivot["organizationname"] == row["organizationname"])
            ]
            if len(n_row) > 0:
                n = n_row[ela_col[0]].iloc[0]
        except Exception:
            pass

        records.append(
            {
                "school_year": yr,
                "district": row["districtname"],
                "school_name": row["organizationname"],
                "erw_score": erw,
                "math_score": math,
                "composite_score": erw + math,
                "n_tested": n,
            }
        )

    result = pd.DataFrame(records)
    result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
    result.to_csv(OUTPUT, index=False)
    print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
