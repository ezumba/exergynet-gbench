"""Google DeepMind gBench integration adapter and evaluation plugin for ExergyNet."""

from .adapter import AdapterConfig, ExergyNetGbenchAdapter
from .compare import ComparisonSummary, compare_runs, mcnemar_exact_p

__version__ = "0.1.0rc1"

__all__ = [
    "__version__",
    "AdapterConfig",
    "ExergyNetGbenchAdapter",
    "ComparisonSummary",
    "compare_runs",
    "mcnemar_exact_p",
]
