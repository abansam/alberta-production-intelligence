-- Run separately per partition to cap memory. Compare all source attributes, including nullable hours.
SELECT count(*) FROM
 (SELECT * FROM src WHERE ProductionMonth=?) s
 FULL OUTER JOIN (SELECT * FROM production WHERE month_start=?::DATE) v
 ON s.source_record=v.source_record
WHERE s.source_record IS NULL OR v.source_record IS NULL OR
 (s.FromToID,s.ProductID,s.OperatorBAID,s.OperatorName,s.ReportingFacilityID,
  s.ReportingFacilityName,s.ReportingFacilityLocation,s.ReportingFacilitySubType,
  s.FacilityMeridian,s.SubmissionDate::DATE,s.volume_tenths,s.hours,s.hours_status,
  s.hours_outside_calendar,s.multi_facility,s.well_case_corrected,s.daily_rate,s.previous_rate,s.rate_flag)
 IS DISTINCT FROM
 (v.well_id,v.product_id,v.operator_id,v.operator_name,v.facility_id,
  v.facility_name,v.facility_location,v.subtype,v.meridian,v.submission_date,
  v.volume_tenths,v.hours,v.hours_status,v.hours_outside_calendar,v.multi_facility,
  v.well_case_corrected,v.daily_rate,v.previous_rate,v.rate_flag);
