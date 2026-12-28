# When Driving Is No Longer an Option (Version 1.0)

**When Driving Is No Longer an Option: Solo-Living Older Adults (65+) With Functional Disabilities and Zero Household Vehicles in the United States, 2020–2024**  
Version 1.0, December 28, 2026

**Author:** David P. Faustina (SeniorMedRides.com, Point Beyond Publishing, LLC)

This folder is the reproducible open-source research package for the published study. The 15 Version 1.0 files from the Zenodo deposit are included byte-for-byte. Added files in this folder (`README.md`, `FILE_LIST.md`, `requirements.txt`, and `LICENSE`) are documentation for this repository.

| Resource | Link |
| --- | --- |
| Live publication page | https://seniormedrides.com/research/when-driving-is-no-longer-an-option/ |
| Version 1.0 DOI | [10.5281/zenodo.25722063](https://doi.org/10.5281/zenodo.25722063) |
| Concept DOI (all versions) | [10.5281/zenodo.25722062](https://doi.org/10.5281/zenodo.25722062) |
| Zenodo record | https://zenodo.org/records/25722063 |

Companion studies in this repository: [`star-v1.0/`](../star-v1.0/) and [`awac-v1.0/`](../awac-v1.0/).

## What this study measures

The study estimates community-dwelling adults aged 65 and older who live alone in housing units (`TYPEHUGQ = 1`, `NP = 1`, `RELSHIPP = 20`) with zero household vehicles available (`VEH = 0`) and who report functional disabilities. The primary intersection is serious walking or climbing difficulty (`DPHY = 1`). Secondary measures are independent living difficulty (`DOUT = 1`), vision difficulty (`DEYE = 1`), any ACS disability recode (`DIS = 1`), and ambulatory or independent living difficulty (`DPHY = 1` or `DOUT = 1`).

Geography: the United States (50 states and the District of Columbia), all 51 jurisdictions, and 179 qualifying metropolitan CBSAs approximated by assigned whole 2020 PUMAs under the locked 95%/95% containment rule. Puerto Rico is excluded. Group quarters (`TYPEHUGQ` 2 and 3) are excluded.

ACS PUMS measures household vehicle availability and self- or proxy-reported functional difficulty. It does not measure personal driving ability, driver's licensure, driving cessation, clinical fitness to drive, or unmet ride requests.

## Package layout

```
when-driving-v1.0/
  README.md                                      added
  FILE_LIST.md                                   added
  LICENSE                                        added (MIT for code; CC BY 4.0 for reports, tables, documentation)
  requirements.txt                               added
  01_FINAL_RESEARCH_REPORT_2026-12-28.md         Zenodo
  01_FINAL_RESEARCH_REPORT_2026-12-28.pdf        Zenodo
  SHA256SUMS_EXECUTION_V1_2026-12-27.txt         Zenodo
  code/                                          Zenodo analytical scripts (MIT)
    download_pums_2020_2024.py
    build_puma_cbsa_map.py
    sdr_wrapper.py
    run_when_driving_analysis.py
    test_pipeline_unit.py
  provenance/                                    Zenodo
    LIBRARY_PINNING.md
    puma_to_179_metro_map.csv
    pums_2020_2024_zip_provenance.csv
  tables/                                        Zenodo
    national_summary_2020_2024.csv
    state_estimates_50_plus_dc_2020_2024.csv
    metro_estimates_179_cbsa_2020_2024.csv
    data_dictionary_execution_v1.txt
```

`FILE_LIST.md` records the SHA-256 of every file in this folder.

## License

- Analytical code in `code/`: [MIT License](LICENSE)
- Report, data tables, provenance files, and documentation: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

See [`LICENSE`](LICENSE) in this folder.

## Dependencies

Install the packages listed in [`requirements.txt`](requirements.txt):

```bash
python3 -m pip install -r requirements.txt
```

The published scripts call frozen Point Beyond `pbstats` v0.1.0 unchanged:

- annotated tag object `f47124a70c533900a3e14a5db4d55996ed174c4a`
- git commit `873f0623a2b97095ddab54a3a45b50439fdf0522`
- `pbstats.pin_info()` `tree_sha256` `d43ca6310a77ba421fab5043f49c2c409558857f7b83641708e1d24249ed92ec`
- reliability profile `SMR_2026`

That module is **not** included in the 15-file Zenodo deposit. `code/sdr_wrapper.py` expects it at `/workspace/point-beyond-research/statistics-module/src`. Verify every file against the hashes in [`provenance/LIBRARY_PINNING.md`](provenance/LIBRARY_PINNING.md) before running. Do not substitute a different statistics library.

The published scripts also hard-code the Version 1.0 execution paths below. Recreate that layout (or bind-mount / symlink to it) before running the scripts unchanged:

| Role | Path expected by the published scripts |
| --- | --- |
| PUMS ZIP cache | `/workspace/smr-when-driving-study/pums-2020-2024-cache` |
| Execution root | `/workspace/smr-when-driving-study/execution-v1-2026-12-27` |
| PUMA–metro map | `/workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/puma_to_179_metro_map.csv` |
| PUMS provenance CSV | `/workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/pums_2020_2024_zip_provenance.csv` |
| Output tables | `/workspace/smr-when-driving-study/execution-v1-2026-12-27/tables/` |
| QA logs | `/workspace/smr-when-driving-study/execution-v1-2026-12-27/logs/` |
| PUMA-map source files | `/workspace/smr-when-driving-study/protocol-draft2-2026-12-27/feasibility-evidence/` |
| Frozen `pbstats` | `/workspace/point-beyond-research/statistics-module/src` |

## Reproducibility instructions

Work from a Unix-like environment with Python 3, `curl`, and `sha256sum`. The original execution used the paths in the table above. The commands below recreate that layout and then run the published scripts unchanged.

### 0. Prepare the frozen execution layout

From the repository root:

```bash
mkdir -p /workspace/smr-when-driving-study/pums-2020-2024-cache
mkdir -p /workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance
mkdir -p /workspace/smr-when-driving-study/execution-v1-2026-12-27/tables
mkdir -p /workspace/smr-when-driving-study/execution-v1-2026-12-27/logs
mkdir -p /workspace/point-beyond-research/statistics-module/src

# Place frozen pbstats v0.1.0 so this import path exists:
#   /workspace/point-beyond-research/statistics-module/src/pbstats

# The analysis reads the locked PUMA map from the execution-root provenance path
cp when-driving-v1.0/provenance/puma_to_179_metro_map.csv \
  /workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/
```

Confirm the 15 Zenodo files in this folder still match the published hashes (see [`FILE_LIST.md`](FILE_LIST.md)). The published scripts may be run from `when-driving-v1.0/code/`; they locate sibling modules from their own directory and read data from the hardcoded paths above.

### 1. Run the unit tests

The nine synthetic tests in `code/test_pipeline_unit.py` use constructed numbers only. They must pass before any PUMS processing. They import `sdr_wrapper`, which imports frozen `pbstats` v0.1.0 and checks the pin.

```bash
cd when-driving-v1.0/code
python3 -m unittest test_pipeline_unit.py -v
```

Expected: 9 tests, all passing. The published report records 9/9 passing on December 27, 2026.

### 2. Acquire the public ACS 2020–2024 5-Year PUMS files

`code/download_pums_2020_2024.py` downloads the 102 official Housing and Person ZIP files for the 50 states and DC from:

`https://www2.census.gov/programs-surveys/acs/data/pums/2024/5-Year/`

It writes files to `/workspace/smr-when-driving-study/pums-2020-2024-cache` and writes a new provenance CSV (with the download timestamps of the new run) to the execution-root provenance path. The download uses zero automatic retries.

```bash
python3 when-driving-v1.0/code/download_pums_2020_2024.py
```

The Version 1.0 download was 102/102 files, 3,235,863,069 bytes (3.01 GiB). After download, compare each ZIP's SHA-256 with [`provenance/pums_2020_2024_zip_provenance.csv`](provenance/pums_2020_2024_zip_provenance.csv). If any hash differs, stop: the Census Bureau may have re-issued a file, and Version 1.0 results may not reproduce.

A re-run of the download script will not recreate the published provenance CSV byte-for-byte, because that file records the original download timestamps. Use the published CSV as the hash list.

### 3. Build or reuse the PUMA-to-179-metro map

The locked map is already in this package:

- [`provenance/puma_to_179_metro_map.csv`](provenance/puma_to_179_metro_map.csv)  
  SHA-256 `6dfcf94085f0b641f18a88f833e45294dd5d72f1a4379918c22e6576a9527135`  
  1,417 assigned 2020 PUMAs, 179 qualifying metropolitan CBSAs

To reproduce the published estimates, copy that file to the execution-root provenance path (step 0). `run_when_driving_analysis.py` reads that path and asserts 179 CBSAs and 1,417 PUMAs.

`code/build_puma_cbsa_map.py` rebuilds and verifies the same map from Protocol Draft 2 feasibility-evidence Census files. Those source files are **not** in the 15-file Zenodo deposit. The script expects them at `/workspace/smr-when-driving-study/protocol-draft2-2026-12-27/feasibility-evidence/`:

- `CenPop2020_Mean_TR.txt`
- `2020_Census_Tract_to_2020_PUMA.txt`
- `list1_2023.xlsx`
- `acs22_cousub22_blkgrp20_st09.txt`
- `CenPop2020_Mean_BG09.txt`
- `puma_cbsa_eligible_95_95_draft2.csv`

If those files are present:

```bash
python3 when-driving-v1.0/code/build_puma_cbsa_map.py
sha256sum /workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/puma_to_179_metro_map.csv
```

The rebuilt file should match the published SHA-256 above.

### 4. Run the analysis

```bash
python3 when-driving-v1.0/code/run_when_driving_analysis.py
```

The script:

1. Verifies the frozen `pbstats` pin.
2. Loads the 179-metro PUMA map.
3. Reads each jurisdiction's Housing and Person PUMS ZIPs in place.
4. Builds national, state, and metro accumulators with the full-sample weight and 80 replicate weights.
5. Writes the three estimate tables and a QA JSON log.

Compare the regenerated tables with the published files in [`tables/`](tables/):

| Published table | SHA-256 |
| --- | --- |
| `tables/national_summary_2020_2024.csv` | `068c46c30724c8b6c83908abd7c84066637f3ebe3fe2dbbe0541aee25df9d876` |
| `tables/state_estimates_50_plus_dc_2020_2024.csv` | `dc2003422886e8df1ee7b96d7c221ad206e6574d91d0bfb4dacb992ebb084b96` |
| `tables/metro_estimates_179_cbsa_2020_2024.csv` | `55b89b9018a48790fa2a656607d21077eb51c064731ff90348d5f3f8891a4182` |

Column definitions are in [`tables/data_dictionary_execution_v1.txt`](tables/data_dictionary_execution_v1.txt).

## Reliability methodology

Estimates use 80-replicate successive difference replication (SDR) through frozen `pbstats` v0.1.0:

- Standard error: `pbstats.sdr_se`
- 90% margin of error: `1.645 × SE` (`pbstats.moe90`)
- Coefficient of variation: unrounded `SE / |estimate|` (`pbstats.cv`)
- Reliability tiers: unrounded `SMR_2026` (`pbstats.classify`)
- Presentation rounding only after classification (`pbstats.round_for_display`)

`SMR_2026` tiers, applied to unrounded `n` and `CV`:

| Tier | Rule |
| --- | --- |
| Reported | `n ≥ 50` and `CV ≤ 0.30` |
| Suppressed | `n < 30`, or `CV` undefined, or `CV > 0.50` |
| Indicative | otherwise |

Share cells take the strictest of the numerator-count, denominator, and share-CV tiers (Section 5.1 / WD-4 in `code/sdr_wrapper.py`). Invalid replicate denominators and zero-count cells are suppressed under those edge-case rules.

Do not quote Indicative cells on their own. Do not report Suppressed estimates as findings. Metro figures describe assigned PUMAs approximating each CBSA, not the exact CBSA boundary.

## Data-use limits

- Source data are public U.S. Census Bureau ACS 2020–2024 5-Year PUMS files. This package does not redistribute those microdata files.
- The Census Bureau has not reviewed, endorsed, or certified this analysis.
- Published tables include unrounded estimates and reliability fields. Apply the `tier` and `display_*` columns when quoting results.
- Five-year estimates are pooled 2020–2024 averages, including pandemic years.
- Metro estimates inherit the Census Bureau's 2010→2020 PUMA conversion for 2020–2021 PUMS records.
- Household vehicle availability is not a measure of driving ability or licensure. Functional difficulty is not a clinical diagnosis. Living alone is not a measure of available rides, transit, or paratransit.

## Citation

Faustina, D. P. (2026). *When Driving Is No Longer an Option: Solo-Living Older Adults (65+) With Functional Disabilities and Zero Household Vehicles in the United States, 2020–2024* (Version 1.0). SeniorMedRides.com / Point Beyond Publishing, LLC. https://doi.org/10.5281/zenodo.25722063

Live study page: https://seniormedrides.com/research/when-driving-is-no-longer-an-option/

## Contact

Questions, corrections, or collaboration: [seniormedrides.com/research](https://seniormedrides.com/research/)
