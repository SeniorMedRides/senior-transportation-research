# Release notes: v1.0.1 (Boise county-coverage correction)

**Tags (proposed):** `senior-transportation-access-v1.0.1` and `aging-without-a-car-v1.0.1`, both on this commit. **Date:** December 11, 2026. **Type:** patch. Wording only; no estimate changes.

## What changed
1. **Boise area label.** `star-v1.0/analysis/estimate_joint.py` and `awac-v1.0/code/v1_0_analysis/estimate_joint.py` (identical files) wrote the Boise label as "Boise PUMA region (Ada, Canyon PUMAs; also covers parts of Gem, Owyhee, Payette, Washington counties)". The four further counties are covered **in full**, not in part. The label is now derived from tract-level nesting in the 2020 tract-to-PUMA file and reads: **"Boise PUMA region (six whole counties: Ada, Canyon, Gem, Owyhee, Payette, Washington)"**. If a future input showed a county only partly inside the PUMAs, the label would name it as partial.
2. **`--published-v1.0-label` option** on `estimate_joint.py` writes the Version 1.0 label, so the output can be compared byte for byte with the Zenodo deposits.
3. **`awac-v1.0/code/run_all.sh` step 1a.** `joint_estimates.csv` is now compared with the new `code/check_label_only.py`: PASS only if the regenerated file is byte-identical to the bundled Version 1.0.1 file once the corrected label is replaced by the Version 1.0 label, and the Boise `area` cell is the only cell that differs. The other six files are still compared with `cmp`.
4. **Correction note** `awac-v1.0/inputs/CORRECTION-2026-12-boise-county-coverage.md`. The frozen `inputs/DATA_DICTIONARY.md` is unchanged (its checksum is verified by the run).

## What did not change
- The six PUMAs (00400, 00500, 00600, 00701, 00702, 00800), the inputs and their checksums, and every estimate, margin of error, coefficient of variation, count, reliability tier and test result.
- All earlier tags (`star-v1.0-deposit-exact`, `awac-v1.0-deposit-exact`, `senior-transportation-access-v1.0`, `aging-without-a-car-v1.0`) and commits. They stay as published and still carry the old label.

## Evidence (run on Dec 3, 2026, Python 3.13.5, all 30 input and bundled-data checksums OK)
- `awac-v1.0/code/run_all.sh` on the v1.0 tag and on this commit: both `run_all: PASS`. Of 45 generated files, 38 are byte-identical, 2 (`joint_estimates.csv`, `joint_estimates.json`) differ only in the Boise label (1 occurrence each), 4 are logs that differ in timestamps and in the 1a result line, and 1 is the scratch copy of the changed script.
- STAR stage A (`star-v1.0/RUN.md`) on this commit with `--published-v1.0-label`: all 7 estimate files byte-identical to the STAR Zenodo deposit data. Without the option: 6 byte-identical, and `joint_estimates.csv` identical except the Boise `area` cell.

## Correction notice
PB-ERR-2026-001, issued December 11, 2026: https://seniormedrides.com/research/corrections/boise-puma-region-county-coverage/
Signed by David P. Faustina for Point Beyond Publishing, LLC.

Our research integrates human intellectual contribution with AI-based research, analysis and technical validation. AI-performed validation does not constitute independent human peer review or external third-party validation. Point Beyond Publishing, LLC retains responsibility for research integrity and publication accountability.
