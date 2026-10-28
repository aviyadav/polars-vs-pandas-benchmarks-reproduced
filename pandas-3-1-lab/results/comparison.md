# CSV read benchmark comparison

- Python: 3.15.2
- Runs per library: 3 (median reported)
- Max threads: library default

## Mixed dataset

File: `data/benchmark.csv` (1,105.0 MB)

| Library | Median s | M rows/s | Peak RAM MB | Best s | Worst s | vs pandas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pandas | 2.705 | 7.39 | 1,946 | 2.627 | 3.533 | 1.00x |
| polars | 1.134 | 17.64 | 2,542 | 1.128 | 1.266 | 2.39x |
| pyarrow | 0.458 | 43.70 | 3,537 | 0.442 | 0.583 | 5.91x |
| duckdb | 0.673 | 29.70 | 1,978 | 0.656 | 0.798 | 4.02x |
| datafusion | 0.439 | 45.53 | 1,555 | 0.431 | 0.645 | 6.16x |

## Numeric dataset

File: `data/numeric.csv` (2,055.3 MB)

| Library | Median s | M rows/s | Peak RAM MB | Best s | Worst s | vs pandas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pandas | 0.641 | 31.20 | 4,310 | 0.610 | 1.349 | 1.00x |
| polars | 0.513 | 39.02 | 2,553 | 0.504 | 0.531 | 1.25x |
| pyarrow | 0.699 | 28.61 | 4,712 | 0.609 | 1.151 | 0.92x |
| duckdb | 0.707 | 28.30 | 2,270 | 0.701 | 0.724 | 0.91x |
| datafusion | 0.527 | 37.93 | 1,341 | 0.526 | 0.693 | 1.22x |

