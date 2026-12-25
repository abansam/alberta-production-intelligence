-- Run against production.duckdb, independent of any external source.
SELECT product_id,unit,count(*) AS records,count(DISTINCT well_id) AS well_ids
FROM production WHERE operator_id='0G30' GROUP BY 1,2 ORDER BY 1;

-- Compare distinct facilities with stored attribute combinations.
SELECT count(DISTINCT facility_id) AS facilities,count(*) AS versions FROM dim_facility;

-- A facility can be reported under multiple operators during the window.
SELECT count(*) AS facilities_with_multiple_operators FROM (
  SELECT facility_id FROM production GROUP BY facility_id HAVING count(DISTINCT operator_id)>1
);

SELECT month_start,facility_location,count(*) AS records
FROM production WHERE facility_id='ABBT0148372' GROUP BY 1,2 ORDER BY 1;
