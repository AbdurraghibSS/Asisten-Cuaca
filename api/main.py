"""Aplikasi FastAPI SIAGA NUSA.

Menjalankan dengan data contoh, tanpa database:

    API_MOCK=true uvicorn api.main:app --reload

Lalu buka http://127.0.0.1:8000/docs.

Tanpa `API_MOCK=true`, endpoint data membalas 503 sampai E2 (#18) menyambungkannya ke database.
"""

import asyncio
import json
from datetime import datetime
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TypeVar
from zoneinfo import ZoneInfo

import psycopg
from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from api.cities import CITIES
from api.schemas import (
    ChatRequest,
    ChatResponse,
    CitiesResponse,
    City,
    ErrorResponse,
    FloodsResponse,
    ForecastResponse,
    HealthResponse,
    HistoryResponse,
    MapResponse,
    RainOutlookResponse,
    RiskResponse,
    RiverResponse,
    StatusResponse,
    WarningsResponse,
)
from pipeline.config import REPO_ROOT, Settings, settings

FIXTURES_DIR: Path = REPO_ROOT / "tests" / "fixtures"
HEALTH_DB_TIMEOUT_S = 2.0

try:
    APP_VERSION = version("siaga-nusa")
except PackageNotFoundError:  # pragma: no cover - hanya terjadi kalau paket belum di-install
    APP_VERSION = "0.0.0"

T = TypeVar("T", bound=BaseModel)


class CityNotFoundError(Exception):
    def __init__(self, slug: str):
        self.slug = slug


class DataNotReadyError(Exception):
    """Endpoint belum tersambung ke database (menunggu E2)."""


@cache
def _read_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / f"{name}.json").read_text(encoding="utf-8"))


def load_fixture(name: str, model: type[T]) -> T:
    """Memuat `tests/fixtures/<name>.json` dan memvalidasinya terhadap kontrak."""
    return model.model_validate(_read_fixture(name))


def get_city(slug: str) -> City:
    city = CITIES.get(slug.lower())
    if city is None:
        raise CityNotFoundError(slug)
    return city


def _localize(value: datetime, tz: ZoneInfo) -> datetime:
    return value.astimezone(tz) if value.tzinfo else value


def for_city(response: T, city: City) -> T:
    """Data contoh per kota dibuat dari satu fixture: kotanya diganti dan jamnya diubah ke zona waktu kota."""
    tz = ZoneInfo(city.timezone)
    data = response.model_copy(deep=True)
    data.city = city  # type: ignore[attr-defined]
    for rows in ("hourly", "bmkg"):
        for row in getattr(data, rows, []):
            row.time = _localize(row.time, tz)
    data.generated_at = _localize(data.generated_at, tz)
    for source in data.sources:  # type: ignore[attr-defined]
        if source.updated_at:
            source.updated_at = _localize(source.updated_at, tz)
    return data


def _check_database(database_url: str, timeout_s: float) -> bool:
    url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(url, connect_timeout=max(1, int(timeout_s))) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


def create_app(config: Settings = settings) -> FastAPI:
    app = FastAPI(
        title="SIAGA NUSA API",
        version=APP_VERSION,
        description=(
            "Data cuaca, prediksi hujan, dan risiko banjir untuk 8 kota pilot. "
            "Bukan sistem peringatan dini resmi: ikuti BMKG dan BPBD."
        ),
    )
    mock = config.api_mock

    @app.exception_handler(CityNotFoundError)
    async def _city_not_found(_: Request, exc: CityNotFoundError) -> JSONResponse:
        body = ErrorResponse(detail=f"Kota '{exc.slug}' tidak tersedia.", valid_cities=list(CITIES))
        return JSONResponse(status_code=404, content=body.model_dump())

    @app.exception_handler(DataNotReadyError)
    async def _not_ready(_: Request, __: DataNotReadyError) -> JSONResponse:
        body = ErrorResponse(
            detail="Data belum tersambung ke database. Jalankan dengan API_MOCK=true untuk data contoh."
        )
        return JSONResponse(status_code=503, content=body.model_dump())

    def data(name: str, model: type[T]) -> T:
        if not mock:
            raise DataNotReadyError
        return load_fixture(name, model)

    @app.get("/health", response_model=HealthResponse, tags=["sistem"])
    async def health() -> HealthResponse:
        if mock:
            return HealthResponse(status="ok", database="not_checked", mock=True, version=APP_VERSION)
        try:
            ok = await asyncio.wait_for(
                asyncio.to_thread(_check_database, config.database_url, HEALTH_DB_TIMEOUT_S),
                timeout=HEALTH_DB_TIMEOUT_S + 1,
            )
        except TimeoutError:
            ok = False
        return HealthResponse(
            status="ok" if ok else "degraded",
            database="ok" if ok else "unreachable",
            mock=False,
            version=APP_VERSION,
        )

    not_found = {404: {"model": ErrorResponse, "description": "Kota tidak tersedia"}}
    not_ready = {503: {"model": ErrorResponse, "description": "Data belum tersambung ke database"}}
    api = APIRouter(prefix="/api", responses=not_ready)

    @api.get("/cities", response_model=CitiesResponse, tags=["prakiraan"])
    async def cities() -> CitiesResponse:
        return data("cities", CitiesResponse)

    @api.get("/forecast/{city}", response_model=ForecastResponse, responses=not_found, tags=["prakiraan"])
    async def forecast(city: str) -> ForecastResponse:
        c = get_city(city)
        return for_city(data("forecast", ForecastResponse), c)

    @api.get("/map", response_model=MapResponse, tags=["prakiraan"])
    async def map_data() -> MapResponse:
        return data("map", MapResponse)

    @api.get("/history/{city}", response_model=HistoryResponse, responses=not_found, tags=["prakiraan"])
    async def history(city: str) -> HistoryResponse:
        c = get_city(city)
        return for_city(data("history", HistoryResponse), c)

    @api.get("/floods", response_model=FloodsResponse, tags=["banjir dan risiko"])
    async def floods() -> FloodsResponse:
        return data("floods", FloodsResponse)

    @api.get("/risk", response_model=RiskResponse, tags=["banjir dan risiko"])
    async def risk() -> RiskResponse:
        return data("risk", RiskResponse)

    @api.get("/river/{city}", response_model=RiverResponse, responses=not_found, tags=["banjir dan risiko"])
    async def river(city: str) -> RiverResponse:
        c = get_city(city)
        return for_city(data("river", RiverResponse), c)

    @api.get("/rain-outlook", response_model=RainOutlookResponse, tags=["prediksi dan peringatan"])
    async def rain_outlook() -> RainOutlookResponse:
        return data("rain_outlook", RainOutlookResponse)

    @api.get("/warnings", response_model=WarningsResponse, tags=["prediksi dan peringatan"])
    async def warnings() -> WarningsResponse:
        return data("warnings", WarningsResponse)

    @api.get("/status", response_model=StatusResponse, tags=["pemantauan"])
    async def status() -> StatusResponse:
        return data("status", StatusResponse)

    @api.post("/chat", response_model=ChatResponse, tags=["chat"])
    async def chat(_: ChatRequest) -> ChatResponse:
        # Agen sungguhan dibuat di D3 (#21). Mode contoh selalu membalas jawaban yang sama.
        return data("chat", ChatResponse)

    app.include_router(api)
    return app


app = create_app()
