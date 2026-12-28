"""Thin SDR aggregation & Section 5.1 (WD-4) wrapper calling frozen pbstats v0.1.0 unchanged.

Protocol: When Driving Is No Longer an Option (Draft 2, locked Dec 27, 2026).
Pinned statistics module: /workspace/point-beyond-research/statistics-module (pbstats v0.1.0).
"""
from __future__ import annotations

import math
import sys
from typing import Any, Dict, Sequence

PBSTATS_SRC = "/workspace/point-beyond-research/statistics-module/src"
if PBSTATS_SRC not in sys.path:
    sys.path.insert(0, PBSTATS_SRC)

import pbstats  # noqa: E402

EXPECTED_PBSTATS_VERSION = "0.1.0"
EXPECTED_TREE_SHA256 = "d43ca6310a77ba421fab5043f49c2c409558857f7b83641708e1d24249ed92ec"
EXPECTED_GIT_COMMIT = "873f0623a2b97095ddab54a3a45b50439fdf0522"

TIER_RANK = {
    "Suppressed": 0,
    "Indicative": 1,
    "Reported": 2,
}
RANK_TO_TIER = {v: k for k, v in TIER_RANK.items()}


def verify_pbstats_pin() -> Dict[str, Any]:
    """Verify pbstats v0.1.0 pin matches locked Protocol Draft 2."""
    info = pbstats.pin_info()
    if info.get("version") != EXPECTED_PBSTATS_VERSION:
        raise RuntimeError(f"pbstats version mismatch: {info.get('version')} != {EXPECTED_PBSTATS_VERSION}")
    if info.get("tree_sha256") != EXPECTED_TREE_SHA256:
        raise RuntimeError(f"pbstats tree_sha256 mismatch: {info.get('tree_sha256')} != {EXPECTED_TREE_SHA256}")
    if info.get("git_commit") != EXPECTED_GIT_COMMIT:
        raise RuntimeError(f"pbstats git_commit mismatch: {info.get('git_commit')} != {EXPECTED_GIT_COMMIT}")
    return info


def strictest_tier(*tiers: str) -> str:
    """Return the strictest SMR_2026 tier (Suppressed < Indicative < Reported)."""
    for t in tiers:
        if t not in TIER_RANK:
            raise ValueError(f"Unknown SMR_2026 tier: {t!r}")
    return RANK_TO_TIER[min(TIER_RANK[t] for t in tiers)]


def evaluate_count(values_81: Sequence[float], n_unweighted: int) -> Dict[str, Any]:
    """Evaluate a weighted count using frozen pbstats v0.1.0 (Section 5)."""
    vals = [float(v) for v in values_81]
    if len(vals) != 81:
        raise ValueError(f"Expected 81 values (full + 80 replicates), got {len(vals)}")
    if n_unweighted < 0:
        raise ValueError(f"n_unweighted must be >= 0, got {n_unweighted}")

    est = vals[0]
    se = pbstats.sdr_se(vals)
    moe90 = pbstats.moe90(vals)
    ci95_low = est - 1.96 * se
    ci95_high = est + 1.96 * se
    cv_val = pbstats.cv(vals)
    cls = pbstats.classify("SMR_2026", n_unweighted, cv_val)
    tier = cls.label

    if tier == "Suppressed":
        disp_est = "— (sample too small)"
        disp_moe90 = "—"
        flag = "zero-count" if (est == 0.0 and n_unweighted == 0) else ""
    else:
        r_est = int(pbstats.round_for_display(est, 0))
        r_moe = int(pbstats.round_for_display(moe90, 0))
        disp_est = f"{r_est:,}"
        disp_moe90 = f"±{r_moe:,}"
        if tier == "Indicative":
            disp_est = f"{disp_est} (indicative only; do not quote on its own)"
        flag = ""

    return {
        "estimate_type": "count",
        "estimate": est,
        "se": se,
        "moe90": moe90,
        "ci95_low": ci95_low,
        "ci95_high": ci95_high,
        "cv": cv_val,
        "n_num": int(n_unweighted),
        "n_den": None,
        "tier": tier,
        "edge_flag": flag,
        "display_estimate": disp_est,
        "display_moe90": disp_moe90,
    }


def evaluate_share(
    num_values_81: Sequence[float],
    den_values_81: Sequence[float],
    n_num: int,
    n_den: int,
) -> Dict[str, Any]:
    """Evaluate a share p = N / D under frozen pbstats v0.1.0 + Section 5.1 (WD-4) rules.

    Step 1 — Denominator validity:
      If D <= 0 or any replicate D_r <= 0 (r = 1..80):
        flag = "invalid replicate denominator", tier = "Suppressed", sdr_se is NOT called.
    Zero-estimate cells (N = 0):
      If Step 1 fails or n_den < 30:
        tier = "Suppressed", display = "— (sample too small)", no zero-count statement.
      If Step 1 passes and n_den >= 30:
        flag = "zero-count", tier = "Suppressed".
        If every replicate N_r == 0: SE = 0.0; else SE = sdr_se(shares).
        CV = None. Display = "— (sample too small; zero sample count)".
    Step 2 & 3 — Component tiers (when Step 1 passes and N != 0):
      num_tier   = classify("SMR_2026", n_num, cv(num_values_81))
      den_tier   = classify("SMR_2026", n_den, cv(den_values_81))
      share_tier = classify("SMR_2026", n_num, cv(share_values_81))
      final_tier = strictest_tier(num_tier, den_tier, share_tier)
    """
    nvals = [float(v) for v in num_values_81]
    dvals = [float(v) for v in den_values_81]
    if len(nvals) != 81 or len(dvals) != 81:
        raise ValueError("Expected 81 values for both numerator and denominator")
    if n_num < 0 or n_den < 0:
        raise ValueError("Unweighted counts must be >= 0")

    # Step 1: Denominator validity (D <= 0 or any D_r <= 0)
    if dvals[0] <= 0.0 or any(d <= 0.0 for d in dvals[1:]):
        return {
            "estimate_type": "share",
            "estimate": None,
            "se": None,
            "moe90": None,
            "ci95_low": None,
            "ci95_high": None,
            "cv": None,
            "n_num": int(n_num),
            "n_den": int(n_den),
            "tier": "Suppressed",
            "edge_flag": "invalid replicate denominator",
            "display_estimate": "— (sample too small)",
            "display_moe90": "—",
        }

    # Safe to form replicate shares since D > 0 and all D_r > 0
    share_vals = [nvals[i] / dvals[i] for i in range(81)]
    est = share_vals[0]

    # Zero-estimate cell handling (N == 0)
    if nvals[0] == 0.0:
        if n_den < 30:
            # Small denominator: Suppressed, no zero-count statement
            return {
                "estimate_type": "share",
                "estimate": 0.0,
                "se": None,
                "moe90": None,
                "ci95_low": None,
                "ci95_high": None,
                "cv": None,
                "n_num": int(n_num),
                "n_den": int(n_den),
                "tier": "Suppressed",
                "edge_flag": "",
                "display_estimate": "— (sample too small)",
                "display_moe90": "—",
            }
        # Step 1 passed and n_den >= 30: flagged "zero-count", remains Suppressed
        if all(v == 0.0 for v in nvals[1:]):
            se = 0.0
        else:
            se = pbstats.sdr_se(share_vals)
        moe90 = 1.645 * se
        return {
            "estimate_type": "share",
            "estimate": 0.0,
            "se": se,
            "moe90": moe90,
            "ci95_low": 0.0 - 1.96 * se,
            "ci95_high": 0.0 + 1.96 * se,
            "cv": None,
            "n_num": int(n_num),
            "n_den": int(n_den),
            "tier": "Suppressed",
            "edge_flag": "zero-count",
            "display_estimate": "— (sample too small; zero sample count)",
            "display_moe90": "—",
        }

    # Step 2: Component tiers using frozen pbstats v0.1.0 (all unrounded)
    se = pbstats.sdr_se(share_vals)
    moe90 = pbstats.moe90(share_vals)
    ci95_low = est - 1.96 * se
    ci95_high = est + 1.96 * se
    cv_share = pbstats.cv(share_vals)
    cv_num = pbstats.cv(nvals)
    cv_den = pbstats.cv(dvals)

    num_tier = pbstats.classify("SMR_2026", n_num, cv_num).label
    den_tier = pbstats.classify("SMR_2026", n_den, cv_den).label
    share_tier = pbstats.classify("SMR_2026", n_num, cv_share).label

    # Step 3: Strictest of the three tiers
    tier = strictest_tier(num_tier, den_tier, share_tier)

    if tier == "Suppressed":
        disp_est = "— (sample too small)"
        disp_moe90 = "—"
    else:
        pct = pbstats.round_for_display(est * 100.0, 1)
        moe_pct = pbstats.round_for_display(moe90 * 100.0, 1)
        disp_est = f"{pct:.1f}%"
        disp_moe90 = f"±{moe_pct:.1f} pp"
        if tier == "Indicative":
            disp_est = f"{disp_est} (indicative only; do not quote on its own)"

    return {
        "estimate_type": "share",
        "estimate": est,
        "se": se,
        "moe90": moe90,
        "ci95_low": ci95_low,
        "ci95_high": ci95_high,
        "cv": cv_share,
        "n_num": int(n_num),
        "n_den": int(n_den),
        "tier": tier,
        "edge_flag": "",
        "display_estimate": disp_est,
        "display_moe90": disp_moe90,
        "num_tier": num_tier,
        "den_tier": den_tier,
        "share_tier": share_tier,
    }


def validate_and_classify_records(
    housing_rows: Sequence[Dict[str, Any]],
    person_rows: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Reference record-level join & cohort classifier (used in unit tests and schema checks)."""
    h_by_serial: Dict[str, Dict[str, Any]] = {}
    for h in housing_rows:
        sn = str(h["SERIALNO"])
        if sn in h_by_serial:
            raise ValueError(f"Duplicate housing SERIALNO: {sn}")
        h_by_serial[sn] = h

    seen_person_keys = set()
    counts = {
        "pop_65plus_cd": 0,
        "solo_65plus": 0,
        "solo_noveh_65plus": 0,
        "primary_dphy": 0,
        "sec_dout": 0,
        "sec_deye": 0,
        "sec_dis": 0,
        "sec_dphy_or_dout": 0,
    }
    for p in person_rows:
        sn = str(p["SERIALNO"])
        sp = str(p["SPORDER"])
        if (sn, sp) in seen_person_keys:
            raise ValueError(f"Duplicate (SERIALNO, SPORDER): {(sn, sp)}")
        seen_person_keys.add((sn, sp))
        if sn not in h_by_serial:
            raise ValueError(f"Unmatched person SERIALNO: {sn}")
        h = h_by_serial[sn]
        if str(p["STATE"]).zfill(2) != str(h["STATE"]).zfill(2):
            raise ValueError(f"STATE mismatch on {sn}")
        if str(p["PUMA"]).zfill(5) != str(h["PUMA"]).zfill(5):
            raise ValueError(f"PUMA mismatch on {sn}")
        for r in range(81):
            col = "PWGTP" if r == 0 else f"PWGTP{r}"
            if p.get(col) is None or str(p.get(col)).strip() == "":
                raise ValueError(f"Missing replicate weight {col} on {(sn, sp)}")

        typehugq = int(h["TYPEHUGQ"])
        agep = int(p["AGEP"])
        if typehugq != 1 or agep < 65:
            continue
        counts["pop_65plus_cd"] += 1

        np_val = int(h["NP"])
        relshipp = int(p["RELSHIPP"])
        if not (np_val == 1 and relshipp == 20):
            continue
        counts["solo_65plus"] += 1

        veh_raw = str(h.get("VEH", "")).strip()
        if veh_raw == "" or int(veh_raw) != 0:
            continue
        counts["solo_noveh_65plus"] += 1

        dphy = int(p["DPHY"]) == 1
        dout = int(p["DOUT"]) == 1
        deye = int(p["DEYE"]) == 1
        dis = int(p["DIS"]) == 1

        if dphy:
            counts["primary_dphy"] += 1
        if dout:
            counts["sec_dout"] += 1
        if deye:
            counts["sec_deye"] += 1
        if dis:
            counts["sec_dis"] += 1
        if dphy or dout:
            counts["sec_dphy_or_dout"] += 1

    return counts
