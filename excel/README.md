# Monthly reconciliation workbook

Open Alberta-Reconciliation.xlsx in Excel. Start on Summary. One check covers each product and month on each of two working tabs. The blue cells on Evidence contain a static snapshot. No credentials, macros or live connections are needed.

1. Balance compares clean against source, SQL against clean and the dashboard export against SQL. Count differences, volume differences and duplicate excess must all equal zero. Product and month must match the expected order. The report volume is rounded to the original tenth after conversion.
2. Quality compares numeric, blank and masked hours against the record count and checks basic flag bounds. A blank review percentage means no eligible prior comparison. Blank hours remain visible even when the accounting check passes.
3. A CHECK warrants tracing that row’s product and month on Evidence. Match the fields to the files listed on Summary. The baseline manifest supplies the originating download URL.
4. For a controlled demonstration, change Evidence I6 by one on a copy. Both the SQL and report differences should move. Undo the change to restore PASS.

## Refresh

Run python scripts/workbook_inputs.py after recalculating the SQL reports. Evidence.tsv contains 48 rows without a header. To compare a replacement snapshot, work on a copy. Format the month and product destination columns as text. Import the TSV as tab-delimited with the first two columns as text, then paste values only into Evidence B6:R53. Preserve GAS before OIL and ascending months. Check both working tabs before saving. Do not sort individual columns.

The supplied Python check reads the delivered file’s stored results. It is not an Excel calculation engine. A changed period range requires new expected keys and an updated workbook. The balance tests detect differences between stages. They cannot detect a common error present in every input.
