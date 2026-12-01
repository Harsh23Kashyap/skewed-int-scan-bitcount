# Data and licenses

## Our code
MIT (LICENSE). Covers src/, scripts/, tests/, validate/, website/ source and the build scripts.

## Paper
Martin Prammer and Jignesh M. Patel, "Rethinking the Encoding of Integers for Scans on Skewed Data", SIGMOD, DOI https://doi.org/10.1145/3626751. Copyright held by the authors. Read for study only; the PDF is not redistributed in this package's public files. No author code exists, so no paper code is included.

## NYC TLC Yellow Taxi Trip Records, 2022
- Source: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page (files from https://d37ci6vzurychx.cloudfront.net/trip-data/).
- Files used: yellow_tripdata_2022-01.parquet (dev slice, sha256 797d6f008e67c3e3371b7f957ab97dbc2b38a9fb0ac083cb5eae4b0297b32372) and February to June 2022 (sha256 per month in results/eval/progress.jsonl and results/rerun.json).
- The Parquet files are not in this package; scripts download them to a shared cache. Derived counts (widths, bit counts, quantile values) are in results/ and website/dist/data.json.
- Terms: the TLC page was not re-read for license text in this package (recorded in FEASIBILITY.md). The data is published by NYC for public use and the paper used the same files. Confirm the current terms before public release.

## Site and build tools
See THIRD_PARTY_NOTICES.md.
