import json
import os
from typing import Dict, Any, Tuple

import pandas as pd


REQUIRED_COLUMNS = [
    "meter_id",
    "reading_timestamp",
    "consumption_kwh",
]


OPTIONAL_COLUMNS = [
    "voltage",
    "current",
    "region",
]


def load_raw_data(file_path: str) -> pd.DataFrame:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")
    return pd.read_csv(file_path)


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if "reading_timestamp" in df.columns:
        df["reading_timestamp"] = pd.to_datetime(df["reading_timestamp"], errors="coerce")

    if "consumption_kwh" in df.columns:
        df["consumption_kwh"] = pd.to_numeric(df["consumption_kwh"], errors="coerce")

    if "voltage" in df.columns:
        df["voltage"] = pd.to_numeric(df["voltage"], errors="coerce")

    if "current" in df.columns:
        df["current"] = pd.to_numeric(df["current"], errors="coerce")

    if "meter_id" in df.columns:
        df["meter_id"] = df["meter_id"].astype(str).str.strip()

    if "region" in df.columns:
        df["region"] = df["region"].astype(str).str.strip()

    return df


def validate_schema(df: pd.DataFrame) -> None:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def remove_invalid_required_rows(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    df = df.copy()
    before = len(df)

    df = df.dropna(subset=["meter_id", "reading_timestamp", "consumption_kwh"])
    df = df[df["meter_id"] != ""]

    removed = before - len(df)
    return df, removed


def sort_data(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)


def remove_duplicates(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    before = len(df)
    df = df.drop_duplicates(subset=["meter_id", "reading_timestamp"], keep="first")
    removed = before - len(df)
    return df.reset_index(drop=True), removed


def remove_negative_consumption(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    before = len(df)
    df = df[df["consumption_kwh"] >= 0].copy()
    removed = before - len(df)
    return df.reset_index(drop=True), removed


def infer_expected_interval_minutes(df: pd.DataFrame) -> float | None:
    temp = df[["meter_id", "reading_timestamp"]].dropna().copy()
    temp = temp.sort_values(["meter_id", "reading_timestamp"])

    temp["diff_min"] = (
        temp.groupby("meter_id")["reading_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    diffs = temp["diff_min"].dropna()
    if diffs.empty:
        return None

    modes = diffs.mode()
    if modes.empty:
        return None

    return float(modes.iloc[0])


def filter_meters_by_min_records(
    df: pd.DataFrame,
    min_records: int = 500
) -> Tuple[pd.DataFrame, int, pd.DataFrame]:
    meter_counts = (
        df.groupby("meter_id")
        .size()
        .reset_index(name="record_count")
    )

    eligible = meter_counts[meter_counts["record_count"] >= min_records]["meter_id"]
    filtered_df = df[df["meter_id"].isin(eligible)].copy()

    removed_meter_count = meter_counts.shape[0] - eligible.shape[0]
    removed_meter_table = meter_counts[meter_counts["record_count"] < min_records].copy()

    return filtered_df.reset_index(drop=True), removed_meter_count, removed_meter_table


def reindex_meter_series(
    df: pd.DataFrame,
    expected_interval_minutes: int = 15
) -> Tuple[pd.DataFrame, int]:
    """
    Reindex each meter to a continuous 15-minute series.
    Missing timestamps are inserted. consumption_kwh is left as NaN for later handling.
    voltage/current/region are forward-filled where appropriate.
    """
    all_frames = []
    inserted_rows = 0

    for meter_id, group in df.groupby("meter_id"):
        group = group.sort_values("reading_timestamp").copy()

        full_index = pd.date_range(
            start=group["reading_timestamp"].min(),
            end=group["reading_timestamp"].max(),
            freq=f"{expected_interval_minutes}min"
        )

        original_len = len(group)

        group = group.set_index("reading_timestamp")
        group = group.reindex(full_index)
        group.index.name = "reading_timestamp"
        group["meter_id"] = meter_id

        if "region" in group.columns:
            group["region"] = group["region"].ffill().bfill()

        if "voltage" in group.columns:
            group["voltage"] = group["voltage"].interpolate(method="linear", limit_direction="both")

        if "current" in group.columns:
            group["current"] = group["current"].interpolate(method="linear", limit_direction="both")

        group = group.reset_index()

        inserted_rows += len(group) - original_len
        all_frames.append(group)

    final_df = pd.concat(all_frames, ignore_index=True)
    final_df = final_df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)

    return final_df, inserted_rows


def fill_consumption_missing(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """
    Fill missing consumption values meter-wise using time interpolation,
    then fallback to forward/back fill.
    """
    df = df.copy()
    before_missing = int(df["consumption_kwh"].isna().sum())

    filled_frames = []

    for meter_id, group in df.groupby("meter_id"):
        group = group.sort_values("reading_timestamp").copy()
        group["consumption_kwh"] = group["consumption_kwh"].interpolate(
            method="linear",
            limit_direction="both"
        )
        group["consumption_kwh"] = group["consumption_kwh"].ffill().bfill()
        filled_frames.append(group)

    df = pd.concat(filled_frames, ignore_index=True)
    df = df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)

    after_missing = int(df["consumption_kwh"].isna().sum())
    filled_count = before_missing - after_missing

    return df, filled_count


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["hour"] = df["reading_timestamp"].dt.hour
    df["day_of_week"] = df["reading_timestamp"].dt.dayofweek
    df["day_of_month"] = df["reading_timestamp"].dt.day
    df["month"] = df["reading_timestamp"].dt.month
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

    return df


def build_preprocessing_summary(
    original_df: pd.DataFrame,
    final_df: pd.DataFrame,
    invalid_rows_removed: int,
    duplicate_rows_removed: int,
    negative_rows_removed: int,
    removed_meter_count: int,
    removed_meter_table: pd.DataFrame,
    expected_interval_minutes: float | None,
    inserted_gap_rows: int,
    filled_consumption_count: int,
) -> Dict[str, Any]:
    return {
        "original_row_count": int(len(original_df)),
        "final_row_count": int(len(final_df)),
        "original_meter_count": int(original_df["meter_id"].nunique()),
        "final_meter_count": int(final_df["meter_id"].nunique()),
        "invalid_required_rows_removed": int(invalid_rows_removed),
        "duplicate_rows_removed": int(duplicate_rows_removed),
        "negative_rows_removed": int(negative_rows_removed),
        "removed_meter_count_due_to_low_history": int(removed_meter_count),
        "removed_meters_due_to_low_history": removed_meter_table.to_dict(orient="records"),
        "expected_interval_minutes": expected_interval_minutes,
        "inserted_gap_rows": int(inserted_gap_rows),
        "filled_consumption_count": int(filled_consumption_count),
        "final_date_range_start": str(final_df["reading_timestamp"].min()),
        "final_date_range_end": str(final_df["reading_timestamp"].max()),
    }


def save_summary_json(summary: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)


def save_summary_text(summary: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    lines = [
        "SMART METER PREPROCESSING SUMMARY",
        "=" * 40,
        "",
        f"Original row count: {summary['original_row_count']}",
        f"Final row count: {summary['final_row_count']}",
        f"Original meter count: {summary['original_meter_count']}",
        f"Final meter count: {summary['final_meter_count']}",
        "",
        f"Invalid required rows removed: {summary['invalid_required_rows_removed']}",
        f"Duplicate rows removed: {summary['duplicate_rows_removed']}",
        f"Negative rows removed: {summary['negative_rows_removed']}",
        "",
        f"Removed meter count due to low history: {summary['removed_meter_count_due_to_low_history']}",
        f"Expected interval minutes: {summary['expected_interval_minutes']}",
        f"Inserted gap rows: {summary['inserted_gap_rows']}",
        f"Filled consumption count: {summary['filled_consumption_count']}",
        "",
        f"Final date range start: {summary['final_date_range_start']}",
        f"Final date range end: {summary['final_date_range_end']}",
        "",
        "Removed meters due to low history:",
    ]

    removed = summary["removed_meters_due_to_low_history"]
    if removed:
        for item in removed:
            lines.append(f"- {item['meter_id']}: {item['record_count']} records")
    else:
        lines.append("- None")

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def preprocess_meter_data(
    input_file: str,
    min_records_per_meter: int = 500,
    expected_interval_minutes_override: int | None = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    raw_df = load_raw_data(input_file)
    df = standardize_columns(raw_df)
    validate_schema(df)

    df, invalid_rows_removed = remove_invalid_required_rows(df)
    df = sort_data(df)
    df, duplicate_rows_removed = remove_duplicates(df)
    df, negative_rows_removed = remove_negative_consumption(df)

    expected_interval = infer_expected_interval_minutes(df)
    if expected_interval_minutes_override is not None:
        expected_interval = float(expected_interval_minutes_override)

    df, removed_meter_count, removed_meter_table = filter_meters_by_min_records(
        df=df,
        min_records=min_records_per_meter
    )

    if expected_interval is None:
        raise ValueError("Could not infer expected interval minutes from the dataset.")

    df, inserted_gap_rows = reindex_meter_series(
        df=df,
        expected_interval_minutes=int(expected_interval)
    )

    df, filled_consumption_count = fill_consumption_missing(df)
    df = add_time_features(df)
    df = sort_data(df)

    summary = build_preprocessing_summary(
        original_df=raw_df,
        final_df=df,
        invalid_rows_removed=invalid_rows_removed,
        duplicate_rows_removed=duplicate_rows_removed,
        negative_rows_removed=negative_rows_removed,
        removed_meter_count=removed_meter_count,
        removed_meter_table=removed_meter_table,
        expected_interval_minutes=expected_interval,
        inserted_gap_rows=inserted_gap_rows,
        filled_consumption_count=filled_consumption_count,
    )

    return df, summary