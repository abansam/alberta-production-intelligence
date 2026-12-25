# Data dictionary

## Source and grain

Petrinex Alberta conventional volumetrics, November 2024 to October 2026. The data pipeline selects ActivityID = PROD and ProductID in GAS or OIL. The acquisition header is stored in [schema.csv](evidence/schema.csv). [The source guide](https://petrinex.ca/media/4gfhoah5/pd_conventional_volumetrics_report.pdf) defines the original 30 columns. The table below covers the retained analytical fields and their lineage.

One row in the DuckDB production view represents one reporting month × facility ID × well ID × product. The pair month_start and source_record locates the source row independently of this business key.

| SQL field | Type | Source or calculation | Interpretation |
|---|---|---|---|
| month_start | Date | ProductionMonth plus day 01 | Production period, independent of filing date |
| calendar_days | Integer | Last day number of production month | Denominator for calendar rates |
| product_id | Text | ProductID | GAS or OIL |
| unit | Text | Product lookup | GAS in 1,000 m³ and OIL in m³, including crude bitumen |
| operator_id | Text | OperatorBAID | Reporting facility operator that month. Preserve leading zeros. |
| operator_name | Text | OperatorName | Name as reported for that operator |
| facility_id | Text | ReportingFacilityID | Reporting location identifier, distinct from a well ID |
| facility_name | Text | ReportingFacilityName | Reported facility name |
| subtype | Text | ReportingFacilitySubType | Petrinex facility classification code |
| facility_location | Text | ReportingFacilityLocation | Survey location string as supplied |
| meridian | Text | FacilityMeridian | 4, 5 or 6 in this snapshot, grouped as W4, W5 and W6 |
| well_id | Text | FromToID | Trimmed uppercase ABWI identifier. A reporting ID does not necessarily identify a separate physical well. |
| volume_tenths | Integer | Volume × 10 | Exact basis for reconciliation |
| volume | Decimal | volume_tenths ÷ 10 | Monthly quantity in the product unit |
| daily_rate | Number | volume ÷ calendar_days | Monthly average per calendar day |
| hours | Nullable integer | Hours | Numeric reported hours. Never aggregate across products. |
| hours_status | Text | Hours | reported, blank or masked. Three source asterisks indicate masking. |
| hours_outside_calendar | Boolean | Numeric hours outside 0 to 24 × calendar_days | Screening flag, including possible clock changes |
| multi_facility | Boolean | Multiple facilities for one well, product and month | Included in totals, excluded from rate comparisons |
| well_case_corrected | Boolean | Trimmed FromToID differs from uppercase form | Tracks capitalization changes |
| previous_rate | Nullable number | Matched prior calendar month | Requires unchanged operator and facility with one facility in each month |
| rate_flag | Text | Comparison of calendar-day rates | drop, rise or empty. Empty includes ineligible observations. |
| submission_date | Date | SubmissionDate | Filing date in the downloaded version |
| source_record | Integer | Ordinal in decompressed CSV | One-based data record excluding header and blank lines |

## Model keys

The fact table stores month_key as YYYYMM, product_key as 1 for GAS and 2 for OIL, and generated integer keys for operator, well and facility. The facility key tracks the combination of ID, name, subtype, location and meridian. Count distinct business IDs across versions. See [model notes](DATABASE.md).

## Controls and reporting outputs

| Files or views | Grain | What the fields measure |
|---|---|---|
| baseline and manifest | Production month | Baseline and rerun SHA-256 of decompressed CSV, byte size, nonblank record count, blank lines, source URL, PROD counts, non-ABWI count, linked distinct IDs, ARC subset and masked hours |
| controls and sql_reconciliation | Month × product | Record counts and volume tenths before cleaning, after cleaning and after SQL joins. Deltas equal later minus earlier. |
| executive_monthly | Month × product | Distinct positive-volume IDs, quantity, rate, rate per ID and same-month annual change |
| operator_monthly | Month × product × reporting operator | Volume rank, prior-year rank, activity and share of the selected product total |
| region_monthly | Month × product × facility meridian | Volume, rate and active IDs by survey zone |
| gap_monthly | Month of return × product | Count of returning IDs and sum of preceding unobserved months |
| quality_monthly | Month × product | Core field presence, excess keys, hours disclosure, eligibility and review counts |
| rate_review | Flagged source record | Prior/current daily rate, signed change and direction |
| arc_bridge | Product × ARC observation group | Positive volume in prior, current or both 12-month windows plus reporting elsewhere in the opposite window |
| brief/cohorts.csv | Gas × grouping method × group | Two alternative partitions of ARC gas IDs. Another operator anywhere in 24 months and months observed under ARC answer different questions. Never sum both grouping methods. |

CSV percentage columns use percentage points on a 0–100 scale for shares, and signed percentage changes for growth. Excel percentage formulas store ratios. For calculation windows, eligibility and division-by-zero handling see [KPI definitions](KPIS.md).
