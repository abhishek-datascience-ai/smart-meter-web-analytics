from fastapi import APIRouter, HTTPException

from app.services.api_data_service import (
    get_daily_profile,
    get_day_of_week_profile,
    get_eda_summary,
    get_meter_summary,
    get_region_summary,
    get_weekday_weekend_profile,
)


router = APIRouter(prefix="/api/visualizations", tags=["Visualizations"])


@router.get("/eda-summary")
def eda_summary():
    try:
        return get_eda_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/daily-profile")
def daily_profile():
    try:
        return get_daily_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/meter-summary")
def meter_summary():
    try:
        return get_meter_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/region-summary")
def region_summary():
    try:
        return get_region_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/weekday-weekend-profile")
def weekday_weekend_profile():
    try:
        return get_weekday_weekend_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/day-of-week-profile")
def day_of_week_profile():
    try:
        return get_day_of_week_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))