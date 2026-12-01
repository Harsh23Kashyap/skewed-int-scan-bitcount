# Ideas

## Candidates
1. Patched INT control. Compare DFE against INT stored at the p99 width with an exception list for the top 1%, counting bits read per value for "d > c" at 5 quantile constants. Mechanism: both remove the leading zeros forced by outliers; DFE pays len(u) extra bits, the patch pays per exception.
2. Constant-position map. Measure DFE's saving over INT as a function of the predicate quantile, to locate where lt(c) erases the saving. Cheap, but closer to a description than a test.
3. Row order and segment stopping. A bit-parallel segment stops only when all 64 values are decided, so file order (by pickup time) versus sorted order changes the INT baseline more than DFE. Tests whether part of the benefit is order-dependent.
4. Per-block DFE width. Choose the DFE width per 64K-row block from the block maximum instead of the column maximum, and count bits saved.
5. EDFE zero cost. Count how many extra strata EDFE's 2 extra bits cost on these all-non-negative columns.

## Novelty check
Not searched (quick depth). Closest paper met in the reading: Li, Chasseur and Patel, SIGMOD 2015, a padded encoding that speeds up scans on skewed data (reference [21] of the forward-encoding paper). Patched frame-of-reference (Zukowski, Heman, Nes and Boncz, ICDE 2006) (Super-Scalar RAM-CPU Cache Compression) is a standard outlier layout for integer columns; it does not appear in the forward-encoding paper's reference list by text search. Whether later work already compares forward encodings with a patched layout is unknown.

## Chosen hypothesis
Candidate 1. On the 5 Yellow Taxi 2022 columns, a patched INT layout at the p99 width reads fewer bits per value than DFE for "d > c" scans with 64-value segment stopping, because the scan cost of DFE is set by lt(c) = len(u) + u - 1 and lt(c) exceeds the p99 width for constants above the median, while the patch adds only about 1% exceptions.
- Mechanism prediction that can be checked: across the 25 (column, quantile) cells of each month, the per-cell log ratio PATCH/DFE falls as lt(c) minus the p99 width rises (negative Spearman correlation). Taxi.Tolls at c = 0, where lt(c) = 5 is below the patch width 10, should favour DFE.
- Outcomes that can be told apart: supported (geometric-mean ratio at most 0.95, 95% interval below 1), tie (interval inside 0.95 to 1.05), refuted (ratio at least 1.05, interval above 1), inconclusive otherwise. The development slice gave a ratio of 0.98 over 4 row blocks, so a tie is a real possibility; that estimate is from the development slice only.
