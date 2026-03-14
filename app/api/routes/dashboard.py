from fastapi import APIRouter, HTTPException, Query

from app.services.dashboard_service import (
    get_dashboard_charts,
    get_dashboard_meter_detail,
    get_dashboard_meter_table,
    get_dashboard_overview,
)


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/overview")
def dashboard_overview():
    try:
        return get_dashboard_overview()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/charts")
def dashboard_charts():
    try:
        return get_dashboard_charts()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/meters")
def dashboard_meters():
    try:
        return get_dashboard_meter_table()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/meter/{meter_id}")
def dashboard_meter_detail(
    meter_id: str,
    prediction_limit: int = Query(default=200, ge=1, le=2000),
    anomaly_limit: int = Query(default=100, ge=1, le=1000),
):
    try:
        return get_dashboard_meter_detail(
            meter_id=meter_id,
            prediction_limit=prediction_limit,
            anomaly_limit=anomaly_limit,
        )
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))