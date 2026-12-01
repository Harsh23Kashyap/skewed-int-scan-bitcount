# Gap

Paper: Prammer and Patel, "Rethinking the Encoding of Integers for Scans on Skewed Data", SIGMOD 2023/2024, DOI https://doi.org/10.1145/3626751.

## Demonstrated
- Data Forward Encoding (DFE) and its extension EDFE move each value's salient bits toward the most significant bit, so a bit-sliced scan can stop after lt(c) = len(u) + u - 1 bits for a predicate constant c (Section 3.4). Proofs of reversibility and order preservation are given as sketches (Theorems 3.2 to 3.4).
- Evaluated on 7 real columns (FEC contributions, London smart meters, 5 NYC Yellow Taxi 2022 columns), each replicated to about 400 million values, plus synthetic Zipf columns, on a 20-thread Xeon with C++ BitWeaving/V (s = 4) and ByteSlice (s = 8) kernels. Reported: ByteSlice with DFE has a geometric-mean scan speedup of 1.47x over ByteSlice; fetch speedups 1.33x (ByteSlice) and 1.19x (BitWeaving/V).
- Assumptions: non-negative values for DFE, widths set from the column maximum, the whole column in one bit-sliced array.

## Reproducible here
- Count claims without timing: Table 3 widths (reproduced 7 of 7 for INT and DFE), DFE correctness on real values (0 failures on about 2.46 million values per column, January 2022), and the ordering that DFE reads fewer bits per value than INT in a segment-level stopping model (5 of 5 Taxi columns at the median constant). See BASELINE_FIDELITY.md.
- Not reproducible here: wall-clock speedups (needs the unreleased C++ kernels and the paper's hardware).

## Weakness
- The paper's control is INT stored at the full column width. Skew in these columns is an outlier problem: the January 2022 Taxi.Tip maximum needs 17 bits while its p99 needs 11. A standard answer to outliers is a patched layout (store most values at a narrow width and the few large ones in an exception list), and the paper does not compare against one. Without that control it is open whether forward encoding beats the simplest outlier fix on scan bits.
- DFE's planned stop depends on the constant: lt(c) grows with c, so constants in the upper tail lose most of the benefit (on January Taxi.Tolls at c = 655 DFE reads 15.06 bits per value against INT's 15.35).

## Prior work
- The paper cites a padded encoding for skew from the same group (Li, Chasseur and Patel, SIGMOD 2015, its reference [21]) and data-driven encoding selection (Jiang et al., 2021, its reference [15]). A text search of the paper's reference list finds no patched frame-of-reference (PFOR) layout. Later work was not searched (quick depth).

## Outcomes
- Useful: patched INT at the p99 width reads at least 5% fewer bits per value than DFE across the cohort (DFE's advantage over INT is largely an outlier effect that a narrower layout also captures).
- Tie: the two layouts are within 5% (DFE matches the simple fix on this count; its other properties then decide).
- Failure of the hypothesis: DFE reads at least 5% fewer bits than patched INT (forward encoding does something a patched layout does not).
