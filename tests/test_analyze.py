"""Pengujian unit untuk akuisisi, penyimpanan, prapemrosesan, dan analisis."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path

import pandas as pd

from src.analysis.analyze import (
    city_summary,
    classify_air_quality,
    classify_rain_intensity,
    compute_correlations,
    compute_heat_index,
    daily_summary,
    detect_anomalies,
    export_csv,
    hourly_diurnal_profile,
)
from src.analysis.preprocess import audit_and_clean
from src.consumer import store
from src.producer.acquire import _merge_city_rows

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "sample_weather.csv"


def _load_sample() -> pd.DataFrame:
    return pd.read_csv(SAMPLE)


def test_audit_and_clean_removes_duplicates_and_invalid_values():
    df = _load_sample()
    duplicated = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    duplicated.loc[2, "humidity"] = 145.0
    duplicated.loc[1, "pm2_5"] = -3.0

    clean, report = audit_and_clean(duplicated)
    assert report["duplicates_removed"] == 1
    assert report["invalid_values_coerced"] == 2
    assert pd.isna(clean.loc[2, "humidity"])
    assert pd.isna(clean.loc[1, "pm2_5"])


def test_daily_summary_groups_and_aggregates_correctly():
    df = _load_sample()
    summary = daily_summary(df)
    assert len(summary) == 2
    day1 = summary.iloc[0]
    assert day1["precipitation"] == 0.4
    assert day1["temperature"] == 27.92
    assert day1["temp_min"] == 26.1
    assert day1["temp_max"] == 30.2
    assert day1["rain_category"] == "Berawan / Tidak Hujan"
    assert day1["air_quality_status"] == "Baik"
    assert day1["heat_index"] > day1["temperature"]


def test_daily_summary_handles_empty_input():
    empty = pd.DataFrame(columns=["city", "timestamp", "temperature"])
    assert daily_summary(empty).empty


def test_heat_index_and_bmkg_rain_classification():
    assert compute_heat_index(30.0, 80.0) == 37.67
    assert compute_heat_index(None, 80.0) is None
    assert classify_rain_intensity(0.0) == "Berawan / Tidak Hujan"
    assert classify_rain_intensity(12.5) == "Hujan Ringan"
    assert classify_rain_intensity(35.0) == "Hujan Sedang"
    assert classify_rain_intensity(75.0) == "Hujan Lebat"
    assert classify_rain_intensity(120.0) == "Hujan Sangat Lebat"
    assert classify_rain_intensity(None) == "Data Belum Tersedia"


def test_classify_air_quality_thresholds():
    assert classify_air_quality(5.0, 12.0) == "Baik"
    assert classify_air_quality(25.0, 60.0) == "Sedang"
    assert classify_air_quality(80.0, 100.0) == "Tidak Sehat"
    assert classify_air_quality(180.0, 380.0) == "Sangat Tidak Sehat"
    assert classify_air_quality(300.0, 450.0) == "Berbahaya"
    assert classify_air_quality(None, None) == "Data Belum Tersedia"


def test_city_summary_correlation_diurnal_and_anomalies():
    df = _load_sample()
    clean, _ = audit_and_clean(df)
    daily = daily_summary(clean)
    cities = city_summary(daily)
    corr = compute_correlations(clean)
    diurnal = hourly_diurnal_profile(clean)

    assert len(cities) == 1
    assert cities.iloc[0]["city"] == "Manado"
    assert corr.loc["temperature", "temperature"] == 1.0
    assert "hour" in diurnal.columns

    synthetic = pd.DataFrame(
        {
            "city": ["Manado"] * 6,
            "date": pd.date_range("2026-12-01", periods=6).date,
            "precipitation": [1.0, 1.2, 0.8, 1.1, 0.9, 60.0],
            "pm2_5": [5.0, 5.1, 4.9, 5.2, 5.0, 5.1],
        }
    )
    anomalies = detect_anomalies(synthetic, z_threshold=2.0)
    assert len(anomalies) == 1
    assert anomalies.iloc[0]["metric"] == "precipitation"


def test_merge_city_rows_handles_different_api_horizons():
    weather = {
        "hourly": {
            "time": ["2026-12-08T00:00", "2026-12-08T01:00"],
            "temperature_2m": [25.5, 26.0],
            "relative_humidity_2m": [88.0, 85.0],
            "precipitation": [0.0, 1.2],
            "wind_speed_10m": [4.1, 5.0],
        }
    }
    air = {
        "hourly": {
            "time": ["2026-12-08T00:00"],
            "pm10": [9.4],
            "pm2_5": [6.1],
        }
    }
    rows = _merge_city_rows("Manado", weather, air)
    assert len(rows) == 2
    assert rows[0]["pm2_5"] == 6.1
    assert rows[1]["pm2_5"] is None


def test_sqlite_upsert_is_idempotent_and_logs_runs(tmp_path):
    db_file = tmp_path / "test.db"
    sample_row = {
        "city": "Manado",
        "timestamp": "2026-12-08T00:00",
        "temperature": 26.0,
        "humidity": 85.0,
        "precipitation": 0.0,
        "wind_speed": 4.5,
        "pm10": 8.0,
        "pm2_5": 5.0,
    }
    updated_row = {**sample_row, "temperature": 27.5}

    with closing(store.get_connection(db_file)) as conn:
        store.init_db(conn)
        store.upsert_measurements(conn, [sample_row])
        store.upsert_measurements(conn, [updated_row])
        run_id = store.record_ingestion_run(
            conn,
            cities_count=1,
            rows_written=1,
            past_days=30,
            forecast_days=7,
            min_timestamp="2026-12-08T00:00",
            max_timestamp="2026-12-08T00:00",
        )
        count, temp = conn.execute(
            "SELECT COUNT(*), temperature FROM measurements WHERE city = 'Manado'"
        ).fetchone()
        runs = store.get_recent_runs(conn)

    assert count == 1
    assert temp == 27.5
    assert run_id == 1
    assert len(runs) == 1
    assert runs[0]["status"] == "SUCCESS"


def test_export_csv_writes_file(tmp_path):
    df = _load_sample()
    summary = daily_summary(df)
    out_path = export_csv(summary, output_dir=tmp_path)
    assert out_path.exists()
    reloaded = pd.read_csv(out_path)
    assert len(reloaded) == len(summary)
