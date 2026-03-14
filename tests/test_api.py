from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200

    data = response.json()
    assert "message" in data


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"


def test_project_status_endpoint():
    response = client.get("/api/summary/project-status")
    assert response.status_code == 200

    data = response.json()
    assert "project" in data
    assert "status" in data


def test_anomaly_summary_endpoint():
    response = client.get("/api/anomalies/summary")
    assert response.status_code == 200

    data = response.json()
    assert "anomaly_count" in data


def test_forecast_summary_endpoint():
    response = client.get("/api/forecast/summary")
    assert response.status_code == 200

    data = response.json()
    assert "model_metrics" in data


def test_visualization_daily_profile_endpoint():
    response = client.get("/api/visualizations/daily-profile")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)


def test_dashboard_overview_endpoint():
    response = client.get("/api/dashboard/overview")
    assert response.status_code == 200

    data = response.json()
    assert "kpis" in data


def test_dashboard_meters_endpoint():
    response = client.get("/api/dashboard/meters")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_dashboard_meter_detail_endpoint():
    response = client.get("/api/dashboard/meter/DEMO_METER_007")
    assert response.status_code == 200

    data = response.json()
    assert data["meter_id"] == "DEMO_METER_007"