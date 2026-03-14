SELECT
    meter_id,
    timestamp AS reading_timestamp,
    consumption_kwh,
    voltage,
    current,
    region
FROM meter_readings
WHERE timestamp >= CURRENT_DATE - INTERVAL '30 days'
  AND timestamp < CURRENT_DATE + INTERVAL '1 day'
ORDER BY meter_id ASC, timestamp ASC;