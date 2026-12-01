# Protocol: forward encoding against a patched INT layout, scan bits on skewed Taxi columns

## Status at registration
UNRUN; locally frozen on 2026-12-01 by `prt seal` (results/freeze.json). Every result below this line is a plan. Label for future results: separately implemented local validation (no author code exists).

## Question
On real skewed integer columns, does Data Forward Encoding (Prammer and Patel, SIGMOD, DOI 10.1145/3626751) read fewer bits per value in a bit-sliced "d > c" scan than a plain patched layout that stores values at the p99 width and keeps the top 1% in an exception list?

## Hypothesis
Patched INT reads fewer bits per value than DFE, because DFE's scan stops at lt(c) = len(u) + u - 1 bits, which exceeds the p99 width for constants above the median, while the patch pays only for about 1% exceptions. Mechanism check: within each month, across the 25 (column, quantile) cells at s = 4, the Spearman correlation between lt(c) minus the patch width and log(PATCH / DFE) is negative.

## Data
NYC TLC Yellow Taxi trip records 2022, monthly Parquet files from https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_YYYY-MM.parquet. Columns trip_distance, fare_amount, tip_amount, tolls_amount, total_amount. Cleaning as in the paper's Section 4.1: drop missing and negative values, multiply by 100 and round to integers. File row order is kept. No replication.

## Evaluation cohort
- Rule fixed now: the 5 months February, March, April, May and June 2022, all rows that survive cleaning, all 5 columns. Unit of analysis: the month.
- Development slice used before the seal: January 2022 only (results/exposure-ledger.md). January is excluded from the evaluation.
- Why 5: the discriminating-power check on January (4 contiguous row blocks) gave a standard deviation of 0.0384 in log R; with a t interval, 5 months is the smallest count whose 95% half-width (2.776 x 0.0384 / sqrt 5 = 0.048) is at most log(1.05) = 0.0488. Month-level spread may be larger than block-level spread; if it is, the precision floor is missed and the result is reported as inconclusive, not extended.

## Methods
- INT: unsigned integers at the width of the month's column maximum.
- DFE: Algorithm 1 at the smallest width b with INT width <= b - ceil(log2 b) + 1 (reproduces 7 of 7 Table 3 rows).
- PATCH: in-band width w_p = bit length of the month's p99 value; values above 2^w_p - 1 are stored as the all-ones sentinel in band plus an exception entry costing (INT width + 6) bits, counted as read whenever its segment is scanned.
- Scan model: "d > c" over 64-value segments in row order; a value is decided at the first bit (from the most significant) where its code differs from the constant's code, capped at the layout's limit (INT width, lt(c) for DFE, w_p for PATCH); a segment reads ceil(max decided bits / s) strata of s bits. Bits per value = s x mean strata per full segment, plus exception bits per value for PATCH.
- Constants c: the month's column quantiles 0.25, 0.5, 0.75, 0.9 and 0.95 (lower method, so c is a real value).
- Code: src/fe.py, scripts/eval_month.py, scripts/run_eval.py; deterministic, no random seeds.

## Control
The DFE layout is the comparison. INT at full width (the paper's own control) is reported alongside. PATCH gets the same information as DFE: the month's values, used once at construction to set the width.

## Primary endpoint
Per month, R = geometric mean over the 5 columns of (sum of PATCH bits per value over the 5 constants) / (sum of DFE bits per value over the 5 constants), at s = 4. Summary: geometric mean of R over the 5 months with a 95% t interval on log R. Numerical target for "supported": geometric mean at most 0.95 with the interval below 1.

## Analysis plan
- Independent unit: month (5). Cells within a month are not independent and are averaged before the month statistic. Months share a year and may share seasonal structure; no clustering correction beyond the month.
- Minimum detectable effect: 5% in R (log 1.05) at the stated precision floor; sample size 5 months from the January block check.
- Discordant-pair floor: not applicable (deterministic counts, no paired binary outcomes); instead at least 4 of 5 months must show the same sign of log R for a supported or refuted call.
- Equivalence margin for a tie: 0.95 to 1.05.
- Decision: supported if the interval is below 1 and the geometric mean is at most 0.95; refuted if the interval is above 1 and the geometric mean is at least 1.05; tie if the interval lies inside 0.95 to 1.05; inconclusive otherwise, or if the half-width exceeds log(1.05).
- Mechanism check: holds if the Spearman correlation is negative in at least 4 of 5 months at s = 4.

## Secondary measures
- The same R at s = 8 (ByteSlice strata).
- DFE against INT per cell (the paper's ordering), and the number of exceptions per column and month.
- Per-column R, to show where each layout wins.

## Costs
CPU only, numpy and pyarrow. About 5 x 45 MB of downloads into the shared cache. Estimated under 10 minutes of wall time in total (estimate from the January baseline, not timed precisely).

## Rerun tolerance
The computation is deterministic. A clean rerun on the same files (same sha256) must reproduce every count exactly; any difference is a defect, not noise.

## Failure handling
A failed month stops the runner and keeps its receipt and log. A fix is written as AMENDMENT-<n>.md and run into a new results directory; the first results are never overwritten (the runner refuses to start if results/eval exists, or if any sealed file changed). A changed source file (different sha256 for a month at a later download) is recorded and the earlier hash is kept.

## Validation scope
- Counts in a model of bit-sliced segment stopping, not measured scan time. A layout that reads fewer bits can still be slower (exception handling, branch costs), and the paper's speedups are not tested.
- Only DFE, not EDFE. Only Yellow Taxi 2022, February to June; FEC and smart-meter columns are not used.
- The PATCH exception cost is a simple bit count; real patched layouts differ in how exceptions are found.

## Unrun
- The evaluation itself: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_eval.py`
- Wall-clock scan timings (Figures 5 to 10 of the paper): no author kernels.
- Table 4 zstd compression ratios: not part of this protocol.
- Novelty search of later work: not searched (quick depth).
