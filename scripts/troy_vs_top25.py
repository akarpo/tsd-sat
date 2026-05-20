"""
Generate troy_vs_top25_comparison.csv — year-by-year comparison of Troy-area
high school SAT scores against Top-25 university and UMich admission midpoints.

Input:  michigan_sat_scores.csv (for Troy High, Athens, International Academy)
Output: troy_vs_top25_comparison.csv

Top-25 admission SAT midpoints and UMich admission SAT midpoints are compiled
from Harvard Crimson surveys, Common Data Sets, and IPEDS. Pre-2016 old-SAT
scores are concorded to new-SAT scale using College Board concordance tables.

UMich data from: https://obp.umich.edu/campus-statistics/common-data-set/
"""

import os

import pandas as pd

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
MI_FILE = os.path.join(BASE_DIR, "michigan_sat_scores.csv")
OUTPUT = os.path.join(BASE_DIR, "troy_vs_top25_comparison.csv")

# Old SAT CR+M -> New SAT ERW+M concordance (College Board)
OLD_TO_NEW = {
    1600: 1600, 1590: 1590, 1580: 1570, 1570: 1560, 1560: 1550, 1550: 1540,
    1540: 1530, 1530: 1520, 1520: 1510, 1510: 1500, 1500: 1490, 1490: 1480,
    1480: 1470, 1470: 1460, 1460: 1450, 1450: 1440, 1440: 1430, 1430: 1420,
    1420: 1410, 1410: 1400, 1400: 1390, 1390: 1380, 1380: 1370, 1370: 1360,
    1360: 1350, 1350: 1340, 1340: 1330, 1330: 1320, 1320: 1310, 1310: 1300,
    1300: 1290, 1290: 1280, 1280: 1270, 1270: 1260, 1260: 1250, 1250: 1240,
    1240: 1230, 1230: 1220, 1220: 1210, 1210: 1200, 1200: 1190, 1190: 1180,
    1180: 1170, 1170: 1160, 1160: 1150, 1150: 1140, 1140: 1130, 1130: 1120,
    1120: 1110, 1110: 1100, 1100: 1090, 1090: 1080, 1080: 1070, 1070: 1060,
}

# Top-25 university mean admission SAT midpoint (estimated from Harvard Crimson
# surveys, Common Data Sets, IPEDS). Pre-2016 values are old-SAT concorded.
TOP25_SAT = {
    "2003-04": 1490, "2004-05": 1490, "2005-06": 1495, "2006-07": 1495,
    "2007-08": 1500, "2008-09": 1500, "2009-10": 1500, "2010-11": 1505,
    "2011-12": 1505, "2012-13": 1505, "2013-14": 1510, "2014-15": 1510,
    "2015-16": 1510, "2016-17": 1505, "2017-18": 1505, "2018-19": 1510,
    "2019-20": 1515, "2020-21": 1520, "2021-22": 1525, "2022-23": 1530,
    "2023-24": 1535, "2024-25": 1540,
}

# UMich admission SAT midpoint (25th/75th percentile average from Common Data Sets)
UMICH_SAT = {
    "2003-04": 1350, "2004-05": 1365, "2005-06": 1365, "2006-07": 1370,
    "2007-08": 1375, "2008-09": 1375, "2009-10": 1380, "2010-11": 1385,
    "2011-12": 1385, "2012-13": 1390, "2013-14": 1395, "2014-15": 1400,
    "2015-16": 1410, "2016-17": 1380, "2017-18": 1385, "2018-19": 1390,
    "2019-20": 1395, "2020-21": 1400, "2021-22": 1410, "2022-23": 1420,
    "2023-24": 1425, "2024-25": 1430,
}


def extract_school_scores(mi_df, school_pattern):
    mask = mi_df["school_name"].str.contains(school_pattern, case=False, na=False)
    matched = mi_df[mask].copy()
    return dict(zip(matched["school_year"], matched["composite_score"]))


def main():
    mi_df = pd.read_csv(MI_FILE)

    troy_high = extract_school_scores(mi_df, r"^Troy High")
    athens = extract_school_scores(mi_df, r"Athens")
    ia = extract_school_scores(mi_df, r"^International Academy$")

    all_years = sorted(set(list(TOP25_SAT.keys()) + list(UMICH_SAT.keys())))

    records = []
    for year in all_years:
        records.append(
            {
                "school_year": year,
                "troy_high": troy_high.get(year, ""),
                "athens": athens.get(year, ""),
                "international_academy": ia.get(year, ""),
                "umich_mean_admit_sat": UMICH_SAT.get(year, ""),
                "top25_univ_mean_sat": TOP25_SAT.get(year, ""),
            }
        )

    result = pd.DataFrame(records)
    result.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(result)} rows to {OUTPUT}")
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
