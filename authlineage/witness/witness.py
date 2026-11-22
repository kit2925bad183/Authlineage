"""M2 — fix-to-witness construction (Phase 4 §D1, flip set).

A Witness is the executable evidence a fix established: the protected route, the operation descriptor,
the flip set F (request classes that were ALLOWED on the vulnerable release and DENIED on the fixed
release), a legitimate principal, the attack principals, and the canary-bearing target object.

Here the flip set is computed by EXECUTING each candidate class on both releases through the oracle,
not hand-specified. For the controlled benchmark the vulnerable/fixed pair is a (ReleaseSpec, ReleaseSpec)
pair; for real apps it would be two built releases (same interface via the executor Target).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

from authlineage.core.models import Principal
from authlineage.oracle.oracle import classify


@dataclass
class OpDescriptor:
    kind: Literal["read", "list", "create", "update", "delete", "action"]
    resource_type: str
    transition_class: Literal["none", "field-update", "soft-delete", "hard-delete"] = "none"


@dataclass
class AuthzClass:
    """A request class: which principal, acting on which object."""
    label: str
    principal_uid: str
    object_id: str

    def key(self) -> str:
        return f"{self.label}:{self.principal_uid}->{self.object_id}"


@dataclass
class Witness:
    route_method: str
    route_path: str                      # concrete path template with {id}
    op: OpDescriptor
    canary: str                          # the target object's secret
    target_id: str
    legit: AuthzClass                    # a principal the fixed policy allows (the owner)
    attack_classes: list[AuthzClass]
    flip_set: list[AuthzClass] = field(default_factory=list)
    buildable: bool = False
    reason: Optional[str] = None


def _principal(uid: str) -> Principal:
    return Principal(label=uid, username=uid, auth_kind="none")


def _decision_on(target, method: str, path_concrete: str, cls: AuthzClass, legit_uid: str,
                 canary: str, target_id: str, mutating: bool) -> str:
    """Return 'A' (allowed) or 'D' (denied) for a class on one release, via the oracle."""
    before = target.snapshot() if mutating else None
    attack = target.send(method, path_concrete, _principal(cls.principal_uid))
    after = target.snapshot() if mutating else None
    diff = target.store.diff(before, after) if mutating and before is not None else None
    control = target.send("GET", path_concrete, _principal(legit_uid))
    r = classify(attack, control, canary, diff, target_id)
    return "A" if r.allowed else "D"


def build_witness(vuln_target, fixed_target, method: str, path_template: str, op: OpDescriptor,
                  legit: AuthzClass, attack_classes: list[AuthzClass], canary: str,
                  target_id: str) -> Witness:
    """Compute the flip set by executing each attack class on both releases.

    IMPORTANT: this is run on fresh stores; mutating ops are measured with snapshot/diff. For the
    controlled benchmark both targets wrap independent stores seeded identically.
    """
    w = Witness(route_method=method, route_path=path_template, op=op, canary=canary, target_id=target_id,
                legit=legit, attack_classes=attack_classes)
    mutating = op.kind in ("update", "delete", "create")
    path_concrete = path_template.replace("{id}", target_id)
    for cls in attack_classes:
        dv = _decision_on(vuln_target, method, path_concrete, cls, legit.principal_uid, canary, target_id, mutating)
        df = _decision_on(fixed_target, method, path_concrete, cls, legit.principal_uid, canary, target_id, mutating)
        if dv == "A" and df == "D":
            w.flip_set.append(cls)
    w.buildable = len(w.flip_set) > 0
    if not w.buildable:
        w.reason = "no class flipped A->D between vulnerable and fixed releases"
    return w
