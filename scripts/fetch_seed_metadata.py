#!/usr/bin/env python3
"""Fetch the public seed metadata of the two BAC benchmarks into a LOCAL, git-ignored cache.

Neither repository states a licence (checked 2026-11-21), so their files are NOT committed or
redistributed by AuthLineage. This script downloads them, pinned to a repository commit, for
private research use, and records SHA-256 hashes so the exact input is traceable.
"""
from __future__ import annotations
import hashlib, json, sys, urllib.request
from pathlib import Path

SOURCES = {
    "absentia_bac_bench": {
        "repo": "https://github.com/avduarte333/Absentia",
        "commit": "80e30361ebe3d6a779886ecb42a8ecbe7e75a561",
        "files": ["data/instances.csv", "data/authz_instances.jsonl", "data/README.md", "README.md"],
    },
    "liu_bac_bench": {
        "repo": "https://github.com/TianMaXingK/BAC-BENCH",
        "commit": "7a0022e2ccf1fe103adf2d7c9b2847dada6b930a",
        "files": ["README.md"],
    },
}
CACHE = Path(__file__).resolve().parents[1] / "benchmarks" / "metadata" / "_cache"


def raw_url(repo: str, commit: str, path: str) -> str:
    owner_repo = repo.removeprefix("https://github.com/")
    return f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{path}"


def main() -> int:
    record = {}
    for key, s in SOURCES.items():
        for f in s["files"]:
            url = raw_url(s["repo"], s["commit"], f)
            dest = CACHE / key / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = urllib.request.urlopen(url, timeout=60).read()
            dest.write_bytes(data)
            record[f"{key}/{f}"] = {"url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
            print(f"fetched {key}/{f} ({len(data)} bytes)")
    (CACHE / "fetch_record.json").write_text(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
