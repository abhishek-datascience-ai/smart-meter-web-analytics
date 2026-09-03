-- 1. Total row count
SELECT COUNT(*) AS total_rows
FROM meter_readings;

-- 2. Distinct meters
SELECT COUNT(DISTINCT meter_id) AS distinct_meters
FROM meter_readings;

-- 3. Time range
SELECT
    MIN(timestamp) AS min_timestamp,
    MAX(timestamp) AS max_timestamp
FROM meter_readings;

-- 4. Null checks
SELECT
    SUM(CASE WHEN meter_id IS NULL THEN 1 ELSE 0 END) AS null_meter_id,
    SUM(CASE WHEN timestamp IS NULL THEN 1 ELSE 0 END) AS null_timestamp,
    SUM(CASE WHEN consumption_kwh IS NULL THEN 1 ELSE 0 END) AS null_consumption_kwh
FROM meter_readings;

-- 5. Duplicate interval check
SELECT
    meter_id,
    timestamp,
    COUNT(*) AS duplicate_count
FROM meter_readings
GROUP BY meter_id, timestamp
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC;

-- 6. Negative consumption values
SELECT *
FROM meter_readings
WHERE consumption_kwh < 0
ORDER BY timestamp ASC;
