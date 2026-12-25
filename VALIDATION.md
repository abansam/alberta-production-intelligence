# Validation and interpretation

## Scope and lineage

One row represents a production month, reporting facility ID, normalized well ID and product. Only PROD with OIL or GAS enters the dataset. The source_record field is the one-based nonblank data record after the header in the original monthly CSV. Join to the acquisition manifest by ProductionMonth for the URL and hash.

Identifier columns are text, including OperatorBAID. FromToID is uppercased after trimming. well_case_corrected records case changes. The reporting facility name, subtype, location and meridian describe the facility. SubmissionDate is kept as source text. OperatorName refers to the reporting operator in that month.

## Units and controls

Divide volume_tenths by 10 to get m³ for OIL (crude oil and crude bitumen) or thousands of m³ for GAS. Never add the two products. Integer storage keeps source precision through summation. daily_rate divides the converted amount by the month's calendar days. It is not an on-stream rate.

Staging checks file hashes and row counts. Cleaning stops on a missing key, duplicate at the defined grain, unexpected ID format or volume outside the observed nonnegative one-decimal format. A future correction with negative volume requires source review. Controls reconcile both row counts and exact tenths by month and product. Verification reopens all partitions and compares identifiers, source references and volumes against staged rows.

hours is nullable. hours_status separates reported numbers, blanks and masked values. hours_outside_calendar flags numeric values outside zero through calendar days × 24. Do not sum hours across products. Missing hours do not invalidate reported volumes.

## Review queues

- multi_facility flags every row where a well ID and product appear at multiple facilities that month. Keep the reported volumes. Count distinct well IDs when counting wells.
- gaps.csv lists internal breaks between observations of the same well ID and product across all facilities. It excludes time before first and after last appearance. An absent row may reflect no production or limited disclosure. No zeros are filled.
- review.csv compares only adjacent months with one facility per well/product in both months, unchanged facility and operator IDs and positive prior rate. previous_rate is empty without a match. For each product and month, the absolute daily rate change must reach the 99th percentile of eligible changes and the rate must drop at least 50% or at least double. rate_flag is drop, rise or blank. change_pct uses prior daily rate as denominator.
- These thresholds are project choices to prioritize large, material changes. They are not regulator or employer standards. Start with the largest absolute changes, then check hours, adjacent months, facility changes and source revisions. No flagged volumes were removed. A flag alone cannot establish a data error or operating failure.

## Snapshot findings · November 2024 to October 2026

The 48 month/product controls reconcile exactly. All 4,246,286 selected rows passed, covering 148,260 distinct normalized well IDs. One ID required uppercase normalization in 24 records. There were no duplicates at the full reporting grain. Removing facility from that grain would flag 2,388 rows for potential duplication.

There were 1,360,417 blank hours and 2,692 masked hours. All 441 records in hours_review.csv show 721 hours in November (281 in 2024 and 160 in 2025). A seasonal clock change is a possible explanation. Confirm reporting conventions before classifying these as errors.

There were 44,278 internal gaps spanning 121,518 unobserved well-product months. Among 3,963,524 comparable rows, 6,380 decreases and 9,232 increases met both screening thresholds. Of these, 771 were associated with operator 0G30. These counts describe events and can include the same well ID more than once.

See the [verification record](QA.md) for independent checks, reproducibility and outstanding platform tests.
