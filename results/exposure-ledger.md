# Exposure ledger

Every look at data before the seal. Evaluation months are listed as not seen.

| Date | Data | Rows or values touched | Purpose | Output |
|---|---|---|---|---|
| 2026-12-01 | Table 3 maxima and Section 4.4 figures from the paper | 7 maxima, 1 p99 figure | width rule check (reading stage, then unit test) | tests/test_fe.py |
| 2026-12-01 | yellow_tripdata_2022-01.parquet (development slice) | 5 columns, about 2.46 million values each | baseline fidelity R1 to R4; discriminating-power check on 4 contiguous row blocks | results/baseline/baseline-dev.json |
| not before the seal | yellow_tripdata_2022-02 to 2022-06 (evaluation cohort) | 0 | not downloaded, not read | none |
| 2026-12-01, after the seal | yellow_tripdata_2022-02 to 2022-06 (evaluation cohort) | 5 columns, about 2.96 to 3.63 million values each per month | sealed evaluation run, once | results/eval/ |
| not used | yellow_tripdata_2022-07 to 2022-12 | 0 | outside the cohort | none |
