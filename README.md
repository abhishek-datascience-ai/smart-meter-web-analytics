# Smart Meter Web Analytics

A production-oriented analytics backend for electricity smart meter interval data, built to support anomaly detection, short-term load forecasting, and web-based visualization delivery for React-compatible frontends.

---

## Overview

This project demonstrates how smart meter interval data stored in PostgreSQL can be transformed into a full analytics workflow and exposed through a FastAPI backend for web applications.

The solution includes:

- PostgreSQL data extraction
- time-series preprocessing and validation
- exploratory data analysis
- hybrid anomaly detection
- short-term load forecasting
- FastAPI endpoints for analytics delivery
- dashboard-ready JSON outputs for React integration
- automated testing and validation

This repository is designed as a backend analytics system, not as a notebook-only demo.

---

## Business Objective

The goal is to build a prototype analytics platform that can:

- analyze interval electricity consumption data
- identify abnormal consumption behavior
- forecast short-term electricity load
- summarize usage by meter and region
- provide web-consumable outputs for dashboard visualization

This makes the project useful for smart energy analytics demonstrations, internal operations dashboards, or client-facing analytics prototypes.

---

## Core Capabilities

### 1. Data Extraction
- connect to PostgreSQL
- extract rolling historical smart meter data
- standardize source fields for downstream analytics

### 2. Data Profiling
- schema validation
- null checks
- duplicate checks
- interval consistency review
- meter coverage review

### 3. Preprocessing
- timestamp parsing and ordering
- invalid row removal
- duplicate removal
- low-history meter filtering
- continuous interval validation

### 4. Exploratory Data Analysis
- consumption distribution analysis
- average daily load behavior
- weekday vs weekend comparison
- meter-level summaries
- region-level summaries

### 5. Feature Engineering
- lag features
- rolling statistics
- cyclical time features
- anomaly-oriented deviation features
- forecast target generation

### 6. Anomaly Detection
- hybrid anomaly detection
- rule-based anomaly flags
- Isolation Forest scoring
- anomaly severity classification
- anomaly summaries by meter and region

### 7. Forecasting
- one-hour-ahead load forecasting
- time-based train/test split
- baseline comparison
- Random Forest forecasting model
- meter-level forecast evaluation

### 8. Web/API Delivery
- FastAPI backend
- health and summary endpoints
- anomaly endpoints
- forecast endpoints
- visualization endpoints
- dashboard-friendly combined endpoints

### 9. Testing and Validation
- file and schema validation
- anomaly quality checks
- forecast quality checks
- API route tests
- validation summary generation

---

## Project Architecture

The project follows a layered structure:

1. **Source Layer**  
   PostgreSQL table: `meter_readings`

2. **Extraction Layer**  
   Database connection and rolling historical export

3. **Validation and Profiling Layer**  
   Raw schema review and time-series quality checks

4. **Preprocessing Layer**  
   Data cleaning and eligible meter filtering

5. **Analytics Layer**  
   EDA, feature engineering, anomaly detection, forecasting

6. **API Layer**  
   FastAPI endpoints serving precomputed analytics outputs

7. **Frontend Integration Layer**  
   Dashboard-oriented JSON responses for React consumption

---

## Technology Stack

### Backend and API
- Python
- FastAPI
- Uvicorn

### Data and Analytics
- Pandas
- NumPy
- Scikit-learn
- Matplotlib

### Database
- PostgreSQL
- SQLAlchemy
- Psycopg2

### Testing
- Pytest
- FastAPI TestClient

---

## Source Data

The PostgreSQL source table used in this project is:

```sql
meter_readings
```

### Main source fields
- `meter_id`
- `timestamp`
- `consumption_kwh`
- `voltage`
- `current`
- `region`

During extraction, the source column `timestamp` is mapped to:

```text
reading_timestamp
```

to standardize downstream analytics processing.

---

## Synthetic Historical Data Note

The original database sample was too small to support meaningful anomaly detection and forecasting.  
To create a realistic analytics prototype, synthetic historical smart meter data was generated and inserted into `meter_readings`.

The synthetic data was designed to simulate:

- 15-minute interval readings
- multi-week history
- residential, commercial, and industrial usage patterns
- weekday vs weekend behavior
- realistic signal variation
- injected anomalous behavior for detection testing

This makes the repository suitable for portfolio demonstration and frontend/API testing.

---

## Final Project Structure

```text
smart-meter-web-analytics/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── anomaly_detection.py
│   │   ├── data_profiling.py
│   │   ├── eda.py
│   │   ├── feature_engineering.py
│   │   ├── forecasting.py
│   │   └── preprocessing.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── anomaly.py
│   │       ├── dashboard.py
│   │       ├── forecast.py
│   │       ├── health.py
│   │       ├── summary.py
│   │       └── visualizations.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   └── queries.py
│   │
│   └── services/
│       ├── __init__.py
│       ├── api_data_service.py
│       └── dashboard_service.py
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
│
├── docs/
│   ├── architecture.md
│   └── frontend_integration.md
│
├── models/
│   └── forecasting/
│       └── load_forecast_model.joblib
│
├── outputs/
│   ├── charts/
│   ├── json/
│   └── reports/
│
├── scripts/
│   ├── build_feature_dataset.py
│   ├── export_sample_data.py
│   ├── preprocess_meter_data.py
│   ├── profile_meter_data.py
│   ├── run_anomaly_detection.py
│   ├── run_api.py
│   ├── run_eda.py
│   ├── run_forecasting.py
│   ├── run_validation_suite.py
│   └── seed_historical_data.py
│
├── sql/
├── tests/
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

---

## End-to-End Workflow

### Step 1 — Seed historical data
Generate 8 weeks of realistic smart meter history:

```bash
python -m scripts.seed_historical_data --weeks 8 --meters 8
```

### Step 2 — Export rolling smart meter data
Extract the latest rolling dataset from PostgreSQL:

```bash
python -m scripts.export_sample_data --last-n-days 30
```

### Step 3 — Profile extracted data
Validate schema and data quality:

```bash
python -m scripts.profile_meter_data
```

### Step 4 — Preprocess the dataset
Clean the exported data and retain modeling-ready meters:

```bash
python -m scripts.preprocess_meter_data
```

### Step 5 — Run EDA
Generate analytical summaries and visualization outputs:

```bash
python -m scripts.run_eda
```

### Step 6 — Build feature dataset
Create lag, rolling, cyclical, and target features:

```bash
python -m scripts.build_feature_dataset
```

### Step 7 — Run anomaly detection
Generate anomaly scores, flags, and summaries:

```bash
python -m scripts.run_anomaly_detection
```

### Step 8 — Run forecasting
Train and evaluate the one-hour-ahead forecasting model:

```bash
python -m scripts.run_forecasting
```

### Step 9 — Run validation
Execute project tests and build a validation summary:

```bash
python -m pytest tests -v
python -m scripts.run_validation_suite
```

### Step 10 — Start the FastAPI backend
Launch the analytics API locally:

```bash
python -m scripts.run_api
```

---

## Local Setup

### 1. Clone the repository

```bash
git clone <your-github-repo-url>
cd smart-meter-web-analytics
```

### 2. Create and activate a virtual environment

#### Windows
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example`.

Example:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=smart_meter_db
DB_USER=your_username
DB_PASSWORD=your_password

SOURCE_TABLE=meter_readings
OUTPUT_RAW_FILE=data/raw/meter_interval_data_30d.csv
EXPORT_LAST_N_DAYS=30
```

---

## API Usage

After starting the API:

```bash
python -m scripts.run_api
```

Open these URLs:

### Root
```text
http://127.0.0.1:8000/
```

### Health Check
```text
http://127.0.0.1:8000/health
```

### Swagger UI
```text
http://127.0.0.1:8000/docs
```

---

## Main API Endpoints

### Health
- `GET /health`

### Summary
- `GET /api/summary/project-status`

### Anomalies
- `GET /api/anomalies/summary`
- `GET /api/anomalies/flags`
- `GET /api/anomalies/meters`
- `GET /api/anomalies/regions`
- `GET /api/anomalies/daily-counts`

### Forecast
- `GET /api/forecast/summary`
- `GET /api/forecast/meter-metrics`
- `GET /api/forecast/predictions`
- `GET /api/forecast/daily-summary`

### Visualizations
- `GET /api/visualizations/eda-summary`
- `GET /api/visualizations/daily-profile`
- `GET /api/visualizations/meter-summary`
- `GET /api/visualizations/region-summary`
- `GET /api/visualizations/weekday-weekend-profile`
- `GET /api/visualizations/day-of-week-profile`

### Dashboard
- `GET /api/dashboard/overview`
- `GET /api/dashboard/charts`
- `GET /api/dashboard/meters`
- `GET /api/dashboard/meter/{meter_id}`

---

## Frontend Integration Strategy

The backend serves **precomputed analytics outputs** rather than retraining models on request.  
This design provides:

- faster API responses
- stable frontend payloads
- easier debugging
- cleaner React integration

### Recommended React flow

1. Load `/api/dashboard/overview`
2. Load `/api/dashboard/charts`
3. Load `/api/dashboard/meters`
4. On meter click, load `/api/dashboard/meter/{meter_id}`

This keeps the frontend simple and reduces orchestration complexity.

---

## Key Generated Outputs

### Processed datasets
- `data/processed/meter_interval_data_clean.csv`
- `data/processed/meter_interval_features.csv`
- `data/processed/meter_interval_anomaly_scored.csv`
- `data/processed/meter_interval_anomalies_only.csv`
- `data/processed/forecast_test_predictions.csv`

### Reports
- `outputs/reports/data_profile_summary.txt`
- `outputs/reports/preprocessing_summary.txt`
- `outputs/reports/eda_summary.txt`
- `outputs/reports/feature_engineering_summary.txt`
- `outputs/reports/anomaly_summary.txt`
- `outputs/reports/forecast_summary.txt`
- `outputs/reports/validation_summary.txt`

### JSON artifacts
- EDA JSON payloads
- anomaly JSON payloads
- forecast JSON payloads
- dashboard-oriented JSON responses via API

### Saved model
- `models/forecasting/load_forecast_model.joblib`

---

## Exploratory Data Analysis Summary

Final cleaned modeling dataset:

- rows: `22,840`
- meters: `8`
- regions: `4`
- date range: `2026-02-13 00:00:00` to `2026-03-14 17:30:00`

Consumption statistics:

- minimum: `0.0690 kWh`
- maximum: `2.9900 kWh`
- mean: `0.6428 kWh`
- median: `0.4850 kWh`
- standard deviation: `0.4541 kWh`

Key findings:

- highest total-consumption meter: `DEMO_METER_007`
- highest-consumption region: `East`
- peak average load hour: `13:00`
- lowest average load hour: `00:00`

---

## Anomaly Detection Summary

The anomaly detection pipeline uses a hybrid strategy:

- statistical rule-based signals
- Isolation Forest unsupervised model
- hybrid anomaly score and severity assignment

### Final anomaly results
- rows analyzed: `22,040`
- anomalies detected: `495`
- anomaly rate: `2.2459%`

### Severity distribution
- Low: `445`
- Medium: `40`
- High: `10`

### Top anomaly concentration
- top anomaly meter: `DEMO_METER_007`
- top anomaly region: `East`

This creates a realistic anomaly distribution suitable for analytics dashboards and monitoring demos.

---

## Forecasting Summary

The forecasting module performs **1-hour-ahead load forecasting** using `target_next_4`.

### Train/test split
- train rows: `17,632`
- test rows: `4,408`
- train meters: `8`
- test meters: `8`

### Model performance
- MAE: `0.027777`
- RMSE: `0.045148`
- MAPE: `4.50475%`
- R²: `0.99018`

### Baseline performance
- MAE: `0.074994`
- RMSE: `0.100721`
- MAPE: `16.932916%`
- R²: `0.951126`

### Improvement vs baseline
- MAE improvement: `62.961%`
- RMSE improvement: `55.1752%`

### Meter-level highlights
- best meter by MAE: `DEMO_METER_003`
- worst meter by MAE: `DEMO_METER_007`

This confirms the forecasting pipeline materially outperforms the baseline on the test window.

---

## Testing and Validation

The project includes:

- output file existence tests
- schema validation tests
- anomaly quality checks
- forecast quality checks
- FastAPI endpoint tests
- consolidated validation reporting

Run:

```bash
python -m pytest tests -v
python -m scripts.run_validation_suite
```

A successful validation run confirms the project is not only implemented, but also regression-checkable and presentation-ready.

---

## Why This Project Is Portfolio-Ready

This project demonstrates more than a standalone data science notebook. It shows:

- structured analytics engineering
- modular Python project organization
- practical time-series preprocessing
- explainable anomaly detection
- evaluated short-term forecasting
- REST API delivery with FastAPI
- frontend-ready analytics payloads
- automated validation and testing

This makes it suitable for showcasing skills in:

- data science
- machine learning engineering
- analytics engineering
- backend analytics APIs
- smart energy analytics

---

## Future Improvements

Potential next enhancements include:

- multi-horizon forecasting
- stronger forecasting baselines such as `lag_4` and `lag_96`
- XGBoost or LightGBM forecasting comparison
- online retraining workflows
- Dockerization
- authentication and access control
- cloud deployment
- live data ingestion pipeline
- React dashboard implementation
- chart APIs optimized specifically for Plotly or Recharts

---

## Repository Notes

### Keep in Git
- source code
- tests
- documentation
- representative generated reports
- JSON artifacts
- charts
- saved model artifact

### Do not commit
- `.env`
- `venv/`
- `__pycache__/`
- temporary machine-specific files

---

## Author

**Abhishek Chauhan**  
Senior Machine Learning Engineer / Analytics Developer

GitHub Portfolio:  
`https://github.com/abhishek-datascience-ai`

---

## License

This project is intended for portfolio and demonstration purposes.