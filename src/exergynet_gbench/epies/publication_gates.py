"""
EDT Fail-Closed Scientific Publication Qualification Gates (PUB-GATE-01 through PUB-GATE-08).

Enforces EDT_CANONICAL_BENCHMARK_EXECUTION_STANDARD_V1 and EDT_BENCHMARK_PUBLICATION_QUALIFICATION_GATE
across every EDT benchmark campaign prior to public release (Zenodo, GitHub, Hugging Face, gBench, EPIES,
ExergyNet.org, Living White Paper).

Prohibits:
- Silent adapter substitution (e.g., BM25 or vmn_rc labeled as canonical VMN@2.1.2)
- Simulated production attribution (e.g., local CognitionWAL labeled as production GEN1)
- Unsupported scoring methods (e.g., lexical F1 >= 0.45 on conversational QA or len >= 12 on unstructured items)
- Commercial aggregation of non-commercial datasets (e.g., CC BY-NC 4.0 LoCoMo)
- Self-certification without independent auditor claim-to-evidence verification
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .attestation import (
    ALLOWED_SCORING_INSTRUMENTS,
    PROHIBITED_SCORING_INSTRUMENTS,
    SHA256_RE,
    evaluate_attestation_dict,
)

PUBLICATION_GATE_STANDARD_VERSION = "EDT-PUB-GATE-001-v1.0"
CANONICAL_VMN_212_CORE_SHA256 = "c046fbe523054fd2bea09ac24712af55e6425bc684fdb6beeb52022eb05d22ac"

ADDITIONAL_PROHIBITED_SCORERS = {
    "len_ge_12_auto_pass",
    "unstructured_auto_pass",
    "regex_heuristic_unverified",
}

NONCOMMERCIAL_LICENSE_PATTERNS = re.compile(r"(?:cc[-_ ]?by[-_ ]?nc|non[-_ ]?commercial)", re.IGNORECASE)


class PublicationQualificationError(RuntimeError):
    """Fail-closed exception raised when any of PUB-GATE-01..08 rejects a benchmark publication package."""

    def __init__(self, report: dict[str, Any]) -> None:
        self.report = report
        failed_gates = [gid for gid, g in (report.get("gates") or {}).items() if not g.get("passed")]
        super().__init__(
            f"{PUBLICATION_GATE_STANDARD_VERSION} REJECTED ({report.get('campaign_id', '?')}): failed gates {failed_gates} -> {report.get('failures')}"
        )


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def evaluate_publication_qualification(manifest: dict[str, Any]) -> dict[str, Any]:
    """Evaluate all eight fail-closed scientific publication gates (PUB-GATE-01..PUB-GATE-08)."""
    campaign_id = str(manifest.get("campaign_id") or "UNKNOWN_CAMPAIGN")
    gates: dict[str, dict[str, Any]] = {}
    all_failures: list[str] = []

    def _record_gate(gate_id: str, name: str, errs: list[str], details: dict[str, Any] | None = None) -> None:
        passed = len(errs) == 0
        gates[gate_id] = {
            "name": name,
            "passed": passed,
            "errors": errs,
            **(details or {}),
        }
        for e in errs:
            all_failures.append(f"{gate_id}:{e}")

    # ── PUB-GATE-01: Dataset & Split Disjointness ──
    g1_errs: list[str] = []
    ds_info = manifest.get("dataset") or {}
    dev_ids = set(ds_info.get("dev_ids") or [])
    heldout_ids = set(ds_info.get("heldout_ids") or [])
    if not heldout_ids and not ds_info.get("full_population_n"):
        g1_errs.append("MISSING_HELDOUT_OR_POPULATION_DEFINITION")
    overlap = sorted(dev_ids & heldout_ids)
    if overlap:
        g1_errs.append(f"DEV_HELDOUT_CONTAMINATION:{len(overlap)}_OVERLAPPING_IDS")
    ds_path_str = ds_info.get("dataset_path")
    ds_expected_sha = str(ds_info.get("dataset_sha256") or "")
    if not SHA256_RE.match(ds_expected_sha):
        g1_errs.append("INVALID_OR_MISSING_DATASET_SHA256")
    elif ds_path_str:
        dp = Path(str(ds_path_str))
        if not dp.is_file():
            g1_errs.append(f"DATASET_FILE_NOT_FOUND:{dp}")
        elif _sha256_file(dp) != ds_expected_sha:
            g1_errs.append("DATASET_FILE_SHA256_MISMATCH")
    _record_gate(
        "PUB-GATE-01",
        "Dataset & Split Disjointness",
        g1_errs,
        {"dev_count": len(dev_ids), "heldout_count": len(heldout_ids), "overlap_count": len(overlap)},
    )

    # ── PUB-GATE-02: Prompt, Model & Hyperparameter Parity ──
    g2_errs: list[str] = []
    att_dict = manifest.get("attestation_bundle") or {}
    att_path = manifest.get("attestation_bundle_path")
    if not att_dict and att_path:
        ap = Path(str(att_path))
        if ap.is_file():
            att_dict = json.loads(ap.read_text(encoding="utf-8"))
        else:
            g2_errs.append(f"ATTESTATION_FILE_NOT_FOUND:{ap}")
    arms = att_dict.get("arms") or []
    if not arms:
        g2_errs.append("EMPTY_COMPARISON_ARMS")
    else:
        intentionally_varied = set(manifest.get("intentionally_varied_parameters") or [])
        prompts = {str(a.get("system_prompt_sha256") or "") for a in arms}
        models = {str(a.get("model_id") or "") for a in arms}
        temps = {float(a.get("temperature", 0.0)) for a in arms}
        max_toks = {int(a.get("max_tokens", 1024)) for a in arms}
        if len(prompts) > 1 and "system_prompt" not in intentionally_varied:
            g2_errs.append(f"UNMATCHED_SYSTEM_PROMPTS:{len(prompts)}")
        if len(models) > 1 and "model_id" not in intentionally_varied:
            g2_errs.append(f"UNMATCHED_MODELS:{sorted(models)}")
        if len(temps) > 1 and "temperature" not in intentionally_varied:
            g2_errs.append(f"UNMATCHED_TEMPERATURES:{sorted(temps)}")
        if len(max_toks) > 1 and "max_tokens" not in intentionally_varied:
            g2_errs.append(f"UNMATCHED_MAX_TOKENS:{sorted(max_toks)}")
    _record_gate("PUB-GATE-02", "Prompt, Model & Hyperparameter Parity", g2_errs)

    # ── PUB-GATE-03: Canonical Adapter & Architecture Receipt Attestation ──
    g3_errs: list[str] = []
    baas_report: dict[str, Any] = {"passed": False, "failures": ["MISSING_ATTESTATION_BUNDLE"]}
    if att_dict:
        baas_report = evaluate_attestation_dict(att_dict)
        if not baas_report.get("passed"):
            for f in baas_report.get("failures") or []:
                g3_errs.append(f"BAAS_V2_REJECT:{f}")
        for a in arms:
            ac = str(a.get("architecture_claim") or "")
            if ac == "GEN0_CANONICAL":
                if str(a.get("expected_vmn_core_sha256") or "") != CANONICAL_VMN_212_CORE_SHA256:
                    g3_errs.append(f"{a.get('arm_id')}:NON_CANONICAL_VMN_CORE_DIGEST")
            if ac in ("GEN1_PRODUCTION_COLD", "GEN1_PRODUCTION_MATURE", "GEN1_TOOL_PASSTHROUGH"):
                if a.get("uses_local_behavioral_cognition_wal"):
                    g3_errs.append(f"{a.get('arm_id')}:SIMULATED_LOCAL_COGNITION_WAL_PROHIBITED")
    else:
        g3_errs.append("MISSING_ATTESTATION_BUNDLE")
    _record_gate("PUB-GATE-03", "Canonical Adapter & Architecture Receipt Attestation", g3_errs)

    # ── PUB-GATE-04: Approved Blinded Scoring Instrument ──
    g4_errs: list[str] = []
    scoring_meta = manifest.get("scoring") or {}
    for a in arms:
        inst = str(a.get("scoring_instrument") or "")
        if inst in PROHIBITED_SCORING_INSTRUMENTS or inst in ADDITIONAL_PROHIBITED_SCORERS or inst not in ALLOWED_SCORING_INSTRUMENTS:
            g4_errs.append(f"{a.get('arm_id')}:PROHIBITED_OR_UNSUPPORTED_SCORER:{inst}")
        if inst == "official_llm_rubric_judge":
            if scoring_meta.get("judge_blinded") is not True:
                g4_errs.append(f"{a.get('arm_id')}:LLM_JUDGE_NOT_BLINDED")
            j_mod = str(scoring_meta.get("judge_model_id") or "")
            if not j_mod:
                g4_errs.append(f"{a.get('arm_id')}:MISSING_JUDGE_MODEL_ID")
            if scoring_meta.get("prohibit_self_judging", True) and j_mod == str(a.get("model_id") or ""):
                g4_errs.append(f"{a.get('arm_id')}:SELF_JUDGING_MODEL_CONFLICT:{j_mod}")
    _record_gate("PUB-GATE-04", "Approved Blinded Scoring Instrument", g4_errs)

    # ── PUB-GATE-05: Offline Raw JSONL Metric & Cost Reconstruction ──
    g5_errs: list[str] = []
    reconstructed_arms: dict[str, dict[str, Any]] = {}
    for a in arms:
        aid = str(a.get("arm_id") or "unknown")
        rp_str = a.get("raw_observations_jsonl_path")
        rsha = str(a.get("raw_observations_sha256") or "")
        if not rp_str or not Path(str(rp_str)).is_file():
            g5_errs.append(f"{aid}:MISSING_RAW_JSONL")
            continue
        rp = Path(str(rp_str))
        if _sha256_file(rp) != rsha:
            g5_errs.append(f"{aid}:RAW_JSONL_SHA256_MISMATCH")
            continue
        rows = [json.loads(l) for l in rp.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not rows:
            g5_errs.append(f"{aid}:EMPTY_RAW_JSONL")
            continue
        corr = sum(1 for r in rows if bool(r.get("correct") is True or r.get("label") is True))
        rec_acc = round(100.0 * corr / len(rows), 2)
        rec_cost = round(sum(float(r.get("cost_usd", 0.0) or 0.0) for r in rows), 6)
        c_acc = float(a.get("claimed_accuracy_pct", -1.0))
        c_cost = float(a.get("claimed_cost_usd", -1.0))
        if abs(rec_acc - c_acc) > 0.05:
            g5_errs.append(f"{aid}:ACCURACY_MISMATCH:{rec_acc}!={c_acc}")
        if abs(rec_cost - c_cost) > 1e-4:
            g5_errs.append(f"{aid}:COST_MISMATCH:${rec_cost:.6f}!=${c_cost:.6f}")
        reconstructed_arms[aid] = {"n": len(rows), "correct": corr, "accuracy_pct": rec_acc, "cost_usd": rec_cost}
    _record_gate("PUB-GATE-05", "Offline Raw JSONL Metric & Cost Reconstruction", g5_errs, {"reconstructed_arms": reconstructed_arms})

    # ── PUB-GATE-06: Commercial License Segregation ──
    g6_errs: list[str] = []
    lic_meta = manifest.get("license_governance") or {}
    lic_id = str(lic_meta.get("dataset_license") or "")
    if not lic_id:
        g6_errs.append("MISSING_DATASET_LICENSE")
    elif NONCOMMERCIAL_LICENSE_PATTERNS.search(lic_id):
        if lic_meta.get("commercial_claim_permitted") is not False:
            g6_errs.append(f"NONCOMMERCIAL_DATASET_COMMERCIAL_CLAIM_PROHIBITED:{lic_id}")
        if lic_meta.get("segregated_noncommercial_track") is not True:
            g6_errs.append(f"NONCOMMERCIAL_DATASET_NOT_SEGREGATED:{lic_id}")
    _record_gate("PUB-GATE-06", "Commercial License Segregation", g6_errs, {"dataset_license": lic_id})

    # ── PUB-GATE-07: Supersession & Historical Preservation ──
    g7_errs: list[str] = []
    sup_meta = manifest.get("supersession_governance") or {}
    if sup_meta.get("historical_observations_modified") is not False:
        g7_errs.append("HISTORICAL_OBSERVATIONS_MODIFICATION_FLAG_NOT_FALSE")
    prior_versions = sup_meta.get("prior_public_versions")
    if not isinstance(prior_versions, list):
        g7_errs.append("MISSING_PRIOR_PUBLIC_VERSIONS_LIST")
    else:
        for idx, pv in enumerate(prior_versions):
            if not pv.get("version_id") or pv.get("disposition") not in ("SUPERSEDED", "HISTORICAL_PRESERVED", "CANONICAL"):
                g7_errs.append(f"INVALID_PRIOR_VERSION_DISPOSITION:index_{idx}")
            if pv.get("disposition") == "SUPERSEDED" and not pv.get("supersession_reason"):
                g7_errs.append(f"MISSING_SUPERSESSION_REASON:{pv.get('version_id')}")
    if sup_meta.get("negative_findings_preserved") is not True:
        g7_errs.append("NEGATIVE_FINDINGS_PRESERVATION_NOT_CONFIRMED")
    _record_gate("PUB-GATE-07", "Supersession & Historical Preservation", g7_errs)

    # ── PUB-GATE-08: Expenditure Ceiling & Independent Auditor Separation ──
    g8_errs: list[str] = []
    exp_meta = manifest.get("expenditure_and_audit") or {}
    actual_spend = float(exp_meta.get("actual_spend_usd", -1.0))
    ceiling_spend = float(exp_meta.get("authorized_ceiling_usd", -1.0))
    if actual_spend < 0 or ceiling_spend < 0:
        g8_errs.append("MISSING_EXPENDITURE_VALUES")
    elif actual_spend > ceiling_spend + 1e-9:
        g8_errs.append(f"EXPENDITURE_CEILING_EXCEEDED:${actual_spend:.6f}>${ceiling_spend:.6f}")

    exec_agent = str(exp_meta.get("execution_session_id") or "").strip()
    audit_agent = str(exp_meta.get("independent_auditor_session_id") or "").strip()
    audit_sha = str(exp_meta.get("independent_audit_report_sha256") or "").strip()
    audit_path = exp_meta.get("independent_audit_report_path")
    if not exec_agent or not audit_agent:
        g8_errs.append("MISSING_EXECUTION_OR_AUDITOR_SESSION_ID")
    elif exec_agent == audit_agent:
        g8_errs.append(f"AUDITOR_NOT_INDEPENDENT_FROM_EXECUTOR:{exec_agent}")
    if exp_meta.get("independent_claim_to_evidence_verified") is not True:
        g8_errs.append("INDEPENDENT_CLAIM_TO_EVIDENCE_NOT_VERIFIED")
    if not SHA256_RE.match(audit_sha):
        g8_errs.append("MISSING_OR_INVALID_AUDIT_REPORT_SHA256")
    elif audit_path:
        ap2 = Path(str(audit_path))
        if not ap2.is_file() or _sha256_file(ap2) != audit_sha:
            g8_errs.append("AUDIT_REPORT_FILE_MISSING_OR_SHA256_MISMATCH")
    _record_gate(
        "PUB-GATE-08",
        "Expenditure Ceiling & Independent Auditor Separation",
        g8_errs,
        {"actual_spend_usd": actual_spend, "authorized_ceiling_usd": ceiling_spend},
    )

    passed_all = len(all_failures) == 0
    return {
        "standard_version": PUBLICATION_GATE_STANDARD_VERSION,
        "campaign_id": campaign_id,
        "passed": passed_all,
        "gates_passed_count": sum(1 for g in gates.values() if g["passed"]),
        "gates_total_count": 8,
        "gates": gates,
        "failures": all_failures,
    }


def enforce_publication_gates_or_raise(manifest: dict[str, Any], out_path: Path | None = None) -> dict[str, Any]:
    report = evaluate_publication_qualification(manifest)
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not report["passed"]:
        raise PublicationQualificationError(report)
    return report
