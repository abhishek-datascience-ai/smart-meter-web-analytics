-- 1. Total row count
SELECT COUNT(*) AS total_rows
FROM smart_meter_readings;

-- 2. Distinct meters
SELECT COUNT(DISTINCT meter_id) AS distinct_meters
FROM smart_meter_readings;

-- 3. Time range
SELECT
    MIN(reading_timestamp) AS min_timestamp,
    MAX(reading_timestamp) AS max_timestamp
FROM smart_meter_readings;

-- 4. Null checks
SELECT
    SUM(CASE WHEN meter_id IS NULL THEN 1 ELSE 0 END) AS null_meter_id,
    SUM(CASE WHEN reading_timestamp IS NULL THEN 1 ELSE 0 END) AS null_reading_timestamp,
    SUM(CASE WHEN consumption_kwh IS NULL THEN 1 ELSE 0 END) AS null_consumption_kwh
FROM smart_meter_readings;

-- 5. Duplicate interval check
SELECT
    meter_id,
    reading_timestamp,
    COUNT(*) AS duplicate_count
FROM smart_meter_readings
GROUP BY meter_id, reading_timestamp
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC;

-- 6. Negative consumption values
SELECT *
FROM smart_meter_readings
WHERE consumption_kwh < 0
ORDER BY reading_timestamp ASC;