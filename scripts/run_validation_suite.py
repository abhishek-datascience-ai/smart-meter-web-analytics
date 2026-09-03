import json
import os
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_JSON = BASE_DIR / "outputs/reports/validation_summary.json"
OUTPUT_TEXT = BASE_DIR / "outputs/reports/validation_summary.txt"


def load_json(relative_path: str) -> dict:
    file_path = BASE_DIR / relative_path
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def run_pytest() -> dict:
    command = [sys.executable, "-m", "pytest", "tests", "-v"]

    result = subprocess.run(
        command,
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
    )

    return {
        "return_code": result.returncode,
        "success": result.returncode == 0,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def extract_pytest_summary(stdout: str) -> str:
    for line in reversed(stdout.splitlines()):
        normalized = line.strip().strip("=").strip()
        if any(
            outcome in normalized
            for outcome in (" passed", " failed", " error", " skipped")
        ):
            return normalized.split(" in ", maxsplit=1)[0]

    return "Pytest summary unavailable"


def build_validation_summary(pytest_result: dict) -> dict:
    eda = load_json("outputs/reports/eda_summary.json")
    anomaly = load_json("outputs/reports/anomaly_summary.json")
    forecast = load_json("outputs/reports/forecast_summary.json")

    return {
        "project": "smart-meter-web-analytics",
        "validation_status": "passed" if pytest_result["success"] else "failed",
        "pytest_success": pytest_result["success"],
        "pytest_return_code": pytest_result["return_code"],
        "pytest_summary": extract_pytest_summary(pytest_result["stdout"]),
        "dataset_overview": {
            "eda_row_count": eda.get("row_count"),
            "eda_meter_count": eda.get("meter_count"),
            "eda_region_count": eda.get("region_count"),
        },
        "anomaly_overview": {
            "anomaly_count": anomaly.get("anomaly_count"),
            "anomaly_rate_pct": anomaly.get("anomaly_rate_pct"),
            "top_anomaly_meter": anomaly.get("top_anomaly_meter", {}).get("meter_id"),
            "top_anomaly_region": anomaly.get("top_anomaly_region", {}).get("region"),
        },
        "forecast_overview": {
            "forecast_horizon": forecast.get("forecast_horizon"),
            "model_mae": forecast.get("model_metrics", {}).get("mae"),
            "model_rmse": forecast.get("model_metrics", {}).get("rmse"),
            "model_r2": forecast.get("model_metrics", {}).get("r2"),
            "baseline_mae": forecast.get("baseline_metrics", {}).get("mae"),
            "baseline_rmse": forecast.get("baseline_metrics", {}).get("rmse"),
            "baseline_r2": forecast.get("baseline_metrics", {}).get("r2"),
            "mae_improvement_pct": forecast.get("mae_improvement_pct_vs_baseline"),
            "rmse_improvement_pct": forecast.get("rmse_improvement_pct_vs_baseline"),
        },
    }


def save_outputs(summary: dict) -> None:
    os.makedirs(OUTPUT_JSON.parent, exist_ok=True)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    lines = [
        "SMART METER VALIDATION SUMMARY",
        "=" * 40,
        "",
        f"Project: {summary['project']}",
        f"Validation status: {summary['validation_status']}",
        f"Pytest success: {summary['pytest_success']}",
        f"Pytest return code: {summary['pytest_return_code']}",
        f"Pytest summary: {summary['pytest_summary']}",
        "",
        "Dataset overview:",
        f"- EDA row count: {summary['dataset_overview']['eda_row_count']}",
        f"- EDA meter count: {summary['dataset_overview']['eda_meter_count']}",
        f"- EDA region count: {summary['dataset_overview']['eda_region_count']}",
        "",
        "Anomaly overview:",
        f"- Anomaly count: {summary['anomaly_overview']['anomaly_count']}",
        f"- Anomaly rate (%): {summary['anomaly_overview']['anomaly_rate_pct']}",
        f"- Top anomaly meter: {summary['anomaly_overview']['top_anomaly_meter']}",
        f"- Top anomaly region: {summary['anomaly_overview']['top_anomaly_region']}",
        "",
        "Forecast overview:",
        f"- Forecast horizon: {summary['forecast_overview']['forecast_horizon']}",
        f"- Model MAE: {summary['forecast_overview']['model_mae']}",
        f"- Model RMSE: {summary['forecast_overview']['model_rmse']}",
        f"- Model R2: {summary['forecast_overview']['model_r2']}",
        f"- Baseline MAE: {summary['forecast_overview']['baseline_mae']}",
        f"- Baseline RMSE: {summary['forecast_overview']['baseline_rmse']}",
        f"- Baseline R2: {summary['forecast_overview']['baseline_r2']}",
        f"- MAE improvement (%): {summary['forecast_overview']['mae_improvement_pct']}",
        f"- RMSE improvement (%): {summary['forecast_overview']['rmse_improvement_pct']}",
    ]

    with open(OUTPUT_TEXT, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def main():
    pytest_result = run_pytest()
    summary = build_validation_summary(pytest_result)
    save_outputs(summary)

    print("Validation suite completed.")
    print(f"Validation status: {summary['validation_status']}")
    print(f"Summary JSON: {OUTPUT_JSON}")
    print(f"Summary text: {OUTPUT_TEXT}")

    if not pytest_result["success"]:
        print("\nPytest stdout:\n")
        print(pytest_result["stdout"])

        if pytest_result["stderr"]:
            print("\nPytest stderr:\n")
            print(pytest_result["stderr"])

        raise SystemExit(1)


if __name__ == "__main__":
    main()
