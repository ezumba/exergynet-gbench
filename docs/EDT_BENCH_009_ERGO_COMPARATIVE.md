# Independent Comparative Evaluation of Amazon Ergo 1.0 with ExergyNet GEN0 and GEN1 Persistent Cognition

**Study ID:** `EDT-BENCH-009`  
**Zenodo DOI:** [10.5281/zenodo.24944380](https://doi.org/10.5281/zenodo.24944380) (Concept DOI `10.5281/zenodo.24944379` · [Zenodo Record 24944380](https://zenodo.org/records/24944380))  
**Foundation Model:** `us.amazon.ergo-1.0` (Amazon Bedrock)  
**Author / Publisher:** EDT INC (`ai@exergynet.org`)  
**Disclosure Policy:** `WHAT-not-HOW` (Negative Findings & Boundaries Preserved)

> **Independent Research Notice:** This study represents independent empirical research conducted by EDT INC using publicly accessible AWS Bedrock model endpoints (`us.amazon.ergo-1.0`). It is not affiliated with, endorsed by, or presented as an official Amazon benchmark result.

---

## 1. Matched Reporting Conditions

All four conditions used identical model parameters (`us.amazon.ergo-1.0`) across matched workloads:
- **A. Amazon Ergo Native:** Direct Bedrock inference over full native context/prompts without persistent memory or cognitive compilation.
- **B. Amazon Ergo + ExergyNet GEN0:** Bounded deterministic xLMP lexical/chronological retrieval (`K <= 8,000` token envelope) with zero model calls during indexing/retrieval.
- **C1. Amazon Ergo + ExergyNet GEN1 Cold:** Empty cognitive state paying full formation, AST/contract verification, authority audit, and storage expenditure.
- **C2. Amazon Ergo + ExergyNet GEN1 Mature:** Warmed cognitive state exercising verified procedural skill transfer, declarative compiled reuse, dependency invalidation, multi-worker concurrency, and cold restart recovery.

---

## 2. Summary Results & Preserved Negative Findings

### Track 1: LongMemEval-S Unseen Disjoint Split (`n = 30`, 6 Question Categories)
| Condition | Correct / 30 | Accuracy | Input+Cache Tok | Output Tok | Est. Cost (USD) | Cost / Correct | Median Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| A. Ergo Native (full context) | 13/30 | 43.33% | 3,285,012 | 18,788 | $1.1169 | $0.0859 | 3,492.6 ms |
| B. Ergo + GEN0 | 7/30 | 23.33% | 92,824 | 18,521 | $0.1901 | $0.0272 | 2,601.4 ms |
| C1. Ergo + GEN1 Cold (open QA) | 8/30 | 26.67% | 92,824 | 19,009 | $0.0993 | $0.0124 | 2,742.3 ms |
| C2. Ergo + GEN1 Mature (open QA) | 7/30 | 23.33% | 92,824 | 18,970 | $0.0992 | $0.0142 | 2,582.7 ms |

- **Preserved Negative Finding:** Narrow `~3.1k`-token average evidence snippets reduced input+cache tokens by **-97.17%** and lowered estimated cost per correct answer by **3.16x** (`GEN0` vs `Native`), but reduced open-ended recall accuracy by **-20.00 pp** (`7/30` vs `13/30`). Open-ended QA remained strictly uncoalesced (`30/30` model invocations in both `C1` and `C2`).
- **Declarative Relational Sub-Track (`n = 10`):** Native (`10/10`, `1,303.4 ms` median) vs GEN1 Cold (`1/1` formation, `1,370.7 ms`) -> GEN1 Mature (`9/9` verified reuse, `0` model invocations, `12.5 ms` median = **104.0x speedup**).

### Track 2: SkillLearnBench Docker Procedural Acquisition & Transfer (`dbscan-parameter-tuning-1` -> `2`)
- **Cross-Task Procedural Transfer (`GEN0` Task 2 vs `Native` Task 2):** `reward=1` maintained while reducing model invocations by **-50.0%** (`7` vs `14`), tool executions by **-57.1%** (`6` vs `14`), total tokens by **-71.9%** (`60,015` vs `213,338`), estimated cost by **-58.9%** (`$0.0569` vs `$0.1385`), and elapsed time by **-30.9%** (`99.0 s` vs `143.2 s`).
- **Preserved Negative Finding (Unverified Promotion Poisoning):** When an unverified early-stop Task 1 failure (`reward=0`) was propagated to Task 2, Task 2 also failed (`reward=0`). Enforcing GEN1 verification-gated admission (`pytest_reward == 1`) blocked poisoning and recovered `reward=1` on both Task 1 and cross-task Task 2 (`-19.2%` tokens, `-23.7%` cost, `-15.4%` latency vs Native).

### Track 3: SWE / Agentic Execution (`pytest`-Verified)
All four conditions (`Native`, `GEN0`, `GEN1 Cold`, `GEN1 Mature` clean-session recovery without conversation history) passed `pytest` `100%`.

### Track 4: Persistent Cognition Lifecycle, Dependency Invalidation & Recovery
- **GEN1 Mature vs Native (`12` evaluations across policy epoch shift `1 -> 2`):** `12/12` accuracy (`100%`), **-91.7% model invocations** (`1` vs `12` — strictly the single re-verification triggered on dependency epoch shift), **-90.7% total tokens**, **-90.3% estimated cost**, **230.5x median latency speedup** (`5.79 ms` vs `1,334.4 ms`), `20/20` 4-worker concurrent executions, and `100%` cold-restart persistence recovery.

---

## 3. Physical Telemetry & Expenditure Boundaries
- **Physical Accelerator Telemetry:** `ENERGY_NOT_OBSERVABLE` on managed AWS Bedrock inference endpoints. No GPU joules are estimated from Bedrock token counts.
- **Resource & Promotional Credit Accounting:** Estimated expenditure uses published per-token Bedrock tariffs (`~$2.85` total campaign sub-track) even where AWS Cost Explorer reflects promotional credits or billing lag (`$0.00` billed).

---

# EDT-BENCH-009-R1: Independent Review Reconciliation & Public Evidence Closure

**Original Pilot Record (Immutable):** `10.5281/zenodo.24944380` (Concept DOI `10.5281/zenodo.24944379`)  
**Foundation Model:** `us.amazon.ergo-1.0` (Amazon Bedrock US inference profile)  
**Disclosure Policy:** `WHAT-NOT-HOW` (Behavioral reproducibility & full negative findings preserved; vaulted internals omitted)  
**Reconciliation Date:** `2026-12-07`

> **Independent Research Notice:** Independent empirical research conducted by EDT INC (`ai@exergynet.org`). Not an official Amazon benchmark publication.

---

## 1. Key Semantic & Boundary Distinctions
- **Input+cache token reduction vs all-token reduction (`LongMemEval-S`, `n=30`):** `GEN0` reduced input+cache tokens by **-97.17%** (`92,824` vs `3,285,012`) and **all tokens** (including output) by **-96.63%** (`111,345` vs `3,303,800`).
- **Inference latency vs verified-state fulfillment latency:** `GEN1 Mature` (`5.79 ms` median in Track 4; `0.72 ms` in the black-box behavioral suite) measures **verified computational state fulfillment** within a valid epoch, NOT raw model inference speed.
- **Cold qualification cost vs Mature marginal cost:** Cold formation pays initial model inference + verification + storage; Mature reuse eliminates redundant model invocations (`0` calls within a valid epoch; `1` call triggered strictly upon epoch `1 -> 2` invalidation).
- **Pilot observations vs full-scale extensions:** The `30`-question `LongMemEval-S` pilot remains an immutable scientific record; the `500`-question `LongMemEval-S` expansion (`EDT-BENCH-009-LME500-V2`) and `25`-task `SkillLearnBench` suite (`EDT-BENCH-009-SLB25-V2`) are separately versioned extension manifests.
- **Observable behavior vs vaulted implementation:** `gen1_behavioral_repro.py` establishes all 8 black-box behavioral invariants without disclosing proprietary verification predicates or internal state transition algorithms.

---

## 2. Economic Accounting & Pricing Discrepancy Resolution (Order 3)

### 2.1 Dual Modeled Estimates vs Actual Billing
- **Pilot Preliminary Model (`$1.00` in / `$1.25` cw / `$0.25` cr / `$4.00` out per 1M):** Used at pilot execution time (`A_NATIVE=$1.116915`, `B_GEN0=$0.190084`, `C1=$0.099332`, `C2=$0.099176`).
- **Official AWS Pricing API US East (`us-east-1` `standard` SKUs, queried `2026-12-07`):** `input=$1.10/M`, `cache_write_30m=$1.375/M`, `cache_read=$0.033/M`, `output=$3.30/M`.
- **Actual AWS Cost Explorer Billing (`2026-12-06..2026-12-07`):** **`$0.00` USD** across `USE1-amazon.ergo-1.0-mantle-{input,output,cache-read,cache-write-30m}-standard` (AWS credits / billing sync lag; NEVER merged with modeled costs and NEVER presented as zero resource cost).

| Condition (`LongMemEval-S`, `n=30`) | Uncached In | Cache Write | Cache Read | Output | Pilot Est. USD | Official AWS US Std USD | Official $/Correct | Actual CE Billed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `A_ERGO_NATIVE` | 120 | 220,420 | 3,064,472 | 18,788 | $1.116915 | **$0.466337** | **$0.035872** | $0.00 |
| `B_ERGO_GEN0` | 120 | 92,704 | 0 | 18,521 | $0.190084 | **$0.188719** | **$0.026960** | $0.00 |
| `C1_ERGO_GEN1_COLD` | 120 | 0 | 92,704 | 19,009 | $0.099332 | **$0.065921** | **$0.008240** | $0.00 |
| `C2_ERGO_GEN1_MATURE` | 120 | 0 | 92,704 | 18,970 | $0.099176 | **$0.065792** | **$0.009399** | $0.00 |

### 2.2 Resolution of `$1.3895/M` Effective GEN0 Rate Discrepancy
The apparent `$1.3895/M` GEN0 input rate flagged in independent review arose from subtracting `$3.30/M` US output cost (`$0.061119`) from the pilot script's `$4.00/M`-derived total (`$0.190084`): `($0.190084 - $0.061119) / 0.092824M = $1.3893/M`. Under consistent Official AWS US pricing (`$1.10 / $1.375 / $0.033 / $3.30`), `B_GEN0` equals **`$0.188719`** with an effective input/cache rate of **`$1.3746/M <= $1.3750/M`**, yielding **59.53% total cost reduction** and **24.84% cost-per-correct reduction (`1.33x`)** (`GEN0` vs `Native`, with `-20.00 pp` accuracy trade-off preserved).

---

## 3. Paired Statistical Analysis (Order 4)
- **Sample Selection:** Deterministic unseen slice `[15:20]` per each of 6 `LongMemEval-S` categories (`n=30`), disjoint from prior splits.
- **`B_ERGO_GEN0` vs `A_ERGO_NATIVE`:** Native `13/30` (`43.33%`, Wilson 95% CI `[0.2738, 0.608]`) vs GEN0 `7/30` (`23.33%`, Wilson 95% CI `[0.1179, 0.4093]`).
  - **Paired 2x2 Contingency:** `both_correct=6`, `native_only=7`, `gen0_only=1`, `both_wrong=16`.
  - **Exact two-sided McNemar p-value:** **`p = 0.070312`** (`discordant=(7, 1)`).
  - **Accuracy difference:** **`-20.00 pp`** (Newcombe paired-difference 95% CI `[-35.75 pp, -2.70 pp]`). Negative finding preserved unmodified.
- **Relational Oracle Denominator (`n=9` vs `10`-question set):** Native evaluated all `10` queries (`n=10`); GEN1 partitioned the `10`-item stream into `1` Cold formation call (`idx=0`) + `9` Mature verified reuse evaluations (`idx=1..9`, `0` model calls; `1 + 9 = 10`).

---

## 4. GEN1 Behavioral Qualification & Bounded Continuation (Orders 5 & 6)
- **Behavioral Suite (`gen1_behavioral_repro.py`):** **8/8 PASS** against live `us.amazon.ergo-1.0`: Cold formation (`1` call, `$0.000407`), Mature reuse (`5` queries, `0` calls, `0.72 ms` median), Unverified & checksum-tampered rejection (`REJECTED_UNVERIFIED_STATE`, `REJECTED_CHECKSUM_MISMATCH`), Epoch `1 -> 2` invalidation (`REJECTED_EPOCH_INVALIDATED` + `1` re-verification `$0.000488`), 4-worker concurrency (`20/20`), clean-subprocess restart recovery (`0` calls), model-call elimination (`-91.7%` across shift), and verification-gated skill transfer (`reward=0` rejected, `reward=1` admitted).
- **Bounded Continuation Batch 2:**
  - `SkillLearnBench` (`travel-planning-1` -> `2`, Docker + official verifier): `TP_A_TASK2` (`reward=0`, `$0.0437`), `TP_C1_TASK1` (`reward=0`, `$0.0423`), `TP_B_TASK2` (`reward=0`, `$0.0851`), **`TP_C2_TASK2` (`BLOCKED_BY_VERIFICATION_GATE`, `0` calls, `$0.00` — blocked unverified skill propagation!)**. Negative outcomes preserved.
  - `SWE Batch 2` (`metrics.py` + `pipeline.py` + `test_pipeline.py`): `completed`, `pytest` **3/3 PASS**, `$0.0275`.
  - **Separately Versioned Extensions Staged:** `EDT-BENCH-009-LME500-V2` (`500Q`, est. `$23.62` across 4 arms at US rates) and `EDT-BENCH-009-SLB25-V2` (`25` tasks, est. `$6.50`).
