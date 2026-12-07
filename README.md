# exergynet-gbench

Official Google DeepMind `gbench` compatibility adapter, persistent-state efficiency evaluation plugin, and **`EPIES-001-v1.1-RC1`** evidence verification & benchmark workflow CLI for ExergyNet. Published by **EDT INC** (`ai@exergynet.org`).

## Installation

```bash
pip install exergynet-gbench==0.2.1
# Optional gBench runtime extra:
pip install "exergynet-gbench[gbench]==0.2.1"
```

## EPIES-001-v1.1-RC1 Developer Workflow (`exergynet-epies`)

Verify submission bundles, independently reconstruct metrics from raw per-question JSONLs, generate certification reports, and run bounded evaluations directly from the CLI:

```bash
# Verify an E3 positive-control submission bundle
exergynet-epies verify ./xlmp_rc_v2_gemini38_n500 --min-level E3 --json

# Reconstruct metrics, latencies, and separated lifecycle costs
exergynet-epies reconstruct ./xlmp_rc_v2_gemini38_n500 --output reconstructed.json

# Generate human-readable or machine-readable EPIES certification report
exergynet-epies report ./xlmp_rc_v2_gemini38_n500 --format text

# Run a bounded offline persistent-state evaluation and emit a verified EPIES bundle (< 15s, $0.00)
exergynet-epies eval-demo --out /tmp/my_epies_demo --architecture my-memory-arch
```

## Python API

```python
from exergynet_gbench import (
    evaluate_memory_architecture,
    validate_bundle,
    reconstruct_metrics,
    format_certification_report,
)

result = evaluate_memory_architecture(
    arm_id="my-custom-retriever",
    out_dir="/tmp/my_bundle",
    retriever_fn=lambda ctx, q: ctx,
)
print(format_certification_report(result["verification"]))
```

## gBench Compatibility Adapter (`exergynet-gbench-adapter`)

```bash
export EXERGYNET_API_KEY="<your-portal-api-key>"
exergynet-gbench-adapter --mode exergynet_governed --port 8091
```

## Verified Research & Standards Links

- **Permanent Zenodo Archive (DOI):** https://doi.org/10.5281/zenodo.24763046 (Concept DOI: `10.5281/zenodo.24763045`)
- **EPIES-001-v1.1-RC1 Standard & Validator:** https://github.com/ezumba/exergynet-research/tree/main/standards/EPIES-001
- **Independent E4 Reproduction Invitation:** https://github.com/ezumba/exergynet-research/blob/main/standards/EPIES-001/E4_INDEPENDENT_REPRODUCTION_INVITATION.md
- **EDT-BENCH-005-PIQ Competitive Report & Leaderboards:** https://exergynet.org/research-edt-bench-005-piq.html
- **Developer Onboarding Guide:** https://exergynet.org/epies-001-onboarding.html
- **Hugging Face Dataset:** https://huggingface.co/datasets/exergynet/ExergyNet-EPIES-001-EDT-BENCH-005-PIQ
- **Evidence Explorer Space:** https://huggingface.co/spaces/exergynet/ExergyNet-Evidence-Explorer
- **EDT-BENCH-003-GBENCH (DOI 10.5281/zenodo.24685204):** https://exergynet.org/research-edt-bench-003.html


- **EPIES-001 Track F (Proposed Extension, DOI 10.5281/zenodo.24901534):** [docs/EPIES_001_TRACK_F.md](docs/EPIES_001_TRACK_F.md) · [PCQ Benchmark (10.5281/zenodo.24901526)](https://doi.org/10.5281/zenodo.24901526) · [ACQ-L1 Benchmark (10.5281/zenodo.24901532)](https://doi.org/10.5281/zenodo.24901532)
- **EDT-BENCH-009 (Amazon Ergo 1.0 vs GEN0/GEN1, DOI 10.5281/zenodo.24944380):** [docs/EDT_BENCH_009_ERGO_COMPARATIVE.md](docs/EDT_BENCH_009_ERGO_COMPARATIVE.md) · [Zenodo 10.5281/zenodo.24944380](https://doi.org/10.5281/zenodo.24944380) · [Web Report](https://exergynet.org/research-edt-bench-009-ergo.html)

*License: Apache-2.0. Neither Google DeepMind nor Hugging Face endorsed or audited these results.*


<!-- EXERGYNET_BUILD_AND_EVALUATE -->
## Build & Evaluate with ExergyNet

1. **Verified Developer Account (`$2.00` Automatic Introductory Credit):** [portal.exergynet.org/?mode=register](https://portal.exergynet.org/?mode=register&src=github&repo=exergynet-gbench) (`SIGNUP_PROMO_2026_11`, no manual approval; Stripe Checkout `$5.00` min replenishment).
2. **Install ExergyCode CLI/TUI (`1.0.0-exergycode.4-007e.1`, SHA-256 verified):**
   - Linux / WSL2: `curl -fsSL https://portal.exergynet.org/downloads/exergycode/install.sh | bash`
   - Windows PowerShell: `irm https://portal.exergynet.org/downloads/exergycode/install.ps1 | iex`
3. **Commercial Inference (`/v1`) & Persistent Memory (`/api/xlmp/ingest`):**
   - Python SDK: `pip install exergynet==0.1.1` (`https://portal.exergynet.org/v1`)
   - Local MCP memory (`2.1.1` on npm): `npx -y @lnes/vanguard-memory-node`
4. **Independent EPIES-001 Evaluation (`0` external E4 submissions to date):**
   - `pip install exergynet-gbench==0.2.1` · [EPIES-001 Standard](https://exergynet.org/epies.html) · [Evaluator Console](https://eval.exergynet.org/evaluator?src=github&repo=exergynet-gbench)
5. **Enterprise Engagement (EDT INC):** [exergynet.org/enterprise.html](https://exergynet.org/enterprise.html) · `ai@exergynet.org`
