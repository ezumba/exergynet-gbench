"""CLI for EPIES-001-v1.1-RC1 verification, metric reconstruction, reporting, and bounded evals."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .attestation import verify_attestation_file
from .publication_gates import evaluate_publication_qualification
from .validator import validate_bundle
from .workflow import (
    evaluate_memory_architecture,
    format_certification_report,
    reconstruct_metrics,
)


def _write_optional(path: str | None, payload: str) -> None:
    if path:
        Path(path).write_text(payload, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="exergynet-epies",
        description="EPIES-001-v1.1-RC1 evidence validator, metric reconstructor, and evaluator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ver = sub.add_parser("verify", help="Verify an EPIES-001 submission bundle")
    p_ver.add_argument("bundle_dir", help="Path to submission bundle directory")
    p_ver.add_argument("--min-level", default="E2", choices=["E0", "E1", "E2", "E3", "E4"])
    p_ver.add_argument("--require-attestation", action="store_true", help="Fail closed if EDT-BAAS-001 architectural_attestation.json is missing or invalid")
    p_ver.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    p_ver.add_argument("--output", help="Optional path to export machine-readable JSON report")

    p_att = sub.add_parser("attest", help="Run fail-closed EDT-BAAS-001 execution attestation gate on an attestation bundle")
    p_att.add_argument("attestation_json", help="Path to architectural_attestation.json")
    p_att.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_pub = sub.add_parser("pub-gate", help="Run fail-closed PUB-GATE-01..08 publication qualification gate on a campaign manifest")
    p_pub.add_argument("manifest_json", help="Path to publication qualification manifest JSON")
    p_pub.add_argument("--output", help="Optional path to export machine-readable gate evaluation report")

    p_rec = sub.add_parser("reconstruct", help="Independently reconstruct metrics from raw JSONLs")
    p_rec.add_argument("bundle_dir", help="Path to submission bundle directory")
    p_rec.add_argument("--output", help="Optional path to write JSON output")

    p_rep = sub.add_parser("report", help="Generate EPIES certification-level report")
    p_rep.add_argument("bundle_dir", help="Path to submission bundle directory")
    p_rep.add_argument("--format", choices=["text", "json"], default="text")
    p_rep.add_argument("--output", help="Optional path to write report")

    p_demo = sub.add_parser(
        "eval-demo",
        help="Run bounded offline persistent-state evaluation and emit a verified EPIES bundle",
    )
    p_demo.add_argument("--out", required=True, help="Output directory for generated bundle")
    p_demo.add_argument("--architecture", default="reference-bounded-demo", help="Architecture ID")
    p_demo.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    p_demo.add_argument("--output", help="Optional path to export machine-readable JSON summary")

    args = parser.parse_args(argv)

    if args.command == "verify":
        res = validate_bundle(
            Path(args.bundle_dir),
            min_level=args.min_level,
            require_attestation=bool(args.require_attestation),
        )
        out_str = format_certification_report(res, "json" if args.as_json else "text")
        print(out_str, end="")
        _write_optional(args.output, json.dumps(res, indent=2) + "\n")
        return 0 if res["ok"] else 1

    if args.command == "attest":
        res = verify_attestation_file(Path(args.attestation_json))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    if args.command == "pub-gate":
        manifest = json.loads(Path(args.manifest_json).read_text(encoding="utf-8"))
        res = evaluate_publication_qualification(manifest)
        out_str = json.dumps(res, indent=2) + "\n"
        print(out_str, end="")
        _write_optional(args.output, out_str)
        return 0 if res["passed"] else 1

    if args.command == "reconstruct":
        res = reconstruct_metrics(Path(args.bundle_dir))
        out_str = json.dumps(res, indent=2) + "\n"
        print(out_str, end="")
        _write_optional(args.output, out_str)
        return 0 if res["ok"] else 1

    if args.command == "report":
        res = validate_bundle(Path(args.bundle_dir), min_level="E2")
        out_str = format_certification_report(res, args.format)
        print(out_str, end="")
        _write_optional(args.output, out_str)
        return 0 if res["ok"] else 1

    if args.command == "eval-demo":
        res = evaluate_memory_architecture(arm_id=args.architecture, out_dir=args.out)
        if args.as_json:
            out_str = json.dumps(res, indent=2) + "\n"
        else:
            out_str = (
                f"Generated & verified EPIES bundle: {res['bundle_dir']}\n"
                + format_certification_report(res["verification"], "text")
            )
        print(out_str, end="")
        _write_optional(args.output, json.dumps(res, indent=2) + "\n")
        return 0 if res["verification"]["ok"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
