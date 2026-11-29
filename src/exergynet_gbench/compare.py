"""Controlled A/B statistical comparison helpers for gBench + ExergyNet runs."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence


def mcnemar_exact_p(correct_a: Sequence[bool], correct_b: Sequence[bool]) -> Optional[float]:
    """Two-sided exact binomial McNemar p-value over paired binary outcomes."""
    if len(correct_a) != len(correct_b) or not correct_a:
        return None
    n01 = sum(1 for a, b in zip(correct_a, correct_b) if not a and b)
    n10 = sum(1 for a, b in zip(correct_a, correct_b) if a and not b)
    n = n01 + n10
    if n == 0:
        return 1.0
    k = min(n01, n10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def _percentile(values: Sequence[float], pct: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(math.ceil((pct / 100.0) * len(s))) - 1))
    return float(s[idx])


@dataclass(frozen=True)
class ComparisonSummary:
    sample_count: int
    accuracy_a: float
    accuracy_b: float
    mcnemar_p_value: Optional[float]
    mean_prompt_tokens_a: Optional[float]
    mean_prompt_tokens_b: Optional[float]
    prompt_token_reduction_pct: Optional[float]
    p50_latency_ms_a: Optional[float]
    p50_latency_ms_b: Optional[float]
    p95_latency_ms_a: Optional[float]
    p95_latency_ms_b: Optional[float]
    energy_measured: bool = False
    statistical_superiority_claimed: bool = False


def compare_runs(
    traces_a: List[Dict[str, Any]],
    traces_b: List[Dict[str, Any]],
    telemetry_a: Optional[List[Dict[str, Any]]] = None,
    telemetry_b: Optional[List[Dict[str, Any]]] = None,
) -> ComparisonSummary:
    """Compare Configuration A (conventional) vs Configuration B (ExergyNet governed)."""
    correct_a = [bool(t.get("correct")) for t in traces_a]
    correct_b = [bool(t.get("correct")) for t in traces_b]
    n = min(len(correct_a), len(correct_b))
    acc_a = (sum(correct_a[:n]) / n) if n else 0.0
    acc_b = (sum(correct_b[:n]) / n) if n else 0.0
    p_val = mcnemar_exact_p(correct_a[:n], correct_b[:n])

    def _mean_prompt(tel: Optional[List[Dict[str, Any]]]) -> Optional[float]:
        if not tel:
            return None
        pts = [
            float(r["usage"]["prompt_tokens"])
            for r in tel
            if isinstance(r.get("usage"), dict) and r["usage"].get("prompt_tokens") is not None
        ]
        return (sum(pts) / len(pts)) if pts else None

    mp_a = _mean_prompt(telemetry_a)
    mp_b = _mean_prompt(telemetry_b)
    red_pct = (
        ((mp_a - mp_b) / mp_a) * 100.0
        if (mp_a is not None and mp_b is not None and mp_a > 0)
        else None
    )

    lat_a = [float(t["elapsed_s"]) * 1000.0 for t in traces_a if t.get("elapsed_s") is not None]
    lat_b = [float(t["elapsed_s"]) * 1000.0 for t in traces_b if t.get("elapsed_s") is not None]

    return ComparisonSummary(
        sample_count=n,
        accuracy_a=acc_a,
        accuracy_b=acc_b,
        mcnemar_p_value=p_val,
        mean_prompt_tokens_a=mp_a,
        mean_prompt_tokens_b=mp_b,
        prompt_token_reduction_pct=red_pct,
        p50_latency_ms_a=_percentile(lat_a, 50.0),
        p50_latency_ms_b=_percentile(lat_b, 50.0),
        p95_latency_ms_a=_percentile(lat_a, 95.0),
        p95_latency_ms_b=_percentile(lat_b, 95.0),
        energy_measured=False,
        statistical_superiority_claimed=bool(p_val is not None and p_val < 0.05 and acc_b > acc_a),
    )
