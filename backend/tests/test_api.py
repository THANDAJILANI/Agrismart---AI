import io
import os
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from PIL import Image

load_dotenv()

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "models" in body


def test_unauthenticated_access_rejected():
    for endpoint in ["/api/farms", "/api/analytics", "/api/notifications", "/api/disease/history"]:
        res = client.get(endpoint)
        assert res.status_code == 401


@pytest.mark.skipif(not os.getenv("MONGODB_URI"), reason="MONGODB_URI required for live MongoDB integration tests")
def test_end_to_end_authenticated_flow():
    import uuid

    unique_email = f"farmer_{uuid.uuid4().hex[:8]}@example.com"
    reg_payload = {
        "full_name": "Test Farmer",
        "email": unique_email,
        "phone_number": "+919876543210",
        "password": "TestPassword123",
        "state": "Andhra Pradesh",
        "district": "Guntur",
        "village": "Tenali",
        "farm_location": "Tenali, Guntur, Andhra Pradesh",
    }
    reg_res = client.post("/api/auth/register", json=reg_payload)
    assert reg_res.status_code == 201, reg_res.text
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Login
    login_res = client.post("/api/auth/login", json={"email": unique_email, "password": "TestPassword123"})
    assert login_res.status_code == 200

    # /me
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == unique_email

    # Farms CRUD
    farm_res = client.post(
        "/api/farms",
        headers=headers,
        json={
            "farm_name": "Test Paddy Plot",
            "farm_location": "Tenali, Guntur",
            "area_hectares": 2.5,
            "soil_type": "Alluvial",
            "current_crop": "Rice",
            "irrigation_method": "Canal",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.json()["id"]

    upd_res = client.put(f"/api/farms/{farm_id}", headers=headers, json={"area_hectares": 3.0})
    assert upd_res.status_code == 200
    assert upd_res.json()["area_hectares"] == 3.0

    # Farm Logbook CRUD
    act_res = client.post(
        "/api/activities",
        headers=headers,
        json={
            "farm_id": farm_id,
            "activity_type": "sowing",
            "title": "Transplanting Paddy",
            "description": "Transplanted BPT-5204 seedlings",
            "activity_date": "2026-07-15",
            "crop_name": "Rice",
            "expense_amount": 4500,
        },
    )
    assert act_res.status_code == 201

    # Invalid image rejected on disease predict
    bad_img = client.post(
        "/api/disease/predict",
        headers=headers,
        files={"image": ("bad.txt", b"not an image", "text/plain")},
    )
    assert bad_img.status_code == 400

    # Tiny invalid image rejected
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), color=(0, 128, 0)).save(buf, format="JPEG")
    tiny_img = client.post(
        "/api/disease/predict",
        headers=headers,
        files={"image": ("tiny.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert tiny_img.status_code in (400, 503)

    # Real leaf prediction & history persistence
    from pathlib import Path
    sample_dir = Path(__file__).resolve().parent.parent / "ml" / "datasets" / "raw" / "plant_disease" / "test"
    sample_img = next(sample_dir.rglob("*.jpg"))
    dis_res = client.post(
        "/api/disease/predict",
        headers=headers,
        data={"farm_id": farm_id},
        files={"image": ("leaf.jpg", sample_img.read_bytes(), "image/jpeg")},
    )
    assert dis_res.status_code == 201
    hist_res = client.get("/api/disease/history", headers=headers)
    assert hist_res.status_code == 200 and hist_res.json()["total"] >= 1

    # Soil analysis
    soil_res = client.post(
        "/api/soil/analyze",
        headers=headers,
        json={
            "farm_id": farm_id,
            "nitrogen": 95,
            "phosphorus": 18,
            "potassium": 180,
            "ph": 6.6,
            "moisture": 28,
            "temperature": 25,
            "electrical_conductivity": 0.4,
            "organic_carbon": 0.65,
            "soil_type": "Alluvial",
            "location": "Tenali, Guntur",
            "measurement_sources": {"nitrogen": "measured", "ph": "measured"},
        },
    )
    assert soil_res.status_code == 201

    # Crop recommendation
    crop_res = client.post(
        "/api/crop/recommend",
        headers=headers,
        json={
            "farm_id": farm_id,
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "temperature": 25,
            "humidity": 82,
            "ph": 6.5,
            "rainfall": 200,
            "location": "Andhra Pradesh",
            "season": "Kharif",
        },
    )
    assert crop_res.status_code == 201
    assert len(crop_res.json()["recommendations"]) == 5

    # Yield prediction
    yield_res = client.post(
        "/api/yield/predict",
        headers=headers,
        json={
            "farm_id": farm_id,
            "crop_type": "Rice",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "season": "Kharif",
            "cultivated_area": 3.0,
            "soil_parameters": {"ph": 6.6, "nitrogen": 95},
            "rainfall": 950,
            "temperature": 27,
            "irrigation_available": True,
        },
    )
    assert yield_res.status_code == 201

    # Irrigation recommendation
    irr_res = client.post(
        "/api/irrigation/recommend",
        headers=headers,
        json={
            "farm_id": farm_id,
            "soil_moisture": 22,
            "soil_type": "Alluvial",
            "crop_type": "Rice",
            "growth_stage": "Vegetative",
            "temperature": 31,
            "humidity": 65,
            "rainfall_forecast": 0,
            "weather_conditions": "Clear",
            "farm_area": 3.0,
            "use_live_weather": True,
        },
    )
    assert irr_res.status_code == 201

    # Weather & Market prices
    assert client.get("/api/weather", headers=headers).status_code == 200
    assert client.get("/api/market-prices", headers=headers).status_code == 200

    # Analytics & Notifications
    analytics_res = client.get("/api/analytics", headers=headers)
    assert analytics_res.status_code == 200
    assert analytics_res.json()["summary"]["total_farms"] == 1

    notif_res = client.get("/api/notifications", headers=headers)
    assert notif_res.status_code == 200
    if notif_res.json()["items"]:
        nid = notif_res.json()["items"][0]["id"]
        assert client.patch(f"/api/notifications/{nid}/read", headers=headers).status_code == 200

    # Voice assistant (only when GROQ_API_KEY configured)
    if os.getenv("GROQ_API_KEY"):
        chat_res = client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": "What crop am I growing?", "language": "en"},
        )
        assert chat_res.status_code == 200
