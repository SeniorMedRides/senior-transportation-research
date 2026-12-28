"""Build and verify the locked PUMA(2020) -> 179 qualifying Metropolitan CBSA map.

Reads ONLY the frozen Protocol Draft 2 feasibility-evidence Census files (read-only)
and verifies 100% agreement with puma_cbsa_eligible_95_95_draft2.csv (Scenario A, majority-land CT split).
"""
from __future__ import annotations

import collections
import csv
import os
import openpyxl

FE_DIR = "/workspace/smr-when-driving-study/protocol-draft2-2026-12-27/feasibility-evidence"
OUT_CSV = "/workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/puma_to_179_metro_map.csv"

STATES = set(
    "01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 "
    "30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56".split()
)


def main() -> None:
    pop_tr = {}
    with open(os.path.join(FE_DIR, "CenPop2020_Mean_TR.txt"), encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["STATEFP"] in STATES:
                pop_tr[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = int(r["POPULATION"])

    puma_tr = {}
    with open(os.path.join(FE_DIR, "2020_Census_Tract_to_2020_PUMA.txt"), encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["STATEFP"] in STATES:
                puma_tr[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = r["STATEFP"] + r["PUMA5CE"]

    cbsa_of_county = {}
    cbsa_meta = {}
    wb = openpyxl.load_workbook(os.path.join(FE_DIR, "list1_2023.xlsx"), read_only=True)
    ws = wb.active
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i < 3 or row[0] is None:
            continue
        code = str(row[0]).strip()
        st = str(row[9]).strip().zfill(2)
        cty = str(row[10]).strip().zfill(3)
        if st not in STATES:
            continue
        cbsa_of_county[st + cty] = code
        cbsa_meta[code] = (str(row[3]).strip(), str(row[4]).strip())

    bg_parts = collections.defaultdict(list)
    with open(os.path.join(FE_DIR, "acs22_cousub22_blkgrp20_st09.txt"), encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            bg_parts[r["GEOID_BLKGRP_20"]].append(r)

    bg_pop = {}
    with open(os.path.join(FE_DIR, "CenPop2020_Mean_BG09.txt"), encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            bg_pop[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"] + r["BLKGRPCE"]] = int(r["POPULATION"])

    bg_pr = {}
    for g, parts in bg_parts.items():
        land = [p for p in parts if int(p["AREALAND_PART"]) > 0]
        if not land:
            bg_pr[g] = None
            continue
        land_by_pr = collections.Counter()
        for p in land:
            land_by_pr[p["GEOID_COUSUB_22"][:5]] += int(p["AREALAND_PART"])
        # Scenario A (locked): majority-land planning region
        bg_pr[g] = land_by_pr.most_common(1)[0][0]

    pc = collections.Counter()
    puma_pop = collections.Counter()
    cbsa_pop = collections.Counter()
    for t, p in puma_tr.items():
        if t.startswith("09"):
            continue
        c = cbsa_of_county.get(t[:5], "NONE")
        w = pop_tr[t]
        pc[(p, c)] += w
        puma_pop[p] += w
        if c != "NONE":
            cbsa_pop[c] += w

    for g, pr in bg_pr.items():
        if pr is None:
            continue
        p = puma_tr[g[:11]]
        c = cbsa_of_county.get(pr, "NONE")
        w = bg_pop[g]
        pc[(p, c)] += w
        puma_pop[p] += w
        if c != "NONE":
            cbsa_pop[c] += w

    pumas_by_cbsa = collections.defaultdict(set)
    for (p, c) in pc:
        if c != "NONE":
            pumas_by_cbsa[c].add(p)

    # Load locked Draft 2 eligible CSV (filter to Metropolitan Statistical Area -> 179)
    locked_metros = {}
    with open(os.path.join(FE_DIR, "puma_cbsa_eligible_95_95_draft2.csv"), encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["type"] == "Metropolitan Statistical Area":
                locked_metros[r["cbsa"]] = r

    assert len(locked_metros) == 179, f"Expected 179 locked metros, got {len(locked_metros)}"

    rows = []
    seen_pumas = set()
    for cbsa, meta_row in locked_metros.items():
        cp = cbsa_pop[cbsa]
        assigned = sorted(p for p in pumas_by_cbsa[cbsa] if pc[(p, cbsa)] / puma_pop[p] >= 0.95)
        covered = sum(pc[(p, cbsa)] for p in assigned)
        cov = covered / cp
        assert abs(cov - float(meta_row["coverage"])) < 1e-6, f"Coverage mismatch for {cbsa}"
        assert len(assigned) == int(meta_row["assigned_pumas"]), f"PUMA count mismatch for {cbsa}"
        assert cp == int(meta_row["pop2020"]), f"pop2020 mismatch for {cbsa}"
        for p in assigned:
            assert p not in seen_pumas, f"PUMA {p} assigned to >1 CBSA!"
            seen_pumas.add(p)
            rows.append({
                "state_fips": p[:2],
                "puma": p[2:],
                "state_puma": p,
                "cbsa": cbsa,
                "cbsa_title": meta_row["title"],
                "cbsa_pop2020": cp,
                "cbsa_coverage": f"{cov:.6f}",
                "cbsa_assigned_pumas": len(assigned),
                "connecticut_cbsa": meta_row["connecticut_cbsa"],
                "puma_pop2020": puma_pop[p],
                "puma_in_cbsa_pop2020": pc[(p, cbsa)],
                "puma_in_cbsa_share": f"{pc[(p, cbsa)] / puma_pop[p]:.6f}",
            })

    rows.sort(key=lambda r: (r["cbsa"], r["state_puma"]))
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"OK: Verified 179 qualifying metropolitan CBSAs, {len(rows)} unique assigned PUMAs -> {OUT_CSV}")


if __name__ == "__main__":
    main()
