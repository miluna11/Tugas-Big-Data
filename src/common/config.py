"""Konfigurasi terpusat pipeline cuaca dan kualitas udara Sulawesi Utara."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "output"
DB_PATH = DATA_DIR / "bigdata.db"

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Open-Meteo memakai UTC secara bawaan; WITA (UTC+8) menjaga batas hari lokal akurat.
TIMEZONE = "Asia/Makassar"
REQUEST_TIMEOUT = 30
PAST_DAYS = 30
FORECAST_DAYS = 7

CITIES: list[dict[str, float | str]] = [
    {"name": "Manado", "latitude": 1.4748, "longitude": 124.8421, "topography": "Pesisir"},
    {"name": "Bitung", "latitude": 1.4451, "longitude": 125.1824, "topography": "Pesisir"},
    {"name": "Tomohon", "latitude": 1.3346, "longitude": 124.8392, "topography": "Dataran Tinggi"},
    {"name": "Kotamobagu", "latitude": 0.7286, "longitude": 124.3113, "topography": "Pedalaman"},
]

WEATHER_HOURLY = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
]

AIR_QUALITY_HOURLY = [
    "pm10",
    "pm2_5",
]
