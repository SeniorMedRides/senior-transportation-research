# Library Pinning Record — pbstats v0.1.0

**Study:** *When Driving Is No Longer an Option: Solo-Living Older Adults (65+) With Functional Disabilities and Zero Household Vehicles in the United States, 2020–2024*
**Execution Package:** `execution-v1-2026-12-27`
**Locked Protocol:** `WHEN_DRIVING_PROTOCOL_DRAFT2_2026-12-27.md` (SHA-256 `50bbf3c19bdbb759c2493096dd2a7c3a61e7f42a0dae9db2dbb1ed04bcdbfcb0`)

## Pinned Statistics Module

- **Repository (local clone, unmodified):** `/workspace/point-beyond-research/statistics-module`
- **Version:** `0.1.0`
- **Annotated Tag `v0.1.0` Object:** `f47124a70c533900a3e14a5db4d55996ed174c4a`
- **Git Commit:** `873f0623a2b97095ddab54a3a45b50439fdf0522`
- **`pbstats.pin_info()` `tree_sha256`:** `d43ca6310a77ba421fab5043f49c2c409558857f7b83641708e1d24249ed92ec`
- **Reliability Profile Used:** `SMR_2026` (unrounded `n` and `CV` per David P. Faustina's Dec 11, 2026 portfolio-wide standard S-1)

## Verified Per-File SHA-256 Hashes (`src/pbstats/`)

| File | SHA-256 |
|---|---|
| `__init__.py` | `f7a6f9982bdc22770c61bb4a5765d5d3947872cfe0ad8eedaa87daed56df6b31` |
| `_version.py` | `91655876efc481b1efe877f2ecb9ab3a37d93114fb0532b50b0d85434298dcbd` |
| `pinning.py` | `620d0cabce2896196aeb2922e2ace9b9ab28db762a34f067e12296051c779dd3` |
| `profiles.py` | `163db94061593f8b8518cec27682d131d873db4ef4730ec5f6176c33ba2cb446` |
| `replicate.py` | `2c128920714e791843b74d59b7b884463fe417651492e5a281914ec31221267a` |
| `rounding.py` | `ffc8f2c516e3b63d6222f66ccb011b716034da2dab0f14389397e60020038a70` |

## Functions Called Unchanged

- `pbstats.sdr_se(values)` — 80-replicate successive difference replication standard error
- `pbstats.moe90(values)` — 90% margin of error (`1.645 * sdr_se`)
- `pbstats.cv(values)` — unrounded coefficient of variation (`SE / |estimate|`, or `None` when estimate is 0)
- `pbstats.classify("SMR_2026", n, cv)` — unrounded tier classification (`Reported`, `Indicative`, `Suppressed`)
- `pbstats.round_for_display(value, places)` — presentation rounding applied strictly after classification
- `pbstats.pin_info()` — programmatic verification of version, git commit, and source tree hash at runtime

No modifications were made to `pbstats v0.1.0`. Study-specific aggregation and Section 5.1 (WD-4) share edge-case rules live strictly in `code/sdr_wrapper.py`.
