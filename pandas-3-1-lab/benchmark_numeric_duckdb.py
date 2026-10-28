from __future__ import annotations

import sys
from pathlib import Path

from benchmark_common import run_cli

NAME = "duckdb"
DEFAULT_FILE = Path("data/numeric.csv")


def version() -> str:
    import duckdb

    return duckdb.__version__


def read(path: Path, max_threads: int | None) -> int:
    import duckdb

    config: dict[str, str | bool | int | float | list[str]] = {}

    if max_threads is not None:
        config = {"threads": max_threads}

    con = duckdb.connect(config=config)

    try:
        relation = con.read_csv(str(path))
        table = relation.to_arrow_table()
    finally:
        con.close()

    return table.num_rows


if __name__ == "__main__":
    run_cli(
        engine=sys.modules[__name__],
        title="duckdb numeric read_csv benchmark",
        default_file=DEFAULT_FILE,
    )
