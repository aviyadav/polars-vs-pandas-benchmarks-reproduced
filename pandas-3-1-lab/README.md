# pandas 3.1 CSV read benchmark lab

Compares CSV reading performance across **pandas**, **polars**, **pyarrow**, **duckdb**
and **datafusion** on two 20-million-row datasets: one mixed (strings + timestamps)
and one purely numeric.

Every benchmark measures the same thing: **time to fully materialize the CSV into an
in-memory table**, plus peak process RAM. Each run happens in a fresh subprocess so
that caches, allocator state and peak-RSS accounting do not leak between iterations.

## Requirements

- Python 3.15+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

Pinned versions used for the results below:

| Package | Version |
| --- | --- |
| Python | 3.15.2 |
| pandas | 3.1.0 |
| polars | 2.1.0 |
| pyarrow | 26.0.0 |
| duckdb | 2.0.0 |
| datafusion | 55.0.0 |

## Setup

```sh
uv sync
```

## Datasets

Both files are generated locally and are **not** checked in (3.1 GB total).

```sh
# Mixed dataset: id, quantity, price, discount, category, region, timestamp
uv run python generate_csv.py --rows 20_000_000 --output data/benchmark.csv

# Numeric dataset: id, value_a, value_b, value_c, quantity, score, ratio
uv run python generate_numeric_csv.py --rows 20_000_000 --output data/numeric.csv
```

| Dataset | File | Rows | Size | Columns |
| --- | --- | ---: | ---: | --- |
| Mixed | `data/benchmark.csv` | 20,000,000 | 1,105.0 MB | 3 int/float, 2 strings, 1 timestamp |
| Numeric | `data/numeric.csv` | 20,000,000 | 2,055.3 MB | 7 numeric |

The mixed dataset is the harder case: it forces string decoding and timestamp parsing.
The numeric dataset is dominated by float parsing.

## Benchmark scripts

Each library has one script per dataset. All of them share the same CLI, the same
output format and the same measurement methodology.

| Library | Mixed dataset | Numeric dataset |
| --- | --- | --- |
| pandas | `benchmark.py` | `benchmark_numeric.py` |
| polars | `benchmark_polars.py` | `benchmark_numeric_polars.py` |
| pyarrow | `benchmark_pyarrow.py` | `benchmark_numeric_pyarrow.py` |
| duckdb | `benchmark_duckdb.py` | `benchmark_numeric_duckdb.py` |
| datafusion | `benchmark_datafusion.py` | `benchmark_numeric_datafusion.py` |

The four non-pandas pairs are thin wrappers around `benchmark_common.py`, which holds
the shared runner: subprocess isolation, JSON worker output, median/best/worst
reporting and peak-RAM measurement.

### What each script actually calls

| Library | Read call | Thread control |
| --- | --- | --- |
| pandas | `pd.read_csv(path, engine="c", parse_dates=["timestamp"])` | `mode.max_threads` option context |
| polars | `pl.read_csv(path, try_parse_dates=True)` | `POLARS_MAX_THREADS` (set before import) |
| pyarrow | `pyarrow.csv.read_csv(path)` | `pa.set_cpu_count` / `pa.set_io_thread_count` |
| duckdb | `con.read_csv(path).to_arrow_table()` | `threads` connection config |
| datafusion | `ctx.read_csv(path).collect()` | `SessionConfig.with_target_partitions` |

Notes on the choices:

- pandas parses `timestamp` explicitly, matching the mixed dataset's intent.
- polars uses `try_parse_dates=True` so the timestamp column becomes a real datetime,
  keeping the work comparable to pandas.
- duckdb materializes through Arrow (`to_arrow_table()`), because a bare relation is
  lazy and would not measure parsing at all.
- datafusion collects all record batches and sums their row counts, so the full file
  is read.

### Options

```sh
uv run python benchmark_polars.py --file data/benchmark.csv --runs 5 --threads 4
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--file` | dataset-specific | CSV file to read |
| `--runs` | `5` | Number of isolated runs; medians are reported |
| `--threads` | library default | Thread/partition count for the library |
| `--worker` | off | Internal: run exactly one iteration and print JSON |

## Running the full comparison

`compare.py` runs every library on every dataset and publishes a table per dataset.

```sh
# Both datasets, 3 runs each, printed to the terminal
uv run python compare.py

# Pin the thread count and write a Markdown report
uv run python compare.py --runs 5 --threads 4 --output results/comparison.md

# Restrict to one dataset and/or a subset of libraries
uv run python compare.py --dataset numeric --only polars --only duckdb
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--runs` | `3` | Runs per library (median reported) |
| `--threads` | library default | Thread/partition count passed to every library |
| `--dataset` | both | `mixed` or `numeric`; repeatable |
| `--output` | none | Write the comparison as a Markdown report |
| `--only` | all | Library to include; repeatable |

A failing library is reported as a `failed` row instead of aborting the whole run.

## Results

Measured on a 16-core Linux machine, Python 3.15.2, 3 runs per library, library-default
thread counts. `vs pandas` is `pandas median / library median`, so higher is better.
Full report: [`results/comparison.md`](results/comparison.md).

### Mixed dataset — `data/benchmark.csv` (1,105.0 MB, 20M rows)

| Library | Median s | M rows/s | Peak RAM MB | Best s | Worst s | vs pandas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pandas | 2.705 | 7.39 | 1,946 | 2.627 | 3.533 | 1.00x |
| polars | 1.134 | 17.64 | 2,542 | 1.128 | 1.266 | 2.39x |
| pyarrow | 0.458 | 43.70 | 3,537 | 0.442 | 0.583 | 5.91x |
| duckdb | 0.673 | 29.70 | 1,978 | 0.656 | 0.798 | 4.02x |
| datafusion | **0.439** | **45.53** | 1,555 | 0.431 | 0.645 | **6.16x** |

Fastest: **datafusion** (0.439 s, 45.53 M rows/s).

### Numeric dataset — `data/numeric.csv` (2,055.3 MB, 20M rows)

| Library | Median s | M rows/s | Peak RAM MB | Best s | Worst s | vs pandas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pandas | 0.641 | 31.20 | 4,310 | 0.610 | 1.349 | 1.00x |
| polars | **0.513** | **39.02** | 2,553 | 0.504 | 0.531 | **1.25x** |
| pyarrow | 0.699 | 28.61 | 4,712 | 0.609 | 1.151 | 0.92x |
| duckdb | 0.707 | 28.30 | 2,270 | 0.701 | 0.724 | 0.91x |
| datafusion | 0.527 | 37.93 | 1,341 | 0.526 | 0.693 | 1.22x |

Fastest: **polars** (0.513 s, 39.02 M rows/s).

### Takeaways

- On the mixed dataset (strings + timestamps) the Arrow-based engines win by a wide
  margin: datafusion is 6.2x and pyarrow 5.9x faster than pandas, with duckdb at 4.0x.
- On the numeric dataset the gap nearly disappears. pandas 3.1's CSV engine is already
  competitive at float parsing, and polars leads by only 1.25x.
- Peak RAM does not track speed. pyarrow is fast but uses the most memory on both
  datasets (3.5 GB / 4.7 GB), while datafusion is both fast and the most frugal
  (1.6 GB / 1.3 GB).
- pandas and pyarrow hold the full file in memory as Arrow/NumPy buffers; duckdb and
  datafusion stream through their own execution engines, which is why their peak RSS
  stays lower.

## Caveats

- Results are single-machine and I/O-cache dependent. Run with `--runs 5` or more and
  compare medians, not single runs.
- Each library is measured with its own default settings unless `--threads` is passed,
  so this compares "out of the box" behavior rather than a tuned configuration.
- The scripts measure **read + materialize only**. No filtering, aggregation or
  conversion to pandas is included, so lazy engines are not penalized for work they
  would normally defer.
- Peak RAM is `ru_maxrss` of the worker process, which includes interpreter and
  library import overhead (~100-200 MB).

## Project layout

```
benchmark.py                     pandas, mixed dataset
benchmark_numeric.py             pandas, numeric dataset
benchmark_polars.py              polars, mixed dataset
benchmark_numeric_polars.py      polars, numeric dataset
benchmark_pyarrow.py             pyarrow, mixed dataset
benchmark_numeric_pyarrow.py     pyarrow, numeric dataset
benchmark_duckdb.py              duckdb, mixed dataset
benchmark_numeric_duckdb.py      duckdb, numeric dataset
benchmark_datafusion.py          datafusion, mixed dataset
benchmark_numeric_datafusion.py  datafusion, numeric dataset
benchmark_common.py              shared runner for the non-pandas scripts
compare.py                       runs everything, publishes the comparison
generate_csv.py                  mixed dataset generator
generate_numeric_csv.py          numeric dataset generator
results/comparison.md            latest published comparison
```
