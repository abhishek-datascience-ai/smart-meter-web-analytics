# Frontend Integration Guide — Smart Meter Web Analytics API

## Purpose

This document explains how a React frontend can consume the Smart Meter Web Analytics API.

## Recommended React-to-API Mapping

### KPI Cards / Dashboard Header
Use:

- `/api/dashboard/overview`

Suggested UI blocks:

- Total rows
- Meter count
- Region count
- Total anomalies
- Anomaly rate
- Forecast MAE
- Forecast RMSE
- Forecast R²
- Forecast improvement vs baseline

---

### Dashboard Chart Section
Use:

- `/api/dashboard/charts`

Suggested chart groups:

- Daily load profile
- Weekday vs weekend profile
- Day-of-week profile
- Meter consumption breakdown
- Region consumption breakdown
- Daily anomaly counts
- Daily forecast summary

---

### Meter Table
Use:

- `/api/dashboard/meters`

Suggested table columns:

- Meter ID
- Region
- Total consumption
- Average consumption
- Peak consumption
- Anomaly count
- Anomaly rate
- Forecast model MAE
- Baseline MAE
- MAE improvement %

---

### Meter Detail Drawer / Detail Page
Use:

- `/api/dashboard/meter/{meter_id}`

Suggested UI sections:

- EDA summary for selected meter
- Anomaly summary for selected meter
- Forecast metric summary
- Recent predictions
- Recent flagged anomalies

---

## Existing Lower-Level Endpoints

These still remain useful for direct chart binding:

### EDA
- `/api/visualizations/eda-summary`
- `/api/visualizations/daily-profile`
- `/api/visualizations/meter-summary`
- `/api/visualizations/region-summary`
- `/api/visualizations/weekday-weekend-profile`
- `/api/visualizations/day-of-week-profile`

### Anomalies
- `/api/anomalies/summary`
- `/api/anomalies/flags`
- `/api/anomalies/meters`
- `/api/anomalies/regions`
- `/api/anomalies/daily-counts`

### Forecast
- `/api/forecast/summary`
- `/api/forecast/meter-metrics`
- `/api/forecast/predictions`
- `/api/forecast/daily-summary`

---

## Recommended Frontend Flow

1. Load `/api/dashboard/overview`
2. Load `/api/dashboard/charts`
3. Load `/api/dashboard/meters`
4. When a user clicks a meter, load `/api/dashboard/meter/{meter_id}`

This reduces frontend orchestration effort and keeps React components simpler.