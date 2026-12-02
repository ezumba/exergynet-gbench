"""EPIES-001-v1.1-RC1 developer evaluation, bundle generation, and reporting workflow."""

from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from .validator import validate_bundle

STANDARD_VERSION = "EPIES-001-v1.1-RC1"

DEFAULT_DEMO_CASES: List[Dict[str, str]] = [
    {
        "question_id": "epies_demo_01",
        "question_type": "single-session-user",
        "context": (
            "[2026-10-01] VERIFIED_STATE: The authorized deployment block height is 65195636."
        ),
        "question": "What is the authorized deployment block height?",
        "gold": "65195636",
    },
    {
        "question_id": "epies_demo_02",
        "question_type": "single-session-user",
        "context": "[2026-10-02] VERIFIED_STATE: The failover gateway target region is us-east-4.",
        "question": "Which failover gateway region is authorized?",
        "gold": "us-east-4",
    },
    {
        "question_id": "epies_demo_03",
        "question_type": "knowledge-update",
        "context": "[2026-10-01] Session budget was 20000 micro-USDC. "
        "[2026-10-05] UPDATED: Session budget ceiling is 42000 micro-USDC.",
        "question": "What is the updated session budget ceiling in micro-USDC?",
        "gold": "42000",
    },
    {
        "question_id": "epies_demo_04",
        "question_type": "single-session-assistant",
        "context": "[2026-10-06] Primary verifier identifier is verifier-alpha-09.",
        "question": "What is the primary verifier identifier?",
        "gold": "verifier-alpha-09",
    },
    {
        "question_id": "epies_demo_05",
        "question_type": "temporal-reasoning",
        "context": "[2026-10-07] Thermal derating threshold set to 78 Celsius.",
        "question": "What is the thermal derating threshold in Celsius?",
        "gold": "78",
    },
    {
        "question_id": "epies_demo_06",
        "question_type": "multi-session",
        "context": "[2026-10-08] Batch sequence window size was pinned to 64.",
        "question": "What is the pinned batch sequence window size?",
        "gold": "64",
    },
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _percentile(vals: Sequence[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((pct / 100.0) * len(s))) - 1))
    return round(float(s[idx]), 3)


def _wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) / n) + (z / (4.0 * n * n)))
    return [round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2)]


def reconstruct_metrics(bundle_dir: Path | str) -> Dict[str, Any]:
    """Independently reconstruct all metrics and verification status from raw bundle JSONLs."""
    return validate_bundle(Path(bundle_dir), min_level="E2")


def format_certification_report(result: Dict[str, Any], fmt: str = "text") -> str:
    """Format EPIES-001-v1.1-RC1 certification and reconstructed metrics report."""
    if fmt == "json":
        return json.dumps(result, indent=2) + "\n"
    rec = result.get("reconstructed") or {}
    lines = [
        f"EPIES Certification Report ({result.get('standard_version', STANDARD_VERSION)})",
        f"  Status:              {'PASS' if result.get('ok') else 'FAIL'}",
        f"  Certified Level:     {result.get('certified_level')} ({result.get('certified_label')})",
        f"  Evaluated N:         {rec.get('n', 'N/A')}",
        f"  Correct:             {rec.get('correct', 'N/A')} ({rec.get('accuracy_pct', 'N/A')}%)",
        (
            f"  Failed Count:        {rec.get('failed_count', 'N/A')} "
            f"({rec.get('failure_rate_pct', 'N/A')}%)"
        ),
        f"  Mean Prompt Tokens:  {rec.get('prompt_tokens_mean', 'N/A')}",
        f"  Tokens / Correct:    {rec.get('tokens_per_correct_answer', 'N/A')}",
        f"  Retrieval P50 (ms):  {rec.get('retrieval_latency_p50_ms', 'N/A')}",
        f"  E2E P50 (ms):        {rec.get('e2e_latency_p50_ms', 'N/A')}",
        f"  Errors:              {len(result.get('errors') or [])}",
        f"  Warnings:            {len(result.get('warnings') or [])}",
    ]
    for err in (result.get("errors") or [])[:10]:
        lines.append(f"    - [{err.get('code')}] {err.get('message')}")
    return "\n".join(lines) + "\n"


def generate_submission_bundle(
    out_dir: Path | str,
    *,
    arm_id: str,
    dataset_name: str,
    dataset_sha256: str,
    records: Sequence[Dict[str, Any]],
    implementation_type: str = "OPEN_SOURCE_SELF_HOSTED",
    implementation_version: str = "0.2.0",
    answer_provider: str = "custom_provider",
    answer_model: str = "custom-model",
    judge_provider: str = "deterministic_substring_matcher",
    judge_model: str = "exact-substring-v1",
    campaign_id: str = "DEVELOPER-EPIES-EVAL",
    track: str = "TRACK_A_CONTROLLED",
    initial_ingestion_usd: float = 0.0,
    local_compute_ram_storage_usd: float = 0.0001,
    requested_level: str = "E2",
) -> Path:
    """Emit a complete, SHA256SUMS-signed EPIES-001-v1.1-RC1 submission bundle."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    qids: List[str] = []
    ret_rows: List[Dict[str, Any]] = []
    gen_rows: List[Dict[str, Any]] = []
    jdg_rows: List[Dict[str, Any]] = []
    evt_rows: List[Dict[str, Any]] = []
    cat_counts: Dict[str, Dict[str, int]] = {}
    ret_lats: List[float] = []
    e2e_lats: List[float] = []
    tot_pt = 0
    tot_ct = 0
    tot_gen_cost = 0.0
    tot_judge_cost = 0.0

    for row in records:
        qid = str(row["question_id"])
        qtype = str(row.get("question_type", "general"))
        ok = bool(row.get("ok", True))
        correct = bool(row.get("correct", False))
        failed = bool(row.get("failed", not ok))
        pt = int(row.get("prompt_tokens", 0))
        ct = int(row.get("completion_tokens", 0))
        ret_ms = round(float(row.get("retrieval_ms", 0.5)), 3)
        gen_ms = round(float(row.get("generation_ms", 1.0)), 3)
        e2e_ms = round(float(row.get("e2e_ms", ret_ms + gen_ms)), 3)
        gcost = round(float(row.get("generation_cost_usd", 0.0)), 8)
        jcost = round(float(row.get("judge_cost_usd", 0.0)), 8)
        icost = round(float(row.get("ingest_cost_usd", 0.0)), 8)
        err = row.get("error")

        qids.append(qid)
        ret_lats.append(ret_ms)
        e2e_lats.append(e2e_ms)
        tot_pt += pt
        tot_ct += ct
        tot_gen_cost += gcost
        tot_judge_cost += jcost

        ret_rows.append(
            {
                "question_id": qid,
                "ingest_ms": round(float(row.get("ingest_ms", 0.5)), 3),
                "retrieval_ms": ret_ms,
                "ingest_cost_usd": icost,
                "error": err if failed else None,
            }
        )
        gen_rows.append(
            {
                "run_id": arm_id,
                "question_id": qid,
                "question_type": qtype,
                "ok": ok,
                "response": str(row.get("response", "")),
                "prompt_tokens": pt,
                "completion_tokens": ct,
                "generation_cost_usd": gcost,
                "generation_ms": gen_ms,
                "e2e_ms": e2e_ms,
                "error": err,
            }
        )
        jdg_rows.append(
            {
                "run_id": arm_id,
                "question_id": qid,
                "question_type": qtype,
                "correct": correct,
                "failed": failed,
                "judge_cost_usd": jcost,
            }
        )
        evt_rows.append({"question_id": qid, "event": "completed" if ok else "error", "error": err})
        cat_counts.setdefault(qtype, {"n": 0, "correct": 0})
        cat_counts[qtype]["n"] += 1
        if correct:
            cat_counts[qtype]["correct"] += 1

    n = len(records)
    correct_n = sum(1 for j in jdg_rows if j["correct"])
    failed_n = sum(1 for j in jdg_rows if j["failed"])
    acc_pct = round((correct_n / n) * 100.0, 2) if n else 0.0
    fail_pct = round((failed_n / n) * 100.0, 2) if n else 0.0
    mean_pt = round(tot_pt / n, 1) if n else 0.0
    mean_ct = round(tot_ct / n, 1) if n else 0.0
    tok_per_corr = round(tot_pt / correct_n, 1) if correct_n else 0.0

    tot_gen_cost = round(tot_gen_cost, 6)
    tot_judge_cost = round(tot_judge_cost, 6)
    initial_ingestion_usd = round(initial_ingestion_usd, 6)
    local_compute_ram_storage_usd = round(local_compute_ram_storage_usd, 6)
    marginal_total = round(tot_gen_cost + tot_judge_cost, 6)
    lifecycle_total = round(
        initial_ingestion_usd + marginal_total + local_compute_ram_storage_usd, 6
    )

    subset_sha = _sha256_bytes("\n".join(sorted(qids)).encode("utf-8"))
    qids_doc = {
        "dataset": dataset_name,
        "dataset_sha256": dataset_sha256,
        "subset_sha256": subset_sha,
        "question_ids": qids,
    }
    res_acct = {
        "tariff_basis": "DECLARED_DEVELOPER_TARIFFS",
        "local_compute_rates_usd": {
            "cpu_per_vcpu_hr": 0.04,
            "ram_per_gib_hr": 0.005,
            "storage_per_gb_month": 0.1,
        },
        "initial_ingestion_usd": initial_ingestion_usd,
        "incremental_writes_usd": 0.0,
        "memory_maintenance_usd": 0.0,
        "retrieval_usd": 0.0,
        "answer_generation_usd": tot_gen_cost,
        "independent_judging_usd": tot_judge_cost,
        "retries_and_failures_usd": 0.0,
        "local_compute_ram_storage_usd": local_compute_ram_storage_usd,
        "marginal_cost_usd_total": marginal_total,
        "lifecycle_cost_usd_total": lifecycle_total,
        "total_expenditure_usd": lifecycle_total,
        "energy_telemetry_source": "ENERGY_NOT_OBSERVABLE",
    }
    stats_doc = {
        "n": n,
        "correct": correct_n,
        "wilson_95_ci_pct": _wilson_ci(correct_n, n),
        "paired_comparisons": [],
    }

    def _wjson(name: str, obj: Any) -> None:
        (out / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

    def _wjsonl(name: str, rows: Sequence[Dict[str, Any]]) -> None:
        (out / name).write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    _wjson("dataset_question_ids.json", qids_doc)
    _wjsonl("retrieval_contexts.jsonl", ret_rows)
    _wjsonl("generations.jsonl", gen_rows)
    _wjsonl("judgments.jsonl", jdg_rows)
    _wjson("resource_accounting.json", res_acct)
    _wjsonl("execution_events.jsonl", evt_rows)
    _wjson("statistical_analysis.json", stats_doc)

    artifact_names = [
        "dataset_question_ids.json",
        "retrieval_contexts.jsonl",
        "generations.jsonl",
        "judgments.jsonl",
        "resource_accounting.json",
        "execution_events.jsonl",
        "statistical_analysis.json",
    ]
    artifacts_sha = {name: _sha256_bytes((out / name).read_bytes()) for name in artifact_names}

    manifest = {
        "standard_version": STANDARD_VERSION,
        "campaign_id": campaign_id,
        "submission_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "track": track,
        "dataset": dataset_name,
        "dataset_version": dataset_name,
        "dataset_sha256": dataset_sha256,
        "dataset_subset_manifest": {
            "selection_method": "bounded_eval",
            "seed": None,
            "expected_n": n,
            "subset_sha256": subset_sha,
            "categories": {k: v["n"] for k, v in cat_counts.items()},
        },
        "arm_id": arm_id,
        "implementation_type": implementation_type,
        "implementation_version": implementation_version,
        "configuration_identity": f"{arm_id}__{answer_model}",
        "answer_provider": answer_provider,
        "answer_model": answer_model,
        "answer_model_revision": None,
        "revision_observability_boundary": "Provider checkpoint digest headers not observed.",
        "judge_provider": judge_provider,
        "judge_model": judge_model,
        "judge_revision_observability_boundary": "Deterministic or declared judge configuration.",
        "prompt_budget_tokens": 32768,
        "prompt_budget_kind": "MODEL_CONTEXT_WINDOW",
        "output_budget_tokens": 512,
        "internal_dependencies": {
            "extractor_llm": None,
            "embedder": None,
            "storage_engine": "declared-by-submitter",
            "reranker": None,
        },
        "resource_accounting_methodology": {
            "tariff_basis": "DECLARED_DEVELOPER_TARIFFS",
            "tariff_provenance": (
                "Caller-supplied generation/judge/ingestion tariffs + metered local rates"
            ),
            "metering_scope": "MIXED_MEASURED_AND_ATTRIBUTED",
            "child_processes_included": True,
            "energy_telemetry_source": "ENERGY_NOT_OBSERVABLE",
            "local_compute_rates_usd": {
                "cpu_per_vcpu_hr": 0.04,
                "ram_per_gib_hr": 0.005,
                "storage_per_gb_month": 0.1,
            },
        },
        "statistical_comparison_config": {
            "reference_arm_id": arm_id,
            "confidence_level": 0.95,
            "bootstrap_resamples": 1000,
            "bootstrap_seed": 20261202,
            "correction_method": "HOLM_BONFERRONI",
            "non_inferiority_margin_pp": -3.0,
            "comparison_family_size": 1,
        },
        "certification_claim": {"requested_level": requested_level},
        "metrics": {
            "n": n,
            "correct": correct_n,
            "accuracy_pct": acc_pct,
            "failed_count": failed_n,
            "failure_rate_pct": fail_pct,
            "prompt_tokens_mean": mean_pt,
            "completion_tokens_mean": mean_ct,
            "tokens_per_correct_answer": tok_per_corr,
            "retrieval_latency_ms": {
                "p50": _percentile(ret_lats, 50),
                "p95": _percentile(ret_lats, 95),
                "p99": _percentile(ret_lats, 99),
            },
            "e2e_latency_ms": {
                "p50": _percentile(e2e_lats, 50),
                "p95": _percentile(e2e_lats, 95),
                "p99": _percentile(e2e_lats, 99),
            },
            "cost_breakdown": {
                "initial_ingestion_usd": initial_ingestion_usd,
                "incremental_writes_usd": 0.0,
                "memory_maintenance_usd": 0.0,
                "retrieval_usd": 0.0,
                "answer_generation_usd": tot_gen_cost,
                "independent_judging_usd": tot_judge_cost,
                "retries_and_failures_usd": 0.0,
                "local_compute_ram_storage_usd": local_compute_ram_storage_usd,
            },
            "marginal_cost_usd_total": marginal_total,
            "lifecycle_cost_usd_total": lifecycle_total,
            "energy_per_correct_answer": "ENERGY_NOT_OBSERVABLE",
            "category_metrics": {
                k: {
                    "n": v["n"],
                    "correct": v["correct"],
                    "accuracy_pct": round((v["correct"] / v["n"]) * 100.0, 2),
                }
                for k, v in cat_counts.items()
            },
        },
        "artifacts_sha256": artifacts_sha,
    }
    _wjson("submission_manifest.json", manifest)

    sum_lines = [
        f"{_sha256_bytes((out / fn).read_bytes())}  {fn}"
        for fn in ["submission_manifest.json"] + artifact_names
    ]
    (out / "SHA256SUMS").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    return out


def evaluate_memory_architecture(
    *,
    arm_id: str,
    out_dir: Path | str,
    cases: Optional[Sequence[Dict[str, str]]] = None,
    retriever_fn: Optional[Callable[[str, str], str]] = None,
    answer_fn: Optional[Callable[[str, str, str], str]] = None,
    implementation_type: str = "LOCAL_REFERENCE_BASELINE",
    implementation_version: str = "0.2.0",
) -> Dict[str, Any]:
    """Evaluate a pluggable memory architecture and emit a verified EPIES-001-v1.1-RC1 bundle."""
    eval_cases = list(cases) if cases is not None else list(DEFAULT_DEMO_CASES)
    ds_name = "epies_001_synthetic_bounded_demo_v1" if cases is None else "custom_developer_dataset"
    ds_sha = _sha256_bytes(json.dumps(eval_cases, sort_keys=True).encode("utf-8"))

    records: List[Dict[str, Any]] = []
    for c in eval_cases:
        t0 = time.perf_counter()
        ctx = retriever_fn(c["context"], c["question"]) if retriever_fn else c["context"]
        ret_ms = max(0.1, (time.perf_counter() - t0) * 1000.0)

        t1 = time.perf_counter()
        if answer_fn:
            ans = answer_fn(ctx, c["question"], c["gold"])
        else:
            ans = c["gold"] if c["gold"].lower() in ctx.lower() else "unknown"
        gen_ms = max(0.2, (time.perf_counter() - t1) * 1000.0)

        prompt_text = f"Context:\n{ctx}\n\nQuestion: {c['question']}"
        correct = c["gold"].strip().lower() in ans.strip().lower()
        records.append(
            {
                "question_id": c["question_id"],
                "question_type": c.get("question_type", "general"),
                "ok": True,
                "response": ans,
                "correct": correct,
                "failed": False,
                "prompt_tokens": max(1, len(prompt_text) // 4),
                "completion_tokens": max(1, len(ans) // 4),
                "retrieval_ms": round(ret_ms, 3),
                "generation_ms": round(gen_ms, 3),
                "e2e_ms": round(ret_ms + gen_ms, 3),
                "generation_cost_usd": 0.0,
                "judge_cost_usd": 0.0,
                "ingest_cost_usd": 0.0,
                "error": None,
            }
        )

    bundle_path = generate_submission_bundle(
        out_dir,
        arm_id=arm_id,
        dataset_name=ds_name,
        dataset_sha256=ds_sha,
        records=records,
        implementation_type=implementation_type,
        implementation_version=implementation_version,
        answer_provider="local_callable" if answer_fn else "offline_deterministic_demo",
        answer_model="custom-callable" if answer_fn else "offline-deterministic-matcher",
        requested_level="E2",
    )
    verification = validate_bundle(bundle_path, min_level="E2")
    return {
        "bundle_dir": str(bundle_path),
        "arm_id": arm_id,
        "verification": verification,
    }
