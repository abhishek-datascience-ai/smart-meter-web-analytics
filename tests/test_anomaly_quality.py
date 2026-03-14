import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]


def load_anomaly_summary() -> dict:
    file_path = BASE_DIR / "outputs/reports/anomaly_summary.json"
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def test_anomaly_summary_exists_and_has_core_fields():
    summary = load_anomaly_summary()

    required_keys = {
        "rows_analyzed",
        "meter_count",
        "region_count",
        "anomaly_count",
        "anomaly_rate_pct",
        "severity_counts",
    }

    assert required_keys.issubset(summary.keys()), "Anomaly summary is missing required keys."


def test_anomaly_count_is_reasonable():
    summary = load_anomaly_summary()

    assert summary["anomaly_count"] > 0, "No anomalies detected."
    assert 0.5 <= summary["anomaly_rate_pct"] <= 10.0, "Anomaly rate is outside expected demo range."


def test_anomaly_severity_distribution_exists():
    summary = load_anomaly_summary()
    severity_counts = summary.get("severity_counts", {})

    assert isinstance(severity_counts, dict)
    assert len(severity_counts) >= 1, "Severity counts are missing or empty."


def test_anomalies_only_matches_summary_count():
    summary = load_anomaly_summary()

    df = pd.read_csv(BASE_DIR / "data/processed/meter_interval_anomalies_only.csv")
    assert len(df) == summary["anomaly_count"], "Anomalies-only file row count does not match anomaly summary."