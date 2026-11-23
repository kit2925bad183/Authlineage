"""Domain models for Controlled Benchmark cases, ground truth, and manifests (Phase 7 §4.2)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from authlineage.benchmark.appgen import ReleaseSpec
from authlineage.core.hashing import sha256_json

BENCHMARK_CATEGORIES: List[str] = [
    "REG_direct",
    "REG_moved",
    "REG_bulk",
    "REG_archived",
    "INTENDED",
    "UNCERTAIN",
    "NOCHANGE",
]


class BenchmarkCase(BaseModel):
    """Complete specification of a controlled benchmark case with known ground truth."""
    model_config = ConfigDict(extra="ignore")

    case_id: str
    instance_seed: int
    category: str
    tenant: str
    target_id: str
    vuln_spec: ReleaseSpec
    fixed_spec: ReleaseSpec
    later_spec: ReleaseSpec
    release_history: List[str] = Field(default_factory=list)
    route_inventory: List[str] = Field(default_factory=list)
    principal_config: Dict[str, Any] = Field(default_factory=dict)
    resource_config: Dict[str, Any] = Field(default_factory=dict)
    witness_definition: Dict[str, Any] = Field(default_factory=dict)
    expected_sre_mapping: Optional[str] = None
    expected_triage_label: str
    expected_regression_status: bool
    expected_first_affected_release: Optional[str] = None
    evidence_pack: Dict[str, Any] = Field(default_factory=dict)
    expected_localization_result: Optional[str] = None
    reproduction_metadata: Dict[str, Any] = Field(default_factory=dict)
    archived: bool = False

    def compute_fingerprint(self) -> str:
        """Computes a deterministic SHA-256 fingerprint over normalized case attributes."""
        canonical = {
            "case_id": self.case_id,
            "category": self.category,
            "instance_seed": self.instance_seed,
            "tenant": self.tenant,
            "target_id": self.target_id,
            "expected_regression_status": self.expected_regression_status,
            "expected_triage_label": self.expected_triage_label,
            "expected_sre_mapping": self.expected_sre_mapping or "",
            "archived": self.archived,
        }
        return sha256_json(canonical)


class BenchmarkManifest(BaseModel):
    """Manifest describing a generated benchmark suite and its reproducibility metadata."""
    model_config = ConfigDict(extra="ignore")

    dataset_name: str = "AUTHLINEAGE-Controlled-Benchmark"
    dataset_version: str = "1.0.0"
    master_seed: int
    n_instances: int
    category_counts: Dict[str, int] = Field(default_factory=dict)
    total_cases: int = 0
    created_at: str = ""
    manifest_hash: str = ""
    case_ids: List[str] = Field(default_factory=list)


class MethodResult(BaseModel):
    """Standardized result schema for all evaluation methods (Phase 7 §5)."""
    model_config = ConfigDict(extra="ignore")

    method_id: str
    case_id: str
    pred_regression: bool
    pred_triage: Optional[str] = None
    mapped_route: Optional[str] = None
    mapping_outcome: Optional[str] = None
    probe_count: int = 0
    abstained: bool = False
    error: Optional[str] = None
    duration_ms: float = 0.0

