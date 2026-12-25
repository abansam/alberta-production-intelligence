# Verification record

**Snapshot window**  November 2024 through October 2026  
**Environment**  Linux, Python 3.12 and the versions in requirements.txt

## Reproduction

The full test started in a separate directory with the 24 original local archives, baseline hashes, schema and source code. It recomputed the manifest, verified the CSV payloads, rebuilt staging and clean partitions, rebuilt DuckDB and regenerated the reports. The offline-package test started directly from clean Parquet with `bash rebuild.sh --clean-inputs`. Neither test depended on re-downloading potentially revised data.

The first comparison revealed unstable ordering for zones within a month and product. The export now orders by month, product and facility zone. Only the presentation order changed.
 
After the sort fix, all 24 clean Parquet files, seven report CSVs, standalone HTML and generated Power BI project files matched the independent rebuild byte for byte. DuckDB was checked by query results, not by binary file identity.

| Control | Result | Evidence |
|---|---|---|
| Acquisition | 24 CSV hashes matched the baseline, 13,069,179 nonblank source records | [Manifest](evidence/manifest.csv) |
| Cleaning | 4,246,286 records retained, 148,260 distinct normalized well IDs | [Monthly controls](evidence/controls.csv) |
| Database | Source and business keys unique, 24 partitions matched on readback | [Database checks](evidence/sql_checks.txt) |
| Reconciliation | All 48 product-month row and volume deltas zero | [SQL reconciliation](evidence/sql_reconciliation.csv) |
| Reporting | 16,473 operator groups, 144 zone groups and 15,612 review events checked against cleaned data | [KPI checks](evidence/kpi_checks.txt) |
| Brief | Six cohort groups across two ways of grouping gas IDs, annual totals, ranks and Kakwa rates checked independently | [Verification code](scripts/brief_checks.py) |
| Excel | 816 evidence cells matched, 48 balance and 48 quality results passed, 1,040 formulas and no stored Excel errors | [Workbook checks](scripts/check_excel.py) |
| HTML | Chromium tested three pages, downloads, both products, month selection, review filters and mobile width | [Browser test](dashboard/test.py) |
| Power BI | Embedded rows matched seven report exports. Initial structural validation covered 39 files with Microsoft schema references | [Snapshot checks](evidence/dashboard_checks.txt) |

## Failure tests

- The acquisition checker rejected an unexpected header and a malformed record. Staging rejects a changed source hash.
- Before workbook export, increasing SQL tenths at Evidence I6, numeric hours at L53 and source rows at D30 separately produced CHECK on Summary. Restoring each input restored PASS.
- The workbook checks read the saved XML and formula caches. Desktop Excel on macOS was not used. The workbook ships with a fixed 48-row evidence range.
- The browser checks use an optional Playwright installation. For instructions see [Dashboard handoff](DASHBOARD.md).

## Remaining limits

Power BI Desktop still needs to refresh the embedded model, execute DAX and render the visual definitions on Windows. The screenshots show the HTML presentation only. The baseline covers public reporting and cannot verify corporate ownership, downtime, missing submissions or production outside the extract. No material has been published.
