#!/usr/bin/env python3
"""Record the licence of each upstream application in the ABSENTIA seed list, at the FIXED commit.

Only a heuristic licence label, the licence-file URL and its SHA-256 are stored; licence texts
are not copied. Labels are keyword heuristics and must be confirmed by a human (column
`human_confirmed` starts as "no").
"""
from __future__ import annotations
import csv, hashlib, sys, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "benchmarks/metadata/_cache/absentia_bac_bench/data/instances.csv"
OUT = ROOT / "benchmarks/metadata/upstream_licences.csv"
CANDIDATES = ["LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING", "LICENSE.rst", "license", "license.md"]
RULES = [  # order matters
    ("AGPL-3.0", ["GNU AFFERO GENERAL PUBLIC LICENSE"]),
    ("LGPL", ["GNU LESSER GENERAL PUBLIC LICENSE"]),
    ("GPL-3.0", ["GNU GENERAL PUBLIC LICENSE", "Version 3"]),
    ("GPL-2.0", ["GNU GENERAL PUBLIC LICENSE", "Version 2"]),
    ("Apache-2.0", ["Apache License", "Version 2.0"]),
    ("MIT", ["Permission is hereby granted, free of charge"]),
    ("BSD-3-Clause", ["Redistribution and use in source and binary forms", "Neither the name"]),
    ("BSD-2-Clause", ["Redistribution and use in source and binary forms"]),
    ("Sustainable Use License", ["Sustainable Use License"]),
    ("Elastic-2.0", ["Elastic License 2.0"]),
    ("BUSL-1.1", ["Business Source License"]),
]


def label(text: str) -> str:
    hits = [name for name, keys in RULES if all(k.lower() in text.lower() for k in keys)]
    if not hits:
        return "UNRECOGNISED"
    if len(hits) > 1 and hits[0] != "BSD-3-Clause":
        return hits[0] + " (+other terms present; check)"
    return hits[0]


def main() -> int:
    rows = list(csv.DictReader(open(SEED)))
    seen, out = set(), []
    for r in rows:
        key = (r["repo"], r["fixed_commit"])
        if key in seen:
            continue
        seen.add(key)
        owner_repo = r["repo"].removeprefix("https://github.com/")
        found = None
        for name in CANDIDATES:
            url = f"https://raw.githubusercontent.com/{owner_repo}/{r['fixed_commit']}/{name}"
            try:
                data = urllib.request.urlopen(url, timeout=30).read()
                found = (name, url, data)
                break
            except urllib.error.HTTPError:
                continue
        if found:
            name, url, data = found
            txt = data.decode("utf-8", "replace")
            out.append({"repo": r["repo"], "fixed_commit": r["fixed_commit"], "licence_file": name,
                        "licence_heuristic": label(txt), "licence_sha256": hashlib.sha256(data).hexdigest(),
                        "url": url, "human_confirmed": "no"})
        else:
            out.append({"repo": r["repo"], "fixed_commit": r["fixed_commit"], "licence_file": "NOT FOUND",
                        "licence_heuristic": "NOT FOUND (check repository manually)", "licence_sha256": "",
                        "url": "", "human_confirmed": "no"})
        print(out[-1]["repo"], "->", out[-1]["licence_heuristic"])
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
