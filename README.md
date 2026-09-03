# Smart Meter Web Analytics

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-orange)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

A modular analytics prototype for smart-meter interval data, providing anomaly detection, short-term load forecasting, and FastAPI endpoints for dashboard integration.

## Key Features

- PostgreSQL extraction with configurable date ranges
- Data profiling, cleaning, and interval validation
- Time-series feature engineering
- Hybrid anomaly detection using statistical rules and Isolation Forest
- One-hour-ahead load forecasting using Random Forest
- Precomputed JSON and CSV outputs for responsive API delivery
- Automated quality and API tests

## Dataset

The committed dataset is synthetic and contains 15-minute readings for residential, commercial, and industrial usage patterns. Synthetic anomalies are included for evaluation and dashboard demonstrations.

The source PostgreSQL schema uses the `meter_readings` table. Its `timestamp` column is exposed as `reading_timestamp` after extraction.

| Dataset metric | Value |
| --- | ---: |
| Cleaned rows | 22,840 |
| Meters | 8 |
| Regions | 4 |
| Reading interval | 15 minutes |

## Results

### Anomaly detection

| Metric | Value |
| --- | ---: |
| Rows analyzed | 22,040 |
| Anomalies detected | 495 |
| Anomaly rate | 2.2459% |
| High-severity anomalies | 10 |

### One-hour-ahead forecasting

| Metric | Model | Baseline |
| --- | ---: | ---: |
| MAE | 0.027777 | 0.074994 |
| RMSE | 0.045148 | 0.100721 |
| MAPE | 4.50475% | 16.932916% |
| R² | 0.99018 | 0.951126 |

The model reduced MAE by 62.961% and RMSE by 55.1752% compared with the baseline on the recorded test window.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python 3.12 | Application language |
| Pandas and NumPy | Data preparation and feature engineering |
| scikit-learn | Anomaly detection and forecasting |
| Matplotlib | Analytics visualizations |
| FastAPI and Uvicorn | REST API |
| PostgreSQL | Source database |
| SQLAlchemy and Psycopg2 | Database access |
| Pytest and HTTPX | Automated testing |

## Project Structure

```text
smart-meter-web-analytics/
├── app/
│   ├── analytics/          # Profiling, preprocessing, EDA, anomaly, forecast
│   ├── api/routes/         # FastAPI endpoints
│   ├── core/               # Environment-based configuration
│   ├── db/                 # PostgreSQL connection and queries
│   ├── services/           # API data assembly
│   └── main.py             # FastAPI application
├── data/
│   ├── processed/          # Committed analytics outputs
│   └── sample/             # Synthetic source data
├── docs/                   # Schema and frontend integration guidance
├── models/forecasting/     # Locally generated model location
├── outputs/                # Charts, JSON payloads, and reports
├── scripts/                # Executable data and analytics workflows
├── sql/                    # Extraction and validation SQL
├── tests/                  # API and analytics quality tests
├── .env.example
├── requirements.txt
└── requirements-dev.txt
```

## Setup

Clone the repository:

```bash
git clone https://github.com/abhishek-datascience-ai/smart-meter-web-analytics.git
cd smart-meter-web-analytics
```

Create and activate a virtual environment on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install runtime dependencies:

```powershell
python -m pip install -r requirements.txt
```

For local testing, install the development dependencies instead:

```powershell
python -m pip install -r requirements-dev.txt
```

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Update `DB_USER` and `DB_PASSWORD` in `.env` for your PostgreSQL installation.

## Analytics Workflow

Run the commands from the repository root:

```powershell
python -m scripts.seed_historical_data --weeks 8 --meters 8
python -m scripts.export_sample_data --last-n-days 30
python -m scripts.profile_meter_data
python -m scripts.preprocess_meter_data
python -m scripts.run_eda
python -m scripts.build_feature_dataset
python -m scripts.run_anomaly_detection
python -m scripts.run_forecasting
python -m pytest tests -v
python -m scripts.run_validation_suite
```

The forecasting model is generated locally at `models/forecasting/load_forecast_model.joblib`. It is excluded from Git because it exceeds GitHub's standard file-size limit.

## API

Start the API:

```powershell
python -m scripts.run_api
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to inspect and test the endpoints.

| Area | Endpoints |
| --- | --- |
| Health | `GET /`, `GET /health` |
| Status | `GET /api/summary/project-status` |
| Anomalies | `/api/anomalies/summary`, `/flags`, `/meters`, `/regions`, `/daily-counts` |
| Forecasting | `/api/forecast/summary`, `/meter-metrics`, `/predictions`, `/daily-summary` |
| Visualizations | `/api/visualizations/eda-summary`, `/daily-profile`, `/meter-summary`, `/region-summary`, `/weekday-weekend-profile`, `/day-of-week-profile` |
| Dashboard | `/api/dashboard/overview`, `/charts`, `/meters`, `/meter/{meter_id}` |

The API serves committed precomputed analytics outputs; it does not retrain models during requests.

## Documentation

- [Frontend integration guide](docs/frontend_integration.md)
- [Source schema review](docs/schema_review.md)
