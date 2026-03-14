import os

from app.analytics.anomaly_detection import (
    plot_anomaly_count_by_meter,
    plot_anomaly_score_distribution,
    plot_anomaly_score_vs_consumption,
    plot_anomaly_timeline_daily,
    run_anomaly_detection,
    save_json,
    save_text_summary,
)


INPUT_FILE = "data/processed/meter_interval_features.csv"

SCORED_OUTPUT_FILE = "data/processed/meter_interval_anomaly_scored.csv"
ANOMALIES_ONLY_FILE = "data/processed/meter_interval_anomalies_only.csv"

SUMMARY_JSON = "outputs/reports/anomaly_summary.json"
SUMMARY_TEXT = "outputs/reports/anomaly_summary.txt"

ANOMALY_FLAGS_JSON = "outputs/json/anomaly_flags.json"
ANOMALY_METER_SUMMARY_JSON = "outputs/json/anomaly_meter_summary.json"
ANOMALY_REGION_SUMMARY_JSON = "outputs/json/anomaly_region_summary.json"
ANOMALY_DAILY_COUNTS_JSON = "outputs/json/anomaly_daily_counts.json"

CHART_METER_COUNTS = "outputs/charts/anomaly_count_by_meter.png"
CHART_DAILY_TIMELINE = "outputs/charts/anomaly_timeline_daily.png"
CHART_SCORE_DISTRIBUTION = "outputs/charts/anomaly_score_distribution.png"
CHART_SCORE_VS_CONSUMPTION = "outputs/charts/anomaly_score_vs_consumption.png"


def main():
    outputs = run_anomaly_detection(
        input_file=INPUT_FILE,
        contamination=0.015,
        score_quantile_threshold=0.985,
    )

    scored_df = outputs["scored_df"]
    anomalies_df = outputs["anomalies_df"]
    meter_summary = outputs["meter_summary"]
    region_summary = outputs["region_summary"]
    daily_counts = outputs["daily_counts"]
    summary = outputs["summary"]

    os.makedirs(os.path.dirname(SCORED_OUTPUT_FILE), exist_ok=True)
    scored_df.to_csv(SCORED_OUTPUT_FILE, index=False)
    anomalies_df.to_csv(ANOMALIES_ONLY_FILE, index=False)

    save_json(summary, SUMMARY_JSON)
    save_text_summary(summary, SUMMARY_TEXT)

    save_json(anomalies_df, ANOMALY_FLAGS_JSON)
    save_json(meter_summary, ANOMALY_METER_SUMMARY_JSON)
    save_json(region_summary, ANOMALY_REGION_SUMMARY_JSON)
    save_json(daily_counts, ANOMALY_DAILY_COUNTS_JSON)

    plot_anomaly_count_by_meter(meter_summary, CHART_METER_COUNTS)
    plot_anomaly_timeline_daily(daily_counts, CHART_DAILY_TIMELINE)
    plot_anomaly_score_distribution(scored_df, CHART_SCORE_DISTRIBUTION)
    plot_anomaly_score_vs_consumption(scored_df, CHART_SCORE_VS_CONSUMPTION)

    print("Anomaly detection completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"Scored dataset: {SCORED_OUTPUT_FILE}")
    print(f"Anomalies-only dataset: {ANOMALIES_ONLY_FILE}")
    print(f"Summary JSON: {SUMMARY_JSON}")
    print(f"Summary text: {SUMMARY_TEXT}")
    print(f"Anomaly flags JSON: {ANOMALY_FLAGS_JSON}")
    print(f"Meter summary JSON: {ANOMALY_METER_SUMMARY_JSON}")
    print(f"Region summary JSON: {ANOMALY_REGION_SUMMARY_JSON}")
    print(f"Daily counts JSON: {ANOMALY_DAILY_COUNTS_JSON}")
    print("Charts generated in outputs/charts/")


if __name__ == "__main__":
    main()