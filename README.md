# SeniorMedRides.com research code: older adults and vehicle access

Open-source code behind the SeniorMedRides.com research series on older adults (65+) and household vehicle access. The first two studies cover eight U.S. study areas: Boise, Las Vegas, Orlando, Phoenix, Sacramento, Salt Lake City, Stockton and Tampa. *When Driving Is No Longer an Option* (Version 1.0) extends that work to all 50 states, the District of Columbia, and 179 qualifying metropolitan areas. All studies use the U.S. Census Bureau's American Community Survey (ACS) 2020–2024 5-year Public Use Microdata Sample (PUMS).

The studies are published by [SeniorMedRides.com](https://seniormedrides.com/research/) and Point Beyond Publishing, LLC. Read the reports, area summaries and methods at **[seniormedrides.com/research](https://seniormedrides.com/research/)**.

## Studies

| Study | What it measures | Report DOI | Folder |
| --- | --- | --- | --- |
| Senior Transportation Access Report, Version 1.0 | How often serious walking difficulty and having no household vehicle occur together among adults 65+ | [10.5281/zenodo.24210261](https://doi.org/10.5281/zenodo.24210261) | [`star-v1.0/`](star-v1.0/) |
| Aging Without a Car, Version 1.0 | Older adults living alone in a household with no vehicle | [10.5281/zenodo.24235541](https://doi.org/10.5281/zenodo.24235541) | [`awac-v1.0/`](awac-v1.0/) |
| When Driving Is No Longer an Option, Version 1.0 | Solo-living older adults (65+) with functional disabilities and zero household vehicles in the United States, 2020–2024 | [10.5281/zenodo.25722063](https://doi.org/10.5281/zenodo.25722063) | [`when-driving-v1.0/`](when-driving-v1.0/) |

Each folder holds the analysis code that produced that study's published estimates. For the first two studies, each folder's `RUN.md` gives the full start-to-finish command, and its `FILE_LIST.md` gives the provenance and SHA-256 of every file. For *When Driving Is No Longer an Option*, start with [`when-driving-v1.0/README.md`](when-driving-v1.0/README.md). Live study page: [seniormedrides.com/research/when-driving-is-no-longer-an-option](https://seniormedrides.com/research/when-driving-is-no-longer-an-option/).

## What the code does

- Downloads ACS 2020–2024 5-year person and housing PUMS files for Arizona, California, Florida, Idaho, Nevada and Utah, plus the 2020 tract-to-PUMA relationship file, and checks every download against a published SHA-256 list.
- For *When Driving Is No Longer an Option*, downloads the 102 ACS 2020–2024 5-year Housing and Person PUMS ZIP files for the 50 states and DC, maps qualifying metros from assigned 2020 PUMAs, and writes national, state, and metro estimate tables.
- Builds the analysis universe: people 65 and older in housing units.
- Computes weighted estimates with replicate-weight margins of error (successive difference replication, 80 replicate weights).
- Age-standardizes rates, runs each study's pre-registered tests and assigns reliability tiers.
- Runs consistency checks on its own output.

Each study followed a pre-registered plan and was independently re-built and verified before publication.

## Requirements

- **Python 3.13.5** for the Senior Transportation Access Report and Aging Without a Car. Those analyses use the Python standard library only. See each folder's `requirements.txt` for the one optional package used by a document checker.
- **When Driving Is No Longer an Option** additionally needs NumPy, pandas, Requests, openpyxl, and frozen Point Beyond `pbstats` v0.1.0. See [`when-driving-v1.0/requirements.txt`](when-driving-v1.0/requirements.txt) and [`when-driving-v1.0/provenance/LIBRARY_PINNING.md`](when-driving-v1.0/provenance/LIBRARY_PINNING.md).
- **Disk space:** about 728 MB for the 16 Census downloads used by the first two studies. The national study downloads 102 PUMS ZIP files (about 3.01 GiB). The scripts read the PUMS zip files in place.
- A Unix-like shell with `curl` and `sha256sum` (macOS or Linux; on Windows, use WSL).

## Quick start

```bash
git clone https://github.com/SeniorMedRides/senior-transportation-research.git
cd senior-transportation-research
```

**Senior Transportation Access Report:** from `star-v1.0/analysis/`, run the single command in [`star-v1.0/RUN.md`](star-v1.0/RUN.md). It downloads the Census files, checks their hashes and runs the scripts in order.

**Aging Without a Car:** follow [`awac-v1.0/RUN.md`](awac-v1.0/RUN.md). In short:

1. Download the 16 Census files into an inputs folder (the commands are in `RUN.md`).
2. Build the `v1_0_1_data/` folder beside `code/`. Thirteen of its files come from the public Zenodo records. The other two, `DATA_DICTIONARY.md` and `SHA256SUMS-v1.0.1-data.txt`, are in [`awac-v1.0/inputs/`](awac-v1.0/inputs/) because no public record carries these exact versions. See [`awac-v1.0/inputs/README.md`](awac-v1.0/inputs/README.md).
3. Run `code/run_all.sh INPUTS_DIR`.

If any downloaded file's hash differs from the published list, the run stops. That usually means the Census Bureau has re-issued a file, and Version 1.0 results may not reproduce.

**When Driving Is No Longer an Option:** follow [`when-driving-v1.0/README.md`](when-driving-v1.0/README.md). In short: install the packages in `when-driving-v1.0/requirements.txt`, place frozen `pbstats` v0.1.0 on the path recorded in `LIBRARY_PINNING.md`, run the unit tests, download the 102 ACS PUMS ZIP files with `download_pums_2020_2024.py`, reuse or rebuild the PUMA-to-179-metro map, and run `run_when_driving_analysis.py`. Compare the output tables with the published CSVs in `when-driving-v1.0/tables/` and on Zenodo ([10.5281/zenodo.25722063](https://doi.org/10.5281/zenodo.25722063)).

## Reproducing the published figures

A successful run reproduces each study's published estimates. Compare the output with the data files in that study's Zenodo record.

## Notes on the code

- **Status labels.** Some scripts carry labels such as "INTERNAL, UNREVIEWED" or "not for publication". These were written while the analysis was under way and are kept unchanged: some are written into output files, and one is required by a consistency check. The studies were independently verified before publication.
- **Process notes.** Some comments name project team members or quote design decisions. They are kept as a record of how the analysis was built.
- **Suppressed cells.** Census PUMS are public data, so the code computes every cell, including those suppressed in the published reports because they did not meet the reliability criteria. Please do not report suppressed estimates as findings.

## Version history

| Tag | What it is |
| --- | --- |
| `star-v1.0-deposit-exact`, `awac-v1.0-deposit-exact` | The scripts exactly as they stood when each study was published |
| `senior-transportation-access-v1.0`, `aging-without-a-car-v1.0` | The public release: the two comments naming internal file paths removed, test paths made relative, and the two required AWAC input files added |
| `senior-transportation-access-v1.0.1`, `aging-without-a-car-v1.0.1` | Correction of the Boise county-coverage label (six whole counties, not "parts of" four); no estimate changes. See [`RELEASE_NOTES-v1.0.1.md`](RELEASE_NOTES-v1.0.1.md) |

To see every change from the original scripts, compare the tags, for example: `git diff awac-v1.0-deposit-exact aging-without-a-car-v1.0`.

## Corrections

**Boise county coverage (v1.0.1, December 2026).** Version 1.0 materials described the Boise PUMA region as the PUMAs covering Ada and Canyon counties that "also include parts of" Gem, Owyhee, Payette and Washington counties. The region is the six 2020 PUMAs 00400, 00500, 00600, 00701, 00702 and 00800, which together cover **six whole counties in Idaho: Ada, Canyon, Gem, Owyhee, Payette and Washington**. No estimate changed. Correction notice: [PB-ERR-2026-001](https://seniormedrides.com/research/corrections/boise-puma-region-county-coverage/). Details: [`RELEASE_NOTES-v1.0.1.md`](RELEASE_NOTES-v1.0.1.md).

## Citing

If you use this code, please cite the relevant report DOI above and this repository.

## License

Code: [MIT License](LICENSE). The two data files in `awac-v1.0/inputs/` are published study data under CC BY-SA 4.0, like the reports and data deposits on Zenodo. For *When Driving Is No Longer an Option*, analytical code is MIT-licensed and the report, data tables, and documentation are CC BY 4.0; see [`when-driving-v1.0/LICENSE`](when-driving-v1.0/LICENSE).

## Contact

Questions, corrections or collaboration: [seniormedrides.com/research](https://seniormedrides.com/research/)
