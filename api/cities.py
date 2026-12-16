"""Daftar 8 kota pilot yang dikenali API.

Sementara didefinisikan di sini supaya API bisa memvalidasi kota sebelum B1 (#3) selesai.
Setelah `pipeline/locations.py` ada, ganti isi file ini dengan impor dari sana supaya hanya ada satu daftar kota.
Koordinat adalah titik pusat kota (perkiraan), cukup untuk peta dan data contoh.
"""

from api.schemas import City

CITIES: dict[str, City] = {
    c.slug: c
    for c in [
        City(slug="jakarta", name="Jakarta", timezone="Asia/Jakarta", lat=-6.2088, lon=106.8456),
        City(slug="bogor", name="Bogor", timezone="Asia/Jakarta", lat=-6.5971, lon=106.8060),
        City(slug="bandung", name="Bandung", timezone="Asia/Jakarta", lat=-6.9175, lon=107.6191),
        City(slug="semarang", name="Semarang", timezone="Asia/Jakarta", lat=-6.9667, lon=110.4167),
        City(slug="yogyakarta", name="Yogyakarta", timezone="Asia/Jakarta", lat=-7.7956, lon=110.3695),
        City(slug="surabaya", name="Surabaya", timezone="Asia/Jakarta", lat=-7.2575, lon=112.7521),
        City(slug="medan", name="Medan", timezone="Asia/Jakarta", lat=3.5952, lon=98.6722),
        City(slug="makassar", name="Makassar", timezone="Asia/Makassar", lat=-5.1477, lon=119.4327),
    ]
}
