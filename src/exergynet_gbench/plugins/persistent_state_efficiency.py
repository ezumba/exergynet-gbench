"""gBench custom evaluation plugin: Persistent State Computational Efficiency.

Measures multi-session state retention and needle-in-session factual recall over
synthetic multi-turn operational corpora without redistributing third-party datasets.

Conforms to gBench's `--eval-plugins-dir` contract:
  gbench --evals-only --eval-plugins-dir <dir> --evals persistent_state_efficiency ...
"""

from __future__ import annotations

from typing import Any

from gbench.runners.eval_suites.base import run_eval_suite

PILLAR = "7. PERSISTENT STATE & GOVERNED CONTEXT"
CONTEXT_DELIMITER = "\n---END_SESSION_CORPUS---\n"


def _build_synthetic_session_corpus(
    session_id: int,
    target_fact: str,
    distractor_turns: int = 12,
) -> str:
    """Build a synthetic multi-turn engineering log with one verifiable state fact."""
    lines = [f"[Session {session_id:02d} Turn 00] Initialization check completed."]
    for turn in range(1, distractor_turns + 1):
        if turn == distractor_turns // 2:
            lines.append(
                f"[Session {session_id:02d} Turn {turn:02d}] VERIFIED_STATE: {target_fact}"
            )
        else:
            lines.append(
                f"[Session {session_id:02d} Turn {turn:02d}] Routine telemetry heartbeat "
                f"batch={session_id * 100 + turn} status=NOMINAL "
                f"checksum=0x{session_id:02x}{turn:02x}"
            )
    return "\n".join(lines)


def _load_persistent_state_samples(
    enable_thinking: bool = False,
    limit: int | None = None,
) -> list[tuple[list[dict[str, Any]], str, dict[str, Any]]]:
    specs = [
        (
            "ps_01",
            "The authorized deployment block height is 65195636.",
            "What is the authorized deployment block height?",
            "65195636",
            "StateRecall",
        ),
        (
            "ps_02",
            "The failover gateway target is region us-east-4.",
            "Which failover gateway region is authorized?",
            "us-east-4",
            "StateRecall",
        ),
        (
            "ps_03",
            "Session budget ceiling was updated to 42000 micro-USDC.",
            "What is the updated session budget ceiling in micro-USDC?",
            "42000",
            "BudgetState",
        ),
        (
            "ps_04",
            "Primary verifier identifier is verifier-alpha-09.",
            "What is the primary verifier identifier?",
            "verifier-alpha-09",
            "GovernanceState",
        ),
        (
            "ps_05",
            "Thermal derating threshold is 78 Celsius.",
            "What is the thermal derating threshold in Celsius?",
            "78",
            "TelemetryState",
        ),
        (
            "ps_06",
            "Batch sequence window size was pinned to 64.",
            "What is the pinned batch sequence window size?",
            "64",
            "ConfigState",
        ),
    ]
    samples: list[tuple[list[dict[str, Any]], str, dict[str, Any]]] = []
    for idx, (sid, fact, question, gold, category) in enumerate(specs, start=1):
        corpus = _build_synthetic_session_corpus(idx, fact, distractor_turns=16)
        suffix = (
            "\nThink step by step before giving the concise answer."
            if enable_thinking
            else "\nAnswer concisely."
        )
        prompt = f"{corpus}{CONTEXT_DELIMITER}{question}{suffix}"
        samples.append(
            (
                [{"role": "user", "content": prompt}],
                gold,
                {"category": category, "sample_id": sid},
            )
        )
    return samples[:limit] if limit is not None else samples


def _eval_persistent_state(response_text: str, gold_answer: str) -> bool:
    if not response_text or not gold_answer:
        return False
    return gold_answer.strip().lower() in response_text.strip().lower()


def run_persistent_state_efficiency(
    model_name: str,
    base_url: str,
    concurrency: int = 2,
    enable_thinking: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    """gBench plugin entrypoint for persistent-state computational efficiency."""
    samples = _load_persistent_state_samples(
        enable_thinking=enable_thinking,
        limit=kwargs.get("limit"),
    )
    return run_eval_suite(
        eval_name="persistent_state_efficiency",
        model_name=model_name,
        base_url=base_url,
        concurrency=concurrency,
        samples=samples,
        eval_fn=_eval_persistent_state,
        thinking=enable_thinking,
        extra_payload=kwargs.get("extra_payload"),
        limit=kwargs.get("limit"),
        max_output_tokens=kwargs.get("max_output_tokens"),
        temperature=kwargs.get("temperature"),
        attempt_count=kwargs.get("attempt_count"),
    )
