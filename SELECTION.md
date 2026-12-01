# Paper selection: Jignesh M. Patel, CMU

Checked 2026-12-01. Speed-first rule (Harsh, 1 Dec): look at 2 candidates, take the first that passes the gate; if neither passes, look at up to 2 more. Four candidates were looked at; three fail, one passes with a condition stated below.

Gate: CPU-only Apple laptop, free tools, pip code, public data, primary experiment plus its clean rerun under 30 minutes, a correctness or count claim preferred over wall-clock timing.

## Candidate 1: SplitDF: Splitting Dataframes for Memory-Efficient Data Analysis
- Venue: VLDB 2024. Authors: A. Kakaraparthy, J. M. Patel (second of 2, senior author), per the publication list on https://jigneshpatel.org/
- Paper: https://jigneshpatel.org/publ/SplitDF.pdf
- Code: https://github.com/UWQuickstep/splitting (commit 10622fef6ee9516dc88c78cb2eb76c3d53723356, 14 Mar 2024). No LICENSE file in the repository root.
- Data: Kaggle datasets listed in `datasets/links.txt` (a Kaggle account is needed to download).
- Gate: authorship pass; access pass; artifact fail (no license; the split-CSV generator is C++ inside a Velox fork built from source with `make release`, tested on x86_64 Ubuntu only); data fail (Kaggle login); compute fit fail on this laptop.
- Result: fails the gate. Not scored.

## Candidate 2: Rethinking the Encoding of Integers for Scans on Skewed Data
- Venue: Proc. ACM Manag. Data 1(4), SIGMOD, Article 257, December 2023 (listed as SIGMOD 2024 on his homepage). DOI https://doi.org/10.1145/3626751
- Authors: Martin Prammer (University of Wisconsin-Madison), Jignesh M. Patel (Carnegie Mellon University), second of 2, senior author. Affiliations read from page 1 of the PDF.
- Open-access copy: https://jigneshpatel.org/publ/ForwardEncoding.pdf (27 pages, sha256 4465f0219e436aa43a3d3e43d1d531bdc233a5b2768952ac2cb77b69d10e8437)
- Code: none released. The PDF has no code or artifact link, and the homepage lists no code for this paper.
- Data: public. NYC TLC Yellow Taxi trip records 2022 (Parquet, https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), FEC individual contributions 2021 to 2022 (https://www.fec.gov/introduction-campaign-finance/how-to-research-public-records/individual-contributions/), London smart meter data (https://data.london.gov.uk/dataset/smartmeter-energy-use-data-in-london-households). Licenses: TLC data is published by NYC for public use; FEC data is US federal public record; the London data is published on the London Datastore. Each license page is to be read at download time in the environment stage.
- Gate:
  - authorship: pass
  - access: pass (author-hosted PDF)
  - artifact: fail for author code; conditional pass for a separate implementation. The encodings are specified exactly (Algorithm 1, Section 3.2 and 3.3 formulas), so DFE and EDFE can be written in numpy, with the zstandard package from pip.
  - data: pass for the Taxi columns (5 of the 7 evaluated columns); the FEC and Home columns are larger downloads and are optional.
  - compute fit: pass for the count claims. Encoding and compressing about 40 million values per column in numpy and zstd takes minutes, not hours (estimate, unrun).
  - scale: the bit-width claims (Table 3) depend only on each column's maximum value; the compression ratios (Table 4) depend on the data, and the paper replicated each column to about 400 million elements, which may shift zstd ratios a little. The effect should still show at one year of Taxi data.
- What can be reproduced without timing: (a) Table 3, minimum bits per column under INT, DFE and EDFE; (b) the Taxi.Tip statement that 99% of values need 11, 15 or 17 bits under INT, DFE or EDFE (Section 4.4); (c) the bits processed per value under the predicate-determined early stop of Section 3.4, a count that stands in for the scan speedups of Figures 5 to 8; (d) Table 4 zstd level 3 compression ratios of the baseline and the bit-sliced layouts; (e) the correctness theorems (DFE is reversible and order-preserving, Theorems 3.2 and 3.3) on every value of a real column.
- Not reproduced: the wall-clock scan and fetch speedups (1.47x, 1.29x, 1.33x, 1.19x), which need the authors' C++ BitWeaving/V and ByteSlice kernels on a 20-thread Xeon.
- Substance scores: scientific value 22/30, centrality 18/25 (a two-author paper with Patel as senior author, in his core area of scan methods), headroom 14/20 (the paper's compression section says no layout is a clear winner, leaving room for an extension), scale invariance 13/15 (bit widths and order preservation do not depend on scale), application and fit 7/10. Total 74/100.
- Result: passes the gate as a separately implemented local validation of the count and correctness claims, not as a rerun of author code.

## Candidate 3: An Evaluation of N-Gram Selection Strategies for Regular Expression Indexing in Contemporary Text Analysis Tasks
- Venue: PVLDB 2025, DOI https://doi.org/10.14778/3773731.3773744; arXiv 2504.12251v2
- Authors: Ling Zhang (UW-Madison), Shaleen Deep (Microsoft Gray Systems Lab), Jignesh M. Patel (Carnegie Mellon University), Karthikeyan Sankaralingam (UW-Madison); Patel third of 4. Read from page 1 of the arXiv PDF.
- Code: https://github.com/mush-zhang/RegexIndexComparison (commit 074be4b0b9c2a55a2486d1fb53559406a664b0b9, 11 Sep 2025). No LICENSE file in the repository root.
- Gate: artifact fail (no license; C++ build against abseil-cpp; the LP-based method needs Gurobi, which is not free for this use). Not scored.

## Candidate 4: Hermes: Off-the-Shelf Real-Time Transactional Analytics
- Venue: PVLDB 2025, DOI https://doi.org/10.14778/3742728.3742731
- Authors: Elena Milkai (UW-Madison), Xiangyao Yu (UW-Madison), Jignesh M. Patel (Carnegie Mellon University), third of 3, per OpenAlex.
- Gate: access fail (OpenAlex reports no open-access copy); compute fit fail (MySQL plus DuckDB or FlexPushdownDB servers, compared against TiDB); the main claim is throughput ("surpasses them by 3x"), which is a wall-clock result. Not scored.

## Chosen paper
Chosen paper: Rethinking the Encoding of Integers for Scans on Skewed Data (Prammer and Patel, SIGMOD 2023/2024).

Why it won: it is the only one of the 4 candidates with public data and a mechanism that pip tools can reproduce on a CPU. Its bit-width, bits-processed, compression and correctness claims are counts, not timings. Condition: no author code exists, so every result will carry the label "separately implemented local validation", and the timing claims stay unrun.
