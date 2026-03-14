from typing import Dict, List

from app.services.api_data_service import (
    get_anomaly_daily_counts,
    get_anomaly_flags,
    get_anomaly_meter_summary,
    get_anomaly_summary,
    get_day_of_week_profile,
    get_daily_profile,
    get_eda_summary,
    get_forecast_daily_summary,
    get_forecast_meter_metrics,
    get_forecast_predictions,
    get_forecast_summary,
    get_meter_summary,
    get_project_status,
    get_region_summary,
    get_weekday_weekend_profile,
)


def _index_by_key(records: List[dict], key: str) -> Dict[str, dict]:
    indexed = {}
    for row in records:
        value = row.get(key)
        if value is not None:
            indexed[value] = row
    return indexed


def get_dashboard_overview() -> dict:
    status = get_project_status()
    eda = get_eda_summary()
    anomaly = get_anomaly_summary()
    forecast = get_forecast_summary()

    return {
        "project": status["project"],
        "status": status["status"],
        "kpis": {
            "row_count": eda.get("row_count"),
            "meter_count": eda.get("meter_count"),
            "region_count": eda.get("region_count"),
            "anomaly_count": anomaly.get("anomaly_count"),
            "anomaly_rate_pct": anomaly.get("anomaly_rate_pct"),
            "forecast_model_mae": forecast.get("model_metrics", {}).get("mae"),
            "forecast_model_rmse": forecast.get("model_metrics", {}).get("rmse"),
            "forecast_model_r2": forecast.get("model_metrics", {}).get("r2"),
            "forecast_mae_improvement_pct": forecast.get("mae_improvement_pct_vs_baseline"),
        },
        "date_ranges": {
            "eda_start": eda.get("date_range_start"),
            "eda_end": eda.get("date_range_end"),
            "anomaly_start": anomaly.get("date_range_start"),
            "anomaly_end": anomaly.get("date_range_end"),
            "forecast_train_start": forecast.get("train_date_range_start"),
            "forecast_train_end": forecast.get("train_date_range_end"),
            "forecast_test_start": forecast.get("test_date_range_start"),
            "forecast_test_end": forecast.get("test_date_range_end"),
        },
        "quality": {
            "anomaly_top_meter": anomaly.get("top_anomaly_meter", {}),
            "anomaly_top_region": anomaly.get("top_anomaly_region", {}),
            "forecast_best_meter": forecast.get("best_meter_by_model_mae", {}),
            "forecast_worst_meter": forecast.get("worst_meter_by_model_mae", {}),
        },
        "asset_status": status["checks"],
    }


def get_dashboard_charts() -> dict:
    return {
        "load_profiles": {
            "daily_profile": get_daily_profile(),
            "weekday_weekend_profile": get_weekday_weekend_profile(),
            "day_of_week_profile": get_day_of_week_profile(),
        },
        "consumption_breakdown": {
            "meter_summary": get_meter_summary(),
            "region_summary": get_region_summary(),
        },
        "anomaly": {
            "daily_counts": get_anomaly_daily_counts(),
        },
        "forecast": {
            "daily_summary": get_forecast_daily_summary(),
        },
    }


def get_dashboard_meter_table() -> List[dict]:
    eda_meters = get_meter_summary()
    anomaly_meters = get_anomaly_meter_summary()
    forecast_meters = get_forecast_meter_metrics()

    eda_index = _index_by_key(eda_meters, "meter_id")
    anomaly_index = _index_by_key(anomaly_meters, "meter_id")
    forecast_index = _index_by_key(forecast_meters, "meter_id")

    all_meter_ids = sorted(set(eda_index) | set(anomaly_index) | set(forecast_index))
    rows = []

    for meter_id in all_meter_ids:
        eda_row = eda_index.get(meter_id, {})
        anomaly_row = anomaly_index.get(meter_id, {})
        forecast_row = forecast_index.get(meter_id, {})

        rows.append({
            "meter_id": meter_id,
            "region": eda_row.get("region") or anomaly_row.get("region") or forecast_row.get("region"),
            "record_count": eda_row.get("record_count"),
            "total_consumption_kwh": eda_row.get("total_consumption_kwh"),
            "avg_consumption_kwh": eda_row.get("avg_consumption_kwh"),
            "peak_consumption_kwh": eda_row.get("peak_consumption_kwh"),
            "anomaly_count": anomaly_row.get("anomaly_count", 0),
            "anomaly_rate_pct": anomaly_row.get("anomaly_rate_pct", 0),
            "avg_anomaly_score": anomaly_row.get("avg_anomaly_score"),
            "model_mae": forecast_row.get("model_mae"),
            "baseline_mae": forecast_row.get("baseline_mae"),
            "mae_improvement_pct": forecast_row.get("mae_improvement_pct"),
        })

    rows.sort(
        key=lambda x: (
            x["total_consumption_kwh"] is None,
            -(x["total_consumption_kwh"] or 0),
        )
    )

    return rows


def get_dashboard_meter_detail(
    meter_id: str,
    prediction_limit: int = 200,
    anomaly_limit: int = 100,
) -> dict:
    eda_meter = next((x for x in get_meter_summary() if x.get("meter_id") == meter_id), None)
    anomaly_meter = next((x for x in get_anomaly_meter_summary() if x.get("meter_id") == meter_id), None)
    forecast_meter = next((x for x in get_forecast_meter_metrics() if x.get("meter_id") == meter_id), None)

    predictions = get_forecast_predictions(limit=prediction_limit, meter_id=meter_id)
    anomalies = get_anomaly_flags(limit=anomaly_limit, meter_id=meter_id)

    if not any([eda_meter, anomaly_meter, forecast_meter, predictions, anomalies]):
        raise KeyError(f"Meter not found: {meter_id}")

    return {
        "meter_id": meter_id,
        "eda_summary": eda_meter,
        "anomaly_summary": anomaly_meter,
        "forecast_summary": forecast_meter,
        "recent_predictions": predictions,
        "recent_anomalies": anomalies,
    }