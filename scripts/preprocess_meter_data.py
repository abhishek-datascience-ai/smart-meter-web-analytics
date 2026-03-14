import os

from app.analytics.preprocessing import (
    preprocess_meter_data,
    save_summary_json,
    save_summary_text,
)
from app.core.config import settings


INPUT_FILE = settings.OUTPUT_RAW_FILE
OUTPUT_FILE = "data/processed/meter_interval_data_clean.csv"
OUTPUT_JSON = "outputs/reports/preprocessing_summary.json"
OUTPUT_TEXT = "outputs/reports/preprocessing_summary.txt"


def main():
    cleaned_df, summary = preprocess_meter_data(
        input_file=INPUT_FILE,
        min_records_per_meter=500,
        expected_interval_minutes_override=15,
    )

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    cleaned_df.to_csv(OUTPUT_FILE, index=False)

    save_summary_json(summary, OUTPUT_JSON)
    save_summary_text(summary, OUTPUT_TEXT)

    print("Preprocessing completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"Processed file: {OUTPUT_FILE}")
    print(f"Summary JSON: {OUTPUT_JSON}")
    print(f"Summary text: {OUTPUT_TEXT}")
    print(f"Final rows: {len(cleaned_df)}")
    print(f"Final distinct meters: {cleaned_df['meter_id'].nunique()}")


if __name__ == "__main__":
    main()