"""Kontrak respons API SIAGA NUSA.

Web (E4–E6) dan agen (D2–D3) bergantung pada bentuk di file ini. Beri tahu tim sebelum mengubahnya.

Aturan umum:
- Setiap respons data membawa `sources`: dari mana angka berasal, label keresmiannya, dan waktunya.
- Waktu memakai ISO 8601 dengan zona waktu kota (WIB `+07:00`, Makassar WITA `+08:00`).
- Data yang belum ada membalas daftar kosong atau `stale: true`, bukan error.
"""

from datetime import date, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceLabel(StrEnum):
    """Seberapa resmi sebuah informasi."""

    RESMI = "RESMI"
    """Langsung dari BMKG."""
    DATA_MODEL_CUACA = "DATA MODEL CUACA"
    """Open-Meteo atau GloFAS, bukan pernyataan resmi."""
    PREDIKSI_SIAGA_NUSA = "PREDIKSI SIAGA NUSA"
    """Hasil hitungan kita sendiri: Model A dan indeks risiko."""
    LAPORAN_WARGA = "LAPORAN WARGA"
    """PetaBencana, belum tentu terverifikasi."""


class Level(StrEnum):
    """Tingkat peluang hujan dan risiko banjir.

    Sengaja bukan Waspada/Siaga/Awas, karena itu status resmi BMKG/BPBD.
    """

    RENDAH = "Rendah"
    SEDANG = "Sedang"
    TINGGI = "Tinggi"


class Source(BaseModel):
    label: SourceLabel
    name: str = Field(examples=["BMKG"], description="Nama sumber yang ditampilkan ke pengguna")
    updated_at: datetime | None = Field(None, description="Waktu data terakhir diperbarui")
    url: str | None = None


class ApiResponse(BaseModel):
    """Dasar semua respons data."""

    generated_at: datetime
    stale: bool = Field(False, description="True kalau data lebih tua dari batas kesegaran sumbernya")
    sources: list[Source]


class City(BaseModel):
    slug: str = Field(examples=["jakarta"])
    name: str = Field(examples=["Jakarta"])
    timezone: str = Field(examples=["Asia/Jakarta"])
    lat: float
    lon: float


class ErrorResponse(BaseModel):
    detail: str
    valid_cities: list[str] | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unreachable", "not_checked"]
    mock: bool
    version: str


# --- Prakiraan -------------------------------------------------------------------------------------------------------


class CitiesResponse(ApiResponse):
    cities: list[City]


class HourlyForecast(BaseModel):
    time: datetime
    temperature_c: float | None = None
    precipitation_mm: float | None = None
    precipitation_mm_previous: float | None = Field(
        None, description="Hujan menurut run prakiraan sebelumnya, untuk grafik perbandingan"
    )
    precipitation_probability_pct: int | None = Field(None, ge=0, le=100)


class BmkgForecast(BaseModel):
    time: datetime
    weather: str | None = Field(None, examples=["Hujan Ringan"], description="Teks cuaca BMKG apa adanya")
    temperature_c: float | None = None
    humidity_pct: int | None = Field(None, ge=0, le=100)
    wind_speed_kmh: float | None = None


class ForecastResponse(ApiResponse):
    city: City
    summary: str | None = Field(None, description="Satu kalimat ringkasan cuaca untuk warga")
    hourly: list[HourlyForecast]
    bmkg: list[BmkgForecast]


class MapCity(BaseModel):
    slug: str
    name: str
    lat: float
    lon: float
    precipitation_mm: list[float | None] = Field(description="Sejajar dengan `hours` di respons")
    rain_chance_tomorrow_pct: int | None = Field(None, ge=0, le=100)
    risk_score: int | None = Field(None, ge=0, le=100)


class MapResponse(ApiResponse):
    hours: list[datetime]
    cities: list[MapCity]


class DailyRain(BaseModel):
    date: date
    precipitation_mm: float | None


class HistoryResponse(ApiResponse):
    city: City
    days: list[DailyRain]


# --- Banjir dan risiko -----------------------------------------------------------------------------------------------


class FloodReport(BaseModel):
    id: str
    reported_at: datetime
    lat: float
    lon: float
    depth_cm: int | None = None
    region: str | None = Field(None, examples=["Jakarta Timur"])
    text: str | None = Field(None, description="Teks laporan warga. Tampilkan sebagai teks biasa, bukan HTML.")


class FloodsResponse(ApiResponse):
    reports: list[FloodReport]
    excluded_count: int = Field(0, description="Laporan yang ditandai latihan/uji/ledakan dan tidak ditampilkan")


class RiskComponent(BaseModel):
    key: Literal["rain_72h", "forecast_24h", "river", "flood_history"]
    name: str = Field(examples=["Hujan 72 jam terakhir"])
    weight: float = Field(ge=0, le=1)
    score: float | None = Field(None, ge=0, le=1, description="Kosong kalau datanya tidak ada")
    explanation: str


class CityRisk(BaseModel):
    slug: str
    name: str
    score: int = Field(ge=0, le=100)
    level: Level
    components: list[RiskComponent]


class RiskResponse(ApiResponse):
    items: list[CityRisk]


class RiverPoint(BaseModel):
    name: str
    lat: float
    lon: float
    confidence: Literal["tinggi", "sedang", "rendah"]


class RiverDay(BaseModel):
    date: date
    discharge_m3s: float | None
    is_forecast: bool


class RiverResponse(ApiResponse):
    city: City
    point: RiverPoint | None
    days: list[RiverDay]


# --- Prediksi dan peringatan -----------------------------------------------------------------------------------------


class RainOutlook(BaseModel):
    slug: str
    name: str
    date: date
    probability: float = Field(ge=0, le=1, description="Peluang hujan 20 mm atau lebih")
    level: Level
    model_version: str


class RainOutlookResponse(ApiResponse):
    items: list[RainOutlook]


class OfficialWarning(BaseModel):
    id: str
    event: str = Field(description="Jenis kejadian dari dokumen CAP BMKG, apa adanya")
    headline: str
    severity: str | None = Field(None, description="Tingkat dari CAP apa adanya, tidak diterjemahkan")
    effective: datetime
    expires: datetime
    areas: list[str]
    cities: list[str] = Field(description="Slug kota pilot dalam radius 30 km")
    infographic_url: str | None = None
    polygon: dict[str, Any] | None = Field(None, description="Geometri GeoJSON")


class WarningsResponse(ApiResponse):
    warnings: list[OfficialWarning]


# --- Pemantauan ------------------------------------------------------------------------------------------------------


class SourceStatus(BaseModel):
    name: str
    label: SourceLabel
    last_success_at: datetime | None
    stale: bool


class JobStatus(BaseModel):
    job: str
    status: Literal["success", "failed", "running"]
    started_at: datetime
    finished_at: datetime | None
    rows: int | None = None
    error: str | None = None


class StatusResponse(ApiResponse):
    sources_status: list[SourceStatus]
    jobs: list[JobStatus]
    quarantine_count: int
    model_version: str | None


# --- Chat ------------------------------------------------------------------------------------------------------------


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)


class AgentStep(BaseModel):
    tool: str
    arguments: dict[str, Any]
    duration_ms: int


class ChatResponse(ApiResponse):
    answer: str = Field(description="Tampilkan sebagai teks biasa, bukan HTML")
    steps: list[AgentStep] = Field(description="Langkah agen untuk panel 'Lihat langkah agen'. Kosong = tanpa tool.")
    mode: Literal["normal", "hemat"] = Field(description="'hemat' saat kuota Gemini habis dan jawaban dari template")
