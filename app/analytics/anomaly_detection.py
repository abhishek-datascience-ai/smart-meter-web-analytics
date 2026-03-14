import json
import os
from typing import Any, Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


REQUIRED_COLUMNS = [
    "meter_id",
    "reading_timestamp",
    "consumption_kwh",
    "region",
    "hour",
    "day_of_week",
    "is_weekend",
    "lag_1",
    "lag_4",
    "lag_96",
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
]


MODEL_FEATURE_COLUMNS = [
    "consumption_kwh",
    "lag_1",
    "lag_4",
    "lag_96",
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
    "hour",
    "day_of_week",
    "is_weekend",
]


def load_feature_data(file_path: str) -> pd.DataFrame:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    df = pd.read_csv(file_path)
    df["reading_timestamp"] = pd.to_datetime(df["reading_timestamp"], errors="coerce")

    numeric_cols = [col for col in df.columns if col not in ["meter_id", "region", "reading_timestamp"]]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def validate_schema(df: pd.DataFrame) -> None:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for anomaly detection: {missing}")


def sort_data(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)


def minmax_normalize(series: pd.Series) -> pd.Series:
    s_min = series.min()
    s_max = series.max()

    if pd.isna(s_min) or pd.isna(s_max) or s_min == s_max:
        return pd.Series(np.zeros(len(series)), index=series.index)

    return (series - s_min) / (s_max - s_min)


def add_rule_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    rolling_std_safe = df["rolling_std_16"].replace(0, np.nan)
    df["local_zscore_16"] = (
        (df["consumption_kwh"] - df["rolling_mean_16"]) / rolling_std_safe
    )

    df["rule_flag_zscore_96"] = df["anomaly_zscore_96"].abs() >= 3.0
    df["rule_flag_local_zscore_16"] = df["local_zscore_16"].abs() >= 3.0
    df["rule_flag_pct_change"] = df["pct_change_from_lag_1"].abs() >= 0.60
    df["rule_flag_ratio_to_baseline"] = (
        (df["ratio_to_meter_hour_mean"] >= 1.60) |
        (df["ratio_to_meter_hour_mean"] <= 0.55)
    )

    rule_cols = [
        "rule_flag_zscore_96",
        "rule_flag_local_zscore_16",
        "rule_flag_pct_change",
        "rule_flag_ratio_to_baseline",
    ]

    df["rule_count"] = df[rule_cols].sum(axis=1)

    zscore_component = np.clip(df["anomaly_zscore_96"].abs() / 6.0, 0, 1)
    local_zscore_component = np.clip(df["local_zscore_16"].abs() / 6.0, 0, 1)
    pct_component = np.clip(df["pct_change_from_lag_1"].abs() / 1.5, 0, 1)
    ratio_component = np.clip((df["ratio_to_meter_hour_mean"] - 1.0).abs() / 0.8, 0, 1)

    for comp_name, comp_series in {
        "zscore_component": zscore_component,
        "local_zscore_component": local_zscore_component,
        "pct_component": pct_component,
        "ratio_component": ratio_component,
    }.items():
        df[comp_name] = comp_series.fillna(0.0)

    df["rule_score"] = (
        0.35 * df["zscore_component"] +
        0.25 * df["local_zscore_component"] +
        0.20 * df["pct_component"] +
        0.20 * df["ratio_component"]
    )

    return df


def prepare_model_matrix(df: pd.DataFrame) -> pd.DataFrame:
    feature_df = df[MODEL_FEATURE_COLUMNS].copy()
    feature_df = feature_df.replace([np.inf, -np.inf], np.nan)

    for col in feature_df.columns:
        median_value = feature_df[col].median()
        feature_df[col] = feature_df[col].fillna(median_value)

    return feature_df


def add_model_scores(
    df: pd.DataFrame,
    contamination: float = 0.015,
    random_state: int = 42,
) -> pd.DataFrame:
    df = df.copy()

    model_input = prepare_model_matrix(df)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )

    model.fit(model_input)

    raw_score = -model.decision_function(model_input)
    prediction = model.predict(model_input)

    df["model_raw_score"] = raw_score
    df["model_score_normalized"] = minmax_normalize(df["model_raw_score"])
    df["model_flag"] = prediction == -1

    return df


def build_anomaly_reason(row: pd.Series) -> str:
    reasons: List[str] = []

    if bool(row["rule_flag_zscore_96"]):
        reasons.append("zscore_96_spike")
    if bool(row["rule_flag_local_zscore_16"]):
        reasons.append("local_window_spike")
    if bool(row["rule_flag_pct_change"]):
        reasons.append("abrupt_interval_change")
    if bool(row["rule_flag_ratio_to_baseline"]):
        reasons.append("deviation_from_hourly_baseline")
    if bool(row["model_flag"]):
        reasons.append("isolation_forest_flag")
    if bool(row["hybrid_flag"]) and not reasons:
        reasons.append("hybrid_score_threshold")

    return ", ".join(reasons)


def assign_severity(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if df["is_anomaly"].sum() == 0:
        df["anomaly_severity"] = "None"
        return df

    medium_cutoff = df.loc[df["is_anomaly"], "anomaly_score"].quantile(0.90)
    high_cutoff = df.loc[df["is_anomaly"], "anomaly_score"].quantile(0.98)

    def classify(row: pd.Series) -> str:
        if not bool(row["is_anomaly"]):
            return "None"
        if row["anomaly_score"] >= high_cutoff:
            return "High"
        if row["anomaly_score"] >= medium_cutoff:
            return "Medium"
        return "Low"

    df["anomaly_severity"] = df.apply(classify, axis=1)
    return df


def finalize_anomaly_flags(
    df: pd.DataFrame,
    score_quantile_threshold: float = 0.985,
) -> Tuple[pd.DataFrame, float]:
    df = df.copy()

    df["anomaly_score"] = (
        0.55 * df["rule_score"] +
        0.45 * df["model_score_normalized"]
    )

    score_threshold = float(df["anomaly_score"].quantile(score_quantile_threshold))
    df["hybrid_flag"] = df["anomaly_score"] >= score_threshold

    df["is_anomaly"] = (
        df["hybrid_flag"] |
        (df["rule_count"] >= 2) |
        df["model_flag"]
    )

    df["anomaly_reason"] = df.apply(build_anomaly_reason, axis=1)
    df = assign_severity(df)

    return df, score_threshold


def dataframe_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    export_df = df.copy()

    for col in export_df.columns:
        if pd.api.types.is_datetime64_any_dtype(export_df[col]):
            export_df[col] = export_df[col].astype(str)

    return export_df.to_dict(orient="records")


def build_meter_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby(["meter_id", "region"])
        .agg(
            record_count=("meter_id", "size"),
            anomaly_count=("is_anomaly", "sum"),
            avg_anomaly_score=("anomaly_score", "mean"),
            max_anomaly_score=("anomaly_score", "max"),
            avg_consumption_kwh=("consumption_kwh", "mean"),
        )
        .reset_index()
    )

    summary["anomaly_rate_pct"] = (
        summary["anomaly_count"] / summary["record_count"] * 100
    )

    numeric_cols = [
        "avg_anomaly_score",
        "max_anomaly_score",
        "avg_consumption_kwh",
        "anomaly_rate_pct",
    ]
    for col in numeric_cols:
        summary[col] = summary[col].round(4)

    summary = summary.sort_values(
        ["anomaly_count", "max_anomaly_score"],
        ascending=[False, False]
    ).reset_index(drop=True)

    return summary


def build_region_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("region")
        .agg(
            meter_count=("meter_id", "nunique"),
            record_count=("meter_id", "size"),
            anomaly_count=("is_anomaly", "sum"),
            avg_anomaly_score=("anomaly_score", "mean"),
            max_anomaly_score=("anomaly_score", "max"),
        )
        .reset_index()
    )

    summary["anomaly_rate_pct"] = (
        summary["anomaly_count"] / summary["record_count"] * 100
    )

    numeric_cols = [
        "avg_anomaly_score",
        "max_anomaly_score",
        "anomaly_rate_pct",
    ]
    for col in numeric_cols:
        summary[col] = summary[col].round(4)

    summary = summary.sort_values(
        ["anomaly_count", "max_anomaly_score"],
        ascending=[False, False]
    ).reset_index(drop=True)

    return summary


def build_daily_anomaly_counts(df: pd.DataFrame) -> pd.DataFrame:
    anomalies = df[df["is_anomaly"]].copy()
    anomalies["date"] = anomalies["reading_timestamp"].dt.date.astype(str)

    if anomalies.empty:
        return pd.DataFrame(columns=["date", "anomaly_count", "avg_anomaly_score", "max_anomaly_score"])

    daily = (
        anomalies.groupby("date")
        .agg(
            anomaly_count=("is_anomaly", "sum"),
            avg_anomaly_score=("anomaly_score", "mean"),
            max_anomaly_score=("anomaly_score", "max"),
        )
        .reset_index()
        .sort_values("date")
    )

    daily["avg_anomaly_score"] = daily["avg_anomaly_score"].round(4)
    daily["max_anomaly_score"] = daily["max_anomaly_score"].round(4)

    return daily


def build_summary(
    df: pd.DataFrame,
    anomalies_df: pd.DataFrame,
    meter_summary: pd.DataFrame,
    region_summary: pd.DataFrame,
    score_threshold: float,
    contamination: float,
) -> Dict[str, Any]:
    total_rows = int(len(df))
    anomaly_count = int(anomalies_df.shape[0])
    anomaly_rate_pct = round((anomaly_count / total_rows) * 100, 4) if total_rows > 0 else 0.0

    top_meter = meter_summary.iloc[0].to_dict() if not meter_summary.empty else {}
    top_region = region_summary.iloc[0].to_dict() if not region_summary.empty else {}

    severity_counts = (
        anomalies_df["anomaly_severity"].value_counts().to_dict()
        if not anomalies_df.empty else {}
    )

    return {
        "rows_analyzed": total_rows,
        "meter_count": int(df["meter_id"].nunique()),
        "region_count": int(df["region"].nunique()) if "region" in df.columns else 0,
        "anomaly_count": anomaly_count,
        "anomaly_rate_pct": anomaly_rate_pct,
        "score_threshold": round(score_threshold, 6),
        "model_contamination": contamination,
        "date_range_start": str(df["reading_timestamp"].min()),
        "date_range_end": str(df["reading_timestamp"].max()),
        "avg_anomaly_score": round(float(df["anomaly_score"].mean()), 6),
        "max_anomaly_score": round(float(df["anomaly_score"].max()), 6),
        "top_anomaly_meter": top_meter,
        "top_anomaly_region": top_region,
        "severity_counts": severity_counts,
    }


def save_json(data: Any, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if isinstance(data, pd.DataFrame):
        payload = dataframe_to_records(data)
    else:
        payload = data

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4)


def save_text_summary(summary: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    top_meter = summary.get("top_anomaly_meter", {})
    top_region = summary.get("top_anomaly_region", {})
    severity_counts = summary.get("severity_counts", {})

    lines = [
        "SMART METER ANOMALY DETECTION SUMMARY",
        "=" * 40,
        "",
        f"Rows analyzed: {summary['rows_analyzed']}",
        f"Meter count: {summary['meter_count']}",
        f"Region count: {summary['region_count']}",
        f"Anomaly count: {summary['anomaly_count']}",
        f"Anomaly rate (%): {summary['anomaly_rate_pct']}",
        f"Hybrid score threshold: {summary['score_threshold']}",
        f"Model contamination: {summary['model_contamination']}",
        f"Date range start: {summary['date_range_start']}",
        f"Date range end: {summary['date_range_end']}",
        f"Average anomaly score: {summary['avg_anomaly_score']}",
        f"Max anomaly score: {summary['max_anomaly_score']}",
        "",
        "Key observations:",
        f"- Top anomaly meter: {top_meter.get('meter_id', 'N/A')} ({top_meter.get('anomaly_count', 'N/A')} anomalies)",
        f"- Top anomaly region: {top_region.get('region', 'N/A')} ({top_region.get('anomaly_count', 'N/A')} anomalies)",
        f"- Severity counts: {severity_counts}",
    ]

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def plot_anomaly_count_by_meter(meter_summary: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = meter_summary.sort_values("anomaly_count", ascending=False)

    plt.figure(figsize=(12, 6))
    plt.bar(plot_df["meter_id"], plot_df["anomaly_count"])
    plt.title("Anomaly Count by Meter")
    plt.xlabel("Meter ID")
    plt.ylabel("Anomaly Count")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_anomaly_timeline_daily(daily_counts: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if daily_counts.empty:
        plt.figure(figsize=(10, 5))
        plt.title("Daily Anomaly Counts")
        plt.xlabel("Date")
        plt.ylabel("Anomaly Count")
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return

    plt.figure(figsize=(12, 5))
    plt.plot(daily_counts["date"], daily_counts["anomaly_count"], marker="o")
    plt.title("Daily Anomaly Counts")
    plt.xlabel("Date")
    plt.ylabel("Anomaly Count")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_anomaly_score_distribution(df: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plt.figure(figsize=(10, 5))
    plt.hist(df["anomaly_score"], bins=50)
    plt.title("Anomaly Score Distribution")
    plt.xlabel("Anomaly Score")
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_anomaly_score_vs_consumption(df: pd.DataFrame, output_path: str, sample_size: int = 2500) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = df[["consumption_kwh", "anomaly_score"]].dropna().copy()

    if len(plot_df) > sample_size:
        plot_df = plot_df.sample(sample_size, random_state=42)

    plt.figure(figsize=(8, 5))
    plt.scatter(plot_df["consumption_kwh"], plot_df["anomaly_score"], alpha=0.5)
    plt.title("Anomaly Score vs Consumption")
    plt.xlabel("Consumption (kWh)")
    plt.ylabel("Anomaly Score")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def run_anomaly_detection(
    input_file: str,
    contamination: float = 0.015,
    score_quantile_threshold: float = 0.985,
) -> Dict[str, Any]:
    df = load_feature_data(input_file)
    validate_schema(df)
    df = sort_data(df)

    df = add_rule_features(df)
    df = add_model_scores(df, contamination=contamination, random_state=42)
    df, score_threshold = finalize_anomaly_flags(
        df=df,
        score_quantile_threshold=score_quantile_threshold,
    )

    df = sort_data(df)

    anomalies_df = df[df["is_anomaly"]].copy().sort_values(
        ["anomaly_score", "reading_timestamp"],
        ascending=[False, True]
    ).reset_index(drop=True)

    meter_summary = build_meter_summary(df)
    region_summary = build_region_summary(df)
    daily_counts = build_daily_anomaly_counts(df)

    summary = build_summary(
        df=df,
        anomalies_df=anomalies_df,
        meter_summary=meter_summary,
        region_summary=region_summary,
        score_threshold=score_threshold,
        contamination=contamination,
    )

    return {
        "scored_df": df,
        "anomalies_df": anomalies_df,
        "meter_summary": meter_summary,
        "region_summary": region_summary,
        "daily_counts": daily_counts,
        "summary": summary,
    }