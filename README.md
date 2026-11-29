# `exergynet-gbench`

Google DeepMind `gbench` integration adapter and general-purpose **Persistent State Computational Efficiency** evaluation plugin for ExergyNet.

Licensed under Apache-2.0. Maintained by EDT INC (`ai@exergynet.org`).

## Installation

```bash
pip install exergynet-gbench
```

## Components
1. **`exergynet_gbench.adapter`**: Lightweight HTTP compatibility shim exposing OpenAI-compatible `/v1/models` and `/v1/chat/completions` for `gbench --remote-endpoint`, forwarding cleanly to ExergyNet Portal (`portal.exergynet.org`) and optionally mediating persistent state via `/api/xlmp/ingest` + `/api/xlmp/zk-query`.
2. **`exergynet_gbench.plugins.persistent_state_efficiency`**: A `gbench`-native evaluation plugin (`--eval-plugins-dir`) measuring multi-session persistent-state recall accuracy and prompt-token efficiency on synthetic session corpora.
3. **`exergynet_gbench.compare`**: Statistical paired comparison (`McNemar` test, token delta, P50/P95 latency) between Configuration A (conventional full-context) and Configuration B (ExergyNet governed context), without fabricating unmeasured energy claims.

## Reproducible Benchmark: EDT-BENCH-003-GBENCH

`exergynet-gbench==0.1.0` was qualified live with `gbench==0.5.0.post1` on `https://portal.exergynet.org` in **[EDT-BENCH-003-GBENCH](https://exergynet.org/research-edt-bench-003.html)** across all 500 LongMemEval-S questions (`vanguard-pro`, blinded `vanguard-ultra` judge). The governed experimental arm uses ExergyNet's published persistent-context integration to prepare question-specific context, followed by inference through the same Vanguard Pro serving interface used by the conventional comparison arm:

```bash
export EXERGYNET_API_KEY="sk-exergy-..."
pip install exergynet==0.1.0 exergynet-gbench==0.1.0 gbench==0.5.0.post1
```

See the full methodology, verified comparative results, and standalone verification script:
- [ExergyNet Research Portal](https://exergynet.org/research-edt-bench-003.html)
- [GitHub Benchmark Repository](https://github.com/ezumba/exergynet-research/tree/main/benchmarks/EDT-BENCH-003)
- [Hugging Face Dataset](https://huggingface.co/datasets/exergynet/ExergyNet-LongMemEval-S-EDT-BENCH-003-gBench)
- [Hugging Face Evidence Explorer](https://huggingface.co/spaces/exergynet/ExergyNet-Evidence-Explorer)

Maintained by **EDT INC** (`ai@exergynet.org`).
