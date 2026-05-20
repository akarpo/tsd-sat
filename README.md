# tsd-sat

SAT score analysis for Michigan high schools (Troy High, Troy Athens, International Academy) benchmarked against Top-25 university admission standards and University of Michigan admission data.

Also includes statewide SAT score compilations with percentile rankings for Colorado, Connecticut, Illinois, and Michigan.

## Key Finding

The gap between top Michigan high school average SAT scores and Top-25 university admission thresholds is widening — from both directions. Troy High's composite declined from ~1227 to ~1194 while Top-25 admission midpoints climbed from ~1505 to ~1540. Even International Academy, the #1 school in Michigan (1335), sits well below the 25th-percentile floor of most Top-25 schools (~1500).

## Data Files

### Primary analysis

| File | Description |
|------|-------------|
| `troy_vs_top25_comparison.csv` | Year-by-year table: Troy High, Athens, International Academy, UMich admission midpoint, and Top-25 admission midpoint (2004–2025) |
| `all_states_sat_scores.csv` | Combined dataset for CO, CT, IL, MI with school-level composite, ERW, Math scores and percentile rankings |

### Per-state data

| File | State | Years | Schools/yr |
|------|-------|-------|------------|
| `michigan_sat_scores.csv` | Michigan | 2016-17 to 2024-25 | ~860 |
| `illinois_sat_scores.csv` | Illinois | 2018-19 to 2024-25 | ~640 |
| `colorado_sat_scores.csv` | Colorado | 2018-19 to 2024-25 | ~500 |
| `connecticut_sat_scores.csv` | Connecticut | 2018-19 to 2024-25 | ~310 |
| `delaware_sat_scores.csv` | Delaware | 2018-19 to 2024-25 | ~45 |
| `rhode_island_sat_scores.csv` | Rhode Island | 2018-19 to 2024-25 | ~65 |

### Column definitions

All per-state files share this schema:

| Column | Description |
|--------|-------------|
| `school_year` | e.g. `2024-25` |
| `district` | School district name |
| `school_name` | School building name |
| `erw_score` | Mean Evidence-Based Reading & Writing score (200–800) |
| `math_score` | Mean Math score (200–800) |
| `composite_score` | ERW + Math (400–1600) |
| `n_tested` | Number of students assessed |

`all_states_sat_scores.csv` adds `state` and `percentile_rank` (within state and year).

## Data Sources

| State | Source | Method |
|-------|--------|--------|
| **Michigan** | [mischooldata.org](https://www.mischooldata.org) K-12 Data Files (College Readiness) | Bulk CSV via email-based export API |
| **Illinois** | [ISBE Report Card Data Library](https://www.isbe.net/ilreportcarddata) | XLSX downloads (SAT tab for 2019–2024; ACT tab for 2025, concorded to SAT) |
| **Colorado** | [CDE SAT/PSAT Data](https://ed.cde.state.co.us/assessment/sat-psat/sat-psat-data) | XLSX downloads (District and School Summary Achievement Results) |
| **Connecticut** | [EdSight](https://public-edsight.ct.gov) | CSV export via SAS Stored Process endpoint |
| **Delaware** | [data.delaware.gov](https://data.delaware.gov/Education/Student-Assessment-Performance/ms6b-mt82) | Socrata API (SoQL queries) |
| **Rhode Island** | [RIDE Assessment Data Portal](https://www3.ride.ri.gov/ADP) | Quick Report XLSX downloads |
| **UMich admission** | [UMich Common Data Sets](https://obp.umich.edu/campus-statistics/common-data-set/) | Manual compilation of 25th/75th percentile midpoints |
| **Top-25 admission** | Harvard Crimson surveys, Common Data Sets, IPEDS | Estimated mean midpoint across Top-10 private universities |

## Notes

- **SAT scale change (2016):** Pre-2016 scores are old SAT Critical Reading + Math (max 1600), concorded to new SAT equivalent using College Board concordance tables. New SAT (2016+) is ERW + Math (max 1600).
- **COVID gaps:** No state assessment data exists for 2019-20 (testing canceled). Connecticut also has no 2020-21 data.
- **Illinois ACT switch:** Illinois switched from SAT to ACT as its state assessment in 2024-25. That year's data uses ACT scores concorded to SAT equivalents via the College Board 2018 concordance table (marked with `source=ACT (concorded)`).
- **International Academy:** Reported as a single entity in Michigan state data. Encompasses all IA campuses (Bloomfield Hills, Okma, East/Baker).
- **School means vs. individual scores:** These are school-level averages, not individual student scores. A school with mean 1200 and SD ~150 would have roughly 15-20% of students scoring above 1400.

## Scripts

See `scripts/` for the Python processing code used to download, parse, and standardize the data from each state's portal.

## Built with

Data collection and analysis performed using [Claude Code](https://claude.ai/claude-code).
