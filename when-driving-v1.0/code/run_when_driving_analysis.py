"""Full 51-jurisdiction (50 states + DC) 2020-2024 ACS 5-Year PUMS execution pipeline.

Locked Protocol: When Driving Is No Longer an Option (Draft 2, Dec 27, 2026).
Mandatory Subtitle: Solo-Living Older Adults (65+) With Functional Disabilities and Zero Household Vehicles in the United States, 2020-2024.
Pinned Statistics Module: pbstats v0.1.0 via sdr_wrapper.py.
"""
from __future__ import annotations

import collections
import csv
import datetime
import json
import os
import sys
import time
import zipfile
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdr_wrapper as sw  # noqa: E402

CACHE_DIR = "/workspace/smr-when-driving-study/pums-2020-2024-cache"
OUT_ROOT = "/workspace/smr-when-driving-study/execution-v1-2026-12-27"
PUMA_MAP_CSV = os.path.join(OUT_ROOT, "provenance", "puma_to_179_metro_map.csv")
PROV_ZIP_CSV = os.path.join(OUT_ROOT, "provenance", "pums_2020_2024_zip_provenance.csv")
TABLES_DIR = os.path.join(OUT_ROOT, "tables")
LOGS_DIR = os.path.join(OUT_ROOT, "logs")

JURISDICTIONS = [
    ("01", "al", "Alabama"), ("02", "ak", "Alaska"), ("04", "az", "Arizona"),
    ("05", "ar", "Arkansas"), ("06", "ca", "California"), ("08", "co", "Colorado"),
    ("09", "ct", "Connecticut"), ("10", "de", "Delaware"), ("11", "dc", "District of Columbia"),
    ("12", "fl", "Florida"), ("13", "ga", "Georgia"), ("15", "hi", "Hawaii"),
    ("16", "id", "Idaho"), ("17", "il", "Illinois"), ("18", "in", "Indiana"),
    ("19", "ia", "Iowa"), ("20", "ks", "Kansas"), ("21", "ky", "Kentucky"),
    ("22", "la", "Louisiana"), ("23", "me", "Maine"), ("24", "md", "Maryland"),
    ("25", "ma", "Massachusetts"), ("26", "mi", "Michigan"), ("27", "mn", "Minnesota"),
    ("28", "ms", "Mississippi"), ("29", "mo", "Missouri"), ("30", "mt", "Montana"),
    ("31", "ne", "Nebraska"), ("32", "nv", "Nevada"), ("33", "nh", "New Hampshire"),
    ("34", "nj", "New Jersey"), ("35", "nm", "New Mexico"), ("36", "ny", "New York"),
    ("37", "nc", "North Carolina"), ("38", "nd", "North Dakota"), ("39", "oh", "Ohio"),
    ("40", "ok", "Oklahoma"), ("41", "or", "Oregon"), ("42", "pa", "Pennsylvania"),
    ("44", "ri", "Rhode Island"), ("45", "sc", "South Carolina"), ("46", "sd", "South Dakota"),
    ("47", "tn", "Tennessee"), ("48", "tx", "Texas"), ("49", "ut", "Utah"),
    ("50", "vt", "Vermont"), ("51", "va", "Virginia"), ("53", "wa", "Washington"),
    ("54", "wv", "West Virginia"), ("55", "wi", "Wisconsin"), ("56", "wy", "Wyoming"),
]

WEIGHT_COLS = ["PWGTP"] + [f"PWGTP{r}" for r in range(1, 81)]
H_COLS = ["SERIALNO", "STATE", "PUMA", "TYPEHUGQ", "NP", "VEH"]
P_COLS = ["SERIALNO", "SPORDER", "STATE", "PUMA", "AGEP", "RELSHIPP", "DIS", "DPHY", "DOUT", "DEYE"] + WEIGHT_COLS

COHORTS = [
    "pop_65plus_cd",
    "solo_65plus",
    "solo_noveh_65plus",
    "primary_dphy",
    "sec_dout",
    "sec_deye",
    "sec_dis",
    "sec_dphy_or_dout",
]

INTERSECTION_GROUPS = [
    ("primary_dphy", "Primary: Ambulatory difficulty (DPHY=1)"),
    ("sec_dout", "Secondary: Independent living difficulty (DOUT=1)"),
    ("sec_deye", "Secondary: Vision difficulty (DEYE=1)"),
    ("sec_dis", "Secondary: Any disability (DIS=1)"),
    ("sec_dphy_or_dout", "Secondary: Ambulatory or independent living difficulty (DPHY=1 or DOUT=1)"),
]

DENOMINATOR_LABELS = {
    "pop_65plus_cd": "Community-dwelling adults 65+ (TYPEHUGQ=1, AGEP>=65)",
    "solo_65plus": "Community-dwelling adults 65+ living alone (TYPEHUGQ=1, NP=1, RELSHIPP=20)",
    "solo_noveh_65plus": "Community-dwelling adults 65+ living alone with no household vehicle (VEH=0)",
}

AGE_BANDS = [
    ("65+", 65, 999),
    ("65-74", 65, 74),
    ("75-84", 75, 84),
    ("85+", 85, 999),
]


def _read_zip_csvs(zip_path: str, usecols: List[str], dtypes: Dict[str, Any]) -> pd.DataFrame:
    dfs = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        csv_members = sorted(m for m in zf.namelist() if m.lower().endswith(".csv"))
        if not csv_members:
            raise RuntimeError(f"No CSV member in {zip_path}")
        for member in csv_members:
            with zf.open(member, "r") as fh:
                df = pd.read_csv(fh, usecols=usecols, dtype=dtypes, low_memory=False)
                dfs.append(df)
    return dfs[0] if len(dfs) == 1 else pd.concat(dfs, ignore_index=True)


def _new_acc() -> Dict[str, Tuple[np.ndarray, int]]:
    return {c: (np.zeros(81, dtype=np.int64), 0) for c in COHORTS}


def _add_to_acc(acc: Dict[str, Tuple[np.ndarray, int]], masks: Dict[str, np.ndarray], wmat: np.ndarray) -> None:
    for c in COHORTS:
        m = masks[c]
        cnt = int(m.sum())
        if cnt > 0:
            wsum, nprev = acc[c]
            wsum += wmat[m].sum(axis=0, dtype=np.int64)
            acc[c] = (wsum, nprev + cnt)


def _build_masks(df: pd.DataFrame) -> Dict[str, np.ndarray]:
    m_cd = (df["TYPEHUGQ"].to_numpy() == 1) & (df["AGEP"].to_numpy() >= 65)
    m_solo = m_cd & (df["NP"].to_numpy() == 1) & (df["RELSHIPP"].to_numpy() == 20)
    m_noveh = m_solo & (df["VEH_INT"].to_numpy() == 0)
    dphy = df["DPHY_INT"].to_numpy() == 1
    dout = df["DOUT_INT"].to_numpy() == 1
    deye = df["DEYE_INT"].to_numpy() == 1
    dis = df["DIS_INT"].to_numpy() == 1
    return {
        "pop_65plus_cd": m_cd,
        "solo_65plus": m_solo,
        "solo_noveh_65plus": m_noveh,
        "primary_dphy": m_noveh & dphy,
        "sec_dout": m_noveh & dout,
        "sec_deye": m_noveh & deye,
        "sec_dis": m_noveh & dis,
        "sec_dphy_or_dout": m_noveh & (dphy | dout),
    }


def _evaluate_geography_rows(
    geo_prefix: Dict[str, Any],
    acc: Dict[str, Tuple[np.ndarray, int]],
) -> List[Dict[str, Any]]:
    rows = []

    # 1. Context denominator counts
    for cid in ("pop_65plus_cd", "solo_65plus", "solo_noveh_65plus"):
        w, n = acc[cid]
        res = sw.evaluate_count(w, n)
        rows.append({
            **geo_prefix,
            "metric_id": f"{cid}_count",
            "metric_category": "context_denominator",
            "metric_label": DENOMINATOR_LABELS[cid],
            "estimate_type": res["estimate_type"],
            "estimate": res["estimate"],
            "se": res["se"],
            "moe90": res["moe90"],
            "ci95_low": res["ci95_low"],
            "ci95_high": res["ci95_high"],
            "cv": res["cv"],
            "n_num": res["n_num"],
            "n_den": "",
            "tier": res["tier"],
            "edge_flag": res["edge_flag"],
            "display_estimate": res["display_estimate"],
            "display_moe90": res["display_moe90"],
            "complementary_suppressed": "no",
        })

    # 2. Primary & secondary intersection groups (count + 3 shares each)
    for gid, glabel in INTERSECTION_GROUPS:
        wg, ng = acc[gid]
        rc = sw.evaluate_count(wg, ng)
        rows.append({
            **geo_prefix,
            "metric_id": f"{gid}_count",
            "metric_category": "primary_intersection" if gid == "primary_dphy" else "secondary_intersection",
            "metric_label": f"{glabel} — Count",
            "estimate_type": rc["estimate_type"],
            "estimate": rc["estimate"],
            "se": rc["se"],
            "moe90": rc["moe90"],
            "ci95_low": rc["ci95_low"],
            "ci95_high": rc["ci95_high"],
            "cv": rc["cv"],
            "n_num": rc["n_num"],
            "n_den": "",
            "tier": rc["tier"],
            "edge_flag": rc["edge_flag"],
            "display_estimate": rc["display_estimate"],
            "display_moe90": rc["display_moe90"],
            "complementary_suppressed": "no",
        })

        for den_id, den_short in (
            ("pop_65plus_cd", "Share of community-dwelling 65+"),
            ("solo_65plus", "Share of living-alone 65+"),
            ("solo_noveh_65plus", "Share of living-alone 65+ with no vehicle"),
        ):
            wd, nd = acc[den_id]
            rs = sw.evaluate_share(wg, wd, ng, nd)
            rows.append({
                **geo_prefix,
                "metric_id": f"{gid}_share_of_{den_id}",
                "metric_category": "primary_intersection" if gid == "primary_dphy" else "secondary_intersection",
                "metric_label": f"{glabel} — {den_short}",
                "estimate_type": rs["estimate_type"],
                "estimate": rs["estimate"],
                "se": rs["se"],
                "moe90": rs["moe90"],
                "ci95_low": rs["ci95_low"],
                "ci95_high": rs["ci95_high"],
                "cv": rs["cv"],
                "n_num": rs["n_num"],
                "n_den": rs["n_den"],
                "tier": rs["tier"],
                "edge_flag": rs["edge_flag"],
                "display_estimate": rs["display_estimate"],
                "display_moe90": rs["display_moe90"],
                "complementary_suppressed": "no",
            })

    return rows


def main() -> None:
    t0 = time.time()
    pin = sw.verify_pbstats_pin()
    print(f"Verified pbstats v{pin['version']} tree_sha256={pin['tree_sha256']}", flush=True)

    # Load verified PUMA -> 179 metro map
    puma_to_cbsa: Dict[str, str] = {}
    cbsa_meta: Dict[str, Dict[str, Any]] = {}
    with open(PUMA_MAP_CSV, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            sp = r["state_puma"]
            c = r["cbsa"]
            puma_to_cbsa[sp] = c
            if c not in cbsa_meta:
                cbsa_meta[c] = {
                    "cbsa": c,
                    "cbsa_title": r["cbsa_title"],
                    "cbsa_pop2020": int(r["cbsa_pop2020"]),
                    "cbsa_coverage": r["cbsa_coverage"],
                    "assigned_pumas": int(r["cbsa_assigned_pumas"]),
                    "connecticut_cbsa": r["connecticut_cbsa"],
                }
    assert len(cbsa_meta) == 179, f"Expected 179 metros, got {len(cbsa_meta)}"
    assert len(puma_to_cbsa) == 1417, f"Expected 1417 assigned PUMAs, got {len(puma_to_cbsa)}"

    # Accumulators
    state_accs: Dict[str, Dict[str, Tuple[np.ndarray, int]]] = {}
    nat_accs: Dict[str, Dict[str, Tuple[np.ndarray, int]]] = {band: _new_acc() for band, _, _ in AGE_BANDS}
    metro_accs: Dict[str, Dict[str, Tuple[np.ndarray, int]]] = {c: _new_acc() for c in cbsa_meta}
    seen_assigned_pumas = set()
    state_qa: List[Dict[str, Any]] = []

    h_dtypes = {"SERIALNO": str, "STATE": str, "PUMA": str, "TYPEHUGQ": "int64", "NP": "int64", "VEH": str}
    p_dtypes: Dict[str, Any] = {
        "SERIALNO": str, "SPORDER": str, "STATE": str, "PUMA": str,
        "AGEP": "int64", "RELSHIPP": "int64", "DIS": str, "DPHY": str, "DOUT": str, "DEYE": str,
    }
    for wc in WEIGHT_COLS:
        p_dtypes[wc] = "int64"

    for idx, (fips, abbr, name) in enumerate(JURISDICTIONS, 1):
        ts = time.time()
        hz = os.path.join(CACHE_DIR, f"csv_h{abbr}.zip")
        pz = os.path.join(CACHE_DIR, f"csv_p{abbr}.zip")

        hdf = _read_zip_csvs(hz, H_COLS, h_dtypes)
        pdf = _read_zip_csvs(pz, P_COLS, p_dtypes)

        # Normalize STATE/PUMA strings
        hdf["STATE"] = hdf["STATE"].str.strip().str.zfill(2)
        hdf["PUMA"] = hdf["PUMA"].str.strip().str.zfill(5)
        pdf["STATE"] = pdf["STATE"].str.strip().str.zfill(2)
        pdf["PUMA"] = pdf["PUMA"].str.strip().str.zfill(5)

        # Join integrity assertions
        dup_h = int(hdf["SERIALNO"].duplicated().sum())
        dup_p = int(pdf.duplicated(subset=["SERIALNO", "SPORDER"]).sum())
        missing_w = int(pdf[WEIGHT_COLS].isna().sum().sum())
        bad_state_h = int((hdf["STATE"] != fips).sum())
        bad_state_p = int((pdf["STATE"] != fips).sum())
        assert dup_h == 0, f"{abbr}: {dup_h} duplicate housing SERIALNO"
        assert dup_p == 0, f"{abbr}: {dup_p} duplicate person (SERIALNO, SPORDER)"
        assert missing_w == 0, f"{abbr}: {missing_w} missing replicate weights"
        assert bad_state_h == 0 and bad_state_p == 0, f"{abbr}: unexpected STATE code"

        merged = pdf.merge(
            hdf,
            on="SERIALNO",
            how="left",
            suffixes=("_p", "_h"),
            validate="many_to_one",
        )
        unmatched = int(merged["TYPEHUGQ"].isna().sum())
        state_mm = int((merged["STATE_p"] != merged["STATE_h"]).sum())
        puma_mm = int((merged["PUMA_p"] != merged["PUMA_h"]).sum())
        assert unmatched == 0, f"{abbr}: {unmatched} unmatched SERIALNO"
        assert state_mm == 0, f"{abbr}: {state_mm} STATE join mismatches"
        assert puma_mm == 0, f"{abbr}: {puma_mm} PUMA join mismatches"

        # Filter to 65+ housing-unit records for cohort processing (keeps memory tiny and fast)
        # First verify disability fields have zero unexpected nulls among 65+ housing-unit records
        cd65 = merged[(merged["TYPEHUGQ"] == 1) & (merged["AGEP"] >= 65)].copy()
        cd65["VEH_INT"] = pd.to_numeric(cd65["VEH"], errors="coerce").fillna(-1).astype(np.int64)
        for col in ("DPHY", "DOUT", "DEYE", "DIS"):
            cd65[f"{col}_INT"] = pd.to_numeric(cd65[col], errors="coerce").fillna(-1).astype(np.int64)
            invalid_d = int((~cd65[f"{col}_INT"].isin([1, 2])).sum())
            assert invalid_d == 0, f"{abbr}: {invalid_d} invalid {col} values in 65+ housing units"

        wmat = cd65[WEIGHT_COLS].to_numpy(dtype=np.int64)
        masks_all = _build_masks(cd65)

        # State accumulator (65+)
        st_acc = _new_acc()
        _add_to_acc(st_acc, masks_all, wmat)
        state_accs[fips] = st_acc

        # National accumulators (65+ and age bands)
        _add_to_acc(nat_accs["65+"], masks_all, wmat)
        ages = cd65["AGEP"].to_numpy()
        for band, lo, hi in AGE_BANDS[1:]:
            bmask = (ages >= lo) & (ages <= hi)
            sub_masks = {c: masks_all[c] & bmask for c in COHORTS}
            _add_to_acc(nat_accs[band], sub_masks, wmat)

        # Metro accumulators (assigned PUMAs only)
        state_pumas = (cd65["STATE_p"] + cd65["PUMA_p"]).to_numpy()
        cbsa_col = np.array([puma_to_cbsa.get(sp, "") for sp in state_pumas], dtype=object)
        for sp in set(state_pumas):
            if sp in puma_to_cbsa:
                seen_assigned_pumas.add(sp)
        present_cbsas = sorted({c for c in cbsa_col if c != ""})
        for cbsa in present_cbsas:
            cmask = cbsa_col == cbsa
            sub_masks = {c: masks_all[c] & cmask for c in COHORTS}
            _add_to_acc(metro_accs[cbsa], sub_masks, wmat)

        dt = time.time() - ts
        state_qa.append({
            "state_fips": fips,
            "state_abbr": abbr.upper(),
            "state_name": name,
            "housing_rows": int(len(hdf)),
            "person_rows": int(len(pdf)),
            "cd_65plus_rows": int(len(cd65)),
            "unmatched_serialno": unmatched,
            "state_mismatch": state_mm,
            "puma_mismatch": puma_mm,
            "dup_housing_serialno": dup_h,
            "dup_person_key": dup_p,
            "missing_replicate_weights": missing_w,
            "primary_dphy_n": int(st_acc["primary_dphy"][1]),
            "primary_dphy_weighted": int(st_acc["primary_dphy"][0][0]),
            "elapsed_sec": round(dt, 2),
        })
        if idx % 10 == 0 or idx == 51:
            print(f"Processed {idx}/51: {name} ({len(pdf):,} persons, {len(cd65):,} CD 65+, {dt:.1f}s)", flush=True)

    # Reconciliation checks
    max_abs_diff = 0
    for c in COHORTS:
        sum_states_w = sum(state_accs[f][c][0] for f in state_accs)
        sum_states_n = sum(state_accs[f][c][1] for f in state_accs)
        diff = int(np.max(np.abs(nat_accs["65+"][c][0] - sum_states_w)))
        assert diff == 0, f"National != sum(states) weight diff={diff} for {c}"
        assert nat_accs["65+"][c][1] == sum_states_n, f"National != sum(states) n for {c}"
        max_abs_diff = max(max_abs_diff, diff)

        # Also check National 65+ == sum(age bands)
        sum_bands_w = sum(nat_accs[b][c][0] for b, _, _ in AGE_BANDS[1:])
        sum_bands_n = sum(nat_accs[b][c][1] for b, _, _ in AGE_BANDS[1:])
        diff_b = int(np.max(np.abs(nat_accs["65+"][c][0] - sum_bands_w)))
        assert diff_b == 0, f"National 65+ != sum(age bands) for {c}"
        assert nat_accs["65+"][c][1] == sum_bands_n, f"National 65+ n != sum(age bands) for {c}"

    missing_pumas = sorted(set(puma_to_cbsa.keys()) - seen_assigned_pumas)
    assert len(missing_pumas) == 0, f"Missing assigned PUMAs in PUMS: {missing_pumas[:10]}"

    # Generate National table
    nat_rows = []
    for band, _, _ in AGE_BANDS:
        nat_rows.extend(_evaluate_geography_rows({
            "geography_level": "National",
            "geo_id": "US",
            "geo_name": "United States (50 states + DC)",
            "age_group": band,
        }, nat_accs[band]))

    # Generate State table (alphabetical by state_name per Section 6)
    state_rows = []
    for fips, abbr, name in sorted(JURISDICTIONS, key=lambda x: x[2]):
        state_rows.extend(_evaluate_geography_rows({
            "geography_level": "State",
            "state_fips": fips,
            "state_abbr": abbr.upper(),
            "geo_name": name,
            "age_group": "65+",
        }, state_accs[fips]))

    # Complementary suppression check for State counts (51 states sum to National)
    comp_supp_log = []
    count_metric_ids = [f"{c}_count" for c in COHORTS]
    for mid in count_metric_ids:
        m_rows = [r for r in state_rows if r["metric_id"] == mid]
        suppressed = [r for r in m_rows if r["tier"] == "Suppressed"]
        if len(suppressed) == 1:
            # Withhold smallest non-suppressed state's display value to prevent recovery by subtraction
            non_supp = sorted([r for r in m_rows if r["tier"] != "Suppressed"], key=lambda r: r["estimate"])
            target = non_supp[0]
            target["complementary_suppressed"] = "yes"
            target["display_estimate"] = "— (complementary suppression)"
            target["display_moe90"] = "—"
            comp_supp_log.append({
                "table": "state",
                "metric_id": mid,
                "primary_suppressed_geo": suppressed[0]["geo_name"],
                "complementary_suppressed_geo": target["geo_name"],
            })

    # Generate Metro table (179 qualifying metropolitan CBSAs, sorted by 2020 pop descending)
    metro_rows = []
    for cbsa, meta in sorted(cbsa_meta.items(), key=lambda kv: (-kv[1]["cbsa_pop2020"], kv[0])):
        metro_rows.extend(_evaluate_geography_rows({
            "geography_level": "Metro_PUMA_Approximation",
            "cbsa": cbsa,
            "cbsa_title": meta["cbsa_title"],
            "geography_label": f"Assigned PUMAs approximating {meta['cbsa_title']}",
            "cbsa_pop2020": meta["cbsa_pop2020"],
            "cbsa_coverage_2020": meta["cbsa_coverage"],
            "assigned_pumas": meta["assigned_pumas"],
            "connecticut_cbsa": meta["connecticut_cbsa"],
            "puma_conversion_note": "Inherits Census 2010->2020 PUMA conversion for 2020-2021 records (WD-3)",
            "age_group": "65+",
        }, metro_accs[cbsa]))

    # Write CSVs
    def _write_csv(path: str, rows: List[Dict[str, Any]]) -> None:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    nat_csv = os.path.join(TABLES_DIR, "national_summary_2020_2024.csv")
    state_csv = os.path.join(TABLES_DIR, "state_estimates_50_plus_dc_2020_2024.csv")
    metro_csv = os.path.join(TABLES_DIR, "metro_estimates_179_cbsa_2020_2024.csv")
    _write_csv(nat_csv, nat_rows)
    _write_csv(state_csv, state_rows)
    _write_csv(metro_csv, metro_rows)

    # Reliability tier counts summary
    def _tier_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        c_all = collections.Counter(r["tier"] for r in rows)
        c_prim_cnt = collections.Counter(r["tier"] for r in rows if r["metric_id"] == "primary_dphy_count")
        c_prim_sh = collections.Counter(r["tier"] for r in rows if r["metric_id"].startswith("primary_dphy_share_"))
        c_flags = collections.Counter(r["edge_flag"] for r in rows if r["edge_flag"])
        return {
            "total_rows": len(rows),
            "all_metrics_tiers": dict(c_all),
            "primary_dphy_count_tiers": dict(c_prim_cnt),
            "primary_dphy_shares_tiers": dict(c_prim_sh),
            "edge_flags": dict(c_flags),
        }

    qa_report = {
        "generated_local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "protocol": "WHEN_DRIVING_PROTOCOL_DRAFT2_2026-12-27.md",
        "protocol_sha256": "50bbf3c19bdbb759c2493096dd2a7c3a61e7f42a0dae9db2dbb1ed04bcdbfcb0",
        "pbstats_pin_info": pin,
        "jurisdictions_processed": len(state_qa),
        "total_housing_rows": sum(s["housing_rows"] for s in state_qa),
        "total_person_rows": sum(s["person_rows"] for s in state_qa),
        "total_cd_65plus_rows": sum(s["cd_65plus_rows"] for s in state_qa),
        "total_unmatched_serialno": sum(s["unmatched_serialno"] for s in state_qa),
        "total_state_mismatches": sum(s["state_mismatch"] for s in state_qa),
        "total_puma_mismatches": sum(s["puma_mismatch"] for s in state_qa),
        "total_dup_housing_serialno": sum(s["dup_housing_serialno"] for s in state_qa),
        "total_dup_person_keys": sum(s["dup_person_key"] for s in state_qa),
        "total_missing_replicate_weights": sum(s["missing_replicate_weights"] for s in state_qa),
        "national_vs_sum_of_51_states_max_abs_weight_diff": max_abs_diff,
        "qualifying_metros_processed": len(cbsa_meta),
        "assigned_pumas_expected": len(puma_to_cbsa),
        "assigned_pumas_observed_in_pums": len(seen_assigned_pumas),
        "complementary_suppression_applied": comp_supp_log,
        "tier_summaries": {
            "national": _tier_summary(nat_rows),
            "state": _tier_summary(state_rows),
            "metro": _tier_summary(metro_rows),
        },
        "elapsed_total_sec": round(time.time() - t0, 2),
        "per_state_qa": state_qa,
    }

    qa_json = os.path.join(LOGS_DIR, "reconciliation_and_qa_checks.json")
    with open(qa_json, "w", encoding="utf-8") as fh:
        json.dump(qa_report, fh, indent=2)

    print(f"DONE in {qa_report['elapsed_total_sec']}s!")
    print(f"  National rows: {len(nat_rows)} -> {nat_csv}")
    print(f"  State rows:    {len(state_rows)} -> {state_csv}")
    print(f"  Metro rows:    {len(metro_rows)} -> {metro_csv}")
    print(f"  Max abs diff (National vs sum of 51 states across all 81 weights): {max_abs_diff}")
    print(f"  Complementary suppression events: {len(comp_supp_log)}")
    print(f"  QA JSON:       {qa_json}")


if __name__ == "__main__":
    main()
