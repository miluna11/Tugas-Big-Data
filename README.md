# Pipeline Akuisisi dan Analisis Cuaca serta Kualitas Udara Sulawesi Utara

Proyek mata kuliah Big Data (2026) untuk mengakuisisi, memvalidasi, menyimpan, dan menganalisis data cuaca serta kualitas udara per jam dari Open-Meteo REST API pada empat kota di Provinsi Sulawesi Utara (Manado, Bitung, Tomohon, dan Kotamobagu).

Setiap siklus akuisisi mengambil 30 hari data historis dan 7 hari prakiraan (total 37 hari atau 3.552 baris per jam untuk empat kota) dalam zona waktu lokal WITA (`Asia/Makassar`), menyimpannya ke SQLite, lalu menghasilkan berkas CSV dan JSON siap visualisasi di Microsoft Power BI, Microsoft Excel, atau Matplotlib.

## Alur Sistem

```text
[Open-Meteo Weather & Air Quality API]
        --> [src/producer/acquire.py]       (HTTP Session + retry + penyelarasan waktu)
        --> [SQLite: data/bigdata.db]       (tabel measurements & ingestion_runs)
        --> [src/analysis/preprocess.py]    (deduplikasi, validasi fisis, audit kosong)
        --> [src/analysis/analyze.py]       (agregasi, Heat Index, BMKG, ISPU, korelasi, anomali)
        --> [data/output/*.csv, *.json]     (Power BI / Excel / Matplotlib)
```

| Modul | Masukan | Proses | Keluaran |
|---|---|---|---|
| `src/common/config.py` | Koordinat 4 kota, parameter API, zona waktu | Menyimpan konstanta endpoint, rentang hari, dan path lokal | Konstanta konfigurasi |
| `src/producer/acquire.py` | Endpoint Weather dan Air Quality Open-Meteo | HTTP GET dengan retry otomatis dan penyelarasan `timestamp` | Baris pengukuran per jam |
| `src/consumer/store.py` | Baris pengukuran per jam | `INSERT OR REPLACE` ke `measurements` dan pencatatan `ingestion_runs` | `data/bigdata.db` |
| `src/analysis/preprocess.py` | Data mentah dari tabel `measurements` | Deduplikasi, cek rentang fisis, audit persentase data kosong | DataFrame bersih + `data_quality.json` |
| `src/analysis/analyze.py` | DataFrame bersih | Agregasi harian/kota, Heat Index NOAA, hujan BMKG, ISPU, korelasi Pearson, anomali z-score | Berkas CSV di `data/output/` |
| `src/main.py` | Argumen CLI (`--past-days`, `--forecast-days`, `--skip-acquire`) | Menjalankan akuisisi, prapemrosesan, dan analisis secara berurutan | Seluruh keluaran pipeline |

## Struktur Direktori

```text
src/
├── main.py                  # Runner terpadu seluruh pipeline
├── common/config.py         # Konfigurasi kota, zona waktu WITA, parameter API
├── producer/acquire.py      # Akuisisi Open-Meteo API dengan retry otomatis
├── consumer/store.py        # Skema SQLite (measurements, ingestion_runs)
└── analysis/
    ├── preprocess.py        # Deduplikasi, validasi fisis, audit kualitas data
    └── analyze.py           # Agregasi harian/kota, Heat Index, BMKG, ISPU, korelasi, anomali
data/
├── sample/                  # Data contoh untuk pengujian unit offline
└── output/                  # Hasil analisis CSV & JSON untuk Power BI / Excel
docs/
├── generate_figures.py      # Skrip pembangkit diagram arsitektur, ERD, dan grafik analisis
└── *.png                    # Gambar diagram dan grafik hasil analisis
tests/
└── test_analyze.py          # Pengujian unit otomatis (pytest)
```

## Cara Menjalankan

```powershell
# 1. Buat dan aktifkan virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Jalankan pipeline lengkap (akuisisi 30 hari historis + 7 hari prakiraan -> analisis)
python -m src.main

# Atau jalankan analisis ulang tanpa memanggil API
python -m src.main --skip-acquire

# 3. Buat grafik visualisasi dari data output
python docs/generate_figures.py

# 4. Jalankan pengujian unit dan pemeriksaan gaya kode
pytest -v
ruff check src tests docs/generate_figures.py
```

## Anggota Kelompok
1. Zackly Milan Kimbal (250211060075)
2. Rey Jeheskiel Tumurang (250211060071)
3. Gamaliel Calvyn Kaligis (250211060111)
