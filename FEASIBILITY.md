# Feasibility

Checked 2026-12-01 on an Apple silicon laptop (macOS 26, CPU only).

- Tools: uv 0.11.31 (Homebrew), CPython 3.13.14 selected by uv, numpy 2.3.5, pyarrow 22.0.0, pytest 8.4.2. Lockfile: `environment/uv.lock` (9 packages resolved).
- Install commands used: `cd environment && uv lock && uv sync`.
- Input: `yellow_tripdata_2022-01.parquet`, 38,139,949 bytes, sha256 797d6f008e67c3e3371b7f957ab97dbc2b38a9fb0ac083cb5eae4b0297b32372, from https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2022-01.parquet (the download link on https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), stored in the shared cache `cache/datasets/nyc-tlc-yellow-2022/`, outside the package. The evaluation months (February to June 2022) are not downloaded yet; the runner fetches them and records each sha256 in its progress log.
- Data terms: the TLC page was not re-read for license text at this stage (quick depth); the paper used the same public files. To be confirmed before any public release.
- Preflight: 11 of 11 unit tests pass (`environment/.venv/bin/python -m pytest -q tests`). The baseline script ran in one call through `prt heavy` and returned 0.
- Cost estimate for the extension: 5 months of about 3 million rows each, 5 columns, 20 scan cells per column; one month of the same work in the baseline took under a minute of wall time (observed, not timed precisely). Download about 5 x 45 MB. Well under the 30-minute limit.
