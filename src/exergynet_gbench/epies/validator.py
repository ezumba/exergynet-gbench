#!/usr/bin/env python3
"""Hardened EPIES-001-v1.1-RC1 Submission Validator & Evidence Reconstructor.

Implements:
- Untrusted input & path/symlink escape protections, bounded parsing, strict JSON (no NaN/Inf/dup keys).
- Full JSON Schema Draft 2020-12 validation with explicit RFC-3339 date-time & sha256 format checks.
- Complete artifact SHA-256 & SHA256SUMS verification.
- Independent metric reconstruction from retrieval_contexts, generations, judgments, dataset_question_ids,
  resource_accounting, execution_events, and statistical_analysis.
- Statistical governance (Wilson CI, paired contingency, exact McNemar, paired bootstrap, Holm-Bonferroni).
- Symmetrical economic accounting & Track C/D/E rules.
- Certification level determination: E0..E4 (never self-awarding E4).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from jsonschema import Draft202012Validator, FormatChecker

_LOCAL_SCHEMA = Path(__file__).resolve().parent / "epies_001_schema_v1.1_rc1.json"
DEFAULT_SCHEMA_PATH = _LOCAL_SCHEMA if _LOCAL_SCHEMA.exists() else (Path(__file__).resolve().parent.parent / "spec/epies_001_schema_v1.1_rc1.json")

MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_JSONL_BYTES = 128 * 1024 * 1024
MAX_JSONL_LINES = 50_000
MAX_LINE_BYTES = 2 * 1024 * 1024

MANDATORY_E2_ARTIFACTS = (
    "dataset_question_ids.json",
    "retrieval_contexts.jsonl",
    "generations.jsonl",
    "judgments.jsonl",
    "resource_accounting.json",
    "execution_events.jsonl",
    "statistical_analysis.json",
)

RFC3339_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
PLACEHOLDER_RE = re.compile(r"^(placeholder|test_placeholder|dummy|tbd$|n/a$|unknown$|none$)", re.IGNORECASE)
VALID_IMPL_TYPES = {
    "HOSTED_COMMERCIAL_SAAS",
    "OPEN_SOURCE_SELF_HOSTED",
    "LOCAL_OSS_PRODUCTION",
    "LOCAL_RELEASE_CANDIDATE",
    "LOCAL_REFERENCE_BASELINE",
    "DIAGNOSTIC_REFERENCE",
}
VALID_TRACKS = {
    "TRACK_A_CONTROLLED",
    "TRACK_B_NATIVE",
    "TRACK_C_CONSTRAINED",
    "TRACK_D_SCALING",
    "TRACK_E_LIFECYCLE",
}


class ValidationErrorDetail(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _make_format_checker() -> FormatChecker:
    fc = FormatChecker()

    @fc.checks("date-time")
    def _check_datetime(val: Any) -> bool:
        if not isinstance(val, str) or not RFC3339_RE.match(val):
            return False
        try:
            datetime.fromisoformat(val.replace("Z", "+00:00"))
            return True
        except ValueError:
            return False

    return fc


FORMAT_CHECKER = _make_format_checker()


def _no_bad_constants(val: str) -> Any:
    raise ValidationErrorDetail("INVALID_JSON_CONSTANT", f"Disallowed numeric constant: {val}")


def _no_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    obj: Dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValidationErrorDetail("DUPLICATE_JSON_KEY", f"Duplicate JSON key: {k}")
        obj[k] = v
    return obj


def _assert_finite_numbers(obj: Any, path: str = "$") -> None:
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            raise ValidationErrorDetail("NON_FINITE_NUMBER", f"Non-finite number at {path}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_finite_numbers(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _assert_finite_numbers(v, f"{path}[{idx}]")


def _safe_resolve_rel(bundle_root: Path, rel_path: str) -> Path:
    if not isinstance(rel_path, str) or not rel_path or "\x00" in rel_path or "\\" in rel_path:
        raise ValidationErrorDetail("UNSAFE_PATH", f"Invalid artifact path: {rel_path!r}")
    p = Path(rel_path)
    if p.is_absolute():
        raise ValidationErrorDetail("UNSAFE_PATH", f"Absolute artifact path rejected: {rel_path}")
    if ".." in p.parts or "." in p.parts:
        raise ValidationErrorDetail("UNSAFE_PATH", f"Relative traversal segment rejected: {rel_path}")

    root_resolved = bundle_root.resolve()
    # Walk path components to reject symlinks even before final resolve
    cur = bundle_root
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValidationErrorDetail("SYMLINK_ESCAPE", f"Symlink artifact rejected: {rel_path}")
    target = (bundle_root / p).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise ValidationErrorDetail("PATH_ESCAPE", f"Artifact escapes bundle root: {rel_path}") from exc
    if target.exists() and not target.is_file():
        raise ValidationErrorDetail("NOT_A_FILE", f"Artifact is not a regular file: {rel_path}")
    return target


def _load_json_strict(path: Path, max_bytes: int) -> Any:
    sz = path.stat().st_size
    if sz > max_bytes:
        raise ValidationErrorDetail("FILE_TOO_LARGE", f"{path.name} exceeds byte limit ({sz} > {max_bytes})")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValidationErrorDetail("INVALID_UTF8", f"{path.name} is not valid UTF-8") from exc
    try:
        data = json.loads(text, parse_constant=_no_bad_constants, object_pairs_hook=_no_duplicate_keys)
    except ValidationErrorDetail:
        raise
    except json.JSONDecodeError as exc:
        raise ValidationErrorDetail("MALFORMED_JSON", f"Malformed JSON in {path.name}: {exc.msg}") from exc
    _assert_finite_numbers(data, path.name)
    return data


def _load_jsonl_strict(path: Path) -> List[Dict[str, Any]]:
    sz = path.stat().st_size
    if sz > MAX_JSONL_BYTES:
        raise ValidationErrorDetail("FILE_TOO_LARGE", f"{path.name} exceeds JSONL limit ({sz} > {MAX_JSONL_BYTES})")
    rows: List[Dict[str, Any]] = []
    with path.open("rb") as f:
        for line_no, raw_line in enumerate(f, start=1):
            if line_no > MAX_JSONL_LINES:
                raise ValidationErrorDetail("TOO_MANY_LINES", f"{path.name} exceeds {MAX_JSONL_LINES} lines")
            if len(raw_line) > MAX_LINE_BYTES:
                raise ValidationErrorDetail("LINE_TOO_LONG", f"{path.name} line {line_no} exceeds byte limit")
            try:
                line = raw_line.decode("utf-8").strip()
            except UnicodeDecodeError as exc:
                raise ValidationErrorDetail("INVALID_UTF8", f"{path.name} line {line_no} invalid UTF-8") from exc
            if not line:
                continue
            try:
                obj = json.loads(line, parse_constant=_no_bad_constants, object_pairs_hook=_no_duplicate_keys)
            except ValidationErrorDetail:
                raise
            except json.JSONDecodeError as exc:
                raise ValidationErrorDetail("MALFORMED_JSONL", f"Malformed JSONL in {path.name} line {line_no}: {exc.msg}") from exc
            if not isinstance(obj, dict):
                raise ValidationErrorDetail("MALFORMED_JSONL", f"{path.name} line {line_no} must be a JSON object")
            _assert_finite_numbers(obj, f"{path.name}:{line_no}")
            rows.append(obj)
    return rows


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _percentile(vals: List[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))
    return float(s[idx])


def _wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) / n) + (z / (4.0 * n * n)))
    return (round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2))


def _mcnemar_exact(a: List[bool], b: List[bool]) -> Dict[str, Any]:
    n11 = sum(1 for x, y in zip(a, b) if x and y)
    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if not x and y)
    n00 = sum(1 for x, y in zip(a, b) if not x and not y)
    k = n10 + n01
    if k == 0:
        p = 1.0
    else:
        lo = min(n10, n01)
        tail = sum(math.comb(k, i) * (0.5 ** k) for i in range(0, lo + 1))
        p = min(1.0, 2.0 * tail)
    return {"both_correct": n11, "a_only": n10, "b_only": n01, "both_wrong": n00, "p_value": round(p, 6)}


def _holm_bonferroni(pvals: List[float]) -> List[float]:
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    adj = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = min(1.0, p * (m - rank))
        running_max = max(running_max, val)
        adj[orig_idx] = round(running_max, 6)
    return adj


def _bootstrap_ci(a: List[bool], b: List[bool], n_boot: int, seed: int) -> Tuple[float, float]:
    n = len(a)
    if n == 0:
        return (0.0, 0.0)
    rng = random.Random(seed)
    pairs = [(1 if x else 0, 1 if y else 0) for x, y in zip(a, b)]
    diffs = []
    for _ in range(n_boot):
        s = 0
        for _i in range(n):
            x, y = pairs[rng.randrange(n)]
            s += x - y
        diffs.append(100.0 * s / n)
    diffs.sort()
    return (round(diffs[int(0.025 * n_boot)], 2), round(diffs[int(0.975 * n_boot)], 2))


def validate_bundle(
    bundle_dir: Path,
    *,
    schema_path: Optional[Path] = None,
    min_level: str = "E2",
    require_attestation: bool = False,
) -> Dict[str, Any]:
    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []

    def add_err(code: str, msg: str) -> None:
        errors.append({"code": code, "message": msg})

    def add_warn(code: str, msg: str) -> None:
        warnings.append({"code": code, "message": msg})

    if not bundle_dir.exists() or not bundle_dir.is_dir():
        return {
            "ok": False,
            "certified_level": "E0",
            "certified_label": "SELF_REPORTED",
            "errors": [{"code": "BUNDLE_NOT_FOUND", "message": "Submission directory does not exist"}],
            "warnings": [],
            "reconstructed": {},
        }

    # Check manifest safely
    try:
        manifest_p = _safe_resolve_rel(bundle_dir, "submission_manifest.json")
        if not manifest_p.exists():
            return {
                "ok": False,
                "certified_level": "E0",
                "certified_label": "SELF_REPORTED",
                "errors": [{"code": "MISSING_MANIFEST", "message": "Missing submission_manifest.json"}],
                "warnings": [],
                "reconstructed": {},
            }
        manifest = _load_json_strict(manifest_p, MAX_MANIFEST_BYTES)
    except ValidationErrorDetail as exc:
        return {
            "ok": False,
            "certified_level": "E0",
            "certified_label": "SELF_REPORTED",
            "errors": [{"code": exc.code, "message": exc.message}],
            "warnings": [],
            "reconstructed": {},
        }

    if not isinstance(manifest, dict):
        return {
            "ok": False,
            "certified_level": "E0",
            "certified_label": "SELF_REPORTED",
            "errors": [{"code": "INVALID_MANIFEST", "message": "submission_manifest.json must be an object"}],
            "warnings": [],
            "reconstructed": {},
        }

    # 1. Schema validation (v1.1-RC1 strict Draft 2020-12)
    s_path = schema_path or DEFAULT_SCHEMA_PATH
    schema = json.loads(s_path.read_text(encoding="utf-8"))
    std_ver = manifest.get("standard_version")
    is_v1_legacy = std_ver == "EPIES-001-v1.0"
    if std_ver not in ("EPIES-001-v1.1-RC1", "EPIES-001-v1.0"):
        add_err("UNSUPPORTED_VERSION", f"Unsupported standard_version: {std_ver!r}")
    elif is_v1_legacy:
        add_warn("LEGACY_V1_BUNDLE", "EPIES-001-v1.0 legacy bundle cannot exceed E1 without full v1.1 evidence artifacts.")

    if std_ver == "EPIES-001-v1.1-RC1":
        validator = Draft202012Validator(schema, format_checker=FORMAT_CHECKER)
        for err in sorted(validator.iter_errors(manifest), key=lambda e: list(e.path)):
            loc = ".".join(str(x) for x in err.path) or "$"
            add_err("SCHEMA_VIOLATION", f"{loc}: {err.message}")
    else:
        # Even for v1.0 legacy, enforce basic integrity fields & forbid placeholders / empty artifacts
        for req in ("standard_version", "campaign_id", "submission_utc", "track", "dataset", "dataset_sha256", "arm_id", "implementation_type", "answer_model", "judge_model", "metrics", "artifacts_sha256"):
            if req not in manifest:
                add_err("SCHEMA_VIOLATION", f"Missing required v1.0 field: {req}")
        if manifest.get("track") not in VALID_TRACKS:
            add_err("INVALID_TRACK", f"Unsupported track: {manifest.get('track')!r}")
        if manifest.get("implementation_type") not in VALID_IMPL_TYPES:
            add_err("UNSUPPORTED_IMPLEMENTATION_TYPE", f"Unsupported implementation_type: {manifest.get('implementation_type')!r}")
        if not FORMAT_CHECKER.conforms(manifest.get("submission_utc", ""), "date-time"):
            add_err("INVALID_TIMESTAMP", "submission_utc must be valid RFC-3339 date-time")
        if not SHA256_RE.match(str(manifest.get("dataset_sha256", ""))):
            add_err("INVALID_DIGEST", "dataset_sha256 must be 64 lowercase hex characters")
        for fld in ("campaign_id", "dataset", "arm_id", "answer_model", "judge_model"):
            if PLACEHOLDER_RE.match(str(manifest.get(fld, "")).strip()):
                add_err("PLACEHOLDER_ID", f"Placeholder value rejected for {fld}")
        m_v1 = manifest.get("metrics") or {}
        for mreq in ("n", "correct", "accuracy_pct", "failed_count", "failure_rate_pct", "prompt_tokens_mean", "retrieval_latency_ms", "e2e_latency_ms", "marginal_cost_usd_total", "lifecycle_cost_usd_total", "energy_per_correct_answer"):
            if mreq not in m_v1:
                add_err("MISSING_RESOURCE_METRIC", f"Missing mandatory metrics.{mreq}")

    # Certification claim check (never self-award E4!)
    cert_claim = manifest.get("certification_claim") or {}
    if cert_claim.get("requested_level") == "E4":
        add_err("SELF_AWARDED_E4_PROHIBITED", "Validator cannot self-award E4 without external independent reproduction attestation.")

    # 2. Verify artifacts_sha256 & SHA256SUMS safely
    artifacts_map = manifest.get("artifacts_sha256")
    verified_artifacts: Dict[str, str] = {}
    if not isinstance(artifacts_map, dict) or len(artifacts_map) == 0:
        add_err("EMPTY_ARTIFACT_INVENTORY", "artifacts_sha256 must be a non-empty map")
    else:
        for rel_name, expected_sha in artifacts_map.items():
            try:
                fp = _safe_resolve_rel(bundle_dir, rel_name)
                if not fp.exists():
                    add_err("MISSING_ARTIFACT", f"Missing artifact listed in artifacts_sha256: {rel_name}")
                    continue
                actual_sha = _sha256_file(fp)
                if actual_sha != expected_sha:
                    add_err("CHECKSUM_MISMATCH", f"SHA-256 mismatch for {rel_name}")
                else:
                    verified_artifacts[rel_name] = actual_sha
            except ValidationErrorDetail as exc:
                add_err(exc.code, exc.message)

    # Check SHA256SUMS if present
    sha_sums_present = False
    try:
        sums_p = _safe_resolve_rel(bundle_dir, "SHA256SUMS")
        if sums_p.exists():
            sha_sums_present = True
            sums_entries: Dict[str, str] = {}
            for ln in sums_p.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                parts = ln.split(None, 1)
                if len(parts) != 2 or not SHA256_RE.match(parts[0]):
                    add_err("MALFORMED_SHA256SUMS", f"Malformed SHA256SUMS line: {ln[:80]}")
                    continue
                digest, fname = parts[0], parts[1].strip()
                if fname.startswith("./"):
                    fname = fname[2:]
                fp = _safe_resolve_rel(bundle_dir, fname)
                if not fp.exists():
                    add_err("MISSING_SHA256SUMS_FILE", f"File listed in SHA256SUMS not found: {fname}")
                else:
                    actual = _sha256_file(fp)
                    if actual != digest:
                        add_err("CHECKSUM_MISMATCH", f"SHA256SUMS mismatch for {fname}")
                    sums_entries[fname] = digest
            for art in artifacts_map or {}:
                if art not in sums_entries:
                    add_err("SHA256SUMS_INCOMPLETE", f"Artifact {art} missing from SHA256SUMS")
    except ValidationErrorDetail as exc:
        add_err(exc.code, exc.message)

    # Separate E1 integrity check from E2/E3 reconstruction checks
    e1_ok = len(errors) == 0 and sha_sums_present and len(verified_artifacts) > 0
    if not sha_sums_present:
        add_err("MISSING_SHA256SUMS", "SHA256SUMS manifest is required")

    # 3. Independent Evidence Reconstruction (required for E2 / E3)
    reconstructed: Dict[str, Any] = {}
    evidence_missing = [f for f in MANDATORY_E2_ARTIFACTS if not (bundle_dir / f).exists()]
    if min_level in ("E2", "E3") or not evidence_missing:
        for mf in evidence_missing:
            add_err("MISSING_EVIDENCE_ARTIFACT", f"Mandatory evidence file missing for reconstruction: {mf}")
    else:
        for mf in evidence_missing:
            add_warn("E1_ONLY_MISSING_EVIDENCE", f"Evidence file absent (prevents E2/E3): {mf}")
    for mf in MANDATORY_E2_ARTIFACTS:
        if (bundle_dir / mf).exists() and (not isinstance(artifacts_map, dict) or mf not in artifacts_map):
            add_err("UNREGISTERED_EVIDENCE_ARTIFACT", f"{mf} exists but is absent from artifacts_sha256")

    e2_ok = False
    e3_ok = False
    if not evidence_missing and len(errors) == 0:
        try:
            ds_p = _safe_resolve_rel(bundle_dir, "dataset_question_ids.json")
            ret_p = _safe_resolve_rel(bundle_dir, "retrieval_contexts.jsonl")
            gen_p = _safe_resolve_rel(bundle_dir, "generations.jsonl")
            jdg_p = _safe_resolve_rel(bundle_dir, "judgments.jsonl")
            res_p = _safe_resolve_rel(bundle_dir, "resource_accounting.json")
            evt_p = _safe_resolve_rel(bundle_dir, "execution_events.jsonl")
            stat_p = _safe_resolve_rel(bundle_dir, "statistical_analysis.json")

            ds_obj = _load_json_strict(ds_p, MAX_JSON_BYTES)
            res_obj = _load_json_strict(res_p, MAX_JSON_BYTES)
            stat_obj = _load_json_strict(stat_p, MAX_JSON_BYTES)
            ret_rows = _load_jsonl_strict(ret_p)
            gen_rows = _load_jsonl_strict(gen_p)
            jdg_rows = _load_jsonl_strict(jdg_p)
            evt_rows = _load_jsonl_strict(evt_p)

            # Verify dataset_question_ids.json
            qids_list = ds_obj.get("question_ids") if isinstance(ds_obj, dict) else None
            if not isinstance(qids_list, list) or not qids_list:
                raise ValidationErrorDetail("INVALID_DATASET_IDS", "dataset_question_ids.json must contain non-empty question_ids list")
            if len(qids_list) != len(set(qids_list)):
                raise ValidationErrorDetail("DUPLICATE_QUESTION_ID", "Duplicate question_id in dataset_question_ids.json")
            if ds_obj.get("dataset_sha256") != manifest.get("dataset_sha256"):
                add_err("DATASET_SHA_MISMATCH", "dataset_question_ids.json dataset_sha256 mismatches manifest")
            subset_sha_actual = hashlib.sha256("\n".join(sorted(qids_list)).encode("utf-8")).hexdigest()
            declared_subset_sha = (manifest.get("dataset_subset_manifest") or {}).get("subset_sha256")
            if declared_subset_sha and declared_subset_sha != subset_sha_actual:
                add_err("SUBSET_SHA_MISMATCH", "dataset_subset_manifest.subset_sha256 mismatches dataset_question_ids.json")

            qid_set = set(qids_list)
            m = manifest["metrics"]
            if len(qids_list) != m["n"]:
                add_err("DENOMINATOR_MISMATCH", f"metrics.n ({m['n']}) != dataset_question_ids count ({len(qids_list)})")

            def _index_unique(rows: List[Dict[str, Any]], label: str) -> Dict[str, Dict[str, Any]]:
                idx: Dict[str, Dict[str, Any]] = {}
                for r in rows:
                    qid = r.get("question_id")
                    if not isinstance(qid, str) or not qid:
                        raise ValidationErrorDetail("MISSING_QUESTION_ID", f"{label} row missing question_id")
                    if qid in idx:
                        raise ValidationErrorDetail("DUPLICATE_QUESTION_ID", f"Duplicate question_id {qid} in {label}")
                    idx[qid] = r
                return idx

            ret_map = _index_unique(ret_rows, "retrieval_contexts.jsonl")
            gen_map = _index_unique(gen_rows, "generations.jsonl")
            jdg_map = _index_unique(jdg_rows, "judgments.jsonl")

            for name, rmap in [("retrieval_contexts.jsonl", ret_map), ("generations.jsonl", gen_map), ("judgments.jsonl", jdg_map)]:
                if set(rmap.keys()) != qid_set:
                    add_err("SUBSET_MEMBERSHIP_MISMATCH", f"{name} question_id set does not match dataset_question_ids.json")

            # Reconstruct metrics directly from raw evidence
            n_rec = len(qids_list)
            correct_rec = 0
            failed_rec = 0
            pt_list: List[float] = []
            ct_list: List[float] = []
            ret_lat_list: List[float] = []
            e2e_lat_list: List[float] = []
            ing_cost_rec = 0.0
            gen_cost_rec = 0.0
            judge_cost_rec = 0.0
            cat_stats: Dict[str, Dict[str, int]] = {}

            for qid in qids_list:
                r_row = ret_map.get(qid, {})
                g_row = gen_map.get(qid, {})
                j_row = jdg_map.get(qid, {})
                is_failed = (not bool(g_row.get("ok", False))) or bool(j_row.get("failed", False)) or bool(r_row.get("error"))
                is_correct = bool(j_row.get("correct", False))
                if is_failed and is_correct:
                    add_err("FAILURE_ACCOUNTING_VIOLATION", f"Failed item {qid} marked correct=true")
                if is_failed:
                    failed_rec += 1
                if is_correct:
                    correct_rec += 1

                qtype = str(j_row.get("question_type") or g_row.get("question_type") or "unknown")
                cs = cat_stats.setdefault(qtype, {"n": 0, "correct": 0})
                cs["n"] += 1
                if is_correct:
                    cs["correct"] += 1

                pt = float(g_row.get("prompt_tokens", 0) or 0)
                ct = float(g_row.get("completion_tokens", 0) or 0)
                if pt < 0 or ct < 0:
                    add_err("NEGATIVE_TOKENS", f"Negative token count on {qid}")
                pt_list.append(pt)
                ct_list.append(ct)

                rms = float(r_row.get("retrieval_ms", 0.0) or 0.0)
                gms = float(g_row.get("generation_ms", g_row.get("latency_ms", 0.0)) or 0.0)
                ems = float(g_row.get("e2e_ms", rms + gms) or 0.0)
                if rms < 0 or gms < 0 or ems < 0:
                    add_err("NEGATIVE_LATENCY", f"Negative latency on {qid}")
                ret_lat_list.append(rms)
                e2e_lat_list.append(ems)

                ing_cost_rec += float(r_row.get("ingest_cost_usd", 0.0) or 0.0)
                gen_cost_rec += float(g_row.get("generation_cost_usd", g_row.get("cost_usd", 0.0)) or 0.0)
                judge_cost_rec += float(j_row.get("judge_cost_usd", j_row.get("jcost", 0.0)) or 0.0)

            acc_rec = round(100.0 * correct_rec / max(n_rec, 1), 2)
            fail_rate_rec = round(100.0 * failed_rec / max(n_rec, 1), 2)
            pt_mean_rec = round(sum(pt_list) / max(n_rec, 1), 1)
            ct_mean_rec = round(sum(ct_list) / max(n_rec, 1), 1)
            tok_per_corr_rec = round(sum(pt_list) / correct_rec, 1) if correct_rec > 0 else None
            ret_p50_rec = round(_percentile(ret_lat_list, 0.50), 3)
            e2e_p50_rec = round(_percentile(e2e_lat_list, 0.50), 3)

            reconstructed = {
                "n": n_rec,
                "correct": correct_rec,
                "failed_count": failed_rec,
                "accuracy_pct": acc_rec,
                "failure_rate_pct": fail_rate_rec,
                "prompt_tokens_mean": pt_mean_rec,
                "completion_tokens_mean": ct_mean_rec,
                "tokens_per_correct_answer": tok_per_corr_rec,
                "retrieval_latency_p50_ms": ret_p50_rec,
                "e2e_latency_p50_ms": e2e_p50_rec,
                "ingest_cost_usd": round(ing_cost_rec, 6),
                "answer_generation_cost_usd": round(gen_cost_rec, 6),
                "judge_cost_usd": round(judge_cost_rec, 6),
                "execution_events_count": len(evt_rows),
            }

            # Compare against declared manifest metrics
            if m["correct"] != correct_rec:
                add_err("METRIC_MISMATCH", f"Declared correct ({m['correct']}) != reconstructed ({correct_rec})")
            if m["failed_count"] != failed_rec:
                add_err("METRIC_MISMATCH", f"Declared failed_count ({m['failed_count']}) != reconstructed ({failed_rec})")
            if abs(m["accuracy_pct"] - acc_rec) > 0.05:
                add_err("METRIC_MISMATCH", f"Declared accuracy_pct ({m['accuracy_pct']}) != reconstructed ({acc_rec})")
            if abs(m["failure_rate_pct"] - fail_rate_rec) > 0.05:
                add_err("METRIC_MISMATCH", f"Declared failure_rate_pct ({m['failure_rate_pct']}) != reconstructed ({fail_rate_rec})")
            if abs(m["prompt_tokens_mean"] - pt_mean_rec) > 1.0:
                add_err("METRIC_MISMATCH", f"Declared prompt_tokens_mean ({m['prompt_tokens_mean']}) != reconstructed ({pt_mean_rec})")
            if abs(m["completion_tokens_mean"] - ct_mean_rec) > 1.0:
                add_err("METRIC_MISMATCH", f"Declared completion_tokens_mean ({m['completion_tokens_mean']}) != reconstructed ({ct_mean_rec})")

            if m.get("category_metrics"):
                for cat, cdecl in m["category_metrics"].items():
                    crec = cat_stats.get(cat)
                    if not crec:
                        add_err("CATEGORY_MISMATCH", f"Declared category {cat} missing in evidence")
                    else:
                        c_acc = round(100.0 * crec["correct"] / crec["n"], 2)
                        if cdecl["n"] != crec["n"] or cdecl["correct"] != crec["correct"] or abs(cdecl["accuracy_pct"] - c_acc) > 0.05:
                            add_err("CATEGORY_MISMATCH", f"Category {cat} mismatch: declared {cdecl} vs reconstructed n={crec['n']} correct={crec['correct']}")

            # Cost & resource accounting check
            cb = m.get("cost_breakdown") or {}
            if abs(cb.get("answer_generation_usd", 0.0) - gen_cost_rec) > max(0.002, 0.02 * gen_cost_rec):
                add_err("COST_MISMATCH", f"Declared answer_generation_usd ({cb.get('answer_generation_usd')}) != reconstructed ({gen_cost_rec:.6f})")
            if abs(cb.get("initial_ingestion_usd", 0.0) - ing_cost_rec) > max(0.002, 0.02 * ing_cost_rec):
                add_err("COST_MISMATCH", f"Declared initial_ingestion_usd ({cb.get('initial_ingestion_usd')}) != reconstructed ({ing_cost_rec:.6f})")
            expected_marginal = (
                cb.get("retrieval_usd", 0.0)
                + cb.get("answer_generation_usd", 0.0)
                + cb.get("independent_judging_usd", 0.0)
                + cb.get("retries_and_failures_usd", 0.0)
            )
            expected_lifecycle = sum(cb.values())
            if abs(m["marginal_cost_usd_total"] - expected_marginal) > 0.005:
                add_err("COST_RECONCILIATION_ERROR", f"marginal_cost_usd_total ({m['marginal_cost_usd_total']}) != sum of marginal components ({expected_marginal:.6f})")
            if abs(m["lifecycle_cost_usd_total"] - expected_lifecycle) > 0.005:
                add_err("COST_RECONCILIATION_ERROR", f"lifecycle_cost_usd_total ({m['lifecycle_cost_usd_total']}) != sum of lifecycle components ({expected_lifecycle:.6f})")

            # Energy claim check
            et_src = (manifest.get("resource_accounting_methodology") or {}).get("energy_telemetry_source")
            if m.get("energy_per_correct_answer") != "ENERGY_NOT_OBSERVABLE":
                if et_src not in ("NVML_DCGM", "HOST_RAPL") or not res_obj.get("hardware_energy_joules_measured"):
                    add_err("UNSUPPORTED_ENERGY_CLAIM", "Physical energy reported without verified hardware telemetry (NVML/DCGM/RAPL).")

            # Resource accounting consistency
            if res_obj.get("total_expenditure_usd", -1) < 0:
                add_err("NEGATIVE_EXPENDITURE", "resource_accounting.json total_expenditure_usd cannot be negative")

            # Track C context budget vs total prompt budget check
            if manifest.get("track") == "TRACK_C_CONSTRAINED":
                tc = manifest.get("track_c_config") or {}
                max_obs_pt = max(pt_list) if pt_list else 0.0
                if abs(tc.get("mean_total_prompt_tokens", -1) - pt_mean_rec) > 1.0:
                    add_err("TRACK_C_MISMATCH", f"mean_total_prompt_tokens ({tc.get('mean_total_prompt_tokens')}) != reconstructed ({pt_mean_rec})")
                if tc.get("within_total_prompt_budget") is True:
                    enforced = tc.get("total_prompt_budget_enforced")
                    if not enforced or max_obs_pt > enforced or pt_mean_rec > enforced:
                        add_err("CONTEXT_BUDGET_VIOLATION", f"Claimed within_total_prompt_budget=true but observed max={max_obs_pt}, mean={pt_mean_rec} > limit={enforced}")

            e2_ok = len(errors) == 0

            # 4. Statistical governance verification for E3
            w_lo, w_hi = _wilson_ci(correct_rec, n_rec)
            decl_wilson = stat_obj.get("wilson_95_ci_pct")
            if not isinstance(decl_wilson, list) or len(decl_wilson) != 2:
                add_err("MISSING_STATISTICAL_CI", "statistical_analysis.json missing wilson_95_ci_pct")
            elif abs(decl_wilson[0] - w_lo) > 0.1 or abs(decl_wilson[1] - w_hi) > 0.1:
                add_err("STATISTICAL_CI_MISMATCH", f"Wilson CI {decl_wilson} != reconstructed [{w_lo}, {w_hi}]")

            comparisons = stat_obj.get("paired_comparisons") or []
            if comparisons:
                raw_pvals: List[float] = []
                for idx, comp in enumerate(comparisons):
                    if comp.get("equivalence_proven_from_nonsignificant_p") is True:
                        add_err("STATISTICAL_MISREPRESENTATION", "Non-significant McNemar p-value cannot be claimed as equivalence")
                    if comp.get("n_paired") != n_rec:
                        add_err("PAIRED_DENOMINATOR_MISMATCH", f"Comparison {idx} n_paired != {n_rec}")
                    a_vec = comp.get("arm_a_correct_vector")
                    b_vec = comp.get("arm_b_correct_vector")
                    if isinstance(a_vec, list) and isinstance(b_vec, list) and len(a_vec) == len(b_vec) == n_rec:
                        mc = _mcnemar_exact([bool(x) for x in a_vec], [bool(y) for y in b_vec])
                        if abs(mc["p_value"] - float(comp.get("mcnemar_p", -1))) > 0.001:
                            add_err("MCNEMAR_MISMATCH", f"Comparison {idx} mcnemar_p mismatch: {comp.get('mcnemar_p')} vs {mc['p_value']}")
                        raw_pvals.append(mc["p_value"])
                        # Check bootstrap CI if declared
                        stat_cfg = manifest.get("statistical_comparison_config") or {}
                        b_lo, b_hi = _bootstrap_ci(
                            [bool(x) for x in a_vec],
                            [bool(y) for y in b_vec],
                            int(stat_cfg.get("bootstrap_resamples", 1000)),
                            int(stat_cfg.get("bootstrap_seed", 20261202)),
                        )
                        decl_bci = comp.get("bootstrap_95_ci_pp")
                        if isinstance(decl_bci, list) and len(decl_bci) == 2:
                            if abs(decl_bci[0] - b_lo) > 0.25 or abs(decl_bci[1] - b_hi) > 0.25:
                                add_err("BOOTSTRAP_CI_MISMATCH", f"Comparison {idx} bootstrap CI {decl_bci} != [{b_lo}, {b_hi}]")
                        margin = float(stat_cfg.get("non_inferiority_margin_pp", -3.0))
                        expected_ni = b_lo > margin
                        if comp.get("non_inferior") is True and not expected_ni:
                            add_err("NON_INFERIORITY_VIOLATION", f"Comparison {idx} claims non_inferior=true while lower CI {b_lo} <= {margin}")
                    elif "mcnemar_p" in comp:
                        raw_pvals.append(float(comp["mcnemar_p"]))
                if raw_pvals and all("holm_bonferroni_p" in c for c in comparisons):
                    expected_holm = _holm_bonferroni(raw_pvals)
                    for idx, (comp, eh) in enumerate(zip(comparisons, expected_holm)):
                        if abs(float(comp["holm_bonferroni_p"]) - eh) > 0.002:
                            add_err("HOLM_BONFERRONI_MISMATCH", f"Comparison {idx} holm_bonferroni_p {comp['holm_bonferroni_p']} != {eh}")

            e3_ok = e2_ok and len(errors) == 0

            # 5. EDT-BAAS-001 execution attestation gate (fail-closed)
            att_path = bundle_dir / "architectural_attestation.json"
            if att_path.exists() or require_attestation:
                from .attestation import verify_attestation_file
                att_res = verify_attestation_file(att_path)
                reconstructed["architectural_attestation"] = att_res
                if not att_res.get("passed"):
                    for f in att_res.get("failures") or ["ARCHITECTURAL_ATTESTATION_FAILED"]:
                        add_err("ARCHITECTURAL_ATTESTATION_FAILED", str(f))
                    e3_ok = False
                    e2_ok = False

        except ValidationErrorDetail as exc:
            add_err(exc.code, exc.message)
        except Exception:
            add_err("INTERNAL_RECONSTRUCTION_ERROR", "Malformed evidence bundle prevented deterministic reconstruction.")

    # Assign level
    if e3_ok:
        level, label = "E3", "PROTOCOL_QUALIFIED"
    elif e2_ok:
        level, label = "E2", "METRICS_RECONSTRUCTED"
    elif e1_ok and not evidence_missing:
        level, label = "E1", "INTEGRITY_VERIFIED"
    elif e1_ok:
        level, label = "E1", "INTEGRITY_VERIFIED"
    else:
        level, label = "E0", "SELF_REPORTED"

    level_order = {"E0": 0, "E1": 1, "E2": 2, "E3": 3, "E4": 4}
    ok = (len(errors) == 0) and (level_order[level] >= level_order.get(min_level, 2))

    return {
        "ok": ok,
        "standard_version": std_ver,
        "certified_level": level,
        "certified_label": label,
        "human_review_gates_required_for_release": [
            "Blind cross-family judge audit verification",
            "Trustee WHAT-not-HOW disclosure & publication authorization",
            "Independent third-party campaign required for E4",
        ],
        "reconstructed": reconstructed,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="EPIES-001-v1.1-RC1 Hardened Submission Validator")
    parser.add_argument("bundle_dir", type=Path, help="Path to submission bundle directory")
    parser.add_argument("--schema", type=Path, default=None, help="Optional schema override")
    parser.add_argument("--min-level", choices=["E1", "E2", "E3"], default="E2", help="Minimum required certification level")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    res = validate_bundle(args.bundle_dir, schema_path=args.schema, min_level=args.min_level)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["ok"] else "FAIL"
        print(f"{status}: level={res['certified_level']} ({res['certified_label']}), errors={len(res['errors'])}, warnings={len(res['warnings'])}")
        for e in res["errors"]:
            print(f"  ERROR [{e['code']}]: {e['message']}")
        for w in res["warnings"]:
            print(f"  WARN  [{w['code']}]: {w['message']}")
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
