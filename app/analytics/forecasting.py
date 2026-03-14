import json
import os
from typing import Any, Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from joblib import dump
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


TARGET_COLUMN = "target_next_4"

REQUIRED_COLUMNS = [
    "meter_id",
    "region",
    "reading_timestamp",
    "consumption_kwh",
    "voltage",
    "current",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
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
    "deviation_from_rolling_mean_16",
    "anomaly_zscore_96",
    TARGET_COLUMN,
]

# Deliberately exclude leakage-prone baseline features:
# - meter_hour_mean
# - deviation_from_meter_hour_mean
# - ratio_to_meter_hour_mean
# Also exclude future targets from model inputs.
CATEGORICAL_FEATURES = [
    "meter_id",
    "region",
]

NUMERIC_FEATURES = [
    "consumption_kwh",
    "voltage",
    "current",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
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
    "deviation_from_rolling_mean_16",
    "anomaly_zscore_96",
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
        raise ValueError(f"Missing required columns for forecasting: {missing}")


def sort_data(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)


def get_model_feature_columns() -> List[str]:
    return CATEGORICAL_FEATURES + NUMERIC_FEATURES


def build_onehot_encoder() -> OneHotEncoder:
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def split_train_test_by_time(
    df: pd.DataFrame,
    test_ratio: float = 0.20,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    unique_ts = np.array(sorted(df["reading_timestamp"].dropna().unique()))
    if len(unique_ts) < 2:
        raise ValueError("Not enough timestamps for time-based train/test split.")

    cutoff_idx = int(len(unique_ts) * (1 - test_ratio))
    cutoff_idx = min(max(1, cutoff_idx), len(unique_ts) - 1)
    cutoff_ts = pd.Timestamp(unique_ts[cutoff_idx])

    train_df = df[df["reading_timestamp"] < cutoff_ts].copy()
    test_df = df[df["reading_timestamp"] >= cutoff_ts].copy()

    if train_df.empty or test_df.empty:
        raise ValueError("Train/test split failed. One split is empty.")

    return train_df, test_df, cutoff_ts


def build_model_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", build_onehot_encoder(), CATEGORICAL_FEATURES),
            ("num", "passthrough", NUMERIC_FEATURES),
        ]
    )

    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=14,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )
    return pipeline


def safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)

    mask = np.abs(y_true) > 1e-6
    if mask.sum() == 0:
        return 0.0

    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def calculate_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    mae = mean_absolute_error(y_true, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mape = safe_mape(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)

    return {
        "mae": round(float(mae), 6),
        "rmse": round(float(rmse), 6),
        "mape_pct": round(float(mape), 6),
        "r2": round(float(r2), 6),
    }


def build_prediction_frame(
    test_df: pd.DataFrame,
    y_true: np.ndarray,
    model_pred: np.ndarray,
    baseline_pred: np.ndarray,
) -> pd.DataFrame:
    pred_df = test_df[
        ["meter_id", "region", "reading_timestamp", "consumption_kwh", TARGET_COLUMN]
    ].copy()

    pred_df = pred_df.rename(columns={TARGET_COLUMN: "actual_target"})
    pred_df["baseline_prediction"] = baseline_pred
    pred_df["model_prediction"] = model_pred
    pred_df["baseline_abs_error"] = np.abs(pred_df["actual_target"] - pred_df["baseline_prediction"])
    pred_df["model_abs_error"] = np.abs(pred_df["actual_target"] - pred_df["model_prediction"])
    pred_df["model_squared_error"] = (pred_df["actual_target"] - pred_df["model_prediction"]) ** 2

    return pred_df.sort_values(["meter_id", "reading_timestamp"]).reset_index(drop=True)


def build_meter_metrics(pred_df: pd.DataFrame) -> pd.DataFrame:
    rows = []

    for meter_id, group in pred_df.groupby("meter_id"):
        y_true = group["actual_target"].to_numpy()
        model_pred = group["model_prediction"].to_numpy()
        baseline_pred = group["baseline_prediction"].to_numpy()

        model_metrics = calculate_metrics(y_true, model_pred)
        baseline_metrics = calculate_metrics(y_true, baseline_pred)

        rows.append({
            "meter_id": meter_id,
            "region": group["region"].iloc[0],
            "record_count": int(len(group)),
            "model_mae": model_metrics["mae"],
            "model_rmse": model_metrics["rmse"],
            "model_mape_pct": model_metrics["mape_pct"],
            "model_r2": model_metrics["r2"],
            "baseline_mae": baseline_metrics["mae"],
            "baseline_rmse": baseline_metrics["rmse"],
            "baseline_mape_pct": baseline_metrics["mape_pct"],
            "baseline_r2": baseline_metrics["r2"],
            "mae_improvement_pct": round(
                ((baseline_metrics["mae"] - model_metrics["mae"]) / baseline_metrics["mae"] * 100)
                if baseline_metrics["mae"] > 1e-9 else 0.0,
                4,
            ),
        })

    meter_metrics = pd.DataFrame(rows).sort_values("model_mae").reset_index(drop=True)
    return meter_metrics


def build_daily_summary(pred_df: pd.DataFrame) -> pd.DataFrame:
    df = pred_df.copy()
    df["date"] = df["reading_timestamp"].dt.date.astype(str)

    daily = (
        df.groupby("date")
        .agg(
            actual_mean=("actual_target", "mean"),
            model_prediction_mean=("model_prediction", "mean"),
            baseline_prediction_mean=("baseline_prediction", "mean"),
            model_mae=("model_abs_error", "mean"),
            baseline_mae=("baseline_abs_error", "mean"),
        )
        .reset_index()
        .sort_values("date")
    )

    numeric_cols = [
        "actual_mean",
        "model_prediction_mean",
        "baseline_prediction_mean",
        "model_mae",
        "baseline_mae",
    ]
    for col in numeric_cols:
        daily[col] = daily[col].round(6)

    return daily


def get_feature_names_from_pipeline(pipeline: Pipeline) -> List[str]:
    preprocessor = pipeline.named_steps["preprocessor"]
    encoder = preprocessor.named_transformers_["cat"]

    cat_names = list(encoder.get_feature_names_out(CATEGORICAL_FEATURES))
    num_names = list(NUMERIC_FEATURES)

    return cat_names + num_names


def build_feature_importance_df(pipeline: Pipeline) -> pd.DataFrame:
    model = pipeline.named_steps["model"]
    feature_names = get_feature_names_from_pipeline(pipeline)

    importances = pd.DataFrame({
        "feature": feature_names,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False).reset_index(drop=True)

    importances["importance"] = importances["importance"].round(6)
    return importances


def dataframe_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    export_df = df.copy()

    for col in export_df.columns:
        if pd.api.types.is_datetime64_any_dtype(export_df[col]):
            export_df[col] = export_df[col].astype(str)

    return export_df.to_dict(orient="records")


def build_summary(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    cutoff_ts: pd.Timestamp,
    model_metrics: Dict[str, float],
    baseline_metrics: Dict[str, float],
    meter_metrics: pd.DataFrame,
    feature_importance_df: pd.DataFrame,
) -> Dict[str, Any]:
    best_meter = meter_metrics.sort_values("model_mae", ascending=True).iloc[0].to_dict()
    worst_meter = meter_metrics.sort_values("model_mae", ascending=False).iloc[0].to_dict()

    top_features = feature_importance_df.head(10).to_dict(orient="records")

    mae_improvement_pct = (
        ((baseline_metrics["mae"] - model_metrics["mae"]) / baseline_metrics["mae"] * 100)
        if baseline_metrics["mae"] > 1e-9 else 0.0
    )

    rmse_improvement_pct = (
        ((baseline_metrics["rmse"] - model_metrics["rmse"]) / baseline_metrics["rmse"] * 100)
        if baseline_metrics["rmse"] > 1e-9 else 0.0
    )

    return {
        "forecast_horizon": "1 hour ahead (target_next_4)",
        "rows_train": int(len(train_df)),
        "rows_test": int(len(test_df)),
        "meter_count_train": int(train_df["meter_id"].nunique()),
        "meter_count_test": int(test_df["meter_id"].nunique()),
        "train_date_range_start": str(train_df["reading_timestamp"].min()),
        "train_date_range_end": str(train_df["reading_timestamp"].max()),
        "test_date_range_start": str(test_df["reading_timestamp"].min()),
        "test_date_range_end": str(test_df["reading_timestamp"].max()),
        "time_split_cutoff": str(cutoff_ts),
        "model_metrics": model_metrics,
        "baseline_metrics": baseline_metrics,
        "mae_improvement_pct_vs_baseline": round(float(mae_improvement_pct), 4),
        "rmse_improvement_pct_vs_baseline": round(float(rmse_improvement_pct), 4),
        "best_meter_by_model_mae": best_meter,
        "worst_meter_by_model_mae": worst_meter,
        "top_feature_importance": top_features,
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

    model_metrics = summary["model_metrics"]
    baseline_metrics = summary["baseline_metrics"]
    best_meter = summary["best_meter_by_model_mae"]
    worst_meter = summary["worst_meter_by_model_mae"]

    lines = [
        "SMART METER FORECASTING SUMMARY",
        "=" * 40,
        "",
        f"Forecast horizon: {summary['forecast_horizon']}",
        f"Train rows: {summary['rows_train']}",
        f"Test rows: {summary['rows_test']}",
        f"Train meter count: {summary['meter_count_train']}",
        f"Test meter count: {summary['meter_count_test']}",
        f"Train date range start: {summary['train_date_range_start']}",
        f"Train date range end: {summary['train_date_range_end']}",
        f"Test date range start: {summary['test_date_range_start']}",
        f"Test date range end: {summary['test_date_range_end']}",
        f"Time split cutoff: {summary['time_split_cutoff']}",
        "",
        "Model metrics:",
        f"- MAE: {model_metrics['mae']}",
        f"- RMSE: {model_metrics['rmse']}",
        f"- MAPE (%): {model_metrics['mape_pct']}",
        f"- R2: {model_metrics['r2']}",
        "",
        "Baseline metrics:",
        f"- MAE: {baseline_metrics['mae']}",
        f"- RMSE: {baseline_metrics['rmse']}",
        f"- MAPE (%): {baseline_metrics['mape_pct']}",
        f"- R2: {baseline_metrics['r2']}",
        "",
        f"MAE improvement vs baseline (%): {summary['mae_improvement_pct_vs_baseline']}",
        f"RMSE improvement vs baseline (%): {summary['rmse_improvement_pct_vs_baseline']}",
        "",
        "Meter highlights:",
        f"- Best meter by model MAE: {best_meter.get('meter_id', 'N/A')} ({best_meter.get('model_mae', 'N/A')})",
        f"- Worst meter by model MAE: {worst_meter.get('meter_id', 'N/A')} ({worst_meter.get('model_mae', 'N/A')})",
        "",
        "Top feature importance:",
    ]

    for item in summary["top_feature_importance"][:10]:
        lines.append(f"- {item['feature']}: {item['importance']}")

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def plot_actual_vs_predicted_top_meter(pred_df: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    meter_totals = (
        pred_df.groupby("meter_id")["actual_target"]
        .sum()
        .sort_values(ascending=False)
    )
    top_meter = meter_totals.index[0]

    plot_df = pred_df[pred_df["meter_id"] == top_meter].copy()
    plot_df = plot_df.sort_values("reading_timestamp").tail(7 * 24 * 4)

    plt.figure(figsize=(12, 5))
    plt.plot(plot_df["reading_timestamp"], plot_df["actual_target"], label="Actual")
    plt.plot(plot_df["reading_timestamp"], plot_df["model_prediction"], label="Model Prediction")
    plt.plot(plot_df["reading_timestamp"], plot_df["baseline_prediction"], label="Baseline Prediction")
    plt.title(f"Actual vs Predicted — {top_meter}")
    plt.xlabel("Timestamp")
    plt.ylabel("Consumption (kWh)")
    plt.xticks(rotation=45, ha="right")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_mae_by_meter(meter_metrics: pd.DataFrame, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = meter_metrics.sort_values("model_mae", ascending=True)

    x = np.arange(len(plot_df))
    width = 0.35

    plt.figure(figsize=(12, 6))
    plt.bar(x - width / 2, plot_df["model_mae"], width=width, label="Model MAE")
    plt.bar(x + width / 2, plot_df["baseline_mae"], width=width, label="Baseline MAE")
    plt.xticks(x, plot_df["meter_id"], rotation=45, ha="right")
    plt.title("Forecast MAE by Meter")
    plt.xlabel("Meter ID")
    plt.ylabel("MAE")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_feature_importance(feature_importance_df: pd.DataFrame, output_path: str, top_n: int = 15) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = feature_importance_df.head(top_n).sort_values("importance", ascending=True)

    plt.figure(figsize=(10, 6))
    plt.barh(plot_df["feature"], plot_df["importance"])
    plt.title("Top Forecast Feature Importance")
    plt.xlabel("Importance")
    plt.ylabel("Feature")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_actual_vs_predicted_scatter(pred_df: pd.DataFrame, output_path: str, sample_size: int = 2500) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plot_df = pred_df[["actual_target", "model_prediction"]].dropna().copy()
    if len(plot_df) > sample_size:
        plot_df = plot_df.sample(sample_size, random_state=42)

    plt.figure(figsize=(8, 6))
    plt.scatter(plot_df["actual_target"], plot_df["model_prediction"], alpha=0.5)

    max_val = max(plot_df["actual_target"].max(), plot_df["model_prediction"].max())
    min_val = min(plot_df["actual_target"].min(), plot_df["model_prediction"].min())
    plt.plot([min_val, max_val], [min_val, max_val])

    plt.title("Actual vs Predicted Scatter")
    plt.xlabel("Actual Target")
    plt.ylabel("Model Prediction")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def run_forecasting(
    input_file: str,
    model_output_path: str,
    test_ratio: float = 0.20,
) -> Dict[str, Any]:
    df = load_feature_data(input_file)
    validate_schema(df)
    df = sort_data(df)

    feature_cols = get_model_feature_columns()

    train_df, test_df, cutoff_ts = split_train_test_by_time(df, test_ratio=test_ratio)

    X_train = train_df[feature_cols].copy()
    y_train = train_df[TARGET_COLUMN].to_numpy()

    X_test = test_df[feature_cols].copy()
    y_test = test_df[TARGET_COLUMN].to_numpy()

    baseline_pred = test_df["consumption_kwh"].to_numpy()

    pipeline = build_model_pipeline()
    pipeline.fit(X_train, y_train)

    model_pred = pipeline.predict(X_test)

    model_metrics = calculate_metrics(y_test, model_pred)
    baseline_metrics = calculate_metrics(y_test, baseline_pred)

    pred_df = build_prediction_frame(
        test_df=test_df,
        y_true=y_test,
        model_pred=model_pred,
        baseline_pred=baseline_pred,
    )

    meter_metrics = build_meter_metrics(pred_df)
    daily_summary = build_daily_summary(pred_df)
    feature_importance_df = build_feature_importance_df(pipeline)

    os.makedirs(os.path.dirname(model_output_path), exist_ok=True)
    dump(pipeline, model_output_path)

    summary = build_summary(
        train_df=train_df,
        test_df=test_df,
        cutoff_ts=cutoff_ts,
        model_metrics=model_metrics,
        baseline_metrics=baseline_metrics,
        meter_metrics=meter_metrics,
        feature_importance_df=feature_importance_df,
    )

    return {
        "pred_df": pred_df,
        "meter_metrics": meter_metrics,
        "daily_summary": daily_summary,
        "feature_importance_df": feature_importance_df,
        "summary": summary,
    }