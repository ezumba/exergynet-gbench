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

Maintained by **EDT INC** (`ai@exergynet.org`).
