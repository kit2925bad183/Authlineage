"""Acceptance: pilot originals untouched, provenance documents present and complete."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_pilot_originals_unchanged():
    bad = []
    for line in (ROOT / "exp" / "PILOT_ORIGINALS.sha256").read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        p = ROOT / "exp" / rel.lstrip("*")
        if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            bad.append(rel)
    assert bad == []


def test_dataset_provenance_document_sections():
    text = (ROOT / "docs" / "DATASET_PROVENANCE.md").read_text()
    for needle in ["avduarte333/Absentia", "TianMaXingK/BAC-BENCH", "80e30361ebe3d6a779886ecb42a8ecbe7e75a561",
                   "7a0022e2ccf1fe103adf2d7c9b2847dada6b930a", "No licence file", "NOT SENT", "Upstream application licences"]:
        assert needle in text, needle


def test_upstream_licence_table_complete():
    rows = list(csv.DictReader(open(ROOT / "benchmarks" / "metadata" / "upstream_licences.csv")))
    assert len(rows) == 30
    assert all(r["human_confirmed"] in {"no", "yes"} for r in rows)


def test_seed_files_not_committed_outside_cache():
    # Unlicensed dataset files may only live in the git-ignored cache.
    gi = (ROOT / ".gitignore").read_text()
    assert "benchmarks/metadata/_cache/" in gi


def test_docker_feasibility_records_have_required_fields():
    res = json.loads((ROOT / "experiments" / "logs" / "docker_feasibility" / "results.json").read_text())
    required = {"app", "repo", "tag", "version", "role", "build_command", "build_ok", "startup_ok",
                "failure_reason", "logs", "egress_blocked"}
    assert res and all(required <= set(r) for r in res)


def test_gate_g2_two_apps_three_or_more_started_releases_with_egress_blocked():
    """Gate G2 acceptance: >=2 applications with >=3 releases that build AND start (from recorded results)."""
    res = json.loads((ROOT / "experiments" / "logs" / "docker_feasibility" / "results.json").read_text())
    ok = {}
    for r in res:
        if r["build_ok"] and r["startup_ok"]:
            ok.setdefault(r["app"], set()).add(r["version"])
        if r["startup_ok"]:
            assert r["egress_blocked"] is True, (r["app"], r["version"])
            assert r.get("container_removed") is True, (r["app"], r["version"])
    assert sum(len(v) >= 3 for v in ok.values()) >= 2, ok
    roles = {(r["app"], r["role"]) for r in res if r["startup_ok"]}
    for app in ok:
        assert {(app, "vulnerable"), (app, "fixed"), (app, "later")} <= roles
