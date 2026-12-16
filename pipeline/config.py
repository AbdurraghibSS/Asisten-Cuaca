"""Konfigurasi dari environment variable atau file `.env`.

Pemakaian: `from pipeline.config import settings`.
Menambah pengaturan baru: tambahkan di kelas `Settings` dan di `.env.example`.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # env_ignore_empty: baris kosong di .env dianggap tidak diisi, sehingga nilai bawaan tetap dipakai.
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", env_ignore_empty=True, extra="ignore")

    database_url: str = "postgresql+psycopg://siaga:siaga_dev@localhost:5434/siaga_nusa"
    qdrant_url: str = "http://127.0.0.1:6333"
    mlflow_tracking_uri: str = "http://127.0.0.1:5000"
    gemini_api_key: str | None = None
    api_key: str | None = None
    api_mock: bool = False
    data_dir: Path = REPO_ROOT / "data"


settings = Settings()
