"""Risk Prioritization Configuration for AuthLineage.

Defines transparent, configurable weights and thresholds for multi-factor authorization risk scoring.
All weights are explicitly normalized and explainable.
"""
from __future__ import annotations

from typing import Dict

# Default risk factor weights summing to 1.0
DEFAULT_RISK_WEIGHTS: Dict[str, float] = {
    "verified_unauthorized_effect": 0.20,  # Verified status relaxation or unexpected code 200/201
    "cross_tenant_access": 0.18,          # BOLA / multi-tenant isolation failure
    "unauthorized_mutation": 0.14,        # Side-effect DB mutation witness under unauth caller
    "resource_sensitivity": 0.12,         # Critical asset (auth, payment, admin, secrets, users)
    "operation_type": 0.10,               # Destructive or state-changing operation (DELETE > BULK > WRITE > READ)
    "bulk_operation": 0.08,               # Batch/mass operation amplifying blast radius
    "finding_recurrence": 0.06,           # Finding reappeared after prior resolution or across releases
    "data_exposure": 0.05,                # Sensitive response fields returned to unauthorized caller
    "scope_of_affected_routes": 0.04,     # Broad endpoint family affected
    "evidence_confidence": 0.03,          # Confidence of underlying SRE mapping and witnesses
}

# Sensitivity keywords for resource classification
SENSITIVE_RESOURCE_KEYWORDS = {
    "critical": ["password", "secret", "token", "key", "credential", "payment", "billing", "card", "auth", "admin"],
    "high": ["user", "account", "profile", "session", "role", "permission", "tenant", "organization"],
    "medium": ["document", "file", "order", "invoice", "record", "setting", "config"],
}

# Operation type risk weights (normalized 0.0 to 1.0)
OPERATION_RISK_MAP: Dict[str, float] = {
    "delete": 1.0,
    "bulk": 0.9,
    "create": 0.8,
    "update": 0.75,
    "archived": 0.6,
    "nested": 0.55,
    "read": 0.4,
    "list": 0.35,
}

# Risk category thresholds
RISK_THRESHOLDS = {
    "CRITICAL": 80.0,
    "HIGH": 60.0,
    "MEDIUM": 35.0,
    "LOW": 0.0,
}
