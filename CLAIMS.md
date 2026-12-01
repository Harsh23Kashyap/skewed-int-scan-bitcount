# Claims

Every sentence and number intended for the site or the email, with its evidence. Paper: Prammer and Patel, SIGMOD, DOI 10.1145/3626751.

## C1

On 5 months of 2022 NYC Yellow Taxi data, a patched INT layout at the p99 width read fewer bits per value than DFE in a 4-bit-stratum scan count: geometric mean ratio 0.913, 95% interval 0.903 to 0.923.

- Label: separately implemented local validation
- Evidence: results/eval/summary.json#/s4/geomean_R, results/eval/summary.json#/s4/ci95_R, results/eval-validation.json#/recomputed/primary_endpoint
- Display values: 5, 2022, 99, 4, 0.913, 95%, 0.903, 0.923

## C2

The ratio was below 1 in 5 of 5 months: 0.922, 0.899, 0.913, 0.915 and 0.916.

- Label: separately implemented local validation
- Evidence: results/eval-validation.json#/recomputed/per_month_R_s4
- Display values: 1, 5, 0.922, 0.899, 0.913, 0.915, 0.916

## C3

Across the 25 cells in each month, the correlation between DFE's stop length minus the patch width and the log ratio was negative in 5 of 5 months, from -0.90 to -0.94.

- Label: separately implemented local validation
- Evidence: results/eval/summary.json#/s4/mechanism_rho
- Display values: 25, 5, -0.90, -0.94

## C4

As a control, DFE read fewer bits per value than full-width INT in 124 of 125 cells, the direction the paper reports.

- Label: separately implemented local validation
- Evidence: results/control-count.json#/dfe_below_int, results/control-count.json#/cells
- Display values: 124, 125

## C5

At 8-bit strata the ratio was 0.961 (interval 0.947 to 0.976), above the 0.95 target, so that result is inconclusive.

- Label: separately implemented local validation
- Evidence: results/eval/summary.json#/s8/geomean_R, results/eval/summary.json#/s8/ci95_R, results/eval/summary.json#/s8/verdict
- Display values: 8, 0.961, 0.947, 0.976, 0.95

## C6

The result depends on one edge case: if the stop length for a constant of 0 is one bit shorter, the ratio becomes 0.991, a tie.

- Label: separately implemented local validation
- Evidence: results/eval-validation.json#/definition_notes/0
- Display values: 0, 0.991

## C7

An independent validator passed 16 of 16 checks and rejected 7 of 7 planted corruptions; a clean rerun matched the original outputs with 0 differences.

- Label: clean rerun
- Evidence: results/eval-validation.json#/checks, results/eval-validation.json#/corruption_tests, results/rerun.json#/matched, results/rerun.json#/differences
- Display values: 16, 7, 0

## C8

These are bit counts in a scan model, not timed scans; wall-clock speedups were not measured.

- Label: unrun
- Evidence: PROTOCOL.md, results/eval/summary.json
- Display values: none
