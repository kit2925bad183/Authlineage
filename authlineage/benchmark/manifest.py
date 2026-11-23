"""Benchmark manifest generation, serialization, and validation (Phase 7 §4.4)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List, Union

from authlineage.benchmark.case_models import BenchmarkCase, BenchmarkManifest
from authlineage.core.hashing import sha256_json

DEFAULT_MANIFEST_PATH = Path(__file__).resolve().parents[2] / "benchmarks" / "controlled" / "manifest.json"


def build_manifest(cases: List[BenchmarkCase], master_seed: int) -> BenchmarkManifest:
    """Builds a deterministic BenchmarkManifest from a set of BenchmarkCases."""
    counts: Dict[str, int] = {}
    case_ids: List[str] = []
    case_fps: List[str] = []

    for c in sorted(cases, key=lambda x: x.case_id):
        counts[c.category] = counts.get(c.category, 0) + 1
        case_ids.append(c.case_id)
        case_fps.append(c.compute_fingerprint())

    # Deterministic manifest hash over sorted case fingerprints and configuration
    canonical_summary = {
        "dataset_name": "AUTHLINEAGE-Controlled-Benchmark",
        "dataset_version": "1.0.0",
        "master_seed": master_seed,
        "total_cases": len(cases),
        "category_counts": counts,
        "case_fingerprints": sorted(case_fps),
    }
    manifest_hash = sha256_json(canonical_summary)

    return BenchmarkManifest(
        dataset_name="AUTHLINEAGE-Controlled-Benchmark",
        dataset_version="1.0.0",
        master_seed=master_seed,
        n_instances=len(cases) // max(1, len(counts)),
        category_counts=counts,
        total_cases=len(cases),
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        manifest_hash=manifest_hash,
        case_ids=case_ids,
    )


def save_manifest(manifest: BenchmarkManifest, path: Union[str, Path] = DEFAULT_MANIFEST_PATH) -> Path:
    """Persists a benchmark manifest to disk."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest.model_dump(), indent=2, sort_keys=True))
    return out_path


def load_manifest(path: Union[str, Path] = DEFAULT_MANIFEST_PATH) -> BenchmarkManifest:
    """Loads a benchmark manifest from disk."""
    in_path = Path(path)
    if not in_path.exists():
        raise FileNotFoundError(f"Benchmark manifest not found at: {in_path}")
    data = json.loads(in_path.read_text(encoding="utf-8"))
    return BenchmarkManifest(**data)

