"""Prapemrosesan dan audit kualitas data pengukuran per jam."""

from __future__ import annotations

import pandas as pd

# Batas fisis permukaan bumi untuk mendeteksi nilai anomali ekstrem atau korup.
_PHYSICAL_BOUNDS: dict[str, tuple[float | None, float | None]] = {
    "temperature": (-50.0, 60.0),
    "humidity": (0.0, 100.0),
    "precipitation": (0.0, None),
    "wind_speed": (0.0, None),
    "pm10": (0.0, None),
    "pm2_5": (0.0, None),
}


def audit_and_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Bersihkan duplikasi, validasi rentang fisis, dan susun laporan kualitas data."""
    if df.empty:
        return df.copy(), {
            "raw_rows": 0,
            "clean_rows": 0,
            "duplicates_removed": 0,
            "invalid_values_coerced": 0,
            "cities": {},
            "missing_by_column": {},
            "start_timestamp": None,
            "end_timestamp": None,
            "total_days": 0,
        }

    raw_rows = len(df)
    clean = df.copy()
    clean["timestamp_dt"] = pd.to_datetime(clean["timestamp"], errors="coerce")
    clean = clean.dropna(subset=["city", "timestamp_dt"])

    clean = clean.sort_values(["city", "timestamp_dt"])
    before_dedup = len(clean)
    clean = clean.drop_duplicates(subset=["city", "timestamp"], keep="last")
    duplicates_removed = before_dedup - len(clean)

    invalid_count = 0
    for col, (low, high) in _PHYSICAL_BOUNDS.items():
        if col not in clean.columns:
            continue
        series = pd.to_numeric(clean[col], errors="coerce")
        invalid_mask = pd.Series(False, index=clean.index)
        if low is not None:
            invalid_mask |= series < low
        if high is not None:
            invalid_mask |= series > high
        invalid_count += int(invalid_mask.sum())
        clean[col] = series.mask(invalid_mask)

    clean["date"] = clean["timestamp_dt"].dt.date
    clean["hour"] = clean["timestamp_dt"].dt.hour

    metric_cols = [c for c in _PHYSICAL_BOUNDS if c in clean.columns]
    missing_by_col: dict[str, dict[str, float | int]] = {}
    for col in metric_cols:
        miss = int(clean[col].isna().sum())
        pct = round((miss / len(clean)) * 100.0, 2) if len(clean) else 0.0
        missing_by_col[col] = {"missing_count": miss, "missing_pct": pct}

    city_counts = {
        str(city): int(cnt)
        for city, cnt in clean.groupby("city").size().items()
    }
    report: dict[str, object] = {
        "raw_rows": raw_rows,
        "clean_rows": len(clean),
        "duplicates_removed": duplicates_removed,
        "invalid_values_coerced": invalid_count,
        "cities": city_counts,
        "missing_by_column": missing_by_col,
        "start_timestamp": clean["timestamp_dt"].min().strftime("%Y-%m-%dT%H:%M"),
        "end_timestamp": clean["timestamp_dt"].max().strftime("%Y-%m-%dT%H:%M"),
        "total_days": int(clean["date"].nunique()),
    }
    return clean.reset_index(drop=True), report
