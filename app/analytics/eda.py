import json
import os
from typing import Any, Dict

import matplotlib.pyplot as plt
import pandas as pd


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


def build_dataset_summary(df: pd.DataFrame) -> Dict[str, Any]:
    return {
        "row_count": int(len(df)),
        "meter_count": int(df["meter_id"].nunique()),
        "region_count": int(df["region"].nunique()) if "region" in df.columns else 0,
        "date_range_start": str(df["reading_timestamp"].min()),
        "date_range_end": str(df["reading_timestamp"].max()),
        "consumption_min_kwh": float(df["consumption_kwh"].min()),
        "consumption_max_kwh": float(df["consumption_kwh"].max()),
        "consumption_mean_kwh": float(df["consumption_kwh"].mean()),
        "consumption_median_kwh": float(df["consumption_kwh"].median()),
        "consumption_std_kwh": float(df["consumption_kwh"].std()),
    }


def build_meter_summary(df: pd.DataFrame) -> pd.DataFrame:
    meter_summary = (
        df.groupby("meter_id")
        .agg(
            record_count=("meter_id", "size"),
            total_consumption_kwh=("consumption_kwh", "sum"),
            avg_consumption_kwh=("consumption_kwh", "mean"),
            peak_consumption_kwh=("consumption_kwh", "max"),
            avg_voltage=("voltage", "mean"),
            avg_current=("current", "mean"),
            region=("region", "first"),
        )
        .reset_index()
        .sort_values("total_consumption_kwh", ascending=False)
    )

    for col in [
        "total_consumption_kwh",
        "avg_consumption_kwh",
        "peak_consumption_kwh",
        "avg_voltage",
        "avg_current",
    ]:
        if col in meter_summary.columns:
            meter_summary[col] = meter_summary[col].round(4)

    return meter_summary


def build_region_summary(df: pd.DataFrame) -> pd.DataFrame:
    if "region" not in df.columns:
        return pd.DataFrame()

    region_summary = (
        df.groupby("region")
        .agg(
            meter_count=("meter_id", "nunique"),
            record_count=("meter_id", "size"),
            total_consumption_kwh=("consumption_kwh", "sum"),
            avg_consumption_kwh=("consumption_kwh", "mean"),
            peak_consumption_kwh=("consumption_kwh", "max"),
        )
        .reset_index()
        .sort_values("total_consumption_kwh", ascending=False)
    )

    for col in [
        "total_consumption_kwh",
        "avg_consumption_kwh",
        "peak_consumption_kwh",
    ]:
        if col in region_summary.columns:
            region_summary[col] = region_summary[col].round(4)

    return region_summary


def build_hourly_daily_profile(df: pd.DataFrame) -> pd.DataFrame:
    profile = (
        df.groupby("hour")
        .agg(
            avg_consumption_kwh=("consumption_kwh", "mean"),
            median_consumption_kwh=("consumption_kwh", "median"),
        )
        .reset_index()
        .sort_values("hour")
    )

    profile["avg_consumption_kwh"] = profile["avg_consumption_kwh"].round(4)
    profile["median_consumption_kwh"] = profile["median_consumption_kwh"].round(4)

    return profile


def build_weekday_weekend_profile(df: pd.DataFrame) -> pd.DataFrame:
    profile = (
        df.groupby(["is_weekend", "hour"])
        .agg(avg_consumption_kwh=("consumption_kwh", "mean"))
        .reset_index()
        .sort_values(["is_weekend", "hour"])
    )

    profile["day_type"] = profile["is_weekend"].map({0: "Weekday", 1: "Weekend"})
    profile["avg_consumption_kwh"] = profile["avg_consumption_kwh"].round(4)

    return profile


def build_day_of_week_profile(df: pd.DataFrame) -> pd.DataFrame:
    dow = (
        df.groupby("day_of_week")
        .agg(avg_consumption_kwh=("consumption_kwh", "mean"))
        .reset_index()
        .sort_values("day_of_week")
    )

    dow["avg_consumption_kwh"] = dow["avg_consumption_kwh"].round(4)

    day_names = {
        0: "Monday",
        1: "Tuesday",
        2: "Wednesday",
        3: "Thursday",
        4: "Friday",
        5: "Saturday",
        6: "Sunday",
    }
    dow["day_name"] = dow["day_of_week"].map(day_names)

    return dow


def save_json(data: Any, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if isinstance(data, pd.DataFrame):
        payload = data.to_dict(orient="records")
    else:
        payload = data

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4)


def save_text_summary(
    dataset_summary: Dict[str, Any],
    meter_summary: pd.DataFrame,
    region_summary: pd.DataFrame,
    hourly_profile: pd.DataFrame,
    dow_profile: pd.DataFrame,
    output_path: str,
) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    top_meter = meter_summary.iloc[0].to_dict() if not meter_summary.empty else {}
    top_region = region_summary.iloc[0].to_dict() if not region_summary.empty else {}
    peak_hour_row = hourly_profile.sort_values("avg_consumption_kwh", ascending=False).iloc[0].to_dict()
    lowest_hour_row = hourly_profile.sort_values("avg_consumption_kwh", ascending=True).iloc[0].to_dict()
    peak_day_row = dow_profile.sort_values("avg_consumption_kwh", ascending=False).iloc[0].to_dict()

    lines = [
        "SMART METER EDA SUMMARY",
        "=" * 40,
        "",
        f"Row count: {dataset_summary['row_count']}",
        f"Meter count: {dataset_summary['meter_count']}",
        f"Region count: {dataset_summary['region_count']}",
        f"Date range start: {dataset_summary['date_range_start']}",
        f"Date range end: {dataset_summary['date_range_end']}",
        "",
        f"Consumption min kWh: {dataset_summary['consumption_min_kwh']:.4f}",
        f"Consumption max kWh: {dataset_summary['consumption_max_kwh']:.4f}",
        f"Consumption mean kWh: {dataset_summary['consumption_mean_kwh']:.4f}",
        f"Consumption median kWh: {dataset_summary['consumption_median_kwh']:.4f}",
        f"Consumption std kWh: {dataset_summary['consumption_std_kwh']:.4f}",
        "",
        "Key observations:",
        f"- Highest total consumption meter: {top_meter.get('meter_id', 'N/A')} ({top_meter.get('total_consumption_kwh', 'N/A')} kWh)",
        f"- Highest consumption region: {top_region.get('region', 'N/A')} ({top_region.get('total_consumption_kwh', 'N/A')} kWh)",
        f"- Peak average load hour: {peak_hour_row.get('hour', 'N/A')} ({peak_hour_row.get('avg_consumption_kwh', 'N/A')} kWh)",
        f"- Lowest average load hour: {lowest_hour_row.get('hour', 'N/A')} ({lowest_hour_row.get('avg_consumption_kwh', 'N/A')} kWh)",
        f"- Highest average consumption day: {peak_day_row.get('day_name', 'N/A')} ({peak_day_row.get('avg_consumption_kwh', 'N/A')} kWh)",
    ]

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def plot_consumption_distribution(df: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plt.figure(figsize=(10, 5))
    plt.hist(df["consumption_kwh"], bins=50)
    plt.title("Consumption Distribution")
    plt.xlabel("Consumption (kWh)")
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_average_daily_load_curve(hourly_profile: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plt.figure(figsize=(10, 5))
    plt.plot(hourly_profile["hour"], hourly_profile["avg_consumption_kwh"], marker="o")
    plt.title("Average Daily Load Curve")
    plt.xlabel("Hour of Day")
    plt.ylabel("Average Consumption (kWh)")
    plt.xticks(range(0, 24))
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_weekday_vs_weekend_load(weekday_weekend_profile: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plt.figure(figsize=(10, 5))

    for label, group in weekday_weekend_profile.groupby("day_type"):
        plt.plot(group["hour"], group["avg_consumption_kwh"], marker="o", label=label)

    plt.title("Weekday vs Weekend Load")
    plt.xlabel("Hour of Day")
    plt.ylabel("Average Consumption (kWh)")
    plt.xticks(range(0, 24))
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_meter_total_consumption(meter_summary: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = meter_summary.sort_values("total_consumption_kwh", ascending=False)

    plt.figure(figsize=(12, 6))
    plt.bar(plot_df["meter_id"], plot_df["total_consumption_kwh"])
    plt.title("Total Consumption by Meter")
    plt.xlabel("Meter ID")
    plt.ylabel("Total Consumption (kWh)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_region_total_consumption(region_summary: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if region_summary.empty:
        return

    plot_df = region_summary.sort_values("total_consumption_kwh", ascending=False)

    plt.figure(figsize=(8, 5))
    plt.bar(plot_df["region"], plot_df["total_consumption_kwh"])
    plt.title("Total Consumption by Region")
    plt.xlabel("Region")
    plt.ylabel("Total Consumption (kWh)")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_consumption_vs_voltage(df: pd.DataFrame, output_path: str, sample_size: int = 2000) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    scatter_df = df[["consumption_kwh", "voltage"]].dropna().copy()

    if len(scatter_df) > sample_size:
        scatter_df = scatter_df.sample(sample_size, random_state=42)

    plt.figure(figsize=(8, 5))
    plt.scatter(scatter_df["voltage"], scatter_df["consumption_kwh"], alpha=0.5)
    plt.title("Consumption vs Voltage")
    plt.xlabel("Voltage")
    plt.ylabel("Consumption (kWh)")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def run_eda(input_file: str) -> Dict[str, Any]:
    df = load_clean_data(input_file)

    dataset_summary = build_dataset_summary(df)
    meter_summary = build_meter_summary(df)
    region_summary = build_region_summary(df)
    hourly_profile = build_hourly_daily_profile(df)
    weekday_weekend_profile = build_weekday_weekend_profile(df)
    dow_profile = build_day_of_week_profile(df)

    return {
        "dataframe": df,
        "dataset_summary": dataset_summary,
        "meter_summary": meter_summary,
        "region_summary": region_summary,
        "hourly_profile": hourly_profile,
        "weekday_weekend_profile": weekday_weekend_profile,
        "dow_profile": dow_profile,
    }