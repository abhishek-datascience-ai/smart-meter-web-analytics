import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


def load_forecast_summary() -> dict:
    file_path = BASE_DIR / "outputs/reports/forecast_summary.json"
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def test_forecast_metrics_exist():
    summary = load_forecast_summary()

    assert "model_metrics" in summary
    assert "baseline_metrics" in summary
    assert "mae_improvement_pct_vs_baseline" in summary
    assert "rmse_improvement_pct_vs_baseline" in summary


def test_model_beats_baseline():
    summary = load_forecast_summary()

    model_metrics = summary["model_metrics"]
    baseline_metrics = summary["baseline_metrics"]

    assert model_metrics["mae"] < baseline_metrics["mae"], "Model MAE is not better than baseline."
    assert model_metrics["rmse"] < baseline_metrics["rmse"], "Model RMSE is not better than baseline."
    assert model_metrics["r2"] > baseline_metrics["r2"], "Model R2 is not better than baseline."


def test_forecast_quality_is_reasonable():
    summary = load_forecast_summary()

    model_metrics = summary["model_metrics"]

    assert model_metrics["r2"] >= 0.90, "Forecast R2 is too low for this demo."
    assert model_metrics["mape_pct"] <= 15.0, "Forecast MAPE is too high for this demo."
    assert summary["mae_improvement_pct_vs_baseline"] > 0, "MAE improvement vs baseline should be positive."
    assert summary["rmse_improvement_pct_vs_baseline"] > 0, "RMSE improvement vs baseline should be positive."


def test_train_test_split_is_non_empty():
    summary = load_forecast_summary()

    assert summary["rows_train"] > 0
    assert summary["rows_test"] > 0
    assert summary["meter_count_train"] >= 1
    assert summary["meter_count_test"] >= 1