from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from exergynet_gbench.epies import (
    PublicationQualificationError,
    compute_canonical_receipt_sha256,
    enforce_publication_gates_or_raise,
    evaluate_publication_qualification,
)

VMN_CORE = Path("/home/edt/vanguard_memory_node/dist/core.js")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _make_valid_fixture(tmp_path: Path) -> dict:
    ds_file = tmp_path / "dataset.json"
    ds_file.write_text(json.dumps([{"id": "q1"}, {"id": "q2"}]), encoding="utf-8")

    adapter_file = tmp_path / "adapter.py"
    adapter_file.write_text("# canonical adapter\n", encoding="utf-8")
    scorer_file = tmp_path / "scorer.py"
    scorer_file.write_text("# official rubric scorer\n", encoding="utf-8")

    raw_base = tmp_path / "base_raw.jsonl"
    raw_base.write_text(
        json.dumps({"question_id": "q1", "correct": True, "cost_usd": 0.01}) + "\n"
        + json.dumps({"question_id": "q2", "correct": False, "cost_usd": 0.01}) + "\n",
        encoding="utf-8",
    )

    raw_vmn = tmp_path / "vmn_raw.jsonl"
    raw_vmn.write_text(
        json.dumps({"question_id": "q1", "correct": True, "cost_usd": 0.004}) + "\n"
        + json.dumps({"question_id": "q2", "correct": True, "cost_usd": 0.004}) + "\n",
        encoding="utf-8",
    )

    vmn_file = VMN_CORE if VMN_CORE.is_file() else tmp_path / "mock_vmn.js"
    if not vmn_file.is_file():
        vmn_file.write_text("// mock", encoding="utf-8")

    g0_receipts = []
    for qid in ("q1", "q2"):
        rf = {
            "question_id": qid,
            "request_id": f"req_{qid}",
            "vmn_root_hash": hashlib.sha256(qid.encode()).hexdigest(),
            "context_chars": 120,
            "retrieval_latency_ms": 1.2,
        }
        g0_receipts.append({**rf, "receipt_sha256": compute_canonical_receipt_sha256(rf)})

    audit_file = tmp_path / "independent_audit.json"
    audit_file.write_text(json.dumps({"verified": True}), encoding="utf-8")

    sys_sha = hashlib.sha256(b"governed_prompt").hexdigest()
    qids_sha = hashlib.sha256(b'["q1","q2"]').hexdigest()
    ds_sha = _sha(ds_file)

    att_bundle = {
        "benchmark_id": "TEST-CAMPAIGN-001",
        "publication_target": "https://exergynet.org/benchmarks.html",
        "dataset_name": "Test-2Q",
        "estimated_spend_usd": 0.028,
        "authorized_ceiling_usd": 1.0,
        "arms": [
            {
                "arm_id": "bm25_matched",
                "architecture_claim": "HYBRID_RRF_BASELINE",
                "model_id": "gemini-3.8-flash",
                "system_prompt_sha256": sys_sha,
                "dataset_sha256": ds_sha,
                "dataset_question_ids_sha256": qids_sha,
                "adapter_path": str(adapter_file),
                "adapter_sha256": _sha(adapter_file),
                "scoring_script_path": str(scorer_file),
                "scoring_script_sha256": _sha(scorer_file),
                "raw_observations_jsonl_path": str(raw_base),
                "raw_observations_sha256": _sha(raw_base),
                "sample_count": 2,
                "uncached_model_calls": 2,
                "scoring_instrument": "official_llm_rubric_judge",
                "claimed_accuracy_pct": 50.0,
                "reconstructed_accuracy_pct": 50.0,
                "claimed_cost_usd": 0.02,
                "reconstructed_cost_usd": 0.02,
            },
            {
                "arm_id": "vmn212_canonical",
                "architecture_claim": "GEN0_CANONICAL",
                "model_id": "gemini-3.8-flash",
                "system_prompt_sha256": sys_sha,
                "dataset_sha256": ds_sha,
                "dataset_question_ids_sha256": qids_sha,
                "adapter_path": str(adapter_file),
                "adapter_sha256": _sha(adapter_file),
                "scoring_script_path": str(scorer_file),
                "scoring_script_sha256": _sha(scorer_file),
                "raw_observations_jsonl_path": str(raw_vmn),
                "raw_observations_sha256": _sha(raw_vmn),
                "sample_count": 2,
                "uncached_model_calls": 2,
                "scoring_instrument": "official_llm_rubric_judge",
                "claimed_accuracy_pct": 100.0,
                "reconstructed_accuracy_pct": 100.0,
                "claimed_cost_usd": 0.008,
                "reconstructed_cost_usd": 0.008,
                "memory_package_id": "@lnes/vanguard-memory-node@2.1.2",
                "vmn_core_path": str(vmn_file),
                "expected_vmn_core_sha256": _sha(vmn_file),
                "vmn_calls_observed": 2,
                "ingestion_granularity": "turn",
                "gen0_receipts": g0_receipts,
            },
        ],
    }

    return {
        "campaign_id": "TEST-CAMPAIGN-001",
        "dataset": {
            "dev_ids": ["dev_1", "dev_2"],
            "heldout_ids": ["q1", "q2"],
            "dataset_path": str(ds_file),
            "dataset_sha256": ds_sha,
        },
        "attestation_bundle": att_bundle,
        "scoring": {
            "judge_blinded": True,
            "judge_model_id": "gemini-3.5-flash-lite",
            "prohibit_self_judging": True,
        },
        "license_governance": {
            "dataset_license": "MIT",
            "commercial_claim_permitted": True,
            "segregated_noncommercial_track": False,
        },
        "supersession_governance": {
            "historical_observations_modified": False,
            "negative_findings_preserved": True,
            "prior_public_versions": [
                {
                    "version_id": "10.5281/zenodo.000001",
                    "disposition": "SUPERSEDED",
                    "supersession_reason": "Prompt asymmetry in pilot",
                }
            ],
        },
        "expenditure_and_audit": {
            "actual_spend_usd": 0.028,
            "authorized_ceiling_usd": 1.0,
            "execution_session_id": "exec_sess_001",
            "independent_auditor_session_id": "auditor_sess_999",
            "independent_claim_to_evidence_verified": True,
            "independent_audit_report_path": str(audit_file),
            "independent_audit_report_sha256": _sha(audit_file),
        },
    }


def test_all_eight_publication_gates_pass_on_qualified_bundle(tmp_path: Path) -> None:
    if not VMN_CORE.is_file():
        pytest.skip("Canonical VMN core.js not present on machine")
    manifest = _make_valid_fixture(tmp_path)
    rep = enforce_publication_gates_or_raise(manifest, tmp_path / "gate_report.json")
    assert rep["passed"] is True
    assert rep["gates_passed_count"] == 8


def test_each_publication_gate_fails_closed_on_violation(tmp_path: Path) -> None:
    if not VMN_CORE.is_file():
        pytest.skip("Canonical VMN core.js not present on machine")
    base = _make_valid_fixture(tmp_path)

    # PUB-GATE-01: dev/heldout overlap
    m1 = copy.deepcopy(base)
    m1["dataset"]["dev_ids"] = ["q1"]
    r1 = evaluate_publication_qualification(m1)
    assert not r1["gates"]["PUB-GATE-01"]["passed"]

    # PUB-GATE-02: unmatched system prompt
    m2 = copy.deepcopy(base)
    m2["attestation_bundle"]["arms"][0]["system_prompt_sha256"] = "a" * 64
    r2 = evaluate_publication_qualification(m2)
    assert not r2["gates"]["PUB-GATE-02"]["passed"]

    # PUB-GATE-03: non-canonical VMN digest substitution
    m3 = copy.deepcopy(base)
    m3["attestation_bundle"]["arms"][1]["expected_vmn_core_sha256"] = "b" * 64
    r3 = evaluate_publication_qualification(m3)
    assert not r3["gates"]["PUB-GATE-03"]["passed"]

    # PUB-GATE-04: self-judging or prohibited lexical_f1_045
    m4 = copy.deepcopy(base)
    m4["scoring"]["judge_model_id"] = "gemini-3.8-flash"
    r4 = evaluate_publication_qualification(m4)
    assert not r4["gates"]["PUB-GATE-04"]["passed"]

    # PUB-GATE-05: claimed accuracy diverges from raw JSONL
    m5 = copy.deepcopy(base)
    m5["attestation_bundle"]["arms"][0]["claimed_accuracy_pct"] = 95.0
    r5 = evaluate_publication_qualification(m5)
    assert not r5["gates"]["PUB-GATE-05"]["passed"]

    # PUB-GATE-06: CC BY-NC 4.0 dataset used for commercial claim
    m6 = copy.deepcopy(base)
    m6["license_governance"] = {
        "dataset_license": "CC-BY-NC-4.0",
        "commercial_claim_permitted": True,
        "segregated_noncommercial_track": False,
    }
    r6 = evaluate_publication_qualification(m6)
    assert not r6["gates"]["PUB-GATE-06"]["passed"]

    # PUB-GATE-07: historical modification or missing supersession reason
    m7 = copy.deepcopy(base)
    m7["supersession_governance"]["historical_observations_modified"] = True
    r7 = evaluate_publication_qualification(m7)
    assert not r7["gates"]["PUB-GATE-07"]["passed"]

    # PUB-GATE-08: execution agent attempting self-audit or budget overrun
    m8 = copy.deepcopy(base)
    m8["expenditure_and_audit"]["independent_auditor_session_id"] = "exec_sess_001"
    with pytest.raises(PublicationQualificationError):
        enforce_publication_gates_or_raise(m8)
