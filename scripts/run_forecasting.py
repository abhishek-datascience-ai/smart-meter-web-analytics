import os

from app.analytics.forecasting import (
    plot_actual_vs_predicted_scatter,
    plot_actual_vs_predicted_top_meter,
    plot_feature_importance,
    plot_mae_by_meter,
    run_forecasting,
    save_json,
    save_text_summary,
)


INPUT_FILE = "data/processed/meter_interval_features.csv"
MODEL_OUTPUT_FILE = "models/forecasting/load_forecast_model.joblib"

PREDICTIONS_OUTPUT_FILE = "data/processed/forecast_test_predictions.csv"

SUMMARY_JSON = "outputs/reports/forecast_summary.json"
SUMMARY_TEXT = "outputs/reports/forecast_summary.txt"

METER_METRICS_JSON = "outputs/json/forecast_meter_metrics.json"
DAILY_SUMMARY_JSON = "outputs/json/forecast_daily_summary.json"
PREDICTION_SAMPLE_JSON = "outputs/json/forecast_prediction_sample.json"

CHART_TOP_METER = "outputs/charts/forecast_actual_vs_predicted_top_meter.png"
CHART_MAE_BY_METER = "outputs/charts/forecast_mae_by_meter.png"
CHART_FEATURE_IMPORTANCE = "outputs/charts/forecast_feature_importance.png"
CHART_SCATTER = "outputs/charts/forecast_actual_vs_predicted_scatter.png"


def main():
    outputs = run_forecasting(
        input_file=INPUT_FILE,
        model_output_path=MODEL_OUTPUT_FILE,
        test_ratio=0.20,
    )

    pred_df = outputs["pred_df"]
    meter_metrics = outputs["meter_metrics"]
    daily_summary = outputs["daily_summary"]
    feature_importance_df = outputs["feature_importance_df"]
    summary = outputs["summary"]

    os.makedirs(os.path.dirname(PREDICTIONS_OUTPUT_FILE), exist_ok=True)
    pred_df.to_csv(PREDICTIONS_OUTPUT_FILE, index=False)

    save_json(summary, SUMMARY_JSON)
    save_text_summary(summary, SUMMARY_TEXT)

    save_json(meter_metrics, METER_METRICS_JSON)
    save_json(daily_summary, DAILY_SUMMARY_JSON)
    save_json(pred_df.head(500), PREDICTION_SAMPLE_JSON)

    plot_actual_vs_predicted_top_meter(pred_df, CHART_TOP_METER)
    plot_mae_by_meter(meter_metrics, CHART_MAE_BY_METER)
    plot_feature_importance(feature_importance_df, CHART_FEATURE_IMPORTANCE)
    plot_actual_vs_predicted_scatter(pred_df, CHART_SCATTER)

    print("Forecasting completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"Saved model: {MODEL_OUTPUT_FILE}")
    print(f"Predictions file: {PREDICTIONS_OUTPUT_FILE}")
    print(f"Summary JSON: {SUMMARY_JSON}")
    print(f"Summary text: {SUMMARY_TEXT}")
    print(f"Meter metrics JSON: {METER_METRICS_JSON}")
    print(f"Daily summary JSON: {DAILY_SUMMARY_JSON}")
    print(f"Prediction sample JSON: {PREDICTION_SAMPLE_JSON}")
    print("Charts generated in outputs/charts/")


if __name__ == "__main__":
    main()