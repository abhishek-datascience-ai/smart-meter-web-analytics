from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.services.api_data_service import (
    get_anomaly_daily_counts,
    get_anomaly_flags,
    get_anomaly_meter_summary,
    get_anomaly_region_summary,
    get_anomaly_summary,
)


router = APIRouter(prefix="/api/anomalies", tags=["Anomalies"])


@router.get("/summary")
def anomaly_summary():
    try:
        return get_anomaly_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/flags")
def anomaly_flags(
    limit: int = Query(default=200, ge=1, le=5000),
    meter_id: Optional[str] = None,
):
    try:
        return get_anomaly_flags(limit=limit, meter_id=meter_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/meters")
def anomaly_meter_summary():
    try:
        return get_anomaly_meter_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/regions")
def anomaly_region_summary():
    try:
        return get_anomaly_region_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/daily-counts")
def anomaly_daily_counts():
    try:
        return get_anomaly_daily_counts()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))