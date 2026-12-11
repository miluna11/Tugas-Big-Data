"""Titik masuk terpadu untuk menjalankan seluruh tahapan pipeline Big Data.

Jalankan dengan:
    python -m src.main
    python -m src.main --skip-acquire
"""

from __future__ import annotations

import argparse

from src.analysis import analyze
from src.common import config
from src.producer import acquire


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline akuisisi, prapemrosesan, dan analisis cuaca Sulut."
    )
    parser.add_argument(
        "--past-days",
        type=int,
        default=config.PAST_DAYS,
        help="Jumlah hari historis yang diambil dari API (bawaan: 30).",
    )
    parser.add_argument(
        "--forecast-days",
        type=int,
        default=config.FORECAST_DAYS,
        help="Jumlah hari prakiraan yang diambil dari API (bawaan: 7).",
    )
    parser.add_argument(
        "--skip-acquire",
        action="store_true",
        help="Lewati pengambilan API dan analisis langsung dari SQLite lokal.",
    )
    args = parser.parse_args()

    if not args.skip_acquire:
        acquire.acquire(past_days=args.past_days, forecast_days=args.forecast_days)
    analyze.run()


if __name__ == "__main__":
    main()
