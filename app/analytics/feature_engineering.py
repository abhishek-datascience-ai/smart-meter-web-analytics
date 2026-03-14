import json
import os
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "meter_id",
    "reading_timestamp",
    "consumption_kwh",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
]


CORE_FEATURE_COLUMNS = [
    "lag_1",
    "lag_4",
    "lag_96",
    "rolling_mean_4",
    "rolling_std_4",
    "rolling_mean_16",
    "rolling_std_16",
    "rolling_mean_96",
    "rolling_std_96",
    "change_from_lag_1",
    "pct_change_from_lag_1",
    "deviation_from_rolling_mean_16",
    "deviation_from_meter_hour_mean",
    "ratio_to_meter_hour_mean",
    "anomaly_zscore_96",
    "target_next_1",
    "target_next_4",
]


def load_clean_data(file_path: str) -> pd.DataFrame:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    df = pd.read_csv(file_path)
    df["reading_timestamp"] = pd.to_datetime(df["reading_timestamp"], errors="coerce")
    df["consumption_kwh"] = pd.to_numeric(df["consumption_kwh"], errors="coerce")

    if "voltage" in df.columns:
        df["voltage"] = pd.to_numeric(df["voltage"], errors="coerce")

    if "current" in df.columns:
        df["current"] = pd.to_numeric(df["current"], errors="coerce")

    return df


def validate_schema(df: pd.DataFrame) -> None:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for feature engineering: {missing}")


def sort_data(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)


def add_interval_index(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["interval_index"] = df["hour"] * 4 + (df["reading_timestamp"].dt.minute // 15)
    return df


def add_cyclical_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)

    df["day_of_week_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7)
    df["day_of_week_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7)

    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)

    return df


def add_lag_features(df: pd.DataFrame, lags: List[int]) -> pd.DataFrame:
    df = df.copy()
    grouped = df.groupby("meter_id")["consumption_kwh"]

    for lag in lags:
        df[f"lag_{lag}"] = grouped.shift(lag)

    return df


def add_rolling_features(df: pd.DataFrame, windows: List[int]) -> pd.DataFrame:
    df = df.copy()

    for window in windows:
        shifted = df.groupby("meter_id")["consumption_kwh"].transform(lambda s: s.shift(1))
        df[f"rolling_mean_{window}"] = shifted.groupby(df["meter_id"]).transform(
            lambda s: s.rolling(window=window, min_periods=window).mean()
        )
        df[f"rolling_std_{window}"] = shifted.groupby(df["meter_id"]).transform(
            lambda s: s.rolling(window=window, min_periods=window).std()
        )

    return df


def add_baseline_and_deviation_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["change_from_lag_1"] = df["consumption_kwh"] - df["lag_1"]

    df["pct_change_from_lag_1"] = np.where(
        df["lag_1"].abs() > 1e-9,
        (df["consumption_kwh"] - df["lag_1"]) / df["lag_1"],
        np.nan,
    )

    df["deviation_from_rolling_mean_16"] = (
        df["consumption_kwh"] - df["rolling_mean_16"]
    )

    df["meter_hour_mean"] = df.groupby(["meter_id", "hour"])["consumption_kwh"].transform("mean")

    df["deviation_from_meter_hour_mean"] = (
        df["consumption_kwh"] - df["meter_hour_mean"]
    )

    df["ratio_to_meter_hour_mean"] = np.where(
        df["meter_hour_mean"].abs() > 1e-9,
        df["consumption_kwh"] / df["meter_hour_mean"],
        np.nan,
    )

    df["anomaly_zscore_96"] = np.where(
        df["rolling_std_96"].abs() > 1e-9,
        (df["consumption_kwh"] - df["rolling_mean_96"]) / df["rolling_std_96"],
        np.nan,
    )

    return df


def add_forecast_targets(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    grouped = df.groupby("meter_id")["consumption_kwh"]
    df["target_next_1"] = grouped.shift(-1)
    df["target_next_4"] = grouped.shift(-4)

    return df


def clean_feature_nulls(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    before = len(df)
    df = df.dropna(subset=CORE_FEATURE_COLUMNS).reset_index(drop=True)
    removed = before - len(df)
    return df, removed


def build_feature_summary(
    original_df: pd.DataFrame,
    final_df: pd.DataFrame,
    rows_removed_due_to_feature_windows: int,
    generated_feature_columns: List[str],
) -> Dict[str, Any]:
    return {
        "original_row_count": int(len(original_df)),
        "final_row_count": int(len(final_df)),
        "original_meter_count": int(original_df["meter_id"].nunique()),
        "final_meter_count": int(final_df["meter_id"].nunique()),
        "rows_removed_due_to_feature_windows": int(rows_removed_due_to_feature_windows),
        "date_range_start": str(final_df["reading_timestamp"].min()),
        "date_range_end": str(final_df["reading_timestamp"].max()),
        "generated_feature_columns": generated_feature_columns,
    }


def save_summary_json(summary: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)


def save_summary_text(summary: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    lines = [
        "SMART METER FEATURE ENGINEERING SUMMARY",
        "=" * 40,
        "",
        f"Original row count: {summary['original_row_count']}",
        f"Final row count: {summary['final_row_count']}",
        f"Original meter count: {summary['original_meter_count']}",
        f"Final meter count: {summary['final_meter_count']}",
        f"Rows removed due to feature windows: {summary['rows_removed_due_to_feature_windows']}",
        "",
        f"Date range start: {summary['date_range_start']}",
        f"Date range end: {summary['date_range_end']}",
        "",
        "Generated feature columns:",
    ]

    for col in summary["generated_feature_columns"]:
        lines.append(f"- {col}")

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def engineer_features(input_file: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df = load_clean_data(input_file)
    validate_schema(df)
    df = sort_data(df)

    original_df = df.copy()

    df = add_interval_index(df)
    df = add_cyclical_time_features(df)
    df = add_lag_features(df, lags=[1, 4, 96])
    df = add_rolling_features(df, windows=[4, 16, 96])
    df = add_baseline_and_deviation_features(df)
    df = add_forecast_targets(df)

    generated_feature_columns = [
        "interval_index",
        "hour_sin",
        "hour_cos",
        "day_of_week_sin",
        "day_of_week_cos",
        "month_sin",
        "month_cos",
        "lag_1",
        "lag_4",
        "lag_96",
        "rolling_mean_4",
        "rolling_std_4",
        "rolling_mean_16",
        "rolling_std_16",
        "rolling_mean_96",
        "rolling_std_96",
        "change_from_lag_1",
        "pct_change_from_lag_1",
        "meter_hour_mean",
        "deviation_from_rolling_mean_16",
        "deviation_from_meter_hour_mean",
        "ratio_to_meter_hour_mean",
        "anomaly_zscore_96",
        "target_next_1",
        "target_next_4",
    ]

    df, removed_rows = clean_feature_nulls(df)
    df = sort_data(df)

    summary = build_feature_summary(
        original_df=original_df,
        final_df=df,
        rows_removed_due_to_feature_windows=removed_rows,
        generated_feature_columns=generated_feature_columns,
    )

    return df, summary