"""Tests for EPIES-001-v1.1-RC1 workflow, bundle generation, validation, and CLI."""

from __future__ import annotations

import json
from pathlib import Path

from exergynet_gbench import (
    __version__,
    evaluate_memory_architecture,
    format_certification_report,
    reconstruct_metrics,
    validate_bundle,
)
from exergynet_gbench.epies.cli import main as epies_cli_main


def test_version_is_0_2_0():
    assert __version__ == "0.2.0"


def test_evaluate_memory_architecture_generates_valid_bundle(tmp_path: Path):
    out_dir = tmp_path / "demo_bundle"
    res = evaluate_memory_architecture(
        arm_id="unit-test-arch",
        out_dir=out_dir,
        retriever_fn=lambda ctx, q: ctx,
    )
    ver = res["verification"]
    assert ver["ok"] is True
    assert ver["reconstructed"]["n"] == 6
    assert ver["reconstructed"]["correct"] == 6
    assert (out_dir / "SHA256SUMS").is_file()
    assert (out_dir / "submission_manifest.json").is_file()

    rec = reconstruct_metrics(out_dir)
    assert rec["ok"] is True
    rep_txt = format_certification_report(rec, "text")
    assert "PASS" in rep_txt
    rep_json = json.loads(format_certification_report(rec, "json"))
    assert rep_json["ok"] is True


def test_negative_control_invalid_bundle_rejected(tmp_path: Path):
    bad_dir = tmp_path / "epies_val_001_bad"
    bad_dir.mkdir()
    bad_manifest = {
        "standard_version": "EPIES-001-v1.1-RC1",
        "campaign_id": "BAD-001",
        "submission_utc": "not-a-timestamp",
        "track": "TRACK_A_CONTROLLED",
        "dataset": "LongMemEval-S",
        "dataset_sha256": "not_a_sha256",
        "arm_id": "placeholder",
        "implementation_type": "UNSUPPORTED_CUSTOM_TYPE",
        "metrics": {"n": 500, "correct": 500, "accuracy_pct": 100.0},
        "artifacts_sha256": {},
    }
    (bad_dir / "submission_manifest.json").write_text(json.dumps(bad_manifest), encoding="utf-8")
    res = validate_bundle(bad_dir, min_level="E1")
    assert res["ok"] is False
    assert res["certified_level"] == "E0"
    assert len(res["errors"]) >= 5


def test_cli_eval_demo_verify_reconstruct_report_and_export(tmp_path: Path):
    out_dir = tmp_path / "cli_bundle"
    export_json = tmp_path / "report.json"

    rc_demo = epies_cli_main(["eval-demo", "--out", str(out_dir), "--architecture", "cli-arch"])
    assert rc_demo == 0

    rc_ver = epies_cli_main(
        ["verify", str(out_dir), "--min-level", "E2", "--json", "--output", str(export_json)]
    )
    assert rc_ver == 0
    exported = json.loads(export_json.read_text(encoding="utf-8"))
    assert exported["ok"] is True

    rc_rec = epies_cli_main(["reconstruct", str(out_dir)])
    assert rc_rec == 0

    rc_rep = epies_cli_main(["report", str(out_dir), "--format", "text"])
    assert rc_rep == 0
