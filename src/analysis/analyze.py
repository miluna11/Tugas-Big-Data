"""Analisis agregasi harian, Heat Index, intensitas hujan BMKG, ISPU, dan korelasi.

Jalankan dengan:
    python -m src.analysis.analyze
"""

from __future__ import annotations

import json
import math
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.analysis.preprocess import audit_and_clean
from src.common import config
from src.consumer import store

_METRIC_COLS = [
    "temperature",
    "humidity",
    "precipitation",
    "wind_speed",
    "pm10",
    "pm2_5",
]


def compute_heat_index(temp_c: float | None, rh: float | None) -> float | None:
    """Hitung indeks panas (°C) memakai regresi Rothfusz standar NOAA/NWS."""
    if temp_c is None or rh is None or pd.isna(temp_c) or pd.isna(rh):
        return None

    t_f = float(temp_c) * 9.0 / 5.0 + 32.0
    r = float(rh)

    # Rumus sederhana Steadman berlaku sebelum batas suhu-kelembaban regresi penuh.
    simple_hi = 0.5 * (t_f + 61.0 + (t_f - 68.0) * 1.2 + r * 0.094)
    if 0.5 * (simple_hi + t_f) < 80.0:
        hi_f = simple_hi
    else:
        hi_f = (
            -42.379
            + 2.04901523 * t_f
            + 10.14333127 * r
            - 0.22475541 * t_f * r
            - 6.83783e-3 * t_f * t_f
            - 5.481717e-2 * r * r
            + 1.22874e-3 * t_f * t_f * r
            + 8.5282e-4 * t_f * r * r
            - 1.99e-6 * t_f * t_f * r * r
        )
        if r < 13.0 and 80.0 <= t_f <= 112.0:
            adj = ((13.0 - r) / 4.0) * math.sqrt((17.0 - abs(t_f - 95.0)) / 17.0)
            hi_f -= adj
        elif r > 85.0 and 80.0 <= t_f <= 87.0:
            hi_f += ((r - 85.0) / 10.0) * ((87.0 - t_f) / 5.0)

    return round((hi_f - 32.0) * 5.0 / 9.0, 2)


def classify_rain_intensity(mm_day: float | None) -> str:
    """Klasifikasikan intensitas curah hujan harian (mm/24 jam) mengacu kriteria BMKG."""
    if mm_day is None or pd.isna(mm_day):
        return "Data Belum Tersedia"
    val = float(mm_day)
    if val < 0.5:
        return "Berawan / Tidak Hujan"
    if val < 20.0:
        return "Hujan Ringan"
    if val < 50.0:
        return "Hujan Sedang"
    if val < 100.0:
        return "Hujan Lebat"
    return "Hujan Sangat Lebat"


def classify_air_quality(pm2_5: float | None, pm10: float | None) -> str:
    """Klasifikasikan kualitas udara harian mengacu baku mutu ISPU Permen LHK 14/2020."""
    p25_missing = pm2_5 is None or pd.isna(pm2_5)
    p10_missing = pm10 is None or pd.isna(pm10)
    if p25_missing and p10_missing:
        return "Data Belum Tersedia"

    p25 = 0.0 if p25_missing else float(pm2_5)
    p10 = 0.0 if p10_missing else float(pm10)

    if p25 <= 15.5 and p10 <= 50.0:
        return "Baik"
    if p25 <= 55.4 and p10 <= 150.0:
        return "Sedang"
    if p25 <= 150.4 and p10 <= 350.0:
        return "Tidak Sehat"
    if p25 <= 250.4 and p10 <= 420.0:
        return "Sangat Tidak Sehat"
    return "Berbahaya"


def load_measurements(db_path: Path | None = None) -> pd.DataFrame:
    """Muat seluruh baris tabel measurements dari SQLite ke DataFrame."""
    with closing(store.get_connection(db_path)) as conn:
        store.init_db(conn)
        return pd.read_sql_query("SELECT * FROM measurements", conn)


def daily_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Hitung ringkasan harian per kota lengkap dengan Heat Index, BMKG, dan ISPU."""
    if df.empty:
        return df.copy()

    out = df.copy()
    if "date" not in out.columns:
        out["date"] = pd.to_datetime(out["timestamp"]).dt.date

    if "temperature" in out.columns and "humidity" in out.columns:
        out["heat_index"] = [
            compute_heat_index(t, h)
            for t, h in zip(out["temperature"], out["humidity"])
        ]

    named_aggs: dict[str, tuple[str, object]] = {}
    if "temperature" in out.columns:
        named_aggs["temperature"] = ("temperature", "mean")
        named_aggs["temp_min"] = ("temperature", "min")
        named_aggs["temp_max"] = ("temperature", "max")
    if "humidity" in out.columns:
        named_aggs["humidity"] = ("humidity", "mean")
    if "heat_index" in out.columns:
        named_aggs["heat_index"] = ("heat_index", "mean")
    if "precipitation" in out.columns:
        named_aggs["precipitation"] = (
            "precipitation",
            lambda s: s.sum(min_count=1),
        )
    if "wind_speed" in out.columns:
        named_aggs["wind_speed"] = ("wind_speed", "mean")
    if "pm10" in out.columns:
        named_aggs["pm10"] = ("pm10", "mean")
    if "pm2_5" in out.columns:
        named_aggs["pm2_5"] = ("pm2_5", "mean")

    summary = (
        out.groupby(["city", "date"], as_index=False)
        .agg(**named_aggs)
        .round(2)
    )

    if "precipitation" in summary.columns:
        summary["rain_category"] = [
            classify_rain_intensity(v) for v in summary["precipitation"]
        ]

    if "pm2_5" in summary.columns or "pm10" in summary.columns:
        summary["air_quality_status"] = [
            classify_air_quality(row.get("pm2_5"), row.get("pm10"))
            for _, row in summary.iterrows()
        ]

    return summary


def city_summary(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Susun tabel perbandingan agregat keseluruhan per kota."""
    if daily_df.empty:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    city_order = [str(c["name"]) for c in config.CITIES]
    present = list(daily_df["city"].unique())
    ordered = [c for c in city_order if c in present] + [
        c for c in present if c not in city_order
    ]

    for city in ordered:
        sub = daily_df[daily_df["city"] == city]
        valid_aq = sub[sub["air_quality_status"] != "Data Belum Tersedia"]
        dom_ispu = (
            str(valid_aq["air_quality_status"].mode().iloc[0])
            if not valid_aq.empty
            else "Data Belum Tersedia"
        )
        rows.append(
            {
                "city": city,
                "days": len(sub),
                "temp_mean": round(float(sub["temperature"].mean()), 2),
                "temp_min": round(float(sub["temp_min"].min()), 2),
                "temp_max": round(float(sub["temp_max"].max()), 2),
                "humidity_mean": round(float(sub["humidity"].mean()), 2),
                "heat_index_mean": round(float(sub["heat_index"].mean()), 2),
                "precip_total": round(float(sub["precipitation"].sum()), 2),
                "rainy_days": int((sub["precipitation"] >= 0.5).sum()),
                "moderate_rain_days": int((sub["precipitation"] >= 20.0).sum()),
                "wind_mean": round(float(sub["wind_speed"].mean()), 2),
                "pm10_mean": round(float(sub["pm10"].mean()), 2),
                "pm2_5_mean": round(float(sub["pm2_5"].mean()), 2),
                "pm2_5_max_daily": round(float(sub["pm2_5"].max()), 2),
                "dominant_ispu": dom_ispu,
            }
        )
    return pd.DataFrame(rows)


def compute_correlations(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Hitung matriks korelasi Pearson antarvariabel cuaca dan kualitas udara."""
    cols = [c for c in _METRIC_COLS if c in hourly_df.columns]
    if hourly_df.empty or len(cols) < 2:
        return pd.DataFrame()
    return hourly_df[cols].corr(method="pearson").round(3)


def hourly_diurnal_profile(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Hitung profil rata-rata tiap jam (00-23 WITA) per kota."""
    if hourly_df.empty:
        return pd.DataFrame()
    df = hourly_df.copy()
    if "hour" not in df.columns:
        df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
    cols = [c for c in ["temperature", "humidity", "pm2_5"] if c in df.columns]
    return (
        df.groupby(["city", "hour"], as_index=False)[cols]
        .mean()
        .round(2)
    )


def detect_anomalies(
    daily_df: pd.DataFrame, z_threshold: float = 2.0
) -> pd.DataFrame:
    """Deteksi hari anomali curah hujan atau PM2.5 per kota menggunakan z-score."""
    if daily_df.empty:
        return pd.DataFrame(
            columns=["city", "date", "metric", "value", "city_mean", "z_score"]
        )

    records: list[dict[str, object]] = []
    for city, grp in daily_df.groupby("city"):
        for metric in ("precipitation", "pm2_5"):
            if metric not in grp.columns:
                continue
            series = grp[metric].dropna()
            if len(series) < 3:
                continue
            mean_val = float(series.mean())
            std_val = float(series.std(ddof=0))
            if std_val == 0.0:
                continue
            for idx, val in series.items():
                z = (float(val) - mean_val) / std_val
                if z >= z_threshold:
                    records.append(
                        {
                            "city": city,
                            "date": grp.loc[idx, "date"],
                            "metric": metric,
                            "value": round(float(val), 2),
                            "city_mean": round(mean_val, 2),
                            "z_score": round(z, 2),
                        }
                    )
    return pd.DataFrame(records)


def export_csv(summary: pd.DataFrame, output_dir: Path | None = None) -> Path:
    """Simpan ringkasan harian ke berkas daily_summary.csv."""
    out_dir = output_dir or config.OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "daily_summary.csv"
    summary.to_csv(out_path, index=False)
    return out_path


def run(
    db_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, Path]:
    """Jalankan prapemrosesan, seluruh analisis, dan ekspor keluaran CSV/JSON."""
    out_dir = output_dir or config.OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = load_measurements(db_path)
    clean_df, quality_report = audit_and_clean(raw_df)

    daily = daily_summary(clean_df)
    cities = city_summary(daily)
    corr = compute_correlations(clean_df)
    diurnal = hourly_diurnal_profile(clean_df)
    anomalies = detect_anomalies(daily)

    paths = {
        "daily_summary": export_csv(daily, out_dir),
        "city_summary": out_dir / "city_summary.csv",
        "correlation_matrix": out_dir / "correlation_matrix.csv",
        "hourly_profile": out_dir / "hourly_profile.csv",
        "anomalies": out_dir / "anomalies.csv",
        "data_quality": out_dir / "data_quality.json",
    }

    cities.to_csv(paths["city_summary"], index=False)
    corr.to_csv(paths["correlation_matrix"])
    diurnal.to_csv(paths["hourly_profile"], index=False)
    anomalies.to_csv(paths["anomalies"], index=False)
    paths["data_quality"].write_text(
        json.dumps(quality_report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(
        f"Prapemrosesan: {quality_report['clean_rows']} baris bersih "
        f"({quality_report['total_days']} hari)."
    )
    print(f"Menulis {len(daily)} baris ringkasan harian ke {paths['daily_summary']}")
    print(f"Menulis ringkasan kota, korelasi, profil diurnal, dan {len(anomalies)} anomali.")
    return paths


if __name__ == "__main__":
    run()
