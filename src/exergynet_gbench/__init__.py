"""Google DeepMind gBench integration adapter, evaluation plugin, and EPIES-001 tooling."""

from .adapter import AdapterConfig, ExergyNetGbenchAdapter
from .compare import ComparisonSummary, compare_runs, mcnemar_exact_p
from .epies import (
    STANDARD_VERSION,
    evaluate_memory_architecture,
    format_certification_report,
    generate_submission_bundle,
    reconstruct_metrics,
    validate_bundle,
)

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "STANDARD_VERSION",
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
