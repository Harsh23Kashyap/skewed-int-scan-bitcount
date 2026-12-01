# Substance

## What an expert learns

On 5 months of 2022 NYC Yellow Taxi data, a patched INT layout at the p99 width reads about 9% fewer bits per value than DFE in a 4-bit-stratum scan count (R 0.913, interval 0.903 to 0.923), and the gain grows with how far DFE's stop length exceeds the patch width (rho -0.90 to -0.94 across 25 cells, 5 of 5 months).

## Strongest objection

The result is a bit count, not a timed scan, and it rests on one edge case: with the stop length for a constant of 0 defined as len(u) - 1 instead of len(u), R moves to 0.991, a tie. Real exception handling in a patched layout also costs more than the flat (INT width + 6) bits per exception charged here, so the time gap could shrink or vanish.

## Auditor verdict

Accept. All 8 claims in claims.json trace to saved result files and match them after rounding; the primary result was recomputed by an independent validator (16 of 16 checks, 7 of 7 planted corruptions rejected) and a clean rerun matched with 0 differences. The study is thin on scope (counts, not timed scans; one edge case decides support versus tie), and the site and email state both limits, so it is accepted as a counted scan-model result, not a speed result. Auditor, 2026-12-01.
