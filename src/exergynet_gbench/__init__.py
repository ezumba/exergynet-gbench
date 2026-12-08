"""Google DeepMind gBench integration adapter, evaluation plugin, and EPIES-001 tooling."""

from .adapter import AdapterConfig, ExergyNetGbenchAdapter
from .compare import ComparisonSummary, compare_runs, mcnemar_exact_p
from .epies import (
    BAAS_VERSION,
    STANDARD_VERSION,
    ArmAttestationRecord,
    BaasAttestationError,
    BenchmarkAttestationBundle,
    Gen0RequestReceipt,
    Gen1ObservationReceipt,
    compute_canonical_receipt_sha256,
    enforce_baas_v2_or_raise,
    evaluate_architectural_attestation,
    evaluate_attestation_dict,
    evaluate_memory_architecture,
    verify_attestation_file,
    format_certification_report,
    generate_submission_bundle,
    reconstruct_metrics,
    validate_bundle,
)

__version__ = "0.2.1"

__all__ = [
    "__version__",
    "BAAS_VERSION",
    "STANDARD_VERSION",
    "ArmAttestationRecord",
    "BaasAttestationError",
    "BenchmarkAttestationBundle",
    "Gen0RequestReceipt",
    "Gen1ObservationReceipt",
    "compute_canonical_receipt_sha256",
    "enforce_baas_v2_or_raise",
    "evaluate_architectural_attestation",
    "evaluate_attestation_dict",
    "verify_attestation_file",
    "AdapterConfig",
    "ExergyNetGbenchAdapter",
    "ComparisonSummary",
    "compare_runs",
    "mcnemar_exact_p",
    "validate_bundle",
    "reconstruct_metrics",
    "generate_submission_bundle",
    "evaluate_memory_architecture",
    "format_certification_report",
]
