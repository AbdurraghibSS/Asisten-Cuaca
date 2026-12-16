import json
import time
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from api.cities import CITIES
from api.main import FIXTURES_DIR, create_app
from api.schemas import SourceLabel
from pipeline.config import Settings

DATA_ENDPOINTS = [
    "/api/cities",
    "/api/forecast/jakarta",
    "/api/map",
    "/api/history/jakarta",
    "/api/floods",
    "/api/risk",
    "/api/river/jakarta",
    "/api/rain-outlook",
    "/api/warnings",
    "/api/status",
]
CITY_ENDPOINTS = ["/api/forecast/{}", "/api/history/{}", "/api/river/{}"]
CHAT_BODY = {"question": "Besok Jakarta hujan lebat nggak?"}


@pytest.fixture
def mock_client() -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, api_mock=True)))


@pytest.fixture
def live_client() -> TestClient:
    # Port 1 tidak pernah dipakai PostgreSQL, jadi koneksi langsung ditolak.
    config = Settings(_env_file=None, api_mock=False, database_url="postgresql+psycopg://x:y@127.0.0.1:1/z")
    return TestClient(create_app(config))


@pytest.mark.parametrize("path", DATA_ENDPOINTS)
def test_mode_contoh_semua_endpoint_200(mock_client, path):
    response = mock_client.get(path)

    assert response.status_code == 200
    body = response.json()
    assert body["sources"], "setiap respons wajib membawa label sumber"
    assert {s["label"] for s in body["sources"]} <= {label.value for label in SourceLabel}


def test_mode_contoh_chat_200(mock_client):
    response = mock_client.post("/api/chat", json=CHAT_BODY)

    assert response.status_code == 200
    assert response.json()["mode"] == "normal"


@pytest.mark.parametrize("template", CITY_ENDPOINTS)
def test_kota_tidak_dikenal_404_dengan_daftar_kota(mock_client, template):
    response = mock_client.get(template.format("tokyo"))

    assert response.status_code == 404
    assert response.json()["valid_cities"] == list(CITIES)


@pytest.mark.parametrize("slug", list(CITIES))
def test_semua_kota_pilot_dikenali(mock_client, slug):
    response = mock_client.get(f"/api/forecast/{slug}")

    assert response.status_code == 200
    assert response.json()["city"]["slug"] == slug


def test_waktu_memakai_zona_waktu_kota(mock_client):
    jakarta = mock_client.get("/api/forecast/jakarta").json()
    makassar = mock_client.get("/api/forecast/makassar").json()

    assert jakarta["hourly"][0]["time"].endswith("+07:00")
    assert makassar["hourly"][0]["time"].endswith("+08:00")
    assert datetime.fromisoformat(jakarta["hourly"][0]["time"]) == datetime.fromisoformat(makassar["hourly"][0]["time"])


def test_pertanyaan_chat_lebih_dari_500_karakter_ditolak(mock_client):
    response = mock_client.post("/api/chat", json={"question": "a" * 501})

    assert response.status_code == 422


def test_health_mode_contoh(mock_client):
    body = mock_client.get("/health").json()

    assert body["status"] == "ok"
    assert body["mock"] is True
    assert body["database"] == "not_checked"


def test_health_tetap_cepat_saat_database_mati(live_client):
    start = time.monotonic()
    response = live_client.get("/health")

    assert response.status_code == 200
    assert response.json()["database"] == "unreachable"
    assert time.monotonic() - start < 5


def test_tanpa_mode_contoh_endpoint_data_membalas_503(live_client):
    assert live_client.get("/api/cities").status_code == 503
    assert live_client.post("/api/chat", json=CHAT_BODY).status_code == 503


def test_tanpa_mode_contoh_kota_salah_tetap_404(live_client):
    assert live_client.get("/api/forecast/tokyo").status_code == 404


def test_halaman_docs_terbuka(mock_client):
    assert mock_client.get("/docs").status_code == 200
    assert mock_client.get("/openapi.json").status_code == 200


def test_setiap_fixture_dipakai_endpoint():
    fixtures = {p.stem for p in FIXTURES_DIR.glob("*.json")}

    assert fixtures == {"cities", "forecast", "map", "history", "floods", "risk", "river", "rain_outlook", "warnings",
                        "status", "chat"}
    for path in FIXTURES_DIR.glob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
