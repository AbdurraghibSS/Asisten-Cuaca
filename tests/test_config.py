from pipeline.config import REPO_ROOT, Settings


def test_nilai_dari_environment_dipakai(monkeypatch):
    monkeypatch.setenv("QDRANT_URL", "http://qdrant:6333")

    assert Settings(_env_file=None).qdrant_url == "http://qdrant:6333"


def test_nilai_kosong_memakai_bawaan(monkeypatch):
    monkeypatch.setenv("QDRANT_URL", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")

    settings = Settings(_env_file=None)

    assert settings.qdrant_url == "http://127.0.0.1:6333"
    assert settings.gemini_api_key is None


# Kunci di .env.example yang sengaja tidak dibaca `Settings`.
DI_LUAR_SETTINGS = {
    "postgres_password", "db_port",                                   # docker compose (#34)
    "database_url_unpooled", "supabase_session_url",                  # scripts/migrate_db.py, setup_supabase_cron.py
    "supabase_transaction_url", "qdrant_cloud_url", "qdrant_cloud_api_key",  # dicatat untuk env Vercel
    "github_dispatch_token",                                          # pemicu jadwal (scripts/, neon/)
}


def test_env_example_hanya_berisi_pengaturan_yang_dikenal():
    baris = (REPO_ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    kunci = {b.split("=", 1)[0].strip().lower() for b in baris if b and not b.startswith("#")}

    assert kunci <= set(Settings.model_fields) | DI_LUAR_SETTINGS
