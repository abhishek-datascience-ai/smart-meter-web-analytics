import argparse
import os
from datetime import datetime
from typing import List

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.connection import get_engine, test_connection


def build_time_index(weeks: int) -> pd.DatetimeIndex:
    """
    Create a 15-minute interval time index ending at the latest 15-minute mark.
    """
    end_ts = pd.Timestamp.now().floor("15min")
    periods = weeks * 7 * 24 * 4
    return pd.date_range(end=end_ts, periods=periods, freq="15min")


def residential_profile(hour_float: np.ndarray) -> np.ndarray:
    morning_peak = 0.35 * np.exp(-0.5 * ((hour_float - 7.0) / 1.8) ** 2)
    evening_peak = 0.70 * np.exp(-0.5 * ((hour_float - 20.0) / 2.5) ** 2)
    overnight = 0.12
    midday = 0.10 * np.exp(-0.5 * ((hour_float - 13.0) / 3.0) ** 2)
    return overnight + morning_peak + evening_peak + midday


def commercial_profile(hour_float: np.ndarray) -> np.ndarray:
    workday_peak = 0.80 * np.exp(-0.5 * ((hour_float - 13.0) / 3.5) ** 2)
    shoulder = 0.20 * np.exp(-0.5 * ((hour_float - 8.0) / 1.8) ** 2)
    baseline = 0.18
    return baseline + workday_peak + shoulder


def industrial_profile(hour_float: np.ndarray) -> np.ndarray:
    flat_load = 0.60 + 0.08 * np.sin((hour_float / 24.0) * 2 * np.pi)
    evening_shift = 0.12 * np.exp(-0.5 * ((hour_float - 18.0) / 4.5) ** 2)
    return flat_load + evening_shift


def generate_meter_series(
    meter_id: str,
    meter_type: str,
    region: str,
    time_index: pd.DatetimeIndex,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Generate one meter's synthetic time series with realistic behavior.
    """
    df = pd.DataFrame({"timestamp": time_index})
    df["meter_id"] = meter_id
    df["region"] = region

    hour_float = (
        df["timestamp"].dt.hour
        + df["timestamp"].dt.minute / 60.0
    ).to_numpy()

    day_of_week = df["timestamp"].dt.dayofweek.to_numpy()
    day_number = (
        (df["timestamp"] - df["timestamp"].min()).dt.total_seconds() / 86400.0
    ).to_numpy()

    if meter_type == "residential":
        load_shape = residential_profile(hour_float)
        weekend_multiplier = np.where(day_of_week >= 5, 1.10, 0.96)
        base_level = rng.uniform(0.45, 0.95)
    elif meter_type == "commercial":
        load_shape = commercial_profile(hour_float)
        weekend_multiplier = np.where(day_of_week >= 5, 0.55, 1.00)
        base_level = rng.uniform(0.90, 1.60)
    else:
        load_shape = industrial_profile(hour_float)
        weekend_multiplier = np.where(day_of_week >= 5, 0.92, 1.00)
        base_level = rng.uniform(1.20, 2.20)

    weekly_wave = 1.0 + 0.06 * np.sin((day_number / 7.0) * 2 * np.pi)
    slow_trend = 1.0 + np.linspace(-0.03, 0.04, len(df))
    weather_proxy = 1.0 + 0.08 * np.sin((day_number / 14.0) * 2 * np.pi + rng.uniform(0, np.pi))
    random_noise = rng.normal(0.0, 0.04, len(df))

    consumption = base_level * load_shape * weekend_multiplier * weekly_wave * slow_trend * weather_proxy
    consumption = consumption * (1.0 + random_noise)
    consumption = np.clip(consumption, 0.08, None)

    anomaly_count = max(4, int(len(df) * 0.003))
    anomaly_idx = rng.choice(len(df), size=anomaly_count, replace=False)

    for idx in anomaly_idx[: anomaly_count // 2]:
        consumption[idx] *= rng.uniform(1.6, 2.4)

    for idx in anomaly_idx[anomaly_count // 2:]:
        consumption[idx] *= rng.uniform(0.35, 0.65)

    consumption = np.round(consumption, 4)

    voltage = 230 + rng.normal(0, 2.8, len(df))
    voltage += np.where((hour_float >= 18) & (hour_float <= 22), -1.0, 0.0)
    voltage = np.clip(voltage, 221, 239)

    current = (consumption * 4000) / np.clip(voltage, 1, None)
    current = np.clip(current, 0.2, None)

    df["consumption_kwh"] = consumption
    df["voltage"] = np.round(voltage, 2)
    df["current"] = np.round(current, 3)

    return df[
        ["meter_id", "timestamp", "consumption_kwh", "voltage", "current", "region"]
    ]


def generate_historical_dataset(
    weeks: int = 8,
    meter_count: int = 8,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a realistic synthetic historical dataset aligned to meter_readings schema.
    """
    rng = np.random.default_rng(seed)
    time_index = build_time_index(weeks=weeks)

    meter_types: List[str] = [
        "residential",
        "residential",
        "residential",
        "commercial",
        "commercial",
        "commercial",
        "industrial",
        "industrial",
    ]

    regions: List[str] = [
        "North",
        "North",
        "West",
        "West",
        "South",
        "South",
        "East",
        "East",
    ]

    all_frames = []

    for i in range(meter_count):
        meter_id = f"DEMO_METER_{i + 1:03d}"
        meter_type = meter_types[i % len(meter_types)]
        region = regions[i % len(regions)]

        meter_df = generate_meter_series(
            meter_id=meter_id,
            meter_type=meter_type,
            region=region,
            time_index=time_index,
            rng=rng,
        )
        all_frames.append(meter_df)

    df = pd.concat(all_frames, ignore_index=True)
    return df


def delete_existing_demo_range(start_ts: datetime, end_ts: datetime) -> None:
    """
    Delete previously generated demo rows in the same time window.
    """
    engine = get_engine()
    delete_sql = text(f"""
        DELETE FROM {settings.SOURCE_TABLE}
        WHERE meter_id LIKE 'DEMO_METER_%'
          AND timestamp >= :start_ts
          AND timestamp <= :end_ts
    """)

    with engine.begin() as connection:
        connection.execute(delete_sql, {"start_ts": start_ts, "end_ts": end_ts})


def insert_dataset(df: pd.DataFrame) -> None:
    """
    Insert synthetic dataset into PostgreSQL.
    Must match actual meter_readings schema.
    """
    engine = get_engine()

    insert_df = df[
        ["meter_id", "timestamp", "consumption_kwh", "voltage", "current", "region"]
    ].copy()

    insert_df.to_sql(
        name=settings.SOURCE_TABLE,
        con=engine,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
    )


def save_csv_copy(df: pd.DataFrame, output_file: str) -> None:
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    df.to_csv(output_file, index=False)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate realistic synthetic smart meter history and load it into PostgreSQL."
    )
    parser.add_argument("--weeks", type=int, default=8, help="Number of weeks of history to generate")
    parser.add_argument("--meters", type=int, default=8, help="Number of demo meters to generate")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument(
        "--output-file",
        type=str,
        default="data/sample/synthetic_meter_readings_8w.csv",
        help="Optional CSV copy of generated data",
    )
    parser.add_argument(
        "--skip-db-load",
        action="store_true",
        help="Generate CSV only and do not insert into PostgreSQL",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    df = generate_historical_dataset(
        weeks=args.weeks,
        meter_count=args.meters,
        seed=args.seed,
    )

    save_csv_copy(df, args.output_file)

    if not args.skip_db_load:
        test_connection()

        start_ts = df["timestamp"].min().to_pydatetime()
        end_ts = df["timestamp"].max().to_pydatetime()

        delete_existing_demo_range(start_ts=start_ts, end_ts=end_ts)
        insert_dataset(df)

    print("Synthetic historical data generation completed.")
    print(f"Source table: {settings.SOURCE_TABLE}")
    print(f"Rows generated: {len(df)}")
    print(f"Distinct meters: {df['meter_id'].nunique()}")
    print(f"Start timestamp: {df['timestamp'].min()}")
    print(f"End timestamp: {df['timestamp'].max()}")
    print(f"CSV output: {args.output_file}")

    if args.skip_db_load:
        print("Database load skipped.")
    else:
        print("Database load completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except SQLAlchemyError as e:
        print(f"SQL/database error: {e}")
        raise
    except Exception as e:
        print(f"Unexpected error: {e}")
        raise