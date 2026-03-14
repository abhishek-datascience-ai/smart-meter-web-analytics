import os

from app.analytics.feature_engineering import (
    engineer_features,
    save_summary_json,
    save_summary_text,
)
from app.core.config import settings


INPUT_FILE = "data/processed/meter_interval_data_clean.csv"
OUTPUT_FILE = "data/processed/meter_interval_features.csv"
OUTPUT_JSON = "outputs/reports/feature_engineering_summary.json"
OUTPUT_TEXT = "outputs/reports/feature_engineering_summary.txt"


def main():
    feature_df, summary = engineer_features(INPUT_FILE)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    feature_df.to_csv(OUTPUT_FILE, index=False)

    save_summary_json(summary, OUTPUT_JSON)
    save_summary_text(summary, OUTPUT_TEXT)

    print("Feature engineering completed successfully.")
    print(f"Input file: {INPUT_FILE}")
    print(f"Feature dataset: {OUTPUT_FILE}")
    print(f"Summary JSON: {OUTPUT_JSON}")
    print(f"Summary text: {OUTPUT_TEXT}")
    print(f"Final rows: {len(feature_df)}")
    print(f"Final distinct meters: {feature_df['meter_id'].nunique()}")


if __name__ == "__main__":
    main()