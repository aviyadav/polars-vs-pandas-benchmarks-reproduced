from __future__ import annotations

import sys
from pathlib import Path

from benchmark_common import run_cli

NAME = "datafusion"
DEFAULT_FILE = Path("data/numeric.csv")


def version() -> str:
    import datafusion

    return datafusion.__version__


def read(path: Path, max_threads: int | None) -> int:
    import datafusion

    config = datafusion.SessionConfig()

    if max_threads is not None:
        config = config.with_target_partitions(max_threads)

    ctx = datafusion.SessionContext(config)
    batches = ctx.read_csv(path).collect()

    return sum(batch.num_rows for batch in batches)


if __name__ == "__main__":
    run_cli(
        engine=sys.modules[__name__],
        title="datafusion numeric read_csv benchmark",
        default_file=DEFAULT_FILE,
    )
