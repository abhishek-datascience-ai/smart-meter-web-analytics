from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]


def resolve(relative_path: str) -> Path:
    return BASE_DIR / relative_path


def test_required_output_files_exist():
    required_files = [
        "data/processed/meter_interval_data_clean.csv",
        "data/processed/meter_interval_features.csv",
        "data/processed/meter_interval_anomaly_scored.csv",
        "data/processed/meter_interval_anomalies_only.csv",
        "data/processed/forecast_test_predictions.csv",
        "outputs/reports/eda_summary.json",
        "outputs/reports/anomaly_summary.json",
        "outputs/reports/forecast_summary.json",
        "models/forecasting/load_forecast_model.joblib",
    ]

    missing = [path for path in required_files if not resolve(path).exists()]
    assert not missing, f"Missing required files: {missing}"


def test_clean_dataset_schema():
    df = pd.read_csv(resolve("data/processed/meter_interval_data_clean.csv"))

    expected_columns = {
        "meter_id",
        "reading_timestamp",
        "consumption_kwh",
        "voltage",
        "current",
        "region",
        "hour",
        "day_of_week",
        "day_of_month",
        "month",
        "is_weekend",
    }

    assert expected_columns.issubset(df.columns), "Clean dataset is missing required columns."
    assert len(df) > 0, "Clean dataset is empty."
    assert df["meter_id"].nunique() >= 1, "No meters found in clean dataset."


def test_feature_dataset_schema():
    df = pd.read_csv(resolve("data/processed/meter_interval_features.csv"))

    expected_columns = {
        "meter_id",
        "reading_timestamp",
        "consumption_kwh",
        "lag_1",
        "lag_4",
        "lag_96",
        "rolling_mean_16",
        "rolling_std_16",
        "anomaly_zscore_96",
        "target_next_1",
        "target_next_4",
    }

    assert expected_columns.issubset(df.columns), "Feature dataset is missing required columns."
    assert len(df) > 0, "Feature dataset is empty."


def test_anomaly_scored_dataset_schema():
    df = pd.read_csv(resolve("data/processed/meter_interval_anomaly_scored.csv"))

    expected_columns = {
        "meter_id",
        "reading_timestamp",
        "anomaly_score",
        "is_anomaly",
        "anomaly_reason",
        "anomaly_severity",
    }

    assert expected_columns.issubset(df.columns), "Anomaly scored dataset is missing required columns."
    assert len(df) > 0, "Anomaly scored dataset is empty."


def test_forecast_predictions_schema():
    df = pd.read_csv(resolve("data/processed/forecast_test_predictions.csv"))

    expected_columns = {
        "meter_id",
        "region",
        "reading_timestamp",
        "actual_target",
        "baseline_prediction",
        "model_prediction",
        "baseline_abs_error",
        "model_abs_error",
    }

    assert expected_columns.issubset(df.columns), "Forecast predictions file is missing required columns."
    assert len(df) > 0, "Forecast predictions file is empty."