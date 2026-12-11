# Correction note: county coverage of the Boise PUMA region (v1.0.1, December 2026)

`DATA_DICTIONARY.md` in this folder is a frozen Version 1.0.1 data file. It is kept byte-identical because `code/run_all.sh` verifies it against `SHA256SUMS-v1.0.1-data.txt`. Its line 6 says the six Boise PUMAs "also include parts of Gem, Owyhee, Payette and Washington counties". That wording is incorrect.

**Correct description:** the Boise PUMA region is the six 2020 PUMAs 00400, 00500, 00600, 00701, 00702 and 00800, which together cover six whole counties in Idaho: Ada, Canyon, Gem, Owyhee, Payette and Washington. Every 2020 census tract of those six counties lies inside the six PUMAs (U.S. Census Bureau, 2020 Census Tract to 2020 PUMA Relationship File, `tract_puma.txt` in the input list, sha256 `5262f460b2c8dbe86b00549e916317b1791fdc595c9af72ab18f6f6a67040531`).

The PUMA list in `study_areas.csv` defines the region. The PUMS has no county variable, and no county list was used to select records. No input, estimate, margin of error or conclusion changes. The columns `county_fips` (16001;16027) and `extra_counties_in_pumas` (16045;16073;16075;16087) are correct as published: the first lists the two core counties named in the study design, the second the four further counties that lie wholly inside the six PUMAs.

See the repository `RELEASE_NOTES-v1.0.1.md` and the published correction notice: PB-ERR-2026-001 https://seniormedrides.com/research/corrections/boise-puma-region-county-coverage/.

## Correction notice
PB-ERR-2026-001, issued December 11, 2026: https://seniormedrides.com/research/corrections/boise-puma-region-county-coverage/
Signed by David P. Faustina for Point Beyond Publishing, LLC.

Our research integrates human intellectual contribution with AI-based research, analysis and technical validation. AI-performed validation does not constitute independent human peer review or external third-party validation. Point Beyond Publishing, LLC retains responsibility for research integrity and publication accountability.
