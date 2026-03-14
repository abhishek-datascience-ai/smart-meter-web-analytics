from app.analytics.data_profiling import (
    load_meter_data,
    standardize_meter_data,
    build_profile_report,
    save_report_as_json,
    save_report_as_text,
)
from app.core.config import settings


INPUT_FILE = settings.OUTPUT_RAW_FILE
OUTPUT_JSON = "outputs/reports/data_profile_summary.json"
OUTPUT_TEXT = "outputs/reports/data_profile_summary.txt"


def main():
    df = load_meter_data(INPUT_FILE)
    df = standardize_meter_data(df)

    report = build_profile_report(df)

    save_report_as_json(report, OUTPUT_JSON)
    save_report_as_text(report, OUTPUT_TEXT)

    print("Data profiling completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"JSON report: {OUTPUT_JSON}")
    print(f"Text report: {OUTPUT_TEXT}")


if __name__ == "__main__":
    main()