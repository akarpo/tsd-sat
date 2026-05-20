"""
Process Rhode Island SAT scores from RIDE Quick Report XLSX downloads.

Input:  ri_raw/ri_ela_YYYY.xlsx, ri_raw/ri_math_YYYY.xlsx (2019, 2021-2025)
Output: rhode_island_sat_scores.csv

Data source: https://www3.ride.ri.gov/ADP — Quick Report XLSX downloads.
ELA and Math are in separate files; merged by school code.
"""

import os
import re

import openpyxl
import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "ri_raw")
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "rhode_island_sat_scores.csv")

YEAR_MAP = {
    2019: "2018-19",
    2021: "2020-21",
    2022: "2021-22",
    2023: "2022-23",
    2024: "2023-24",
    2025: "2024-25",
}


def read_ri_xlsx(filepath):
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active

    header = None
    header_idx = 0
    for i, row in enumerate(ws.iter_rows(max_row=15, values_only=True)):
        vals = [str(c).strip() if c else "" for c in row]
        if any("School" in v for v in vals) and any("District" in v or "LEA" in v for v in vals):
            header = vals
            header_idx = i
            break

    if header is None:
        wb.close()
        return pd.DataFrame()

    rows = list(ws.iter_rows(min_row=header_idx + 2, values_only=True))
    wb.close()

    school_col = next((i for i, h in enumerate(header) if "School" in h and "Code" not in h and "Name" in h), None)
    if school_col is None:
        school_col = next((i for i, h in enumerate(header) if "School" in h and "Code" not in h), None)
    code_col = next((i for i, h in enumerate(header) if "School" in h and "Code" in h), None)
    district_col = next(
        (i for i, h in enumerate(header) if ("District" in h or "LEA" in h) and "Code" not in h), None
    )
    mean_col = next((i for i, h in enumerate(header) if "Mean" in h or "Average" in h or "Avg" in h), None)
    n_col = next((i for i, h in enumerate(header) if "Count" in h or "Number" in h or "N " in h), None)

    records = []
    for row in rows:
        vals = list(row)
        if not vals or not any(vals):
            continue
        try:
            score = float(vals[mean_col]) if mean_col and vals[mean_col] else None
        except (TypeError, ValueError):
            score = None
        if score is None:
            continue
        try:
            n = float(vals[n_col]) if n_col and vals[n_col] else None
        except (TypeError, ValueError):
            n = None

        records.append(
            {
                "school_code": str(vals[code_col]).strip() if code_col and vals[code_col] else "",
                "school_name": str(vals[school_col]).strip() if school_col and vals[school_col] else "",
                "district": str(vals[district_col]).strip() if district_col and vals[district_col] else "",
                "score": score,
                "n_tested": n,
            }
        )
    return pd.DataFrame(records)


def main():
    years = set()
    for f in os.listdir(RAW_DIR):
        m = re.search(r"(\d{4})", f)
        if m:
            years.add(int(m.group(1)))

    frames = []
    for year in sorted(years):
        ela_file = os.path.join(RAW_DIR, f"ri_ela_{year}.xlsx")
        math_file = os.path.join(RAW_DIR, f"ri_math_{year}.xlsx")

        if not os.path.exists(ela_file) or not os.path.exists(math_file):
            print(f"  {year}: missing ELA or Math file, skipping")
            continue

        ela_df = read_ri_xlsx(ela_file)
        math_df = read_ri_xlsx(math_file)

        if len(ela_df) == 0 or len(math_df) == 0:
            print(f"  {year}: no data")
            continue

        merge_key = "school_code" if "school_code" in ela_df.columns else "school_name"
        merged = ela_df.merge(math_df, on=merge_key, suffixes=("_ela", "_math"))

        school_year = YEAR_MAP.get(year, f"{year - 1}-{str(year)[-2:]}")
        records = []
        for _, row in merged.iterrows():
            records.append(
                {
                    "school_year": school_year,
                    "district": row.get("district_ela", row.get("district", "")),
                    "school_name": row.get("school_name_ela", row.get("school_name", "")),
                    "erw_score": row["score_ela"],
                    "math_score": row["score_math"],
                    "composite_score": row["score_ela"] + row["score_math"],
                    "n_tested": row.get("n_tested_ela"),
                }
            )
        df = pd.DataFrame(records)
        print(f"  {year}: {len(df)} schools")
        frames.append(df)

    if frames:
        result = pd.concat(frames, ignore_index=True)
        result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
        result.to_csv(OUTPUT, index=False)
        print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
