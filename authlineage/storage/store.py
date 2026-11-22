"""M8 — evidence store and report helpers (Phase 4 §E4).

Content-addressed JSON records with provenance. Deterministic: the same inputs under the same config
produce byte-identical files (sorted keys, fixed float formatting via json).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class Store:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._records: list[dict] = []

    def put(self, kind: str, record: dict) -> str:
        payload = {"kind": kind, **record}
        blob = json.dumps(payload, sort_keys=True).encode()
        cid = f"{kind}:{hashlib.sha256(blob).hexdigest()[:12]}"
        payload["_id"] = cid
        self._records.append(payload)
        return cid

    def write(self, name: str) -> Path:
        path = self.root / name
        path.write_text(json.dumps(self._records, sort_keys=True, indent=1))
        return path

    def checksum(self, name: str) -> str:
        return hashlib.sha256((self.root / name).read_bytes()).hexdigest()
