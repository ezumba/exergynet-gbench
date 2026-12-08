"""Fail-closed negative & positive controls for EDT-BAAS-001-v2.0 Execution Attestation Gate."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from exergynet_gbench import (
    ArmAttestationRecord,
    BenchmarkAttestationBundle,
    Gen0RequestReceipt,
    Gen1ObservationReceipt,
    compute_canonical_receipt_sha256,
    evaluate_architectural_attestation,
    evaluate_memory_architecture,
)
from exergynet_gbench.epies.validator import validate_bundle

def _make_vmn_core(tmp_path: Path) -> Path:
    p = tmp_path / "core.js"
    p.write_text("// @lnes/vanguard-memory-node@2.1.2 core\n", encoding="utf-8")
    return p


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_gen0_receipt(qid: str, req_id: str, vmn_root: str) -> Gen0RequestReceipt:
    fields = {
        "question_id": qid,
        "request_id": req_id,
        "vmn_root_hash": vmn_root,
        "context_chars": 900,
        "retrieval_latency_ms": 12.5,
    }
    return Gen0RequestReceipt(**fields, receipt_sha256=compute_canonical_receipt_sha256(fields))


def _make_gen1_receipt(
    item_id: str,
    req_id: str,
    *,
    cognition_class: str = "VERIFIED_EXECUTABLE_COGNITION",
    elision_source: str = "JIT_REUSE",
    model_invoked: bool = False,
    witness_quorum_met: bool = True,
    witness_verified_count: int = 3,
) -> Gen1ObservationReceipt:
    fields = {
        "item_id": item_id,
        "request_id": req_id,
        "architecture_used": "gen1",
        "sidecar_version": "v3.2-global-prod",
        "cognition_class": cognition_class,
        "elision_source": elision_source,
        "authority_engine": "REAL_LNES22_SERVER",
        "model_invoked": model_invoked,
        "dep_root_at_entry": "dep_a",
        "dep_root_at_commit": "dep_a",
        "witness_quorum_met": witness_quorum_met,
        "witness_verified_count": witness_verified_count,
    }
    return Gen1ObservationReceipt(**fields, receipt_sha256=compute_canonical_receipt_sha256(fields))


def _setup_raw_files(tmp_path: Path, rows: list[dict]) -> dict[str, str]:
    adapter_p = tmp_path / "adapter.py"
    adapter_p.write_text("# canonical adapter\n", encoding="utf-8")
    scorer_p = tmp_path / "scorer.py"
    scorer_p.write_text("# official scorer\n", encoding="utf-8")
    raw_p = tmp_path / "raw.jsonl"
    raw_p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return {
        "adapter_path": str(adapter_p),
        "adapter_sha256": _sha_file(adapter_p),
        "scoring_script_path": str(scorer_p),
        "scoring_script_sha256": _sha_file(scorer_p),
        "raw_observations_jsonl_path": str(raw_p),
        "raw_observations_sha256": _sha_file(raw_p),
    }


def test_negative_forged_replayed_duplicated_mismatched_and_incomplete_receipts(tmp_path: Path):
    vmn_core = _make_vmn_core(tmp_path)
    rows = [
        {"question_id": "q1", "correct": True, "cost_usd": 0.01},
        {"question_id": "q2", "correct": False, "cost_usd": 0.01},
    ]
    paths = _setup_raw_files(tmp_path, rows)

    # 1. Forged GEN0 receipt digest
    r1_forged = Gen0RequestReceipt("q1", "req_1", "a" * 64, 900, 12.5, receipt_sha256="f" * 64)
    r2_ok = _make_gen0_receipt("q2", "req_2", "b" * 64)
    res_forged = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_FORGED",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="A",
                    architecture_claim="GEN0_CANONICAL",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    memory_package_id="@lnes/vanguard-memory-node@2.1.2",
                    vmn_core_path=str(vmn_core),
                    expected_vmn_core_sha256=_sha_file(vmn_core),
                    vmn_calls_observed=2,
                    gen0_receipts=[r1_forged, r2_ok],
                    claimed_accuracy_pct=50.0,
                    reconstructed_accuracy_pct=50.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                )
            ],
        )
    )
    assert res_forged["passed"] is False
    assert any("FORGED_GEN0_RECEIPT" in f for f in res_forged["failures"])

    # 2. Replayed request_id across arms
    r1_ok = _make_gen0_receipt("q1", "req_shared", "a" * 64)
    r2_ok2 = _make_gen0_receipt("q2", "req_2", "b" * 64)
    g1_1 = _make_gen1_receipt("q1", "req_shared")  # replays req_shared!
    g1_2 = _make_gen1_receipt("q2", "req_g1_2")
    res_replay = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_REPLAY",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="A_GEN0",
                    architecture_claim="GEN0_CANONICAL",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    memory_package_id="@lnes/vanguard-memory-node@2.1.2",
                    vmn_core_path=str(vmn_core),
                    expected_vmn_core_sha256=_sha_file(vmn_core),
                    vmn_calls_observed=2,
                    gen0_receipts=[r1_ok, r2_ok2],
                    claimed_accuracy_pct=50.0,
                    reconstructed_accuracy_pct=50.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                ),
                ArmAttestationRecord(
                    arm_id="B_GEN1",
                    architecture_claim="GEN1_PRODUCTION_MATURE",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=0,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[g1_1, g1_2],
                    claimed_accuracy_pct=50.0,
                    reconstructed_accuracy_pct=50.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                ),
            ],
        )
    )
    assert res_replay["passed"] is False
    assert any("REPLAYED_GEN1_REQUEST_ID" in f for f in res_replay["failures"])

    # 3. Duplicated item_id receipt + mismatched claimed accuracy vs raw JSONL + incomplete receipt
    g1_dup_a = _make_gen1_receipt("q1", "req_x1")
    g1_dup_b = _make_gen1_receipt("q1", "req_x2")
    res_dup = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_DUP",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="B_GEN1",
                    architecture_claim="GEN1_PRODUCTION_MATURE",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=0,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[g1_dup_a, g1_dup_b],
                    claimed_accuracy_pct=100.0,  # Mismatches raw JSONL 50.0%!
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                )
            ],
        )
    )
    assert res_dup["passed"] is False
    joined_dup = "\n".join(res_dup["failures"])
    assert "DUPLICATE_GEN1_ITEM_RECEIPT" in joined_dup
    assert "RAW_JSONL_ACCURACY_MISMATCH" in joined_dup

    # 4. Tool passthrough misclassified as mature cognition
    g1_pt_bad = _make_gen1_receipt(
        "q1",
        "req_pt1",
        cognition_class="VERIFIED_COGNITION",
        elision_source="JIT_REUSE",
        model_invoked=False,
    )
    g1_pt_ok = _make_gen1_receipt(
        "q2",
        "req_pt2",
        cognition_class="TOOL_CALL_PASSTHROUGH",
        elision_source="NONE",
        model_invoked=True,
        witness_quorum_met=False,
        witness_verified_count=0,
    )
    res_pt = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_PT",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="PT",
                    architecture_claim="GEN1_TOOL_PASSTHROUGH",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[g1_pt_bad, g1_pt_ok],
                    claimed_accuracy_pct=50.0,
                    reconstructed_accuracy_pct=50.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                )
            ],
        )
    )
    assert res_pt["passed"] is False
    assert any("TOOL_PASSTHROUGH_MISCLASSIFIED_AS_COGNITION" in f for f in res_pt["failures"])


def test_positive_end_to_end_gen0_and_gen1_pass_and_pipeline_blocks_missing_attestation(tmp_path: Path):
    vmn_core = _make_vmn_core(tmp_path)
    rows = [
        {"question_id": "q1", "correct": True, "cost_usd": 0.01},
        {"question_id": "q2", "correct": True, "cost_usd": 0.01},
    ]
    paths = _setup_raw_files(tmp_path, rows)

    res_ok = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="EDT-BENCH-VALID",
            publication_target="https://exergynet.org/valid",
            dataset_name="D",
            estimated_spend_usd=0.04,
            authorized_ceiling_usd=0.10,
            arms=[
                ArmAttestationRecord(
                    arm_id="GEN0",
                    architecture_claim="GEN0_CANONICAL",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    memory_package_id="@lnes/vanguard-memory-node@2.1.2",
                    vmn_core_path=str(vmn_core),
                    expected_vmn_core_sha256=_sha_file(vmn_core),
                    vmn_calls_observed=2,
                    gen0_receipts=[
                        _make_gen0_receipt("q1", "g0_1", "a" * 64),
                        _make_gen0_receipt("q2", "g0_2", "b" * 64),
                    ],
                    claimed_accuracy_pct=100.0,
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                ),
                ArmAttestationRecord(
                    arm_id="GEN1_MATURE",
                    architecture_claim="GEN1_PRODUCTION_MATURE",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=0,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[
                        _make_gen1_receipt("q1", "g1_1"),
                        _make_gen1_receipt("q2", "g1_2"),
                    ],
                    claimed_accuracy_pct=100.0,
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **paths,
                ),
            ],
        )
    )
    assert res_ok["passed"] is True, res_ok

    # Pipeline integration proof: EPIES bundle without architectural_attestation.json fails closed when require_attestation=True
    epies_dir = tmp_path / "epies_bundle"
    evaluate_memory_architecture(arm_id="demo", out_dir=epies_dir)
    v_fail = validate_bundle(epies_dir, require_attestation=True)
    assert v_fail["ok"] is False
    assert any(e["code"] == "ARCHITECTURAL_ATTESTATION_FAILED" for e in v_fail["errors"])


def test_baas_v2_runner_enforcement_cold_mature_and_raw_dedup(tmp_path: Path):
    import pytest
    from exergynet_gbench import BaasAttestationError, enforce_baas_v2_or_raise

    # 1. Duplicate raw JSONL item_id rejected
    dup_dir = tmp_path / "dup"
    dup_dir.mkdir(parents=True, exist_ok=True)
    dup_rows = [
        {"question_id": "q1", "correct": True, "cost_usd": 0.01},
        {"question_id": "q1", "correct": True, "cost_usd": 0.01},
    ]
    dup_paths = _setup_raw_files(dup_dir, dup_rows)
    res_raw_dup = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_RAW_DUP",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="NATIVE_DUP",
                    architecture_claim="NATIVE",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    claimed_accuracy_pct=100.0,
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.02,
                    reconstructed_cost_usd=0.02,
                    **dup_paths,
                )
            ],
        )
    )
    assert res_raw_dup["passed"] is False
    assert any("RAW_JSONL_DUPLICATE_ITEM_ID" in f for f in res_raw_dup["failures"])

    # 2. Mature elision with invalid elision_source="LOCAL_WAL" rejected
    wal_dir = tmp_path / "wal"
    wal_dir.mkdir(parents=True, exist_ok=True)
    ok_rows = [
        {"question_id": "q1", "correct": True, "cost_usd": 0.0},
        {"question_id": "q2", "correct": True, "cost_usd": 0.0},
    ]
    ok_paths = _setup_raw_files(wal_dir, ok_rows)
    res_wal_src = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_WAL_SRC",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="M_WAL",
                    architecture_claim="GEN1_PRODUCTION_MATURE",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=0,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[
                        _make_gen1_receipt("q1", "req_w1", elision_source="LOCAL_WAL", model_invoked=False),
                        _make_gen1_receipt("q2", "req_w2", elision_source="JIT_REUSE", model_invoked=False),
                    ],
                    claimed_accuracy_pct=100.0,
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.0,
                    reconstructed_cost_usd=0.0,
                    **ok_paths,
                )
            ],
        )
    )
    assert res_wal_src["passed"] is False
    assert any("INVALID_MATURE_ELISION_SOURCE" in f for f in res_wal_src["failures"])

    # 3. GEN1_PRODUCTION_COLD with zero model_invoked receipts rejected
    res_cold_zero = evaluate_architectural_attestation(
        BenchmarkAttestationBundle(
            benchmark_id="B_COLD_ZERO",
            publication_target="https://exergynet.org/b",
            dataset_name="D",
            arms=[
                ArmAttestationRecord(
                    arm_id="C_FAKE",
                    architecture_claim="GEN1_PRODUCTION_COLD",
                    model_id="m",
                    system_prompt_sha256="1" * 64,
                    dataset_sha256="2" * 64,
                    sample_count=2,
                    uncached_model_calls=2,
                    gen1_sidecar_version="v3.2-global-prod",
                    gen1_receipt_count=2,
                    gen1_receipt_arch_used="gen1",
                    gen1_authority_engine="REAL_LNES22_SERVER",
                    gen1_receipts=[
                        _make_gen1_receipt("q1", "req_c1", elision_source="JIT_REUSE", model_invoked=False),
                        _make_gen1_receipt("q2", "req_c2", elision_source="JIT_REUSE", model_invoked=False),
                    ],
                    claimed_accuracy_pct=100.0,
                    reconstructed_accuracy_pct=100.0,
                    claimed_cost_usd=0.0,
                    reconstructed_cost_usd=0.0,
                    **ok_paths,
                )
            ],
        )
    )
    assert res_cold_zero["passed"] is False
    assert any("GEN1_COLD_ZERO_MODEL_INVOCATIONS_IN_RECEIPTS" in f for f in res_cold_zero["failures"])

    # 4. enforce_baas_v2_or_raise fails closed on invalid bundle and writes file on valid bundle
    out_file = tmp_path / "att.json"
    with pytest.raises(BaasAttestationError):
        enforce_baas_v2_or_raise(
            {
                "benchmark_id": "BAD",
                "publication_target": "https://exergynet.org/bad",
                "dataset_name": "D",
                "arms": [],
            },
            out_file,
        )
    assert not out_file.exists()

    valid_dict = {
        "benchmark_id": "GOOD_NATIVE",
        "publication_target": "https://exergynet.org/good",
        "dataset_name": "D",
        "estimated_spend_usd": 0.0,
        "authorized_ceiling_usd": 1.0,
        "arms": [
            {
                "arm_id": "NATIVE_OK",
                "architecture_claim": "NATIVE",
                "model_id": "m",
                "system_prompt_sha256": "1" * 64,
                "dataset_sha256": "2" * 64,
                "sample_count": 2,
                "uncached_model_calls": 2,
                "claimed_accuracy_pct": 100.0,
                "reconstructed_accuracy_pct": 100.0,
                "claimed_cost_usd": 0.0,
                "reconstructed_cost_usd": 0.0,
                **ok_paths,
            }
        ],
    }
    rep = enforce_baas_v2_or_raise(valid_dict, out_file)
    assert rep["passed"] is True
    assert out_file.is_file()
