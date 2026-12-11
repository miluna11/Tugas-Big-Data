"""Akuisisi data cuaca dan kualitas udara dari Open-Meteo API ke SQLite.

Jalankan dengan:
    python -m src.producer.acquire --past-days 30 --forecast-days 7
"""

from __future__ import annotations

import argparse
import logging
from contextlib import closing
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.common import config
from src.consumer import store

logger = logging.getLogger(__name__)


def _build_session() -> requests.Session:
    """Buat sesi HTTP dengan retry otomatis untuk galat jaringan sementara."""
    retry = Retry(
        total=3,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _fetch(
    session: requests.Session,
    url: str,
    city: dict,
    hourly: list[str],
    past_days: int,
    forecast_days: int,
) -> dict:
    """Ambil payload JSON per jam untuk satu kota menggunakan zona waktu lokal."""
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": ",".join(hourly),
        "past_days": past_days,
        "forecast_days": forecast_days,
        "timezone": city.get("timezone", config.TIMEZONE),
    }
    response = session.get(url, params=params, timeout=config.REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def _at(hourly: dict, key: str, index: int | None):
    if index is None:
        return None
    values = hourly.get(key)
    if not values or index >= len(values):
        return None
    return values[index]


def _merge_city_rows(city_name: str, weather: dict, air: dict) -> list[dict]:
    """Selaraskan array cuaca dan kualitas udara berdasarkan timestamp yang sama."""
    w_hourly = weather.get("hourly", {})
    a_hourly = air.get("hourly", {})
    timestamps = w_hourly.get("time", [])

    # Pemetaan O(1) menjaga kelengkapan baris cuaca meski horizon kualitas udara pendek.
    a_index = {ts: i for i, ts in enumerate(a_hourly.get("time", []))}

    rows: list[dict] = []
    for i, ts in enumerate(timestamps):
        ai = a_index.get(ts)
        rows.append(
            {
                "city": city_name,
                "timestamp": ts,
                "temperature": _at(w_hourly, "temperature_2m", i),
                "humidity": _at(w_hourly, "relative_humidity_2m", i),
                "precipitation": _at(w_hourly, "precipitation", i),
                "wind_speed": _at(w_hourly, "wind_speed_10m", i),
                "pm10": _at(a_hourly, "pm10", ai),
                "pm2_5": _at(a_hourly, "pm2_5", ai),
            }
        )
    return rows


def acquire(
    past_days: int = config.PAST_DAYS,
    forecast_days: int = config.FORECAST_DAYS,
    db_path: Path | None = None,
) -> dict[str, object]:
    """Ambil data seluruh kota pada konfigurasi dan simpan ke SQLite."""
    total = 0
    min_ts: str | None = None
    max_ts: str | None = None

    with _build_session() as session, closing(store.get_connection(db_path)) as conn:
        store.init_db(conn)
        for city in config.CITIES:
            weather = _fetch(
                session,
                config.WEATHER_URL,
                city,
                config.WEATHER_HOURLY,
                past_days,
                forecast_days,
            )
            air = _fetch(
                session,
                config.AIR_QUALITY_URL,
                city,
                config.AIR_QUALITY_HOURLY,
                past_days,
                forecast_days,
            )
            rows = _merge_city_rows(str(city["name"]), weather, air)
            written = store.upsert_measurements(conn, rows)
            total += written
            if rows:
                city_min = rows[0]["timestamp"]
                city_max = rows[-1]["timestamp"]
                min_ts = city_min if min_ts is None else min(min_ts, city_min)
                max_ts = city_max if max_ts is None else max(max_ts, city_max)
            logger.info("%s: tersimpan %d baris", city["name"], written)
            print(f"{city['name']}: tersimpan {written} baris")

        run_id = store.record_ingestion_run(
            conn,
            cities_count=len(config.CITIES),
            rows_written=total,
            past_days=past_days,
            forecast_days=forecast_days,
            min_timestamp=min_ts,
            max_timestamp=max_ts,
        )

    print(f"Selesai (run_id={run_id}). Total baris ditulis: {total}")
    return {
        "run_id": run_id,
        "cities_count": len(config.CITIES),
        "rows_written": total,
        "min_timestamp": min_ts,
        "max_timestamp": max_ts,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Akuisisi data cuaca dan kualitas udara Open-Meteo ke SQLite."
    )
    parser.add_argument(
        "--past-days",
        type=int,
        default=config.PAST_DAYS,
        help="Jumlah hari historis ke belakang (bawaan: 30).",
    )
    parser.add_argument(
        "--forecast-days",
        type=int,
        default=config.FORECAST_DAYS,
        help="Jumlah hari prakiraan ke depan (bawaan: 7).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    acquire(past_days=args.past_days, forecast_days=args.forecast_days)
