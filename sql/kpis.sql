-- Each comparison joins the exact prior calendar month one year earlier.
CREATE OR REPLACE VIEW executive_monthly AS
WITH totals AS (
 SELECT month_start,product_id,unit,sum(volume) AS volume,
        count(DISTINCT well_id) FILTER(volume>0) AS active_ids,
        sum(volume)/max(calendar_days) AS daily_rate
 FROM production GROUP BY 1,2,3
)
SELECT t.*,t.daily_rate/nullif(t.active_ids,0) AS daily_per_active_id,
       y.volume AS prior_year_volume,100*(t.volume/nullif(y.volume,0)-1) AS yoy_pct
FROM totals t LEFT JOIN totals y ON t.product_id=y.product_id
 AND t.month_start=y.month_start+INTERVAL '1 year';

CREATE OR REPLACE VIEW operator_monthly AS
WITH totals AS (
 SELECT month_start,product_id,unit,operator_id,operator_name,sum(volume) AS volume,
        count(DISTINCT well_id) FILTER(volume>0) AS active_ids,
        sum(volume)/max(calendar_days) AS daily_rate
 FROM production GROUP BY 1,2,3,4,5
), ranked AS (
 SELECT *,rank() OVER (PARTITION BY month_start,product_id ORDER BY volume DESC) AS volume_rank,
        100*volume/nullif(sum(volume) OVER (PARTITION BY month_start,product_id),0) AS share_pct
 FROM totals
)
SELECT t.*,t.daily_rate/nullif(t.active_ids,0) AS daily_per_active_id,
       y.volume AS prior_year_volume,y.volume_rank AS prior_year_rank,
       100*(t.volume/nullif(y.volume,0)-1) AS yoy_pct
FROM ranked t LEFT JOIN ranked y ON t.operator_id=y.operator_id AND t.product_id=y.product_id
 AND t.month_start=y.month_start+INTERVAL '1 year';

CREATE OR REPLACE VIEW region_monthly AS
SELECT month_start,product_id,unit,'W'||meridian AS facility_zone,
       sum(volume) AS volume,count(DISTINCT well_id) FILTER(volume>0) AS active_ids,
       sum(volume)/max(calendar_days) AS daily_rate
FROM production GROUP BY 1,2,3,4;

-- Single-facility, same operator and same facility, adjacent months only.
CREATE OR REPLACE VIEW well_performance AS
SELECT month_start,product_id,unit,operator_id,facility_id,well_id,volume,daily_rate,
       previous_rate,100*(daily_rate/nullif(previous_rate,0)-1) AS mom_rate_pct,
       daily_rate-previous_rate AS daily_change,rate_flag,hours,hours_status,
       hours_outside_calendar,multi_facility,source_record
FROM production;

CREATE OR REPLACE VIEW quality_monthly AS
SELECT month_start,product_id,count(*) AS records,
 count(*) FILTER(volume IS NOT NULL AND well_id<>'' AND operator_id<>'' AND facility_id<>'') AS complete_core,
 count(*)-count(DISTINCT (facility_id,well_id)) AS excess_keys,
 count(*) FILTER(hours_status='blank') AS blank_hours,
 count(*) FILTER(hours_status='masked') AS masked_hours,
 count(hours) AS reported_hours,count(*) FILTER(hours_outside_calendar) AS calendar_review,
 count(*) FILTER(multi_facility) AS multi_facility_rows,
 count(*) FILTER(well_case_corrected) AS normalized_rows,
 count(*) FILTER(previous_rate>0) AS comparable,
 count(*) FILTER(rate_flag='drop') AS drops,count(*) FILTER(rate_flag='rise') AS rises,
 100.0*complete_core/records AS core_complete_pct,100.0*reported_hours/records AS hours_reported_pct,
 100.0*(drops+rises)/nullif(comparable,0) AS review_pct
FROM production GROUP BY 1,2;

-- An internal reporting gap ends when a well/product reappears.
CREATE OR REPLACE VIEW gap_monthly AS
WITH seen AS (SELECT DISTINCT well_id,product_id,month_start FROM production),
history AS (
 SELECT *,date_diff('month',lag(month_start) OVER
 (PARTITION BY well_id,product_id ORDER BY month_start),month_start)-1 AS skipped
 FROM seen
)
SELECT month_start,product_id,count(*) FILTER(skipped>0) AS returning_after_gap,
       sum(greatest(skipped,0)) AS unobserved_months
FROM history GROUP BY 1,2;

-- Full-year portfolio bridge. Aggregate to well/product before assigning cohorts.
CREATE OR REPLACE VIEW arc_bridge AS
WITH periods AS (
 SELECT product_id,unit,well_id,
 coalesce(sum(volume) FILTER(operator_id='0G30' AND month_start<'2025-11-01'),0) AS prior_vol,
 coalesce(sum(volume) FILTER(operator_id='0G30' AND month_start>='2025-11-01'),0) AS current_vol,
 bool_or(operator_id<>'0G30' AND month_start<'2025-11-01') AS other_prior,
 bool_or(operator_id<>'0G30' AND month_start>='2025-11-01') AS other_current
 FROM production WHERE month_start BETWEEN '2024-11-01' AND '2026-10-01'
 GROUP BY 1,2,3
), classified AS (
 SELECT *,CASE WHEN prior_vol>0 AND current_vol>0 THEN 'Continuing'
 WHEN prior_vol=0 AND other_prior THEN 'Entering - seen with another operator'
 WHEN prior_vol=0 THEN 'Entering - no prior observation'
 WHEN other_current THEN 'Leaving - seen with another operator'
 ELSE 'Leaving - no current observation' END AS cohort
 FROM periods WHERE prior_vol>0 OR current_vol>0
)
SELECT product_id,unit,cohort,count(*) AS well_ids,sum(prior_vol) AS prior_volume,
 sum(current_vol) AS current_volume,sum(current_vol-prior_vol) AS volume_change
FROM classified GROUP BY 1,2,3;
