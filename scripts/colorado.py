"""
Process Colorado SAT scores from CDE SAT/PSAT XLSX files.

Input:  co_raw/co_summary_YYYY.xlsx (2019, 2021-2025)
Output: colorado_sat_scores.csv

Data source: https://ed.cde.state.co.us/assessment/sat-psat/sat-psat-data
(District and School Summary Achievement Results)

Note: The 2019 file has a different structure (Test/Grade columns with scores
in separate columns) vs 2021-2025 (Content/Grade with separate rows per
content area). Both formats are handled. Header rows vary (up to row 35 due
to COVID disclaimer text in 2021).
"""

import os

import openpyxl
import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "co_raw")
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "colorado_sat_scores.csv")

YEAR_MAP = {
    2019: "2018-19",
    2021: "2020-21",
    2022: "2021-22",
    2023: "2022-23",
    2024: "2023-24",
    2025: "2024-25",
}


def find_header_row(ws, max_search=40):
    for i, row in enumerate(ws.iter_rows(max_row=max_search, values_only=True)):
        vals = [str(c).strip() if c else "" for c in row]
        if vals and vals[0] in ("Level", "level"):
            return i, vals
    return None, None


def process_2019(filepath):
    """2019 format: Test and Grade columns, scores in separate named columns."""
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active
    hdr_idx, header = find_header_row(ws)
    if hdr_idx is None:
        wb.close()
        return pd.DataFrame()

    rows = list(ws.iter_rows(min_row=hdr_idx + 2, values_only=True))
    wb.close()

    level_col = 0
    district_col = header.index("District Name") if "District Name" in header else None
    school_col = header.index("School Name") if "School Name" in header else None
    test_col = header.index("Test") if "Test" in header else None
    grade_col = header.index("Grade") if "Grade" in header else None

    composite_col = erw_col = math_col = n_col = None
    for i, h in enumerate(header):
        hl = h.lower()
        if "total score" in hl and "mean" in hl:
            composite_col = i
        elif ("evidence" in hl or "reading" in hl or "ebrw" in hl) and "mean" in hl:
            erw_col = i
        elif "math" in hl and "mean" in hl and "total" not in hl:
            math_col = i
        elif "number" in hl and ("valid" in hl or "tested" in hl):
            n_col = i

    records = []
    for row in rows:
        vals = list(row)
        if not vals[level_col] or str(vals[level_col]).strip().lower() != "school":
            continue
        if test_col and str(vals[test_col]).strip().upper() != "SAT":
            continue
        if grade_col and "11" not in str(vals[grade_col]):
            continue
        try:
            erw = float(vals[erw_col]) if erw_col and vals[erw_col] else None
            math = float(vals[math_col]) if math_col and vals[math_col] else None
        except (TypeError, ValueError):
            continue
        if erw is None or math is None:
            continue
        try:
            n = float(vals[n_col]) if n_col and vals[n_col] else None
        except (TypeError, ValueError):
            n = None
        records.append(
            {
                "school_year": "2018-19",
                "district": vals[district_col] if district_col else "",
                "school_name": vals[school_col] if school_col else "",
                "erw_score": erw,
                "math_score": math,
                "composite_score": erw + math,
                "n_tested": n,
            }
        )
    return pd.DataFrame(records)


def process_2021_plus(filepath, file_year):
    """2021+ format: Content/Grade with separate rows per content area."""
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active
    hdr_idx, header = find_header_row(ws)
    if hdr_idx is None:
        wb.close()
        return pd.DataFrame()

    rows = list(ws.iter_rows(min_row=hdr_idx + 2, values_only=True))
    wb.close()

    level_col = 0
    district_col = next((i for i, h in enumerate(header) if "district" in h.lower() and "name" in h.lower()), None)
    school_col = next((i for i, h in enumerate(header) if "school" in h.lower() and "name" in h.lower()), None)
    content_col = next((i for i, h in enumerate(header) if "content" in h.lower()), None)
    grade_col = next((i for i, h in enumerate(header) if "grade" in h.lower()), None)
    mean_col = next((i for i, h in enumerate(header) if "mean" in h.lower() and "score" in h.lower()), None)
    n_col = next(
        (i for i, h in enumerate(header) if "number" in h.lower() and ("valid" in h.lower() or "tested" in h.lower())),
        None,
    )

    school_data = {}
    for row in rows:
        vals = list(row)
        if not vals[level_col] or str(vals[level_col]).strip().lower() != "school":
            continue
        if grade_col and "11" not in str(vals[grade_col]):
            continue
        content = str(vals[content_col]).strip().lower() if content_col and vals[content_col] else ""
        school_key = (
            str(vals[district_col]).strip() if district_col else "",
            str(vals[school_col]).strip() if school_col else "",
        )
        try:
            score = float(vals[mean_col]) if mean_col and vals[mean_col] else None
        except (TypeError, ValueError):
            score = None
        try:
            n = float(vals[n_col]) if n_col and vals[n_col] else None
        except (TypeError, ValueError):
            n = None

        if school_key not in school_data:
            school_data[school_key] = {"erw": None, "math": None, "n": n}
        if "evidence" in content or "ebrw" in content or "reading" in content:
            school_data[school_key]["erw"] = score
        elif "math" in content:
            school_data[school_key]["math"] = score
        if n is not None:
            school_data[school_key]["n"] = n

    records = []
    school_year = YEAR_MAP.get(file_year, f"{file_year - 1}-{str(file_year)[-2:]}")
    for (district, school), data in school_data.items():
        if data["erw"] is not None and data["math"] is not None:
            records.append(
                {
                    "school_year": school_year,
                    "district": district,
                    "school_name": school,
                    "erw_score": data["erw"],
                    "math_score": data["math"],
                    "composite_score": data["erw"] + data["math"],
                    "n_tested": data["n"],
                }
            )
    return pd.DataFrame(records)


def main():
    frames = []
    for filename in sorted(os.listdir(RAW_DIR)):
        if not filename.endswith(".xlsx"):
            continue
        filepath = os.path.join(RAW_DIR, filename)
        file_year = int(filename.replace("co_summary_", "").replace(".xlsx", ""))

        if file_year == 2019:
            df = process_2019(filepath)
        else:
            df = process_2021_plus(filepath, file_year)
        print(f"  {filename}: {len(df)} schools")
        frames.append(df)

    result = pd.concat(frames, ignore_index=True)
    result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
    result.to_csv(OUTPUT, index=False)
    print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
