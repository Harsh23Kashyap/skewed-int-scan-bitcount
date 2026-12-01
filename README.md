# Patched INT against DFE: a bit count study on skewed integer columns

A separately implemented local validation and extension of Martin Prammer and Jignesh M. Patel, "Rethinking the Encoding of Integers for Scans on Skewed Data" (SIGMOD, Proc. ACM Manag. Data 1(4), Article 257, 2023, DOI https://doi.org/10.1145/3626751). No author code was released; all code here was written from the paper's text.

## Question

Does a patched INT layout at the p99 width read fewer bits per value than the paper's DFE encoding in a scan that stops at 4-bit strata?

## Finding

- On 5 months of 2022 NYC Yellow Taxi data (February to June), the geometric mean ratio of patched INT bits to DFE bits was 0.913, 95% interval 0.903 to 0.923 (C1). By the protocol rule written before the run, the hypothesis is supported.
- The ratio was below 1 in 5 of 5 months: 0.922, 0.899, 0.913, 0.915, 0.916 (C2).
- Mechanism: across the 25 cells in each month, the correlation between DFE's stop length minus the patch width and the log ratio was negative in 5 of 5 months, from -0.90 to -0.94 (C3).
- Control: DFE read fewer bits per value than full-width INT in 124 of 125 cells, the direction the paper reports (C4).
- At 8-bit strata the ratio was 0.961 (interval 0.947 to 0.976), above the 0.95 target, so that result is inconclusive (C5).

## What was reproduced, extended and measured

- Reproduced (January 2022 dev slice): INT and DFE bit widths from the paper's Table 3 maxima, 7 of 7 rows each; DFE reversibility and order preservation, 0 failures; DFE below INT at the median in 5 of 5 columns. The Taxi.Tip p99 target was partly outside tolerance (1,262 cents against about 1,493; DFE p99 width 14 against the paper's 15). See BASELINE_FIDELITY.md.
- Extended: the patched INT layout and the segment-stopping scan count in PROTOCOL.md, sealed before the run (results/freeze.json).
- Checked: an independent validator passed 16 of 16 checks and rejected 7 of 7 planted corruptions; a clean rerun matched the first outputs with 0 differences (C7).
- Not measured: wall-clock scan time (C8). EDFE was not implemented.

## Application

`website/` is a static page. Pick a month, column, constant and stratum width (250 saved cases from the validated month files), see the bit-plane strip and its evidence, pin and compare cases, and export a case as JSON with provenance.

## How to run

```
cd environment && uv sync && cd ..
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python validate/validate_eval.py results/eval "$(mktemp -d)/validation.json"   # needs the 5 Parquet files
environment/.venv/bin/python scripts/control_count.py .   # rewrites results/control-count.json with the same counts
environment/.venv/bin/python scripts/run_eval.py        # full run into results/eval/; refuses if that folder exists
environment/.venv/bin/python scripts/rerun_clean.py     # clean rerun; rewrites results/rerun/ and results/rerun.json
cd website && npm ci && npm run build && npm run check && npm run preview
```

Data files go in `../../cache/datasets/nyc-tlc-yellow-2022/`; sha256 for each month is in results/eval/progress.jsonl.

## Evidence labels

Claims in CLAIMS.md and claims.json carry one label each: separately implemented local validation (C1 to C6), clean rerun (C7), unrun (C8).

## Limits

- These are bit counts in a scan model, not timed scans.
- The result depends on one edge case: if the stop length for a constant of 0 is one bit shorter, the ratio becomes 0.991, a tie (C6).
- Each exception is charged a flat INT width plus 6 bits; real exception handling costs more, so a timed gap could shrink.
- One dataset (NYC Yellow Taxi 2022), 5 columns, 5 months.

## Licenses and credits

Our code is MIT (LICENSE). Data and paper terms are in DATA_AND_LICENSES.md; tools and credits in THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap with AI assistance. Not affiliated with or endorsed by the paper's authors or Carnegie Mellon University.
