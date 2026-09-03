# Forecasting Model Artifact

The trained forecasting model is generated locally at:

```text
models/forecasting/load_forecast_model.joblib
```

The binary is excluded from Git because it exceeds GitHub's standard file-size limit.

To recreate the model, run:

```bash
python -m scripts.run_forecasting
```
