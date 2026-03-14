from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.anomaly import router as anomaly_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.forecast import router as forecast_router
from app.api.routes.health import router as health_router
from app.api.routes.summary import router as summary_router
from app.api.routes.visualizations import router as visualizations_router


app = FastAPI(
    title="Smart Meter Web Analytics API",
    version="1.0.0",
    description="API for smart meter EDA, anomaly detection, forecasting, and visualization-ready outputs.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(summary_router)
app.include_router(anomaly_router)
app.include_router(forecast_router)
app.include_router(visualizations_router)
app.include_router(dashboard_router)


@app.get("/")
def root():
    return {
        "message": "Smart Meter Web Analytics API is running.",
        "docs": "/docs",
        "health": "/health",
        "dashboard_overview": "/api/dashboard/overview",
    }