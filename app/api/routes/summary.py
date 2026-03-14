from fastapi import APIRouter, HTTPException

from app.services.api_data_service import get_project_status


router = APIRouter(prefix="/api/summary", tags=["Summary"])


@router.get("/project-status")
def project_status():
    try:
        return get_project_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))