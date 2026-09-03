import json
from pathlib import Path
from typing import Any, List, Optional

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]


def resolve_path(relative_path: str) -> Path:
    return BASE_DIR / relative_path


def load_json_file(relative_path: str) -> Any:
    file_path = resolve_path(relative_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Required file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_csv_file(relative_path: str) -> pd.DataFrame:
    file_path = resolve_path(relative_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Required file not found: {file_path}")

    return pd.read_csv(file_path)


def get_project_status() -> dict:
    required_checks = {
        "processed_clean_data": resolve_path("data/processed/meter_interval_data_clean.csv").exists(),
        "feature_dataset": resolve_path("data/processed/meter_interval_features.csv").exists(),
        "anomaly_scored_dataset": resolve_path("data/processed/meter_interval_anomaly_scored.csv").exists(),
        "forecast_predictions": resolve_path("data/processed/forecast_test_predictions.csv").exists(),
        "eda_summary": resolve_path("outputs/reports/eda_summary.json").exists(),
        "anomaly_summary": resolve_path("outputs/reports/anomaly_summary.json").exists(),
        "forecast_summary": resolve_path("outputs/reports/forecast_summary.json").exists(),
    }
    generated_artifacts = {
        "saved_forecast_model": resolve_path(
            "models/forecasting/load_forecast_model.joblib"
        ).exists(),
    }

    completed_assets = sum(required_checks.values())
    total_assets = len(required_checks)

    return {
        "project": "smart-meter-web-analytics",
        "status": "ready" if completed_assets == total_assets else "partial",
        "completed_assets": completed_assets,
        "total_assets": total_assets,
        "checks": required_checks,
        "generated_artifacts": generated_artifacts,
    }


def get_anomaly_summary() -> dict:
    return load_json_file("outputs/reports/anomaly_summary.json")


def get_anomaly_flags(limit: int = 200, meter_id: Optional[str] = None) -> List[dict]:
    data = load_json_file("outputs/json/anomaly_flags.json")

    if meter_id:
        data = [row for row in data if row.get("meter_id") == meter_id]

    return data[:limit]


def get_anomaly_meter_summary() -> List[dict]:
    return load_json_file("outputs/json/anomaly_meter_summary.json")


def get_anomaly_region_summary() -> List[dict]:
    return load_json_file("outputs/json/anomaly_region_summary.json")


def get_anomaly_daily_counts() -> List[dict]:
    return load_json_file("outputs/json/anomaly_daily_counts.json")


def get_forecast_summary() -> dict:
    return load_json_file("outputs/reports/forecast_summary.json")


def get_forecast_meter_metrics() -> List[dict]:
    return load_json_file("outputs/json/forecast_meter_metrics.json")


def get_forecast_daily_summary() -> List[dict]:
    return load_json_file("outputs/json/forecast_daily_summary.json")


def get_forecast_predictions(limit: int = 200, meter_id: Optional[str] = None) -> List[dict]:
    df = load_csv_file("data/processed/forecast_test_predictions.csv")

    if "reading_timestamp" in df.columns:
        df["reading_timestamp"] = pd.to_datetime(df["reading_timestamp"], errors="coerce")

    if meter_id:
        df = df[df["meter_id"] == meter_id]

    df = df.sort_values(["meter_id", "reading_timestamp"])

    if "reading_timestamp" in df.columns:
        df["reading_timestamp"] = df["reading_timestamp"].astype(str)

    return df.head(limit).to_dict(orient="records")


def get_eda_summary() -> dict:
    return load_json_file("outputs/reports/eda_summary.json")


def get_daily_profile() -> List[dict]:
    return load_json_file("outputs/json/eda_daily_profile.json")


def get_meter_summary() -> List[dict]:
    return load_json_file("outputs/json/eda_meter_summary.json")


def get_region_summary() -> List[dict]:
    return load_json_file("outputs/json/eda_region_summary.json")


def get_weekday_weekend_profile() -> List[dict]:
    return load_json_file("outputs/json/eda_weekday_weekend_profile.json")


def get_day_of_week_profile() -> List[dict]:
    return load_json_file("outputs/json/eda_day_of_week_profile.json")
