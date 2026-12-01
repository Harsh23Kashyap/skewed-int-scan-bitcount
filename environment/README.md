# Environment

Needs uv (0.11 or later) and network access for the data files.

```
cd environment
uv sync            # installs numpy 2.3.5, pyarrow 22.0.0, pytest 8.4.2 from uv.lock
cd ..
environment/.venv/bin/python -m pytest -q tests
```

Data: download `yellow_tripdata_2022-01.parquet` from https://d37ci6vzurychx.cloudfront.net/trip-data/ into `../../cache/datasets/nyc-tlc-yellow-2022/` and check sha256 797d6f008e67c3e3371b7f957ab97dbc2b38a9fb0ac083cb5eae4b0297b32372. The sealed runner `scripts/run_eval.py` downloads the February to June 2022 files itself.

Baseline: `environment/.venv/bin/python scripts/baseline_dev.py` (refuses to run if `results/baseline/baseline-dev.json` exists).
