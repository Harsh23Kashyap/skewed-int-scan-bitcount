# Findings

Paper: Prammer and Patel, "Rethinking the Encoding of Integers for Scans on Skewed Data" (SIGMOD, DOI 10.1145/3626751). No author code was released, so everything here is a separately implemented local validation. All results are bit counts in a scan model, not timed scans.

## Primary result

Question: on skewed columns, does a patched INT layout (in-band width set to the month's p99 value, larger values stored as exceptions) read fewer bits per value than DFE in a bit-sliced scan for "d > c"?

At stratum width s = 4, over 5 evaluation months (February to June 2022 NYC Yellow Taxi), 5 columns (Dist, Fare, Tip, Tolls, Total) and 5 constants per column (quantiles 0.25, 0.5, 0.75, 0.9, 0.95):

- Geometric mean ratio R (PATCH bits over DFE bits) = 0.913, 95% t interval 0.903 to 0.923. The protocol's precision floor was a half-width of 0.0488 in log R; the observed half-width was 0.0114.
- Per-month R: 0.922, 0.899, 0.913, 0.915, 0.916. All 5 of 5 months fall below 1.
- Verdict by the sealed rule (mean at most 0.95, interval below 1): supported.
- Mechanism check: in 5 of 5 months, the Spearman correlation across the 25 cells between (DFE stop length lt(c) minus patch width) and log(PATCH / DFE) is negative, from -0.90 to -0.94. Patching wins most where DFE's stop length is longest, that is, for constants above the median.

## Control

DFE against full-width INT, the paper's own comparison: DFE reads fewer bits per value than INT in 124 of 125 cells at s = 4. The one exception is Total at quantile 0.95 in February. This agrees with the direction the paper reports (Sections 3.4 and 4.2); the paper reports wall-clock speedups, which were not measured here.

## Secondary result

At s = 8 (ByteSlice strata), geometric mean R = 0.961, 95% interval 0.947 to 0.976. The interval is below 1 but the mean is above the 0.95 target, so the protocol calls this inconclusive. The mechanism correlation is negative in 5 of 5 months (-0.63 to -0.81).

## What failed or did not match

- Baseline R2 was partly outside tolerance. On the January development month, the Taxi.Tip p99 was 1,262 cents against the paper's figure of about 1,493 (15.5% below, tolerance 15%). The DFE width for that value came out at 14 bits against the paper's 15. The capacity rule from Section 3.2 gives 14 and reproduces 7 of 7 Table 3 rows, so the paper's 15 follows a rule not found in the text read here. The primary endpoint does not use this width.
- The primary depends on one edge case. For a constant of 0 (Tolls has c = 0 at 4 of 5 quantiles), the producer uses lt(0) = len(u). With lt(0) = len(u) - 1, the primary R would be 0.991, a tie. The validator records len(u) as the needed value, because 4 bits cannot tell 0 from 1, but a reader who defines the stop differently would not see the effect.

## Checks on the result

- An independent validator (no producer import) recomputed every count from the 5 Parquet files: 16 of 16 checks pass, and 7 of 7 planted corruptions were rejected. It reproduces R = 0.913 and the same interval.
- A clean rerun with the locked environment matched the original outputs in 6 of 6 files with 0 differences.

## Limits

- Counts in a scan model with 64-value segments, not timed scans. Real exception handling costs more than the simple (INT width + 6) bits per exception used here.
- DFE only; EDFE was not implemented.
- One dataset: NYC Yellow Taxi 2022, February to June, 5 columns. The FEC and smart-meter columns from the paper were not used.
- Novelty was not searched. The same group's 2015 padded-encoding paper (reference [21]) is the closest prior work met.

## Unrun

- Wall-clock speedups (paper Figures 5 to 10): out of scope.
- Table 4 zstd compression ratios: not part of this protocol.
- Validator on the rerun outputs: `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python -B <pkg>/validate/validate_eval.py <pkg>/results/rerun <pkg>/results/rerun-validation.json` (not needed for the result, since the rerun matched field for field).
- Per-column R tables at s = 8: the data is in results/eval/month-2022-0N.json but no table was written.
