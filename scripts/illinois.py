"""
Process Illinois SAT/ACT scores from ISBE Report Card Data Library XLSX files.

Input:  il_raw/il_rc_YYYY.xlsx (2019, 2021-2025)
Output: illinois_sat_scores.csv

Data source: https://www.isbe.net/ilreportcarddata
Note: 2024-25 (il_rc_2025.xlsx) switched from SAT to ACT as the state
assessment. ACT scores are concorded to SAT equivalents using College Board
2018 concordance tables with linear interpolation for fractional scores.
"""

import os

import openpyxl
import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "il_raw")
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "illinois_sat_scores.csv")

YEAR_MAP = {
    2019: "2018-19",
    2021: "2021-22",
    2022: "2022-23",
    2023: "2023-24",
    2024: "2023-24",
}

# ACT Composite -> SAT Total concordance (College Board 2018)
ACT_TO_SAT_COMPOSITE = {
    36: 1590, 35: 1570, 34: 1550, 33: 1520, 32: 1500, 31: 1480,
    30: 1450, 29: 1430, 28: 1400, 27: 1370, 26: 1340, 25: 1310,
    24: 1280, 23: 1250, 22: 1210, 21: 1170, 20: 1140, 19: 1110,
    18: 1080, 17: 1040, 16: 1010, 15: 970, 14: 930, 13: 890,
    12: 850, 11: 810, 10: 770, 9: 730,
}

# ACT Math -> SAT Math concordance
ACT_MATH_TO_SAT_MATH = {
    36: 800, 35: 790, 34: 780, 33: 760, 32: 750, 31: 730,
    30: 710, 29: 700, 28: 680, 27: 660, 26: 640, 25: 620,
    24: 600, 23: 580, 22: 570, 21: 550, 20: 530, 19: 510,
    18: 490, 17: 470, 16: 460, 15: 440, 14: 420, 13: 400,
    12: 390, 11: 370, 10: 360, 9: 340,
}

# ACT ELA -> SAT ERW concordance
ACT_ELA_TO_SAT_ERW = {
    36: 790, 35: 780, 34: 760, 33: 740, 32: 730, 31: 710,
    30: 700, 29: 680, 28: 660, 27: 640, 26: 630, 25: 610,
    24: 600, 23: 580, 22: 560, 21: 550, 20: 530, 19: 510,
    18: 500, 17: 480, 16: 460, 15: 440, 14: 420, 13: 400,
    12: 390, 11: 370, 10: 360, 9: 340,
}


def concordance_interpolate(table, score):
    if score is None:
        return None
    score = float(score)
    keys = sorted(table.keys())
    if score <= keys[0]:
        return table[keys[0]]
    if score >= keys[-1]:
        return table[keys[-1]]
    lo = max(k for k in keys if k <= score)
    hi = min(k for k in keys if k >= score)
    if lo == hi:
        return table[lo]
    frac = (score - lo) / (hi - lo)
    return table[lo] + frac * (table[hi] - table[lo])


def process_sat_file(filepath, file_year):
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb["SAT"]

    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    header = list(rows[0])

    school_type_col = header.index("School Type")
    name_col = header.index("School Name")
    district_col = header.index("District")
    city_col = header.index("City")
    erw_col = header.index("SAT Reading Average")
    math_col = header.index("SAT Math Average")

    records = []
    for row in rows[1:]:
        vals = list(row)
        if not vals[school_type_col] or "HIGH" not in str(vals[school_type_col]).upper():
            continue
        try:
            erw = float(vals[erw_col])
            math = float(vals[math_col])
        except (TypeError, ValueError):
            continue
        records.append(
            {
                "school_year": YEAR_MAP.get(file_year, f"{file_year - 1}-{str(file_year)[-2:]}"),
                "district": vals[district_col],
                "school_name": vals[name_col],
                "city": vals[city_col],
                "erw_score": erw,
                "math_score": math,
                "composite_score": erw + math,
                "source": "SAT",
            }
        )
    return pd.DataFrame(records)


def process_act_file(filepath):
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb["ACT"]

    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    header = list(rows[0])

    school_type_col = header.index("School Type")
    name_col = header.index("School Name")
    district_col = header.index("District")
    city_col = header.index("City")
    ela_col = header.index("ACT ELA Average Score - Grade 11")
    math_col = header.index("ACT Math Average Score - Grade 11")

    records = []
    for row in rows[1:]:
        vals = list(row)
        if not vals[school_type_col] or "HIGH" not in str(vals[school_type_col]).upper():
            continue
        try:
            act_ela = float(vals[ela_col])
            act_math = float(vals[math_col])
        except (TypeError, ValueError):
            continue
        sat_erw = concordance_interpolate(ACT_ELA_TO_SAT_ERW, act_ela)
        sat_math = concordance_interpolate(ACT_MATH_TO_SAT_MATH, act_math)
        records.append(
            {
                "school_year": "2024-25",
                "district": vals[district_col],
                "school_name": vals[name_col],
                "city": vals[city_col],
                "erw_score": round(sat_erw, 1),
                "math_score": round(sat_math, 1),
                "composite_score": round(sat_erw + sat_math, 1),
                "source": "ACT (concorded)",
            }
        )
    return pd.DataFrame(records)


def main():
    frames = []
    for filename in sorted(os.listdir(RAW_DIR)):
        if not filename.endswith(".xlsx"):
            continue
        filepath = os.path.join(RAW_DIR, filename)
        file_year = int(filename.replace("il_rc_", "").replace(".xlsx", ""))

        if file_year == 2025:
            df = process_act_file(filepath)
            print(f"  {filename} (ACT concorded): {len(df)} schools")
        else:
            df = process_sat_file(filepath, file_year)
            print(f"  {filename} (SAT): {len(df)} schools")
        frames.append(df)

    result = pd.concat(frames, ignore_index=True)
    result = result.sort_values(["school_year", "composite_score"], ascending=[True, False])
    result.to_csv(OUTPUT, index=False)
    print(f"\nWrote {len(result)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
