"""Unit and controlled A/B smoke tests for exergynet-gbench."""

from __future__ import annotations

import json

import httpx

from exergynet_gbench import AdapterConfig, ExergyNetGbenchAdapter, compare_runs, mcnemar_exact_p
from exergynet_gbench.adapter import CONTEXT_DELIMITER


def _mock_exergynet_upstream(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/omega/models":
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "model_id": "vanguard-engine",
                        "provider": "exergynet",
                        "context_limit": 32768,
                    }
                ],
                "total": 1,
            },
        )
    if request.url.path == "/api/xlmp/ingest":
        return httpx.Response(
            200,
            json={"success": True, "hollow_object": {"xlmp_root": "root_smoke_001"}},
        )
    if request.url.path == "/api/xlmp/zk-query":
        body = json.loads(request.content.decode())
        assert body["xlmp_root"] == "root_smoke_001"
        return httpx.Response(
            200,
            json={
                "journal": {"status": "found", "result": "Authorized block height is 65195636."},
                "seal": {"sha256_integrity": True},
            },
        )
    if request.url.path == "/v1/chat/completions":
        body = json.loads(request.content.decode())
        assert "return_token_ids" not in body
        prompt_text = body["messages"][-1]["content"]
        prompt_tokens = max(1, len(prompt_text) // 4)
        answer = "65195636" if "65195636" in prompt_text else "unknown"
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "model": body.get("model", "vanguard-standard"),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": answer},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": 4,
                    "total_tokens": prompt_tokens + 4,
                },
            },
        )
    return httpx.Response(404)


def test_adapter_models_and_vllm_field_stripping():
    cfg = AdapterConfig(api_key="sk-exergy-test", mode="conventional")
    with ExergyNetGbenchAdapter(
        cfg,
        upstream_transport=httpx.MockTransport(_mock_exergynet_upstream),
    ) as adapter:
        r_models = httpx.get(f"{adapter.base_url}/models")
        assert r_models.status_code == 200
        models = {m["id"]: m for m in r_models.json()["data"]}
        assert "vanguard-standard" in models
        assert "vanguard-engine" in models
        assert models["vanguard-engine"]["max_model_len"] == 32768

        r_chat = httpx.post(
            f"{adapter.base_url}/chat/completions",
            json={
                "model": "vanguard-standard",
                "messages": [
                    {
                        "role": "user",
                        "content": f"Height 65195636{CONTEXT_DELIMITER}What height?",
                    }
                ],
                "return_token_ids": True,
            },
        )
        assert r_chat.status_code == 200
        assert r_chat.json()["choices"][0]["message"]["content"] == "65195636"


def test_governed_mode_reduces_prompt_tokens_over_conventional():
    long_corpus = ("Telemetry line nominal. " * 80) + "VERIFIED_STATE: 65195636."
    prompt = f"{long_corpus}{CONTEXT_DELIMITER}What is the height?"

    with ExergyNetGbenchAdapter(
        AdapterConfig(api_key="sk-exergy-test", mode="conventional"),
        upstream_transport=httpx.MockTransport(_mock_exergynet_upstream),
    ) as a_conv:
        r_a = httpx.post(
            f"{a_conv.base_url}/chat/completions",
            json={"model": "vanguard-standard", "messages": [{"role": "user", "content": prompt}]},
        ).json()
        tel_a = a_conv.telemetry.snapshot()

    with ExergyNetGbenchAdapter(
        AdapterConfig(api_key="sk-exergy-test", mode="exergynet_governed"),
        upstream_transport=httpx.MockTransport(_mock_exergynet_upstream),
    ) as a_gov:
        r_b = httpx.post(
            f"{a_gov.base_url}/chat/completions",
            json={"model": "vanguard-standard", "messages": [{"role": "user", "content": prompt}]},
        ).json()
        tel_b = a_gov.telemetry.snapshot()

    assert r_a["choices"][0]["message"]["content"] == "65195636"
    assert r_b["choices"][0]["message"]["content"] == "65195636"
    assert tel_b[0]["governed"] is True
    assert tel_b[0]["xlmp_root"] == "root_smoke_001"
    summary = compare_runs(
        [{"correct": True, "elapsed_s": 0.05}],
        [{"correct": True, "elapsed_s": 0.04}],
        tel_a,
        tel_b,
    )
    assert summary.prompt_token_reduction_pct is not None
    assert summary.prompt_token_reduction_pct > 50.0
    assert summary.energy_measured is False
    assert mcnemar_exact_p([True, False], [True, True]) == 1.0
