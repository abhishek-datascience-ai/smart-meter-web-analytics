# Schema Review — Smart Meter Web Analytics

## Purpose

This document captures the observed raw data schema and its suitability for downstream analytics.

## Required Fields

- `meter_id`
- `reading_timestamp`
- `consumption_kwh`

## Optional Fields

- `voltage`
- `current`
- `power_factor`

## Review Checklist

- [ ] Required columns exist
- [ ] Timestamp is parseable as datetime
- [ ] Consumption column is numeric
- [ ] Duplicate meter-timestamp pairs reviewed
- [ ] Missing values reviewed
- [ ] Interval frequency inferred
- [ ] Gaps and irregular intervals reviewed
- [ ] Negative consumption values reviewed

## Expected Use in Later Milestones

- Milestone 4: preprocessing and data cleaning
- Milestone 5: exploratory analysis
- Milestone 6: feature engineering
- Milestone 7: anomaly detection
- Milestone 8: forecasting