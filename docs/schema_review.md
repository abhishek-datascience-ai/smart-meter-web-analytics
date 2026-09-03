# Source Schema Review

## Purpose

This document records the PostgreSQL source schema and the validated characteristics of the extracted smart-meter data.

## Source Table

`meter_readings`

## Source Fields

| Field | Requirement | Description |
| --- | --- | --- |
| `meter_id` | Required | Unique meter identifier |
| `timestamp` | Required | Source reading timestamp |
| `consumption_kwh` | Required | Interval electricity consumption |
| `voltage` | Optional | Measured voltage |
| `current` | Optional | Measured current |
| `region` | Optional | Geographic grouping |

The extraction query aliases `timestamp` to `reading_timestamp` for downstream processing.

## Validated Data Characteristics

The committed profiling report records:

- 22,844 extracted rows
- 10 source meters
- no missing required columns
- no duplicate meter-timestamp pairs
- no negative consumption values
- a 15-minute inferred interval

Preprocessing removes meters with insufficient history before analytics and modeling.

## Downstream Uses

- Data cleaning and interval validation
- Exploratory analysis
- Feature engineering
- Anomaly detection
- Short-term load forecasting
