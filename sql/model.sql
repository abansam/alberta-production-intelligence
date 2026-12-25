-- Input is a temporary view over the validated monthly partitions.
CREATE TABLE dim_month AS
SELECT DISTINCT replace(ProductionMonth,'-','')::INTEGER AS month_key,
       (ProductionMonth||'-01')::DATE AS month_start,
       day(last_day(month_start))::SMALLINT AS calendar_days
FROM src ORDER BY 1;
ALTER TABLE dim_month ADD PRIMARY KEY(month_key);

CREATE TABLE dim_product(product_key SMALLINT PRIMARY KEY, product_id VARCHAR UNIQUE,
                         product_name VARCHAR, unit VARCHAR);
INSERT INTO dim_product VALUES (1,'GAS','Gas','1000 m3'), (2,'OIL','Crude oil and crude bitumen','m3');

CREATE TABLE dim_operator AS
SELECT row_number() OVER (ORDER BY OperatorBAID,OperatorName)::INTEGER AS operator_key,
       OperatorBAID AS operator_id, OperatorName AS operator_name
FROM (SELECT DISTINCT OperatorBAID,OperatorName FROM src);
ALTER TABLE dim_operator ADD PRIMARY KEY(operator_key);

CREATE TABLE dim_well AS
SELECT row_number() OVER (ORDER BY FromToID)::INTEGER AS well_key, FromToID AS well_id
FROM (SELECT DISTINCT FromToID FROM src);
ALTER TABLE dim_well ADD PRIMARY KEY(well_key);

-- Keep each reported combination of attributes. A facility ID can recur.
CREATE TABLE dim_facility AS
SELECT row_number() OVER (ORDER BY facility_id,facility_name,subtype,facility_location,meridian)::INTEGER AS facility_key, *
FROM (SELECT DISTINCT ReportingFacilityID AS facility_id, ReportingFacilityName AS facility_name,
      ReportingFacilitySubType AS subtype, ReportingFacilityLocation AS facility_location,
      FacilityMeridian AS meridian FROM src);
ALTER TABLE dim_facility ADD PRIMARY KEY(facility_key);

CREATE TABLE fact_production AS
SELECT m.month_key,p.product_key,o.operator_key,f.facility_key,w.well_key,
       s.volume_tenths, s.hours, s.hours_status, s.hours_outside_calendar,
       s.multi_facility, s.well_case_corrected, s.previous_rate, s.rate_flag,
       s.SubmissionDate::DATE AS submission_date, s.source_record::INTEGER AS source_record
FROM src s
JOIN dim_month m ON m.month_key=replace(s.ProductionMonth,'-','')::INTEGER
JOIN dim_operator o ON o.operator_id=s.OperatorBAID AND o.operator_name=s.OperatorName
JOIN dim_product p ON p.product_id=s.ProductID
JOIN dim_well w ON w.well_id=s.FromToID
JOIN dim_facility f ON f.facility_id=s.ReportingFacilityID AND f.facility_name=s.ReportingFacilityName
 AND f.subtype=s.ReportingFacilitySubType AND f.facility_location=s.ReportingFacilityLocation
 AND f.meridian=s.FacilityMeridian
ORDER BY month_key,source_record;

CREATE VIEW production AS
SELECT m.month_start,m.calendar_days,p.product_id,p.unit,o.operator_id,o.operator_name,
       f.facility_id,f.facility_name,f.subtype,f.facility_location,f.meridian,w.well_id,
       a.volume_tenths,(a.volume_tenths * 0.1)::DECIMAL(18,1) AS volume,
       a.volume_tenths/(10*m.calendar_days) AS daily_rate,
       a.hours,a.hours_status,a.hours_outside_calendar,a.multi_facility,
       a.well_case_corrected,a.previous_rate,a.rate_flag,a.submission_date,a.source_record
FROM fact_production a
JOIN dim_month m USING(month_key)
JOIN dim_product p USING(product_key)
JOIN dim_operator o USING(operator_key)
JOIN dim_facility f USING(facility_key)
JOIN dim_well w USING(well_key);
