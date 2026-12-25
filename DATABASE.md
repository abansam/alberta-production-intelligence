# Production database

Open `database/production.duckdb` with DuckDB. The six physical tables and the `production` view are self-contained. The build and checks use Python 3.12 and DuckDB 2.0.1. No server or credentials are needed.

## Run locally on a Mac

Unzip the package. Open Terminal, type `cd `, drag the alberta folder into Terminal, and press Return. With Python 3.12 installed, run the following from that folder.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/database.py --verify
python - <<'PY'
import duckdb
with duckdb.connect('database/production.duckdb', read_only=True) as db:
    db.sql("SELECT count(*) AS records, count(DISTINCT well_id) AS well_ids FROM production WHERE operator_id='0G30'").show()
PY
```

Expect 36,672 records and 1,611 distinct reporting well IDs across the 24 months. A well can report both products. Do not sum distinct counts across products or months.

To rebuild from the included Parquet files, run `python scripts/database.py`. The builder verifies a temporary database before replacing the local database. It regenerates evidence/sql_checks.txt and evidence/sql_reconciliation.csv. For additional queries see sql/inspect.sql.

## Star schema

Each fact represents one month × facility ID × well ID × product. The source locator is month plus source_record. Each dimension connects to the fact through its named integer primary key. The build checks relationships and fact uniqueness on the snapshot. It does not enforce foreign keys for later manual edits. Treat the file as read-only and rebuild it from inputs.

| Dimension | Key | Business meaning |
|---|---|---|
| dim_month | month_key | YYYYMM, month start and calendar days |
| dim_product | product_key | GAS or OIL, name and reporting unit |
| dim_operator | operator_key | Reporting business associate code and name |
| dim_facility | facility_key | Distinct facility ID, name, subtype, location and meridian combination |
| dim_well | well_key | Normalized reporting well identifier |

The operator key lives on the fact. Across the window, 2,151 facility IDs appear under multiple operators. This observation alone does not establish a sale. The 16,265 distinct facilities yield 16,266 dimension rows. ABBT0148372 has one location string through December 2024 and another from January 2025. Both are preserved. Count distinct facility_id for facility counts. Use business IDs across rebuilds because generated integer keys can change.

The production view restores readable fields and converts exact integer tenths to decimal volume. Group by product and unit before aggregation. GAS is measured in thousands of cubic metres and OIL in cubic metres. The latter includes crude bitumen. See VALIDATION.md for rate, missingness and exception rules.

## Release checks

The verifier reopens the database read-only. It checks total counts before and after joins, uniqueness at the source and business grains, and reconciles each product-month to source controls. A full outer join by source record within each month compares every reconstructed value with the clean input, including missing hours and prior rates. The diagnostic queries in sql/inspect.sql work without the source files. The reconciliation and round-trip queries require the verifier's temporary inputs.
