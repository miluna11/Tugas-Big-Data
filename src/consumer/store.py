"""Lapisan penyimpanan SQLite untuk pengukuran per jam dan log akuisisi."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from src.common import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS measurements (
    city          TEXT NOT NULL,
    timestamp     TEXT NOT NULL,
    temperature   REAL,
    humidity      REAL,
    precipitation REAL,
    wind_speed    REAL,
    pm10          REAL,
    pm2_5         REAL,
    PRIMARY KEY (city, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_measurements_timestamp
    ON measurements (timestamp);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at        TEXT NOT NULL,
    cities_count  INTEGER NOT NULL,
    rows_written  INTEGER NOT NULL,
    past_days     INTEGER NOT NULL,
    forecast_days INTEGER NOT NULL,
    min_timestamp TEXT,
    max_timestamp TEXT,
    status        TEXT NOT NULL
);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Buka koneksi SQLite dan buat direktori induk jika belum ada."""
    path = db_path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Inisialisasi tabel measurements, indeks, dan tabel ingestion_runs."""
    conn.executescript(_SCHEMA)
    conn.commit()


def upsert_measurements(conn: sqlite3.Connection, rows: list[dict]) -> int:
    """Simpan atau perbarui baris pengukuran berdasarkan (city, timestamp)."""
    if not rows:
        return 0
    sql = """
        INSERT OR REPLACE INTO measurements
            (city, timestamp, temperature, humidity, precipitation,
             wind_speed, pm10, pm2_5)
        VALUES
            (:city, :timestamp, :temperature, :humidity, :precipitation,
             :wind_speed, :pm10, :pm2_5)
    """
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)


def record_ingestion_run(
    conn: sqlite3.Connection,
    *,
    cities_count: int,
    rows_written: int,
    past_days: int,
    forecast_days: int,
    min_timestamp: str | None,
    max_timestamp: str | None,
    status: str = "SUCCESS",
) -> int:
    """Catat metadata satu siklus eksekusi akuisisi ke tabel ingestion_runs."""
    run_at = datetime.now(UTC).isoformat(timespec="seconds")
    cursor = conn.execute(
        """
        INSERT INTO ingestion_runs (
            run_at, cities_count, rows_written, past_days,
            forecast_days, min_timestamp, max_timestamp, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_at,
            cities_count,
            rows_written,
            past_days,
            forecast_days,
            min_timestamp,
            max_timestamp,
            status,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def get_recent_runs(conn: sqlite3.Connection, limit: int = 5) -> list[dict]:
    """Ambil riwayat eksekusi akuisisi terbaru."""
    rows = conn.execute(
        "SELECT * FROM ingestion_runs ORDER BY run_id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]
