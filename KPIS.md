# Production measures and dashboard inputs

**Decision question** | Did gas growth come from well IDs already reporting under ARC, or from changes in the reporting population?

For the twelve months ending October 2026, ARC-operated facilities reported 7.469 billion m³ of gas versus 6.893 billion m³ the previous year. Growth of 8.36% masks a 7.39% decrease for IDs present under ARC in both years. Check reporting duration and operating hours before interpreting the continuing group's change as physical decline.

| ARC gas cohort | IDs | Change in million m³ |
|---|---:|---:|
| Continuing | 1,426 | −508.1901 |
| Entering, no prior observation | 114 | +1,036.5069 |
| Entering, previously seen with another operator | 35 | +64.5752 |
| Leaving, no current observation | 35 | −15.0490 |
| Leaving, now seen with another operator | 1 | −1.2965 |
| Total change | 1,611 unique IDs across both periods | +576.5465 |

The comparison covers November 2024 to October 2025 and November 2025 to October 2026. Positive ARC volume at any point in a window qualifies. The operator test checks the opposite window for the same ID and product. Neither a first observation nor a change of operator proves drilling, an acquisition or a sale. Continuing IDs can have different numbers of producing months.

## SQL views and export guide

The views in sql/kpis.sql run against the included DuckDB file. The reports folder contains CSV snapshots named after the views, except that rate_review is the flagged subset of well_performance. Use the CSVs for import. Set operator_id, facility_id and well_id to text. Parse month_start as a date. Percentages already use a 0–100 scale. Keep the two products separate. GAS uses thousands of cubic metres. OIL uses cubic metres and includes crude bitumen.

| View | Row definition | Metric and use |
|---|---|---|
| executive_monthly | Month × product | Reported volume, daily rate, active ID count, average daily rate per active ID and same-month annual change |
| operator_monthly | Month × product × reporting operator | Descending volume rank with tied ranks, operator volume divided by all included volume, prior-year rank and volume, productivity |
| region_monthly | Month × product × facility meridian | W4, W5 and W6 describe facility survey zones. They do not identify geological plays or well coordinates. |
| well_performance | Month × product × well ID × facility | Change in daily rate against the preceding eligible month and flags for review |
| quality_monthly | Month × product | Core completeness, excess keys, hour coverage, normalization, multi-facility rows and change flags |
| gap_monthly | Reappearance month × product | IDs returning after a gap and sum of months unobserved during those gaps |
| arc_bridge | Product × ARC reporting cohort | Unique IDs, prior and current volume, current less prior volume across fixed annual windows |

### Calculation rules

- Active IDs are distinct reporting identifiers with positive volume within the selected product and grouping. Distinct counts cannot be summed across groups. Compute them from the base data for a new grouping.
- Daily rate is monthly volume divided by calendar days. Divide again by active IDs for daily productivity. Longer windows require summed volume and the corresponding calendar day count.
- Year-over-year change is 100 × (current volume / same month last year − 1). Missing baselines stay blank. Compare annual totals directly for annual changes. Do not average monthly percentages.
- Dataset share uses the full included product-month, even when displaying only a shortlist. Operator means the reporting facility operator. No company net entitlement or complete provincial market share is inferred.
- Monthly well rate change uses the same operator and facility and excludes multi-facility cases in either month. Negative values are decreases. Review candidates must also meet the relative and absolute change tests in VALIDATION.md. These are screening signals, not reservoir decline estimates.
- Core completeness checks volume and the well, operator and facility identifiers on included rows. Excess keys count records beyond the first per well and facility within a product-month. Numeric hours coverage divides reported hours rows by all rows. Masked and blank hours remain separate. Review rate divides flags by comparable records only.
- Gaps exclude time outside the first and last observations. The gap table assigns the entire interval to the month of return. It cannot prove a missing submission.

## Rebuild and audit

With the environment from DATABASE.md active, run `python scripts/kpis.py` after the base database build. This refreshes the SQL views, CSVs and evidence/kpi_checks.txt. Run `python scripts/check_kpis.py` to independently check the exports against the clean Parquet and validation files. A base database rebuild removes reporting views until the KPI script runs again.

For a quick SQL check, query the included file.

```sql
SELECT operator_name, volume_rank, share_pct, yoy_pct
FROM operator_monthly
WHERE month_start = DATE '2026-10-01' AND product_id = 'GAS'
ORDER BY volume_rank, operator_id LIMIT 10;
```
