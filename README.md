# SIAGA NUSA

Asisten AI yang membantu warga memahami cuaca dan risiko banjir di Indonesia. Jawabannya hanya diambil dari data,
dan selalu disertai sumber serta waktunya.

> **Status:** tahap awal pengembangan. Aplikasinya belum bisa dijalankan.

SIAGA NUSA **bukan** sistem peringatan dini resmi. Saat cuaca ekstrem atau banjir, ikuti informasi BMKG dan BPBD.

## Yang akan dibangun

- **Pipeline data** otomatis dari BMKG, Open-Meteo, GloFAS, dan PetaBencana
- **Model A**: peluang hujan 20 mm atau lebih untuk besok, di 8 kota
- **Indeks risiko banjir** yang setiap komponennya bisa dijelaskan
- **Agen AI** berbasis Gemini yang memilih sendiri data atau panduan resmi yang dibutuhkan
- **Dasbor web** dengan peta dan widget tanya jawab

## Menyiapkan laptop

Butuh Python 3.11 atau lebih baru dan Git.

```bash
git clone https://github.com/AbdurraghibSS/Asisten-Cuaca.git
cd Asisten-Cuaca
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env             # Windows (cmd): copy .env.example .env
pytest
```

Grup dependensi lain dipasang saat dibutuhkan, misalnya `pip install -e ".[dev,ml]"`:

| Grup | Untuk |
|---|---|
| `local` | Embedding lokal, pembaca PDF, penjadwal |
| `ml` | Pelatihan model dan MLflow |
| `notebook` | Notebook eksperimen |

## Arsitektur

Bagian-bagian sistem, alur data, dan urutan pengembangannya dijelaskan di
[docs/arsitektur.md](docs/arsitektur.md). Baca ini dulu sebelum mengerjakan issue pertama.

## Menjalankan API dengan data contoh

Sebelum database tersambung, API bisa dijalankan dengan data contoh dari `tests/fixtures/`:

```bash
API_MOCK=true uvicorn api.main:app --reload
```

Di Windows, isi `API_MOCK=true` di file `.env`, lalu jalankan `uvicorn api.main:app --reload`.

Buka http://127.0.0.1:8000/docs untuk mencoba semua endpoint. Bentuk respons ada di `api/schemas.py`. Tanpa
`API_MOCK=true`, endpoint data membalas 503 sampai terhubung ke database.

## Struktur folder

| Folder | Isi |
|---|---|
| `pipeline/` | Pengambilan, pembersihan, dan pemuatan data; fitur dan prediksi model |
| `api/` | FastAPI dan agen AI |
| `web/` | Dasbor |
| `sql/` | Skema dan view database |
| `notebooks/` | Eksperimen dan pelatihan model |
| `models/` | Salinan model yang dipakai aplikasi |
| `docker/` | Dockerfile dan konfigurasi nginx |
| `docs/` | Dokumentasi |
| `tests/` | Tes otomatis |
| `data/` | Data lokal, tidak di-commit |

## Ikut mengerjakan

Pekerjaan dibagi lewat [issues](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues). Baca
[CONTRIBUTING.md](CONTRIBUTING.md) sebelum membuat branch pertama.
