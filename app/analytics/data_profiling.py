import json
import os
from typing import Dict, Any

import pandas as pd


REQUIRED_COLUMNS = [
    "meter_id",
    "reading_timestamp",
    "consumption_kwh",
]


OPTIONAL_COLUMNS = [
    "voltage",
    "current",
    "power_factor",
]


def load_meter_data(file_path: str) -> pd.DataFrame:
    """
    Load raw smart meter CSV data.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    df = pd.read_csv(file_path)
    return df


def standardize_meter_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardize key datatypes for profiling.
    """
    df = df.copy()

    if "reading_timestamp" in df.columns:
        df["reading_timestamp"] = pd.to_datetime(
            df["reading_timestamp"], errors="coerce"
        )

    if "consumption_kwh" in df.columns:
        df["consumption_kwh"] = pd.to_numeric(
            df["consumption_kwh"], errors="coerce"
        )

    if "meter_id" in df.columns:
        df["meter_id"] = df["meter_id"].astype(str)

    for col in OPTIONAL_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def validate_required_columns(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Check required and optional columns.
    """
    present_columns = list(df.columns)
    missing_required = [col for col in REQUIRED_COLUMNS if col not in present_columns]
    present_optional = [col for col in OPTIONAL_COLUMNS if col in present_columns]

    return {
        "present_columns": present_columns,
        "missing_required_columns": missing_required,
        "present_optional_columns": present_optional,
        "is_schema_valid": len(missing_required) == 0,
    }


def get_basic_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Basic dataset-level metrics.
    """
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "distinct_meters": int(df["meter_id"].nunique()) if "meter_id" in df.columns else 0,
        "date_range_start": (
            str(df["reading_timestamp"].min()) if "reading_timestamp" in df.columns else None
        ),
        "date_range_end": (
            str(df["reading_timestamp"].max()) if "reading_timestamp" in df.columns else None
        ),
    }


def get_dtypes_summary(df: pd.DataFrame) -> Dict[str, str]:
    """
    Column datatype summary.
    """
    return {col: str(dtype) for col, dtype in df.dtypes.items()}


def get_null_summary(df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    """
    Null counts and percentages for each column.
    """
    total_rows = len(df)
    result = {}

    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
        result[col] = {
            "null_count": null_count,
            "null_percentage": null_pct,
        }

    return result


def get_duplicate_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Check duplicate full rows and duplicate meter-timestamp combinations.
    """
    full_row_duplicates = int(df.duplicated().sum())

    if {"meter_id", "reading_timestamp"}.issubset(df.columns):
        meter_timestamp_duplicates = int(
            df.duplicated(subset=["meter_id", "reading_timestamp"]).sum()
        )
    else:
        meter_timestamp_duplicates = None

    return {
        "full_row_duplicates": full_row_duplicates,
        "meter_timestamp_duplicates": meter_timestamp_duplicates,
    }


def get_consumption_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Consumption quality checks.
    """
    if "consumption_kwh" not in df.columns:
        return {}

    series = df["consumption_kwh"]

    return {
        "min_consumption_kwh": float(series.min()) if not series.dropna().empty else None,
        "max_consumption_kwh": float(series.max()) if not series.dropna().empty else None,
        "mean_consumption_kwh": float(series.mean()) if not series.dropna().empty else None,
        "median_consumption_kwh": float(series.median()) if not series.dropna().empty else None,
        "negative_consumption_count": int((series < 0).sum()),
        "zero_consumption_count": int((series == 0).sum()),
    }


def infer_global_interval_minutes(df: pd.DataFrame) -> Any:
    """
    Infer likely interval frequency in minutes using timestamp differences
    across all meters. Uses the mode of per-meter differences.
    """
    if not {"meter_id", "reading_timestamp"}.issubset(df.columns):
        return None

    tmp = df[["meter_id", "reading_timestamp"]].dropna().copy()
    tmp = tmp.sort_values(["meter_id", "reading_timestamp"])
    tmp["diff_min"] = (
        tmp.groupby("meter_id")["reading_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    diffs = tmp["diff_min"].dropna()

    if diffs.empty:
        return None

    mode_series = diffs.mode()
    if mode_series.empty:
        return None

    return float(mode_series.iloc[0])


def get_interval_gap_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Measure interval irregularities against inferred expected interval.
    """
    if not {"meter_id", "reading_timestamp"}.issubset(df.columns):
        return {}

    expected_interval = infer_global_interval_minutes(df)
    if expected_interval is None:
        return {
            "expected_interval_minutes": None,
            "records_with_gap_gt_expected": 0,
        }

    tmp = df[["meter_id", "reading_timestamp"]].dropna().copy()
    tmp = tmp.sort_values(["meter_id", "reading_timestamp"])
    tmp["diff_min"] = (
        tmp.groupby("meter_id")["reading_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    gap_count = int((tmp["diff_min"] > expected_interval).sum())

    return {
        "expected_interval_minutes": expected_interval,
        "records_with_gap_gt_expected": gap_count,
    }


def get_meter_level_summary(df: pd.DataFrame, top_n: int = 10) -> Dict[str, Any]:
    """
    Meter-level record counts and time coverage.
    """
    if not {"meter_id", "reading_timestamp"}.issubset(df.columns):
        return {}

    grouped = (
        df.groupby("meter_id")
        .agg(
            record_count=("meter_id", "size"),
            first_timestamp=("reading_timestamp", "min"),
            last_timestamp=("reading_timestamp", "max"),
            avg_consumption_kwh=("consumption_kwh", "mean"),
        )
        .reset_index()
        .sort_values("record_count", ascending=False)
    )

    top_records = grouped.head(top_n).copy()
    top_records["first_timestamp"] = top_records["first_timestamp"].astype(str)
    top_records["last_timestamp"] = top_records["last_timestamp"].astype(str)
    top_records["avg_consumption_kwh"] = top_records["avg_consumption_kwh"].round(4)

    return {
        "top_meters_by_record_count": top_records.to_dict(orient="records")
    }


def build_profile_report(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Build a complete profiling report.
    """
    report = {
        "schema_validation": validate_required_columns(df),
        "basic_summary": get_basic_summary(df),
        "data_types": get_dtypes_summary(df),
        "null_summary": get_null_summary(df),
        "duplicate_summary": get_duplicate_summary(df),
        "consumption_summary": get_consumption_summary(df),
        "interval_gap_summary": get_interval_gap_summary(df),
        "meter_level_summary": get_meter_level_summary(df),
    }
    return report


def save_report_as_json(report: Dict[str, Any], output_path: str) -> None:
    """
    Save report as JSON.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)


def save_report_as_text(report: Dict[str, Any], output_path: str) -> None:
    """
    Save a simple human-readable profiling summary.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    lines = []
    lines.append("SMART METER DATA PROFILE SUMMARY")
    lines.append("=" * 40)
    lines.append("")

    schema = report.get("schema_validation", {})
    basic = report.get("basic_summary", {})
    dup = report.get("duplicate_summary", {})
    consumption = report.get("consumption_summary", {})
    interval = report.get("interval_gap_summary", {})

    lines.append(f"Schema valid: {schema.get('is_schema_valid')}")
    lines.append(f"Missing required columns: {schema.get('missing_required_columns')}")
    lines.append("")
    lines.append(f"Total rows: {basic.get('row_count')}")
    lines.append(f"Total columns: {basic.get('column_count')}")
    lines.append(f"Distinct meters: {basic.get('distinct_meters')}")
    lines.append(f"Date range start: {basic.get('date_range_start')}")
    lines.append(f"Date range end: {basic.get('date_range_end')}")
    lines.append("")
    lines.append(f"Full row duplicates: {dup.get('full_row_duplicates')}")
    lines.append(f"Meter-timestamp duplicates: {dup.get('meter_timestamp_duplicates')}")
    lines.append("")
    lines.append(f"Min consumption_kwh: {consumption.get('min_consumption_kwh')}")
    lines.append(f"Max consumption_kwh: {consumption.get('max_consumption_kwh')}")
    lines.append(f"Mean consumption_kwh: {consumption.get('mean_consumption_kwh')}")
    lines.append(f"Negative consumption count: {consumption.get('negative_consumption_count')}")
    lines.append(f"Zero consumption count: {consumption.get('zero_consumption_count')}")
    lines.append("")
    lines.append(f"Expected interval (minutes): {interval.get('expected_interval_minutes')}")
    lines.append(
        f"Records with gap > expected interval: {interval.get('records_with_gap_gt_expected')}"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))