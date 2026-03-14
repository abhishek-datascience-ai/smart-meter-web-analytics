from app.analytics.eda import (
    plot_average_daily_load_curve,
    plot_consumption_distribution,
    plot_consumption_vs_voltage,
    plot_meter_total_consumption,
    plot_region_total_consumption,
    plot_weekday_vs_weekend_load,
    run_eda,
    save_json,
    save_text_summary,
)
from app.core.config import settings


INPUT_FILE = "data/processed/meter_interval_data_clean.csv"

EDA_SUMMARY_JSON = "outputs/reports/eda_summary.json"
EDA_SUMMARY_TEXT = "outputs/reports/eda_summary.txt"

EDA_DAILY_PROFILE_JSON = "outputs/json/eda_daily_profile.json"
EDA_METER_SUMMARY_JSON = "outputs/json/eda_meter_summary.json"
EDA_REGION_SUMMARY_JSON = "outputs/json/eda_region_summary.json"
EDA_WEEKDAY_WEEKEND_JSON = "outputs/json/eda_weekday_weekend_profile.json"
EDA_DAY_OF_WEEK_JSON = "outputs/json/eda_day_of_week_profile.json"

CHART_CONSUMPTION_DISTRIBUTION = "outputs/charts/consumption_distribution.png"
CHART_DAILY_LOAD_CURVE = "outputs/charts/average_daily_load_curve.png"
CHART_WEEKDAY_WEEKEND = "outputs/charts/weekday_vs_weekend_load.png"
CHART_METER_TOTAL = "outputs/charts/meter_total_consumption.png"
CHART_REGION_TOTAL = "outputs/charts/region_total_consumption.png"
CHART_CONSUMPTION_VOLTAGE = "outputs/charts/consumption_vs_voltage.png"


def main():
    eda_outputs = run_eda(INPUT_FILE)

    dataset_summary = eda_outputs["dataset_summary"]
    meter_summary = eda_outputs["meter_summary"]
    region_summary = eda_outputs["region_summary"]
    hourly_profile = eda_outputs["hourly_profile"]
    weekday_weekend_profile = eda_outputs["weekday_weekend_profile"]
    dow_profile = eda_outputs["dow_profile"]
    df = eda_outputs["dataframe"]

    save_json(dataset_summary, EDA_SUMMARY_JSON)
    save_json(hourly_profile, EDA_DAILY_PROFILE_JSON)
    save_json(meter_summary, EDA_METER_SUMMARY_JSON)
    save_json(region_summary, EDA_REGION_SUMMARY_JSON)
    save_json(weekday_weekend_profile, EDA_WEEKDAY_WEEKEND_JSON)
    save_json(dow_profile, EDA_DAY_OF_WEEK_JSON)

    save_text_summary(
        dataset_summary=dataset_summary,
        meter_summary=meter_summary,
        region_summary=region_summary,
        hourly_profile=hourly_profile,
        dow_profile=dow_profile,
        output_path=EDA_SUMMARY_TEXT,
    )

    plot_consumption_distribution(df, CHART_CONSUMPTION_DISTRIBUTION)
    plot_average_daily_load_curve(hourly_profile, CHART_DAILY_LOAD_CURVE)
    plot_weekday_vs_weekend_load(weekday_weekend_profile, CHART_WEEKDAY_WEEKEND)
    plot_meter_total_consumption(meter_summary, CHART_METER_TOTAL)
    plot_region_total_consumption(region_summary, CHART_REGION_TOTAL)
    plot_consumption_vs_voltage(df, CHART_CONSUMPTION_VOLTAGE)

    print("EDA completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"EDA summary JSON: {EDA_SUMMARY_JSON}")
    print(f"EDA summary text: {EDA_SUMMARY_TEXT}")
    print(f"Meter summary JSON: {EDA_METER_SUMMARY_JSON}")
    print(f"Region summary JSON: {EDA_REGION_SUMMARY_JSON}")
    print(f"Daily profile JSON: {EDA_DAILY_PROFILE_JSON}")
    print(f"Weekday/weekend JSON: {EDA_WEEKDAY_WEEKEND_JSON}")
    print(f"Day-of-week JSON: {EDA_DAY_OF_WEEK_JSON}")
    print("Charts generated in outputs/charts/")


if __name__ == "__main__":
    main()