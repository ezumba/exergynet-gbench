"""
EDT Benchmark Architectural Attestation Standard (EDT-BAAS-001-v2.0).

Fail-closed execution attestation & publication gate requiring:
1. Qualified implementation digests verified on disk.
2. Dataset, prompt, model config, and scoring script provenance.
3. Request-bound GEN0 VMN execution receipts.
4. Observation-bound GEN1 runtime receipts with canonical receipt_sha256 verification.
5. Explicit GEN1 Cold, Mature, Passthrough, and Local Reference classifications.
6. Direct offline metric & expenditure reconstruction from preserved raw JSONL files.
7. Anti-forgery, anti-replay, anti-duplication, and completeness checks.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BAAS_VERSION = "EDT-BAAS-001-v2.0"

QUALIFIED_GEN0_PACKAGES = {
    "@lnes/vanguard-memory-node@2.1.2",
}

QUALIFIED_GEN1_SIDECAR_VERSIONS = {
    "v3",
    "v3.1-stateless-opt",
    "v3.2-global-prod",
    "v3.2-tools-sse",
}

ALLOWED_SCORING_INSTRUMENTS = {
    "official_llm_rubric_judge",
    "docker_pytest_native",
    "exact_numerical_oracle",
    "formal_lnes22_gate",
    "native_domain_simulator",
}

PROHIBITED_SCORING_INSTRUMENTS = {
    "lexical_f1_045",
    "token_f1_045",
    "unstructured_len_gt_10",
    "agent_self_reported",
    "substring_match",
}

GEN1_LIVE_PRODUCTION_CLASSES = {
    "GEN1_PRODUCTION_COLD",
    "GEN1_PRODUCTION_MATURE",
    "GEN1_TOOL_PASSTHROUGH",
}

ALLOWED_GEN1_PRODUCTION_ELISION_SOURCES = {
    "JIT_REUSE",
    "LINKED_REUSE",
    "VERIFIED_LEASE",
    "VERIFIED_COALESCER",
    "GOVERNED_FALLBACK",
}


class BaasAttestationError(RuntimeError):
    """Fail-closed exception raised when EDT-BAAS-001-v2.0 attestation rejects a benchmark bundle."""

    def __init__(self, report: dict[str, Any]) -> None:
        self.report = report
        failures = "; ".join(report.get("failures") or ["UNKNOWN_ATTESTATION_FAILURE"])
        super().__init__(f"{BAAS_VERSION} ATTESTATION FAILED ({report.get('benchmark_id', '?')}): {failures}")

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def compute_canonical_receipt_sha256(receipt_fields: dict[str, Any]) -> str:
    body = {k: v for k, v in receipt_fields.items() if k != "receipt_sha256"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class Gen0RequestReceipt:
    question_id: str
    request_id: str
    vmn_root_hash: str
    context_chars: int
    retrieval_latency_ms: float = 0.0
    receipt_sha256: str = ""


@dataclass(frozen=True)
class Gen1ObservationReceipt:
    item_id: str
    request_id: str
    architecture_used: str
    sidecar_version: str
    cognition_class: str
    elision_source: str
    authority_engine: str
    model_invoked: bool
    dep_root_at_entry: str
    dep_root_at_commit: str
    witness_quorum_met: bool = False
    witness_verified_count: int = 0
    receipt_sha256: str = ""


@dataclass(frozen=True)
class ArmAttestationRecord:
    arm_id: str
    # NATIVE | GEN0_CANONICAL | GEN0_CANDIDATE_RC | GEN1_PRODUCTION_COLD | GEN1_PRODUCTION_MATURE | GEN1_TOOL_PASSTHROUGH | GEN1_LOCAL_REFERENCE | HYBRID_RRF_BASELINE | COMPETITOR_OSS
    architecture_claim: str
    model_id: str
    system_prompt_sha256: str
    dataset_sha256: str = ""
    dataset_question_ids_sha256: str = ""
    temperature: float = 0.0
    max_tokens: int = 1024
    adapter_path: str | None = None
    adapter_sha256: str | None = None
    scoring_script_path: str | None = None
    scoring_script_sha256: str | None = None
    raw_observations_jsonl_path: str | None = None
    raw_observations_sha256: str | None = None
    extractor_model_id: str | None = None
    embedder_model_id: str | None = None
    sample_count: int = 0
    uncached_model_calls: int = 0
    cached_replay_only: bool = False
    # GEN0 fields
    memory_package_id: str | None = None
    vmn_core_path: str | None = None
    expected_vmn_core_sha256: str | None = None
    vmn_calls_observed: int = 0
    ingestion_granularity: str = "turn"  # turn | session | none
    evidence_window_on_multi_turn_session: bool = False
    uses_benchmark_specific_routing_heuristics: bool = False
    gen0_receipts: list[Gen0RequestReceipt] = field(default_factory=list)
    # GEN1 fields
    gen1_sidecar_version: str | None = None
    gen1_receipt_count: int = 0
    gen1_receipt_arch_used: str | None = None
    gen1_authority_engine: str | None = None
    uses_local_behavioral_cognition_wal: bool = False
    uses_prereigstered_admin_contracts: bool = False
    gen1_receipts: list[Gen1ObservationReceipt] = field(default_factory=list)
    # Scoring & reconstruction
    scoring_instrument: str = "official_llm_rubric_judge"
    claimed_accuracy_pct: float = 0.0
    reconstructed_accuracy_pct: float = 0.0
    claimed_cost_usd: float = 0.0
    reconstructed_cost_usd: float = 0.0
    billing_class: str = "PROMO_OR_SHADOW"
    production_equivalence_claimed: bool = False
    disclosure_notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BenchmarkAttestationBundle:
    benchmark_id: str
    publication_target: str
    dataset_name: str
    arms: list[ArmAttestationRecord]
    estimated_spend_usd: float = 0.0
    authorized_ceiling_usd: float = 0.0
    disclosed_limitations: list[str] = field(default_factory=list)


def _verify_file_digest(label: str, path_str: str | None, expected_sha: str | None, arm_id: str, arm_fails: list[str]) -> None:
    if not path_str or not expected_sha:
        arm_fails.append(f"{arm_id}:MISSING_PROVENANCE_DIGEST:{label}")
        return
    if not SHA256_RE.match(expected_sha):
        arm_fails.append(f"{arm_id}:MALFORMED_SHA256:{label}")
        return
    p = Path(path_str)
    if not p.is_file():
        arm_fails.append(f"{arm_id}:MISSING_PROVENANCE_FILE:{label}")
        return
    actual = _sha256_file(p)
    if actual != expected_sha:
        arm_fails.append(f"{arm_id}:DIGEST_MISMATCH:{label}")


def _reconstruct_raw_jsonl(arm: ArmAttestationRecord, arm_fails: list[str]) -> set[str]:
    item_ids: set[str] = set()
    if not arm.raw_observations_jsonl_path:
        arm_fails.append(f"{arm.arm_id}:MISSING_RAW_OBSERVATIONS_JSONL_PATH")
        return item_ids
    p = Path(arm.raw_observations_jsonl_path)
    if not p.is_file():
        arm_fails.append(f"{arm.arm_id}:MISSING_RAW_OBSERVATIONS_FILE")
        return item_ids
    if not arm.raw_observations_sha256 or not SHA256_RE.match(arm.raw_observations_sha256):
        arm_fails.append(f"{arm.arm_id}:MISSING_OR_INVALID_RAW_JSONL_SHA256")
        return item_ids
    if _sha256_file(p) != arm.raw_observations_sha256:
        arm_fails.append(f"{arm.arm_id}:RAW_JSONL_SHA256_MISMATCH")
        return item_ids

    rows: list[dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s:
            continue
        rows.append(json.loads(s))
    if not rows:
        arm_fails.append(f"{arm.arm_id}:EMPTY_RAW_OBSERVATIONS_JSONL")
        return item_ids

    n_rows = len(rows)
    if arm.sample_count > 0 and n_rows != arm.sample_count:
        arm_fails.append(f"{arm.arm_id}:RAW_JSONL_COUNT_MISMATCH:{n_rows}!={arm.sample_count}")

    correct_cnt = sum(1 for r in rows if bool(r.get("correct") is True or r.get("label") is True))
    raw_acc = round(100.0 * correct_cnt / n_rows, 2)
    if abs(raw_acc - arm.claimed_accuracy_pct) > 0.05:
        arm_fails.append(f"{arm.arm_id}:RAW_JSONL_ACCURACY_MISMATCH:{raw_acc}!={arm.claimed_accuracy_pct}")

    raw_cost = round(sum(float(r.get("cost_usd", 0.0) or 0.0) for r in rows), 6)
    if abs(raw_cost - arm.claimed_cost_usd) > 1e-4:
        arm_fails.append(f"{arm.arm_id}:RAW_JSONL_COST_MISMATCH:${raw_cost:.6f}!=${arm.claimed_cost_usd:.6f}")

    for idx, r in enumerate(rows):
        iid = str(r.get("question_id") or r.get("item_id") or "").strip()
        if not iid:
            arm_fails.append(f"{arm.arm_id}:RAW_JSONL_MISSING_ITEM_ID:row_{idx}")
            break
        if iid in item_ids:
            arm_fails.append(f"{arm.arm_id}:RAW_JSONL_DUPLICATE_ITEM_ID:{iid}")
            break
        item_ids.add(iid)
    return item_ids


def evaluate_architectural_attestation(bundle: BenchmarkAttestationBundle) -> dict[str, Any]:
    """Fail-closed execution attestation evaluator (EDT-BAAS-001-v2.0)."""
    failures: list[str] = []
    arm_reports: list[dict[str, Any]] = []

    if not bundle.arms:
        failures.append("EMPTY_ARMS_BUNDLE")

    if bundle.estimated_spend_usd > bundle.authorized_ceiling_usd:
        failures.append(
            f"EXPENDITURE_EXCEEDS_AUTHORIZATION: ${bundle.estimated_spend_usd:.4f} > ${bundle.authorized_ceiling_usd:.4f}"
        )

    prompt_hashes = {a.system_prompt_sha256 for a in bundle.arms if a.system_prompt_sha256}
    qset_hashes = {a.dataset_question_ids_sha256 for a in bundle.arms if a.dataset_question_ids_sha256}
    dataset_hashes = {a.dataset_sha256 for a in bundle.arms if a.dataset_sha256}
    sample_counts = {a.sample_count for a in bundle.arms if a.sample_count > 0}
    if len(prompt_hashes) > 1:
        failures.append(f"ASYMMETRIC_SYSTEM_PROMPTS: {len(prompt_hashes)} distinct prompt hashes across compared arms")
    if len(qset_hashes) > 1 or len(dataset_hashes) > 1:
        failures.append("UNMATCHED_DATASET_OR_QUESTION_POPULATIONS")
    if len(sample_counts) > 1:
        failures.append(f"UNEQUAL_SAMPLE_SIZES: sample counts vary across arms {sorted(sample_counts)}")

    oss_extractors = {
        a.extractor_model_id for a in bundle.arms if a.architecture_claim == "COMPETITOR_OSS" and a.extractor_model_id
    }
    if len(oss_extractors) > 1:
        failures.append(f"ASYMMETRIC_OSS_EXTRACTORS: {sorted(oss_extractors)}")

    seen_global_request_ids: set[str] = set()

    for arm in bundle.arms:
        arm_fails: list[str] = []

        # 1. Mandatory dataset, prompt, and implementation provenance
        if not SHA256_RE.match(arm.system_prompt_sha256):
            arm_fails.append(f"{arm.arm_id}:MISSING_OR_INVALID_SYSTEM_PROMPT_SHA256")
        if not SHA256_RE.match(arm.dataset_sha256):
            arm_fails.append(f"{arm.arm_id}:MISSING_OR_INVALID_DATASET_SHA256")
        _verify_file_digest("adapter", arm.adapter_path, arm.adapter_sha256, arm.arm_id, arm_fails)
        _verify_file_digest("scoring_script", arm.scoring_script_path, arm.scoring_script_sha256, arm.arm_id, arm_fails)

        # 2. Direct raw JSONL metric & cost reconstruction
        raw_item_ids = _reconstruct_raw_jsonl(arm, arm_fails)

        # 3. Cached replay & zero-live-execution guard
        if arm.cached_replay_only or (
            arm.uncached_model_calls == 0
            and arm.architecture_claim not in ("HYBRID_RRF_BASELINE", "GEN1_PRODUCTION_MATURE")
        ):
            arm_fails.append(f"{arm.arm_id}:CACHED_REPLAY_OR_ZERO_LIVE_EXECUTION")

        # 4. Scoring instrument validation
        if arm.scoring_instrument in PROHIBITED_SCORING_INSTRUMENTS or arm.scoring_instrument not in ALLOWED_SCORING_INSTRUMENTS:
            arm_fails.append(f"{arm.arm_id}:SCORING_DIVERGENCE:{arm.scoring_instrument}")

        # 5. Summary metric/cost parity
        if abs(arm.claimed_accuracy_pct - arm.reconstructed_accuracy_pct) > 0.05:
            arm_fails.append(
                f"{arm.arm_id}:ACCURACY_RECONSTRUCTION_MISMATCH:{arm.claimed_accuracy_pct}!={arm.reconstructed_accuracy_pct}"
            )
        if abs(arm.claimed_cost_usd - arm.reconstructed_cost_usd) > 1e-4:
            arm_fails.append(
                f"{arm.arm_id}:COST_RECONSTRUCTION_MISMATCH:${arm.claimed_cost_usd:.6f}!=${arm.reconstructed_cost_usd:.6f}"
            )

        # 6. GEN0 Canonical request-bound verification
        if arm.architecture_claim == "GEN0_CANONICAL":
            if arm.memory_package_id not in QUALIFIED_GEN0_PACKAGES:
                arm_fails.append(f"{arm.arm_id}:NON_CANONICAL_GEN0_PACKAGE:{arm.memory_package_id}")
            if arm.vmn_calls_observed <= 0:
                arm_fails.append(f"{arm.arm_id}:ZERO_VMN_EXECUTION_CALLS")
            if arm.uses_benchmark_specific_routing_heuristics:
                arm_fails.append(f"{arm.arm_id}:BENCHMARK_SPECIFIC_ROUTING_HEURISTICS_IN_GEN0_CANONICAL")
            if arm.evidence_window_on_multi_turn_session:
                arm_fails.append(f"{arm.arm_id}:WHOLE_SESSION_EVIDENCE_WINDOW_TRUNCATION")
            if arm.ingestion_granularity != "turn":
                arm_fails.append(f"{arm.arm_id}:INVALID_GEN0_GRANULARITY:{arm.ingestion_granularity}")
            _verify_file_digest("vmn_core", arm.vmn_core_path, arm.expected_vmn_core_sha256, arm.arm_id, arm_fails)

            if len(arm.gen0_receipts) != arm.sample_count or arm.sample_count <= 0:
                arm_fails.append(f"{arm.arm_id}:GEN0_RECEIPT_COUNT_MISMATCH:{len(arm.gen0_receipts)}!={arm.sample_count}")
            seen_qids: set[str] = set()
            for r in arm.gen0_receipts:
                if not r.question_id or not r.request_id or not SHA256_RE.match(r.vmn_root_hash):
                    arm_fails.append(f"{arm.arm_id}:INCOMPLETE_GEN0_RECEIPT:{r.question_id}")
                    break
                expected_hash = compute_canonical_receipt_sha256({
                    "question_id": r.question_id,
                    "request_id": r.request_id,
                    "vmn_root_hash": r.vmn_root_hash,
                    "context_chars": r.context_chars,
                    "retrieval_latency_ms": r.retrieval_latency_ms,
                })
                if r.receipt_sha256 != expected_hash:
                    arm_fails.append(f"{arm.arm_id}:FORGED_GEN0_RECEIPT:{r.question_id}")
                    break
                if r.question_id in seen_qids:
                    arm_fails.append(f"{arm.arm_id}:DUPLICATE_GEN0_QUESTION_RECEIPT:{r.question_id}")
                    break
                if r.request_id in seen_global_request_ids:
                    arm_fails.append(f"{arm.arm_id}:REPLAYED_REQUEST_ID:{r.request_id}")
                    break
                seen_qids.add(r.question_id)
                seen_global_request_ids.add(r.request_id)
            if raw_item_ids and seen_qids and seen_qids != raw_item_ids:
                arm_fails.append(f"{arm.arm_id}:GEN0_RECEIPT_ITEM_MISMATCH")

        # 7. GEN1 Production observation-bound verification
        if arm.architecture_claim in GEN1_LIVE_PRODUCTION_CLASSES:
            if arm.uses_local_behavioral_cognition_wal:
                arm_fails.append(f"{arm.arm_id}:LOCAL_COGNITION_WAL_SUBSTITUTION")
            if arm.gen1_receipt_arch_used != "gen1":
                arm_fails.append(f"{arm.arm_id}:INVALID_GEN1_ARCH_HEADER:{arm.gen1_receipt_arch_used}")
            if arm.gen1_sidecar_version not in QUALIFIED_GEN1_SIDECAR_VERSIONS:
                arm_fails.append(f"{arm.arm_id}:UNQUALIFIED_GEN1_SIDECAR:{arm.gen1_sidecar_version}")
            if arm.gen1_authority_engine != "REAL_LNES22_SERVER":
                arm_fails.append(f"{arm.arm_id}:MISSING_REAL_LNES22_AUTHORITY_RECEIPT")
            if arm.uses_prereigstered_admin_contracts and not any("contract" in n.lower() for n in arm.disclosure_notes):
                arm_fails.append(f"{arm.arm_id}:UNDISCLOSED_PREREGISTERED_CONTRACTS")

            if len(arm.gen1_receipts) != arm.sample_count or arm.sample_count <= 0:
                arm_fails.append(f"{arm.arm_id}:GEN1_RECEIPT_COUNT_MISMATCH:{len(arm.gen1_receipts)}!={arm.sample_count}")
            seen_items: set[str] = set()
            for r in arm.gen1_receipts:
                if (
                    not r.item_id
                    or not r.request_id
                    or r.architecture_used != "gen1"
                    or not r.dep_root_at_entry
                    or not r.dep_root_at_commit
                ):
                    arm_fails.append(f"{arm.arm_id}:INCOMPLETE_GEN1_RECEIPT:{r.item_id}")
                    break
                expected_hash = compute_canonical_receipt_sha256({
                    "item_id": r.item_id,
                    "request_id": r.request_id,
                    "architecture_used": r.architecture_used,
                    "sidecar_version": r.sidecar_version,
                    "cognition_class": r.cognition_class,
                    "elision_source": r.elision_source,
                    "authority_engine": r.authority_engine,
                    "model_invoked": r.model_invoked,
                    "dep_root_at_entry": r.dep_root_at_entry,
                    "dep_root_at_commit": r.dep_root_at_commit,
                    "witness_quorum_met": r.witness_quorum_met,
                    "witness_verified_count": r.witness_verified_count,
                })
                if r.receipt_sha256 != expected_hash:
                    arm_fails.append(f"{arm.arm_id}:FORGED_GEN1_RECEIPT:{r.item_id}")
                    break
                if r.item_id in seen_items:
                    arm_fails.append(f"{arm.arm_id}:DUPLICATE_GEN1_ITEM_RECEIPT:{r.item_id}")
                    break
                if r.request_id in seen_global_request_ids:
                    arm_fails.append(f"{arm.arm_id}:REPLAYED_GEN1_REQUEST_ID:{r.request_id}")
                    break
                if arm.architecture_claim == "GEN1_TOOL_PASSTHROUGH":
                    if r.cognition_class in ("VERIFIED_COGNITION", "VERIFIED_EXECUTABLE_COGNITION") or r.elision_source != "NONE" or not r.model_invoked:
                        arm_fails.append(f"{arm.arm_id}:TOOL_PASSTHROUGH_MISCLASSIFIED_AS_COGNITION:{r.item_id}")
                        break
                if arm.architecture_claim == "GEN1_PRODUCTION_MATURE" and not r.model_invoked:
                    if r.elision_source not in ALLOWED_GEN1_PRODUCTION_ELISION_SOURCES:
                        arm_fails.append(f"{arm.arm_id}:INVALID_MATURE_ELISION_SOURCE:{r.elision_source}:{r.item_id}")
                        break
                    if not r.witness_quorum_met or r.witness_verified_count < 2:
                        arm_fails.append(f"{arm.arm_id}:MATURE_ELISION_WITHOUT_WITNESS_QUORUM:{r.item_id}")
                        break
                seen_items.add(r.item_id)
                seen_global_request_ids.add(r.request_id)
            if arm.architecture_claim == "GEN1_PRODUCTION_COLD" and arm.gen1_receipts:
                if not any(r.model_invoked for r in arm.gen1_receipts):
                    arm_fails.append(f"{arm.arm_id}:GEN1_COLD_ZERO_MODEL_INVOCATIONS_IN_RECEIPTS")
            if raw_item_ids and seen_items and seen_items != raw_item_ids:
                arm_fails.append(f"{arm.arm_id}:GEN1_RECEIPT_ITEM_MISMATCH")

        # 8. Production equivalence guard
        if arm.production_equivalence_claimed and arm.architecture_claim in (
            "GEN1_LOCAL_REFERENCE",
            "GEN0_CANDIDATE_RC",
            "HYBRID_RRF_BASELINE",
        ):
            arm_fails.append(f"{arm.arm_id}:INVALID_PRODUCTION_EQUIVALENCE_CLAIM:{arm.architecture_claim}")

        failures.extend(arm_fails)
        arm_reports.append({
            "arm_id": arm.arm_id,
            "architecture_claim": arm.architecture_claim,
            "passed": len(arm_fails) == 0,
            "failures": arm_fails,
        })

    return {
        "standard_version": BAAS_VERSION,
        "benchmark_id": bundle.benchmark_id,
        "publication_target": bundle.publication_target,
        "passed": len(failures) == 0,
        "failure_count": len(failures),
        "failures": failures,
        "arms": arm_reports,
    }


def evaluate_attestation_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Parse JSON dictionary into BenchmarkAttestationBundle and enforce EDT-BAAS-001-v2.0."""
    arms: list[ArmAttestationRecord] = []
    for raw_arm in data.get("arms") or []:
        g0 = [Gen0RequestReceipt(**r) for r in (raw_arm.get("gen0_receipts") or [])]
        g1 = [Gen1ObservationReceipt(**r) for r in (raw_arm.get("gen1_receipts") or [])]
        arm_kwargs = {k: v for k, v in raw_arm.items() if k not in ("gen0_receipts", "gen1_receipts")}
        arms.append(ArmAttestationRecord(**arm_kwargs, gen0_receipts=g0, gen1_receipts=g1))
    bundle = BenchmarkAttestationBundle(
        benchmark_id=str(data["benchmark_id"]),
        publication_target=str(data["publication_target"]),
        dataset_name=str(data["dataset_name"]),
        arms=arms,
        estimated_spend_usd=float(data.get("estimated_spend_usd", 0.0)),
        authorized_ceiling_usd=float(data.get("authorized_ceiling_usd", 0.0)),
        disclosed_limitations=list(data.get("disclosed_limitations") or []),
    )
    return evaluate_architectural_attestation(bundle)


def verify_attestation_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {
            "standard_version": BAAS_VERSION,
            "passed": False,
            "failure_count": 1,
            "failures": [f"MISSING_ATTESTATION_FILE:{path}"],
            "arms": [],
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    return evaluate_attestation_dict(data)


def enforce_baas_v2_or_raise(
    bundle_dict: dict[str, Any],
    attestation_out_path: Path | str | None = None,
) -> dict[str, Any]:
    """Fail-closed runner gate: evaluates EDT-BAAS-001-v2.0, persists bundle if valid, raises BaasAttestationError on failure."""
    report = evaluate_attestation_dict(bundle_dict)
    if not report["passed"]:
        raise BaasAttestationError(report)
    if attestation_out_path is not None:
        out_p = Path(attestation_out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(bundle_dict, indent=2) + "\n", encoding="utf-8")
    return report
