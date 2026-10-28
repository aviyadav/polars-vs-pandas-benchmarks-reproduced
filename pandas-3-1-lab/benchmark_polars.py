from __future__ import annotations

import os
import sys
from pathlib import Path

from benchmark_common import run_cli

NAME = "polars"
DEFAULT_FILE = Path("data/benchmark.csv")


def version() -> str:
    import polars as pl

    return pl.__version__


def setup(max_threads: int | None) -> None:
    # Polars reads POLARS_MAX_THREADS when it is imported.
    if max_threads is not None:
        os.environ["POLARS_MAX_THREADS"] = str(max_threads)


def read(path: Path, max_threads: int | None) -> int:
    import polars as pl

    df = pl.read_csv(
        path,
        try_parse_dates=True,
    )

    return df.height


if __name__ == "__main__":
    run_cli(
        engine=sys.modules[__name__],
        title="polars read_csv benchmark",
        default_file=DEFAULT_FILE,
    )
