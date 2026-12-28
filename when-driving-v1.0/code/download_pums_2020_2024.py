"""Download all 51 jurisdictions (50 states + DC) 2020-2024 ACS 5-Year PUMS Housing & Person ZIPs.

Strict rules:
- Zero automatic retries (HTTPAdapter(max_retries=0)). Any non-200 or error halts immediately.
- Zero HTTP response headers or cookies saved (WD-6).
- Records exact URL, HTTP status, bytes, SHA-256, and timestamps to provenance/pums_2020_2024_zip_provenance.csv.
"""
from __future__ import annotations

import concurrent.futures
import csv
import datetime
import hashlib
import os
import sys
import requests
from requests.adapters import HTTPAdapter

BASE_URL = "https://www2.census.gov/programs-surveys/acs/data/pums/2024/5-Year"
CACHE_DIR = "/workspace/smr-when-driving-study/pums-2020-2024-cache"
PROV_CSV = "/workspace/smr-when-driving-study/execution-v1-2026-12-27/provenance/pums_2020_2024_zip_provenance.csv"

# 50 states + DC: (fips, postal_lower, name)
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


def download_one(task: tuple[str, str, str, str]) -> dict:
    fips, abbr, name, kind = task
    fname = f"csv_{kind}{abbr}.zip"
    url = f"{BASE_URL}/{fname}"
    dest = os.path.join(CACHE_DIR, fname)

    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=0))
    session.mount("http://", HTTPAdapter(max_retries=0))

    started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    resp = session.get(url, stream=True, timeout=(30, 300), headers={"User-Agent": "SeniorMedRides-Research/1.0"})
    status = resp.status_code
    if status != 200:
        raise RuntimeError(f"HTTP {status} for {url} (no retry)")

    h = hashlib.sha256()
    nbytes = 0
    tmp_dest = dest + ".part"
    with open(tmp_dest, "wb") as fh:
        for chunk in resp.iter_content(chunk_size=1024 * 1024):
            if chunk:
                fh.write(chunk)
                h.update(chunk)
                nbytes += len(chunk)
    os.replace(tmp_dest, dest)
    finished = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

    return {
        "state_fips": fips,
        "state_abbr": abbr.upper(),
        "state_name": name,
        "file_type": "housing" if kind == "h" else "person",
        "filename": fname,
        "url": url,
        "http_status": status,
        "bytes": nbytes,
        "sha256": h.hexdigest(),
        "started_local": started,
        "finished_local": finished,
    }


def main() -> None:
    os.makedirs(CACHE_DIR, exist_ok=True)
    tasks = [(fips, abbr, name, kind) for (fips, abbr, name) in JURISDICTIONS for kind in ("h", "p")]
    assert len(tasks) == 102

    results = []
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(download_one, t): t for t in tasks}
        for fut in concurrent.futures.as_completed(futs):
            t = futs[fut]
            try:
                rec = fut.result()
                results.append(rec)
                if len(results) % 10 == 0 or len(results) == 102:
                    print(f"Downloaded {len(results)}/102: latest {rec['filename']} ({rec['bytes']:,} B)", flush=True)
            except Exception as exc:
                errors.append((t, str(exc)))
                print(f"ERROR downloading {t}: {exc}", file=sys.stderr, flush=True)

    if errors:
        print(f"FATAL: {len(errors)} download(s) failed (zero retries policy). Halting.", file=sys.stderr)
        sys.exit(1)

    results.sort(key=lambda r: (r["state_fips"], r["file_type"]))
    with open(PROV_CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    total_bytes = sum(r["bytes"] for r in results)
    print(f"SUCCESS: 102/102 ZIPs downloaded ({total_bytes / (1024**3):.2f} GiB) -> {PROV_CSV}")


if __name__ == "__main__":
    main()
