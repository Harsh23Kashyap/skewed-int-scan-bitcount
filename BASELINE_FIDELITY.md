# Baseline fidelity

Written 2026-12-01 before the baseline ran. Label for everything below: separately implemented local validation. The authors released no code, outputs, logs or checkpoints, so this is the smallest baseline that shows the reported ordering, run on a development slice only.

Development slice: NYC TLC Yellow Taxi trip records, January 2022 (one of the 12 months of 2022 the paper used), file `yellow_tripdata_2022-01.parquet`, sha256 797d6f008e67c3e3371b7f957ab97dbc2b38a9fb0ac083cb5eae4b0297b32372. Months February to December 2022 are not downloaded or read before the seal.

## Reported
- R1. Table 3 (page 16): minimum bits under INT and DFE for 7 columns, from each column's maximum (for example Taxi.Tip 18 and 22, Taxi.Tolls 17 and 21, FEC.Amt 27 and 31).
- R2. Section 4.4: 99% of Taxi.Tip values are under about 1,493 cents and need 11 bits under INT and 15 under DFE (17 under EDFE).
- R3. Theorems 3.2 and 3.3 (pages 10 to 11): DFE is reversible within its range and preserves order for every comparison operator.
- R4. Sections 3.4 and 4.2: on skewed columns, DFE lets a bit-sliced scan stop earlier than INT, so fewer strata are processed per value. The paper reports this as wall-clock speedups (geometric mean 1.47x for ByteSlice with DFE over ByteSlice); it does not report a bits-per-value count.

## Ours
- R1: the width rule applied to the 7 Table 3 maxima, plus the same rule applied to the January maxima (which differ from the full-year maxima, so January widths are not compared to Table 3).
- R2: p99 of Taxi.Tip in January only, not the full year and not replicated to 400 million rows. EDFE is not computed here.
- R3: checked on every non-negative, non-missing January value of the 5 Taxi columns (Dist, Fare, Tip, Tolls, Total), converted to integer units of 0.01 as in Section 4.1, plus exhaustively for b = 12 in the unit tests.
- R4: replaced by a count: bits read per value for the scan "d > c", 64-value segments in file order (BitWeaving/V style, stratum width s = 4, and ByteSlice style, s = 8). A segment stops when every value in it is decided by its leading bits; DFE also stops at lt(c) (Section 3.4). Constants c are the column's January quantiles 0.25, 0.5, 0.75, 0.9 and 0.95. No timing is measured.
- Settings that differ from the paper: one month instead of 12; no replication; widths set from the January maximum; segment-level stopping is modelled as counts, not run in C++ kernels.

## Tolerance
Stated before running.
- R1: 7 of 7 rows match exactly for INT and for DFE.
- R2: INT bits = 11 and DFE bits = 15 exactly; the January p99 within 15% of 1,493 cents (1,269 to 1,717).
- R3: 0 decode failures and 0 order violations out of all January values.
- R4: the ordering "DFE reads fewer bits per value than INT" holds at c = median in at least 4 of 5 columns at s = 4. Fewer than 4 of 5 is a discrepancy that must be explained before the seal.

## Verdict
Filled 2026-12-01 after one run (`results/baseline/baseline-dev.json`, log `results/baseline/baseline-dev.log`). Label: separately implemented local validation.
- R1: within tolerance. INT 7 of 7 rows, DFE 7 of 7 rows.
- R2: partly outside tolerance. January p99 of Taxi.Tip is 1,262 cents, 15.5% below 1,493 (tolerance was 15%); INT bits 11 (match); DFE bits 14, not 15. The minimum width from the capacity formula of Section 3.2 (b - ceil(log2 b) + 1 >= 11) is b = 14, so the paper's 15 follows some other rule that the text read here does not state. Decision: keep the Section 3.2 minimum-width rule, which reproduces all 7 Table 3 rows, and record R2's DFE figure as an unresolved discrepancy. The primary endpoint does not use the p99 DFE width.
- R3: within tolerance. 0 decode failures and 0 order violations on each of the 5 columns (2,450,997 to 2,463,931 values per column).
- R4: within tolerance. DFE reads fewer bits per value than INT at c = median in 5 of 5 columns at s = 4 (for example Taxi.Tip 11.99 against 19.78 bits per value; Taxi.Tolls 8.00 against 16.00).
