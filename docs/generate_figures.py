"""Pembuat diagram arsitektur, skema basis data, dan grafik analisis bergaya akademik."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle

DOCS_DIR = Path(__file__).resolve().parent
REPO_DIR = DOCS_DIR.parent
OUT_DIR = REPO_DIR / "data" / "output"

# Warna grafik untuk masing-masing kota
CITY_PALETTE = {
    "Manado": "#1b4965",
    "Bitung": "#b5651d",
    "Tomohon": "#2d6a4f",
    "Kotamobagu": "#6b2d5c",
}
CITY_MARKERS = {
    "Manado": "o",
    "Bitung": "s",
    "Tomohon": "^",
    "Kotamobagu": "D",
}
CITY_ORDER = ["Manado", "Bitung", "Tomohon", "Kotamobagu"]

BULAN_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}


def _fmt_date_id(val: float, _pos=None) -> str:
    dt = mdates.num2date(val)
    return f"{dt.day:02d} {BULAN_ID[dt.month]}"


def _style_axis(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.tick_params(colors="#222222", labelsize=8.5)
    ax.grid(True, linestyle=":", linewidth=0.7, color="#bdbdbd", alpha=0.8)


def _draw_rect_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    fill: str = "#ffffff",
    border: str = "#222222",
    header_fill: str | None = None,
    title_size: float = 9.2,
    sub_size: float = 7.8,
) -> None:
    rect = Rectangle(
        (x, y),
        w,
        h,
        facecolor=fill,
        edgecolor=border,
        linewidth=1.3,
        zorder=2,
    )
    ax.add_patch(rect)

    if header_fill:
        hdr_h = h * 0.34
        hdr = Rectangle(
            (x, y + h - hdr_h),
            w,
            hdr_h,
            facecolor=header_fill,
            edgecolor=border,
            linewidth=1.1,
            zorder=3,
        )
        ax.add_patch(hdr)
        ax.text(
            x + w / 2,
            y + h - hdr_h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color="#111111",
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + (h - hdr_h) / 2,
            subtitle,
            ha="center",
            va="center",
            fontsize=sub_size,
            color="#222222",
            linespacing=1.3,
            zorder=4,
        )
    else:
        ax.text(
            x + w / 2,
            y + h * 0.68,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color="#111111",
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=sub_size,
            color="#333333",
            linespacing=1.28,
            zorder=4,
        )


def _draw_arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    label_pos: tuple[float, float] | None = None,
) -> None:
    arrow = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        linewidth=1.3,
        color="#222222",
        zorder=5,
    )
    ax.add_patch(arrow)
    if label:
        lx, ly = label_pos if label_pos else ((x1 + x2) / 2, (y1 + y2) / 2 + 0.03)
        ax.text(
            lx,
            ly,
            label,
            ha="center",
            va="center",
            fontsize=7.3,
            color="#111111",
            bbox={
                "boxstyle": "square,pad=0.18",
                "facecolor": "#ffffff",
                "edgecolor": "#cccccc",
                "linewidth": 0.6,
            },
            zorder=6,
        )


def generate_architecture() -> None:
    """Bangun diagram blok arsitektur pipeline bergaya teknik monokrom."""
    quality = json.loads((OUT_DIR / "data_quality.json").read_text(encoding="utf-8"))
    daily = pd.read_csv(OUT_DIR / "daily_summary.csv")
    clean_rows_id = f"{quality['clean_rows']:,}".replace(",", ".")
    total_days = quality["total_days"]

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(11.8, 6.2), dpi=300, facecolor="#ffffff")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    ax.text(
        0.5,
        0.955,
        "Arsitektur Pipeline Akuisisi, Penyimpanan, Prapemrosesan, dan Analisis Data",
        ha="center",
        va="center",
        fontsize=11.8,
        fontweight="bold",
        color="#111111",
    )

    # Baris atas: Sumber API -> Akuisisi -> SQLite
    _draw_rect_box(
        ax,
        0.02,
        0.65,
        0.22,
        0.16,
        "Open-Meteo Weather API",
        "GET /v1/forecast\n30 hari historis + 7 hari prakiraan\nSuhu, RH, Hujan, Angin (WITA)",
        header_fill="#ededed",
    )
    _draw_rect_box(
        ax,
        0.02,
        0.43,
        0.22,
        0.16,
        "Open-Meteo Air Quality API",
        "GET /v1/air-quality\nPM10 & PM2.5 per jam\nZona waktu Asia/Makassar",
        header_fill="#ededed",
    )

    _draw_rect_box(
        ax,
        0.34,
        0.82,
        0.25,
        0.09,
        "src/common/config.py",
        "4 Kota Sulut | WITA | Parameter API",
        fill="#f7f7f7",
        title_size=8.4,
        sub_size=7.4,
    )

    _draw_rect_box(
        ax,
        0.34,
        0.51,
        0.25,
        0.22,
        "1. Akuisisi (Producer)",
        "src/producer/acquire.py\nHTTP Session + Retry otomatis\nPenyelarasan timestamp cuaca & udara",
        header_fill="#e2e2e2",
    )

    _draw_rect_box(
        ax,
        0.69,
        0.51,
        0.29,
        0.22,
        "2. Penyimpanan SQLite",
        f"src/consumer/store.py -> bigdata.db\nTabel measurements ({clean_rows_id} baris)\nTabel ingestion_runs (log siklus)",
        header_fill="#e2e2e2",
    )

    # Baris bawah: Prapemrosesan -> Analisis -> Keluaran & Visualisasi
    _draw_rect_box(
        ax,
        0.69,
        0.11,
        0.29,
        0.22,
        "3. Prapemrosesan & Audit",
        "src/analysis/preprocess.py\nDeduplikasi, validasi rentang fisis,\naudit persentase data kosong",
        header_fill="#e2e2e2",
    )

    _draw_rect_box(
        ax,
        0.34,
        0.11,
        0.25,
        0.22,
        "4. Analisis Statistik",
        "src/analysis/analyze.py\nAgregasi harian, Heat Index NOAA,\nHujan BMKG, ISPU, Korelasi, Anomali",
        header_fill="#e2e2e2",
    )

    _draw_rect_box(
        ax,
        0.02,
        0.11,
        0.22,
        0.22,
        "5. Keluaran & Visualisasi",
        f"data/output/ ({len(daily)} baris harian,\n{total_days} hari x 4 kota, korelasi, anomali)\nPower BI / Excel & Matplotlib",
        header_fill="#ededed",
    )

    # Panah penghubung
    _draw_arrow(ax, 0.24, 0.73, 0.34, 0.66, "JSON Cuaca", (0.285, 0.745))
    _draw_arrow(ax, 0.24, 0.51, 0.34, 0.57, "JSON Udara", (0.285, 0.495))
    _draw_arrow(ax, 0.465, 0.82, 0.465, 0.73)
    _draw_arrow(
        ax,
        0.59,
        0.62,
        0.69,
        0.62,
        f"{clean_rows_id} baris",
        (0.64, 0.665),
    )
    _draw_arrow(ax, 0.835, 0.51, 0.835, 0.33, "SELECT *", (0.895, 0.42))
    _draw_arrow(ax, 0.69, 0.22, 0.59, 0.22, "DataFrame bersih", (0.64, 0.265))
    _draw_arrow(ax, 0.34, 0.22, 0.24, 0.22, "CSV & JSON", (0.29, 0.265))

    ax.text(
        0.5,
        0.03,
        "Orkestrasi terpadu: python -m src.main (menjalankan tahapan 1 hingga 5 secara berurutan)",
        ha="center",
        va="center",
        fontsize=8.0,
        style="italic",
        color="#444444",
    )

    plt.tight_layout()
    fig.savefig(DOCS_DIR / "architecture_diagram.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_schema() -> None:
    """Bangun diagram skema basis data SQLite (measurements dan ingestion_runs)."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(11.6, 5.2), dpi=300, facecolor="#ffffff")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    ax.text(
        0.5,
        0.945,
        "Skema Basis Data SQLite (data/bigdata.db)",
        ha="center",
        va="center",
        fontsize=11.8,
        fontweight="bold",
        color="#111111",
    )

    def draw_table_box(
        x: float,
        y: float,
        w: float,
        h: float,
        name: str,
        columns: list[tuple[str, str, str, str]],
        footer: str,
    ) -> None:
        ax.add_patch(
            Rectangle((x, y), w, h, facecolor="#ffffff", edgecolor="#222222", linewidth=1.3)
        )
        hdr_h = 0.095
        ax.add_patch(
            Rectangle(
                (x, y + h - hdr_h),
                w,
                hdr_h,
                facecolor="#262626",
                edgecolor="#222222",
                linewidth=1.3,
            )
        )
        ax.text(
            x + w / 2,
            y + h - hdr_h / 2,
            name,
            ha="center",
            va="center",
            fontsize=9.6,
            fontweight="bold",
            color="#ffffff",
        )

        row_h = (h - hdr_h - 0.075) / len(columns)
        top_row_y = y + h - hdr_h - row_h / 2
        for idx, (key_tag, col_name, col_type, desc) in enumerate(columns):
            ry = top_row_y - idx * row_h
            if idx % 2 == 1:
                ax.add_patch(
                    Rectangle(
                        (x + 0.004, ry - row_h / 2),
                        w - 0.008,
                        row_h,
                        facecolor="#f5f5f5",
                        edgecolor="none",
                    )
                )
            if key_tag:
                ax.text(
                    x + 0.025,
                    ry,
                    key_tag,
                    ha="center",
                    va="center",
                    fontsize=6.9,
                    fontweight="bold",
                    color="#ffffff",
                    bbox={"boxstyle": "square,pad=0.18", "facecolor": "#444444", "edgecolor": "none"},
                )
            ax.text(
                x + 0.055,
                ry,
                col_name,
                ha="left",
                va="center",
                fontsize=8.1,
                fontweight="bold",
                family="monospace",
                color="#111111",
            )
            ax.text(
                x + 0.215,
                ry,
                col_type,
                ha="left",
                va="center",
                fontsize=7.3,
                family="monospace",
                color="#444444",
            )
            ax.text(
                x + w - 0.012,
                ry,
                desc,
                ha="right",
                va="center",
                fontsize=7.3,
                color="#333333",
            )

        ax.plot([x, x + w], [y + 0.068, y + 0.068], color="#bdbdbd", linewidth=0.8)
        ax.text(
            x + w / 2,
            y + 0.034,
            footer,
            ha="center",
            va="center",
            fontsize=7.2,
            style="italic",
            color="#444444",
        )

    draw_table_box(
        0.02,
        0.08,
        0.48,
        0.80,
        "TABEL: measurements",
        [
            ("PK", "city", "TEXT NOT NULL", "Nama kota (4 kota)"),
            ("PK", "timestamp", "TEXT NOT NULL", "Waktu ISO-8601 (WITA)"),
            ("", "temperature", "REAL", "Suhu 2 m (°C)"),
            ("", "humidity", "REAL", "Kelembaban relatif (%)"),
            ("", "precipitation", "REAL", "Curah hujan per jam (mm)"),
            ("", "wind_speed", "REAL", "Kecepatan angin (km/j)"),
            ("", "pm10", "REAL", "Partikulat PM10 (µg/m³)"),
            ("", "pm2_5", "REAL", "Partikulat PM2.5 (µg/m³)"),
        ],
        "Indeks: idx_measurements_timestamp (timestamp) | Upsert: INSERT OR REPLACE",
    )

    draw_table_box(
        0.54,
        0.08,
        0.44,
        0.80,
        "TABEL: ingestion_runs",
        [
            ("PK", "run_id", "INTEGER AI", "ID unik siklus akuisisi"),
            ("", "run_at", "TEXT NOT NULL", "Waktu eksekusi (UTC)"),
            ("", "cities_count", "INTEGER", "Jumlah kota diakuisisi"),
            ("", "rows_written", "INTEGER", "Total baris ditulis"),
            ("", "past_days", "INTEGER", "Rentang historis (hari)"),
            ("", "forecast_days", "INTEGER", "Rentang prakiraan (hari)"),
            ("", "min_timestamp", "TEXT", "Batas awal data"),
            ("", "max_timestamp", "TEXT", "Batas akhir data"),
            ("", "status", "TEXT NOT NULL", "Status (SUCCESS)"),
        ],
        "Mencatat jejak audit setiap pemanggilan acquire() ke basis data",
    )

    plt.tight_layout()
    fig.savefig(DOCS_DIR / "erd_diagram.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_dashboard() -> None:
    """Bangun grafik empat panel perbandingan cuaca, PM2.5, dan siklus diurnal."""
    daily = pd.read_csv(OUT_DIR / "daily_summary.csv")
    daily["dt"] = pd.to_datetime(daily["date"])
    hourly = pd.read_csv(OUT_DIR / "hourly_profile.csv")

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig = plt.figure(figsize=(12.6, 8.2), dpi=300, facecolor="#ffffff")
    fig.suptitle(
        "Perbandingan Cuaca, Kualitas Udara, dan Siklus Diurnal 4 Kota Sulawesi Utara\n"
        "(Periode 11 November hingga 17 Desember 2026)",
        fontsize=11.8,
        fontweight="bold",
        color="#111111",
        y=0.98,
    )
    gs = fig.add_gridspec(
        2, 2, hspace=0.38, wspace=0.22, left=0.065, right=0.975, top=0.88, bottom=0.08
    )

    # Panel A: Rata-rata suhu harian
    ax1 = fig.add_subplot(gs[0, 0])
    for city in CITY_ORDER:
        sub = daily[daily["city"] == city].sort_values("dt")
        ax1.plot(
            sub["dt"],
            sub["temperature"],
            marker=CITY_MARKERS[city],
            markevery=4,
            linewidth=1.7,
            markersize=4.5,
            color=CITY_PALETTE[city],
            label=city,
        )
    ax1.set_title("A. Rata-rata Suhu Udara Harian (°C)", fontsize=10.0, fontweight="bold", color="#111111")
    ax1.set_ylabel("Suhu (°C)", fontsize=8.8)
    ax1.set_ylim(20.0, 31.2)
    ax1.xaxis.set_major_locator(mdates.DayLocator(interval=7))
    ax1.xaxis.set_major_formatter(plt.FuncFormatter(_fmt_date_id))
    _style_axis(ax1)
    ax1.legend(loc="upper right", fontsize=7.8, ncol=2, frameon=True, facecolor="#ffffff", edgecolor="#cccccc")

    # Panel B: Curah hujan harian dengan garis ambang Hujan Sedang BMKG
    ax2 = fig.add_subplot(gs[0, 1])
    for city in CITY_ORDER:
        sub = daily[daily["city"] == city].sort_values("dt")
        ax2.plot(
            sub["dt"],
            sub["precipitation"],
            marker=CITY_MARKERS[city],
            markevery=4,
            linewidth=1.5,
            markersize=4.2,
            color=CITY_PALETTE[city],
            label=city,
            alpha=0.9,
        )
    ax2.axhline(20.0, color="#333333", linestyle="--", linewidth=1.2, label="Ambang Hujan Sedang BMKG (20 mm)")
    ax2.set_title("B. Akumulasi Curah Hujan Harian (mm/hari)", fontsize=10.0, fontweight="bold", color="#111111")
    ax2.set_ylabel("Curah Hujan (mm/hari)", fontsize=8.8)
    ax2.set_ylim(0, 41.0)
    ax2.xaxis.set_major_locator(mdates.DayLocator(interval=7))
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(_fmt_date_id))
    _style_axis(ax2)
    ax2.legend(loc="upper left", fontsize=7.4, ncol=2, frameon=True, facecolor="#ffffff", edgecolor="#cccccc")

    # Panel C: Rata-rata harian PM2.5 vs batas ISPU Baik
    ax3 = fig.add_subplot(gs[1, 0])
    for city in CITY_ORDER:
        sub = daily[(daily["city"] == city) & (daily["pm2_5"].notna())].sort_values("dt")
        ax3.plot(
            sub["dt"],
            sub["pm2_5"],
            marker=CITY_MARKERS[city],
            markevery=4,
            linewidth=1.7,
            markersize=4.5,
            color=CITY_PALETTE[city],
            label=city,
        )
    ax3.axhline(15.5, color="#8b1e1e", linestyle="--", linewidth=1.3, label="Batas ISPU Baik (15,5 µg/m³)")
    ax3.set_title("C. Konsentrasi Harian PM2.5 terhadap Baku Mutu ISPU", fontsize=10.0, fontweight="bold", color="#111111")
    ax3.set_ylabel("PM2.5 (µg/m³)", fontsize=8.8)
    ax3.set_ylim(0, 41.0)
    ax3.xaxis.set_major_locator(mdates.DayLocator(interval=7))
    ax3.xaxis.set_major_formatter(plt.FuncFormatter(_fmt_date_id))
    _style_axis(ax3)
    ax3.legend(loc="upper right", fontsize=7.5, ncol=2, frameon=True, facecolor="#ffffff", edgecolor="#cccccc")

    # Panel D: Siklus suhu diurnal per jam WITA
    ax4 = fig.add_subplot(gs[1, 1])
    for city in CITY_ORDER:
        sub = hourly[hourly["city"] == city].sort_values("hour")
        ax4.plot(
            sub["hour"],
            sub["temperature"],
            marker=CITY_MARKERS[city],
            markevery=3,
            linewidth=1.7,
            markersize=4.5,
            color=CITY_PALETTE[city],
            label=city,
        )
    ax4.set_title("D. Profil Suhu Diurnal Rata-rata per Jam (WITA)", fontsize=10.0, fontweight="bold", color="#111111")
    ax4.set_xlabel("Jam Lokal (WITA)", fontsize=8.8)
    ax4.set_ylabel("Suhu Rata-rata (°C)", fontsize=8.8)
    ax4.set_xticks([0, 3, 6, 9, 12, 15, 18, 21, 23])
    ax4.set_xticklabels([f"{h:02d}:00" for h in [0, 3, 6, 9, 12, 15, 18, 21, 23]])
    ax4.set_ylim(19.5, 33.5)
    _style_axis(ax4)
    ax4.legend(loc="upper right", fontsize=7.8, ncol=2, frameon=True, facecolor="#ffffff", edgecolor="#cccccc")

    fig.savefig(DOCS_DIR / "dashboard_viz.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_correlation_and_heat_index() -> None:
    """Bangun grafik matriks korelasi Pearson dan perbandingan suhu vs Heat Index."""
    corr = pd.read_csv(OUT_DIR / "correlation_matrix.csv", index_col=0)
    cities = pd.read_csv(OUT_DIR / "city_summary.csv")

    labels = {
        "temperature": "Suhu",
        "humidity": "Kelembaban",
        "precipitation": "Hujan",
        "wind_speed": "Angin",
        "pm10": "PM10",
        "pm2_5": "PM2.5",
    }
    disp = [labels.get(c, c) for c in corr.columns]

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.4, 4.9), dpi=300, facecolor="#ffffff", gridspec_kw={"width_ratios": [1.15, 1.0]}
    )

    # Panel A: Heatmap korelasi Pearson
    mat = corr.values.astype(float)
    im = ax1.imshow(mat, cmap="RdBu_r", vmin=-1.0, vmax=1.0, aspect="auto")
    ax1.set_xticks(range(len(disp)))
    ax1.set_yticks(range(len(disp)))
    ax1.set_xticklabels(disp, fontsize=8.8, rotation=20, ha="right")
    ax1.set_yticklabels(disp, fontsize=8.8)
    ax1.set_title("A. Matriks Korelasi Pearson (N = 3.552 Jam)", fontsize=10.2, fontweight="bold", color="#111111", pad=10)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            txt_color = "#ffffff" if abs(val) >= 0.55 else "#111111"
            ax1.text(
                j,
                i,
                f"{val:.3f}".replace(".", ","),
                ha="center",
                va="center",
                fontsize=7.6,
                fontweight="bold" if abs(val) >= 0.45 and i != j else "normal",
                color=txt_color,
            )

    cbar = fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=8.0)
    cbar.set_label("Koefisien Korelasi (r)", fontsize=8.4)

    # Panel B: Suhu Udara Aktual vs Heat Index NOAA per Kota
    x = np.arange(len(cities))
    width = 0.34
    bars1 = ax2.bar(
        x - width / 2,
        cities["temp_mean"],
        width=width,
        color="#4a5568",
        label="Suhu Aktual (°C)",
        edgecolor="#222222",
        linewidth=0.7,
    )
    bars2 = ax2.bar(
        x + width / 2,
        cities["heat_index_mean"],
        width=width,
        color="#b5651d",
        label="Heat Index NOAA (°C)",
        edgecolor="#222222",
        linewidth=0.7,
    )

    for bar in list(bars1) + list(bars2):
        h = bar.get_height()
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.45,
            f"{h:.2f}".replace(".", ","),
            ha="center",
            va="bottom",
            fontsize=8.0,
            color="#111111",
        )

    ax2.set_xticks(x)
    ax2.set_xticklabels(cities["city"], fontsize=9.0)
    ax2.set_ylabel("Temperatur (°C)", fontsize=8.8)
    ax2.set_ylim(0, 38.5)
    ax2.set_title("B. Perbandingan Suhu Aktual dan Heat Index", fontsize=10.2, fontweight="bold", color="#111111", pad=10)
    _style_axis(ax2)
    ax2.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="#ffffff", edgecolor="#cccccc")

    plt.tight_layout()
    fig.savefig(DOCS_DIR / "correlation_heatmap.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    generate_architecture()
    generate_schema()
    generate_dashboard()
    generate_correlation_and_heat_index()
    print("Seluruh diagram dan grafik di docs/ berhasil diperbarui.")
