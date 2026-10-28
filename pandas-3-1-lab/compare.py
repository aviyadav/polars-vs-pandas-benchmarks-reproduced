from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent

DATASETS = {
    "mixed": {
        "title": "Mixed dataset",
        "file": Path("data/benchmark.csv"),
        "scripts": {
            "pandas": "benchmark.py",
            "polars": "benchmark_polars.py",
            "pyarrow": "benchmark_pyarrow.py",
            "duckdb": "benchmark_duckdb.py",
            "datafusion": "benchmark_datafusion.py",
        },
    },
    "numeric": {
        "title": "Numeric dataset",
        "file": Path("data/numeric.csv"),
        "scripts": {
            "pandas": "benchmark_numeric.py",
            "polars": "benchmark_numeric_polars.py",
            "pyarrow": "benchmark_numeric_pyarrow.py",
            "duckdb": "benchmark_numeric_duckdb.py",
            "datafusion": "benchmark_numeric_datafusion.py",
        },
    },
}

BASELINE = "pandas"


@dataclass
class Result:
    library: str
    runs: int
    rows: int
    median_duration: float
    median_throughput: float
    median_peak_ram_mb: float
    best_duration: float
    worst_duration: float
    error: str | None = None


def run_once(script: Path, path: Path, max_threads: int | None) -> dict:
    """Run a single benchmark worker and return its JSON result."""

    command = [
        sys.executable,
        str(script),
        "--worker",
        "--file",
        str(path),
    ]

    if max_threads is not None:
        command.extend(["--threads", str(max_threads)])

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )

    if completed.returncode != 0:
        message = completed.stderr.strip().splitlines()
        detail = message[-1] if message else "unknown error"
        raise RuntimeError(detail)

    return json.loads(completed.stdout.strip().splitlines()[-1])


def benchmark_library(
    library: str,
    script: Path,
    path: Path,
    runs: int,
    max_threads: int | None,
) -> Result:
    durations = []
    throughputs = []
    peak_rams = []
    rows = 0

    try:
        for _ in range(runs):
            result = run_once(script, path, max_threads)

            durations.append(result["duration"])
            throughputs.append(result["rows_per_second"])
            peak_rams.append(result["peak_ram_mb"])
            rows = result["rows"]
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        return Result(
            library=library,
            runs=0,
            rows=0,
            median_duration=0.0,
            median_throughput=0.0,
            median_peak_ram_mb=0.0,
            best_duration=0.0,
            worst_duration=0.0,
            error=str(error),
        )

    return Result(
        library=library,
        runs=runs,
        rows=rows,
        median_duration=statistics.median(durations),
        median_throughput=statistics.median(throughputs),
        median_peak_ram_mb=statistics.median(peak_rams),
        best_duration=min(durations),
        worst_duration=max(durations),
    )


def benchmark_dataset(
    name: str,
    config: dict,
    runs: int,
    max_threads: int | None,
    only: list[str] | None,
) -> list[Result]:
    path = ROOT / config["file"]

    if not path.exists():
        raise FileNotFoundError(path)

    results = []

    for library, script_name in config["scripts"].items():
        if only is not None and library not in only:
            continue

        script = ROOT / script_name

        print(
            f"  {library:<12} {script_name} ...",
            end="",
            flush=True,
        )

        result = benchmark_library(
            library=library,
            script=script,
            path=path,
            runs=runs,
            max_threads=max_threads,
        )

        if result.error is None:
            print(f" {result.median_duration:.3f} s")
        else:
            print(f" failed: {result.error}")

        results.append(result)

    return results


def format_table(results: list[Result]) -> list[str]:
    baseline = next(
        (result for result in results if result.library == BASELINE),
        None,
    )

    headers = [
        "Library",
        "Median s",
        "M rows/s",
        "Peak RAM MB",
        "Best s",
        "Worst s",
        "vs pandas",
    ]

    rows = []

    for result in results:
        if result.error is not None:
            rows.append([result.library, "failed", "-", "-", "-", "-", "-"])
            continue

        if baseline is None or baseline.error is not None:
            speedup = "-"
        else:
            speedup = f"{baseline.median_duration / result.median_duration:.2f}x"

        rows.append(
            [
                result.library,
                f"{result.median_duration:.3f}",
                f"{result.median_throughput / 1_000_000:.2f}",
                f"{result.median_peak_ram_mb:,.0f}",
                f"{result.best_duration:.3f}",
                f"{result.worst_duration:.3f}",
                speedup,
            ]
        )

    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]

    def render(cells: list[str]) -> str:
        return "  ".join(
            cell.ljust(widths[index]) if index == 0 else cell.rjust(widths[index])
            for index, cell in enumerate(cells)
        )

    lines = [render(headers), "  ".join("-" * width for width in widths)]
    lines.extend(render(row) for row in rows)

    return lines


def format_markdown(results: list[Result]) -> list[str]:
    baseline = next(
        (result for result in results if result.library == BASELINE),
        None,
    )

    lines = [
        "| Library | Median s | M rows/s | Peak RAM MB | Best s | Worst s | vs pandas |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for result in results:
        if result.error is not None:
            lines.append(f"| {result.library} | failed | - | - | - | - | - |")
            continue

        if baseline is None or baseline.error is not None:
            speedup = "-"
        else:
            speedup = f"{baseline.median_duration / result.median_duration:.2f}x"

        lines.append(
            f"| {result.library} "
            f"| {result.median_duration:.3f} "
            f"| {result.median_throughput / 1_000_000:.2f} "
            f"| {result.median_peak_ram_mb:,.0f} "
            f"| {result.best_duration:.3f} "
            f"| {result.worst_duration:.3f} "
            f"| {speedup} |"
        )

    return lines


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run every CSV benchmark and compare the libraries.",
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--dataset",
        choices=sorted(DATASETS),
        action="append",
        default=None,
        help="Only run the given dataset (repeatable).",
    )

    parser.add_argument(
        "--only",
        action="append",
        default=None,
        help="Only run the given library (repeatable).",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write the comparison as a Markdown report.",
    )

    args = parser.parse_args()

    dataset_names = args.dataset or list(DATASETS)

    print("=" * 72)
    print("CSV read benchmark comparison")
    print("=" * 72)
    print(f"Python      : {platform.python_version()}")
    print(f"Runs        : {args.runs}")
    print(f"Max threads : {args.threads if args.threads is not None else 'library default'}")
    print()

    report = [
        "# CSV read benchmark comparison",
        "",
        f"- Python: {platform.python_version()}",
        f"- Runs per library: {args.runs} (median reported)",
        f"- Max threads: {args.threads if args.threads is not None else 'library default'}",
        "",
    ]

    for name in dataset_names:
        config = DATASETS[name]
        path = ROOT / config["file"]

        print(f"{config['title']} ({config['file']})")
        print(f"  size: {path.stat().st_size / 1024**2:,.1f} MB")
        print()

        results = benchmark_dataset(
            name=name,
            config=config,
            runs=args.runs,
            max_threads=args.threads,
            only=args.only,
        )

        print()

        for line in format_table(results):
            print(line)

        fastest = min(
            (result for result in results if result.error is None),
            key=lambda result: result.median_duration,
            default=None,
        )

        if fastest is not None:
            print()
            print(
                f"Fastest: {fastest.library} "
                f"({fastest.median_duration:.3f} s, "
                f"{fastest.median_throughput / 1_000_000:.2f} M rows/s)"
            )

        print()

        report.append(f"## {config['title']}")
        report.append("")
        report.append(f"File: `{config['file']}` ({path.stat().st_size / 1024**2:,.1f} MB)")
        report.append("")
        report.extend(format_markdown(results))
        report.append("")

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text("\n".join(report) + "\n", encoding="utf-8")
        print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
