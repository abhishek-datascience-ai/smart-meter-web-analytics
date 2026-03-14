from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.services.api_data_service import (
    get_forecast_daily_summary,
    get_forecast_meter_metrics,
    get_forecast_predictions,
    get_forecast_summary,
)


router = APIRouter(prefix="/api/forecast", tags=["Forecast"])


@router.get("/summary")
def forecast_summary():
    try:
        return get_forecast_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/meter-metrics")
def forecast_meter_metrics():
    try:
        return get_forecast_meter_metrics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predictions")
def forecast_predictions(
    limit: int = Query(default=200, ge=1, le=5000),
    meter_id: Optional[str] = None,
):
    try:
        return get_forecast_predictions(limit=limit, meter_id=meter_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/daily-summary")
def forecast_daily_summary():
    try:
        return get_forecast_daily_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))