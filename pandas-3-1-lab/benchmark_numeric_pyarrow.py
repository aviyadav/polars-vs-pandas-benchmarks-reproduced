from __future__ import annotations

import sys
from pathlib import Path

from benchmark_common import run_cli

NAME = "pyarrow"
DEFAULT_FILE = Path("data/numeric.csv")


def version() -> str:
    import pyarrow as pa

    return pa.__version__


def read(path: Path, max_threads: int | None) -> int:
    import pyarrow as pa
    import pyarrow.csv as pc

    if max_threads is not None:
        pa.set_cpu_count(max_threads)
        pa.set_io_thread_count(max_threads)

    table = pc.read_csv(path)

    return table.num_rows


if __name__ == "__main__":
    run_cli(
        engine=sys.modules[__name__],
        title="pyarrow numeric read_csv benchmark",
        default_file=DEFAULT_FILE,
    )
