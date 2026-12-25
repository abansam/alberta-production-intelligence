-- Gas volumes in source thousands of cubic metres. Each ID appears once per lens.
WITH wells AS (
 SELECT well_id, bool_or(operator_id <> '0G30') AS another_operator,
 count(DISTINCT month_start) FILTER(operator_id='0G30') AS arc_months,
 coalesce(sum(volume) FILTER(operator_id='0G30' AND month_start<'2025-11-01'),0) AS prior,
 coalesce(sum(volume) FILTER(operator_id='0G30' AND month_start>='2025-11-01'),0) AS recent
 FROM production WHERE product_id='GAS' GROUP BY 1
), groups AS (
 SELECT *, 'Operator history' AS lens,
 IF(another_operator,'Also reported elsewhere','ARC only') AS segment FROM wells WHERE arc_months>0
 UNION ALL
 SELECT *, 'Observation history', CASE WHEN prior=0 THEN 'Entering'
 WHEN recent=0 THEN 'Leaving' WHEN arc_months=24 THEN 'All 24 months'
 ELSE 'Both years, partial history' END FROM wells WHERE arc_months>0
)
SELECT lens,segment,count(*) AS ids,sum(prior) AS prior_000m3,sum(recent) AS recent_000m3,
 sum(recent-prior) AS change_000m3 FROM groups GROUP BY 1,2 ORDER BY 1,2;

-- October review population. Hours exclusions are counted on the gas record alone.
SELECT count(*) AS records, count(*) FILTER(previous_rate>0) AS comparable,
 count(*) FILTER(rate_flag='drop') AS drops,count(*) FILTER(rate_flag='rise') AS rises,
 count(*) FILTER(rate_flag='drop' AND hours_status='blank') AS blank_hours_on_drops,
 count(*) FILTER(rate_flag='drop' AND hours_status='masked') AS masked_hours_on_drops
FROM production WHERE month_start='2026-10-01' AND operator_id='0G30' AND product_id='GAS';

-- All facility volume, including observations ineligible for rate screening.
SELECT month_start,facility_id, count(DISTINCT well_id) AS ids,
 sum(volume)/max(calendar_days) AS daily_000m3,
 count(*) FILTER(rate_flag='drop') AS drops, count(*) FILTER(rate_flag='rise') AS rises
FROM production WHERE product_id='GAS' AND month_start>='2026-09-01'
 AND facility_id='ABBT0155023' GROUP BY 1,2 ORDER BY 1;
