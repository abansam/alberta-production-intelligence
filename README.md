# Alberta Oil & Gas Production Intelligence

**[Launch Interactive Dashboard](https://abansam.github.io/alberta-production-intelligence/) · [Executive Summary (PDF)](brief/Alberta-Production-Brief.pdf) · [Excel Reconciliation](excel/Alberta-Reconciliation.xlsx)**

An independent analysis of Alberta's oil and gas production using 24 months of public Petrinex data, with a focus on operator performance, production trends, data governance and reporting accuracy.

**Technology:** Python · Pandas · SQL · DuckDB · Excel · HTML · JavaScript

| Source records | Production records | Well identifiers | Reporting operators |
|---:|---:|---:|---:|
| 13,069,179 | 4,246,286 | 148,260 | 434 |

[![Interactive Dashboard](dashboard/Overview.png)](https://abansam.github.io/alberta-production-intelligence/)

## Explore the dashboard

[Open the live dashboard](https://abansam.github.io/alberta-production-intelligence/) — no installation or login required.

1. Select natural gas and October 2026. Find ARC in sixth place on the operator leaderboard.
2. Open Operations and select decreases to review ARC’s 39 flagged observations. The annual comparison remains fixed.
3. On Data quality, compare numeric hours coverage with core field completeness. The two measures answer different questions.

## Findings

ARC-operated facilities reported **8.36% more gas** in the 12 months ending October 2026 than in the previous 12 months. Restricting the comparison to IDs reported only under ARC during the full study window brings the increase to **0.19%**. This sensitivity check does not establish asset transfers.

At Kakwa 10-16-062-04W6, 25 well IDs triggered decrease flags in October 2026 while the facility’s total daily rate rose **1.36%** from September. Check producing hours and assignment changes before diagnosing downtime. Across ARC’s October gas decreases, 35 hours fields were blank and four were masked.

The [supporting queries](sql/brief.sql) and [cohort totals](brief/cohorts.csv) show the calculation. The [KPI notes](KPIS.md) distinguish operator history from the separate comparison of IDs entering or leaving the ARC reporting population.

## Explore the work

| Question | Where to look |
|---|---|
| Which controls catch duplicated or missing rows? | [Validation rules](VALIDATION.md) and [test results](QA.md) |
| How do the dimensions preserve historical reporting? | [Database guide](DATABASE.md) and [star schema](sql/model.sql) |
| How can a reviewer trace a monthly difference? | [Excel guide](excel/README.md) and [SQL balances](evidence/sql_reconciliation.csv) |
| How do the operational and governance pages look? | [Operations](dashboard/Operations.png) and [Data quality](dashboard/Quality.png) |

The screenshots show the offline HTML dashboard. The separate Power BI project contains editable PBIR pages, a semantic model and DAX measures. Desktop refresh and rendering remain unverified. No public dashboard or service connection is required.

## Data and scope

[Petrinex Alberta Public Data](https://www.petrinex.ca/public-data/apd/) supplies the conventional volumetric CSVs. The [source guide](https://petrinex.ca/media/4gfhoah5/pd_conventional_volumetrics_report.pdf) defines activities, confidentiality and units. Of 13,069,179 records, 4,246,286 report PROD for GAS or OIL. The reporting grain is one month, facility, well identifier and product. All 48 monthly product totals reconcile to integer tenths.

GAS uses thousands of cubic metres. OIL includes crude oil and crude bitumen in cubic metres. The public extract excludes separate oil sands and waste plant reporting. These results describe the included Alberta facility records. They do not establish corporate net production, sales, reserves or verified operational failures.

## Reproduce

Use Python 3.12, curl and the pinned packages. Run from the repository root in a fresh directory. The source package includes a standalone HTML snapshot and excludes raw archives, the database, intermediate tables and the generated Power BI folder. The full offline package includes the clean partitions, DuckDB database and both dashboard formats.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash rebuild.sh
```

The [baseline](evidence/baseline.csv) records hashes of the original decompressed CSVs. Petrinex can revise earlier months. If a hash differs, inspect the revision before refreshing any historical claims. A revised source may prevent exact reproduction. Keep the baseline intact for comparisons.

With the full offline package, run `bash rebuild.sh --clean-inputs` to rebuild from the included Parquet files without accessing Petrinex. Use `bash rebuild.sh --offline` only with all original archives cached in data/raw. These commands regenerate local outputs and dashboard definitions. Work in a copy if you have made changes. The PDF, screenshots and workbook are dated snapshots. The script verifies the workbook against the exported evidence and leaves it unchanged.

**Abansam Mammarappalli** · Computer Science, University of Calgary · Independent portfolio project using public data. No affiliation with ARC Resources or Petrinex.

## Attribution

Petrinex source data © Government of Alberta, Crown copyright. See the [data notice](NOTICE.md) for scope and terms.
