> **[PRELIMINARY_PILOT_3_16X_SUPERSEDED]:** The preliminary `3.16x` pilot cost-per-correct ratio below used pre-API-lookup `$1.00/$4.00` rates and is superseded by R1 (`1.33x` on 30Q) and R2 (`15.48x` on identically matched `N=100` uncached pairs) under Official AWS US East `standard` pricing (`$1.10/$1.375/$0.033/$3.30`).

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

---

# EDT-BENCH-009-R2: Full-Scale Qualification, Provider-Cache Attribution & SkillLearnBench Expansion

**Campaign:** `EDT-BENCH-009-R2-FULL-SCIENTIFIC-QUALIFICATION-001`  
**Pilot Archive (Immutable):** `10.5281/zenodo.24944380` (Concept `10.5281/zenodo.24944379`)  
**Foundation Model:** `us.amazon.ergo-1.0` (Amazon Bedrock US East `standard` profile: `$1.10` in / `$1.375` cw / `$0.033` cr / `$3.30` out per 1M)  
**Disclosure Doctrine:** `WHAT-NOT-HOW` (Negative Findings, Failed Transfers & Expenditure Boundaries Preserved)

> **Independent Research Notice:** Independent empirical research conducted by EDT INC (`ai@exergynet.org`). Not an official Amazon benchmark publication.

---

## 1. LongMemEval-S Full 500-Question GEN0/GEN1 Execution & Stratified Native Baseline

Because live `A_NATIVE` execution on unsorted `LongMemEval-S` haystacks showed `0%` cross-question Bedrock cache hits (`$0.1517/Q`, `$15.17` for `100Q`), running all `500Q` of uncached `A_NATIVE` (`~$75.84`) would exceed the `$65.00` shared campaign ceiling. Under Order 5 budget discipline, `B_GEN0`, `C1_GEN1_COLD`, and `C2_GEN1_MATURE` were executed across **all `500 / 500` questions** (`1,500` arm-isolated evaluations, `cache_read_tokens = 0`), matched against a **stratified `N = 100` `A_NATIVE` baseline** across all 6 question categories (`50` `single-session-user` + `10` each across the remaining 5 categories):

| Condition | Questions | Correct | Accuracy (Wilson 95% CI) | Input+Cache Tok | Output Tok | AWS US Std USD | $/Correct | Median Latency |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| `A_ERGO_NATIVE` (stratified) | 100 | 64 | **64.00%** `[54.24, 72.73]` | 10,941,187 | 37,585 | $15.168053 | $0.237001 | 5,493.5 ms |
| `B_ERGO_GEN0` (full dataset) | **500** | 148 | **29.60%** `[25.77, 33.74]` | 1,535,969 | 287,811 | **$3.060680** | **$0.020680** | 2,200.8 ms |
| `C1_ERGO_GEN1_COLD` (full dataset) | **500** | 145 | **29.00%** `[25.19, 33.13]` | 1,537,969 | 283,637 | **$3.049660** | **$0.021032** | 2,218.0 ms |
| `C2_ERGO_GEN1_MATURE` (full dataset) | **500** | 143 | **28.60%** `[24.81, 32.71]` | 1,537,969 | 264,002 | **$2.984871** | **$0.020873** | 2,180.7 ms |

### Paired McNemar Tests (`N = 100` Matched Pairs) & Reconciliation of `R1` Interval vs Exact Test
- **`B_GEN0` vs `A_NATIVE` (`n=100`):** discordant pairs `(29, 3)` -> **exact McNemar `p = 2.56e-6`**, **`-26.00 pp`**.
- **`C1_GEN1_COLD` vs `A_NATIVE` (`n=100`):** discordant pairs `(30, 5)` -> **exact McNemar `p = 2.236e-5`**, **`-25.00 pp`**.
- **`C2_GEN1_MATURE` vs `A_NATIVE` (`n=100`):** discordant pairs `(30, 3)` -> **exact McNemar `p = 1.40e-6`**, **`-27.00 pp`**.
- **R1 Reconciliation Note:** In the `n=30` pilot (`discordant=(7,1)`), Newcombe Method 10 used a normal `z=1.96` approximation (matching asymptotic McNemar `chi2 = 4.50`, `p = 0.033895`), whereas exact discrete binomial McNemar gave `p = 0.070312`. At `n=100`, both exact and asymptotic tests confirm the negative narrow-context accuracy trade-off (`p < 3e-5`), while ExergyNet reduces cost per correct answer by **`>11x`** (`$0.0207` vs `$0.2370`) when provider prefix caching is absent (`cr = 0`).

---

## 2. Bedrock Provider-Cache vs ExergyNet Architectural Attribution

A dedicated `N = 30` control (`longmemeval_s_cleaned[20:25]`) measured identical `B_GEN0` prompts across Pass 1 (`0%` provider cache hit -> `cw = 89,454`) and Pass 2 (`100%` Bedrock Mantle 30m prefix cache hit -> `cr = 89,454`):
- **ExergyNet Architectural Token Reduction (`0%` provider cache hit):** **-97.27%** input tokens (`~3.0k` vs `~109.4k` tok/Q), yielding **-95.89%** cost reduction vs uncached Native (`$0.1869` vs `~$4.54`).
- **Additional Bedrock Provider Prefix-Cache Savings:** **-63.36%** (`$0.186943 -> $0.068498`), accounting for the `R1` `B_GEN0` vs `C1`/`C2` price gap. With arm header isolation in `R2`, `B_GEN0`, `C1`, and `C2` show equivalent open-QA costs (`$3.06` vs `$3.05` vs `$2.98` over `500Q`), proving that GEN1's incremental cost elimination occurs strictly on **verified computational state reuse** (`-91.7%` model calls in Track 4; `8/8` behavioral PASS) rather than open-ended inference.

---

## 3. SkillLearnBench Reconciliation & Multi-Domain Qualification

- **Dataset Version Reconciliation:** Official `SkillLearnBench` (`commit 726e1f7`, COLM 2026) contains **20 tasks across 15 sub-domains (100 instances)**. The earlier `25` count referred to `25` prebuilt local Docker images (`5` families x `5` instances).
- **R2 Execution Coverage (`15` of `20` official task families executed; `5` heavy/apt-timeout Dockerfiles explicitly unexecuted):**
  - **10-Turn Matched Sweep (`14` paired families + `temperature-simulation-2`):** `A_NATIVE` (`1/15`), **`B_GEN0` (`2/14`, passing `offer-letter-generator-2` for `$0.0431` where `A` & `C1` scored `0`)**, `C1_COLD` (`1/14`). Across the `13` families where `C1_COLD` scored `reward=0`, **`C2_GEN1_MATURE` (`BLOCKED_BY_VERIFICATION_GATE`) executed `0` wasted calls (`$0.00`)**, blocking unverified skill propagation (`1` `SUCCESSFUL_TRANSFER` on `dbscan-parameter-tuning`, `13` `BLOCKED_TRANSFER`).
  - **16-Turn Depth Sub-Batch (`3` families):** `offer-letter-generator` `C1` passed (`reward=1`, `$0.0507`) and admitted transfer to `C2`, which scored `reward=0` (`FAILED_TRANSFER`, `$0.0257`, `5` calls — preserved honestly alongside `A=1`, `B=0`); `github-repo-analytics` & `earthquake-plate-calculation` `C1=0 -> C2 BLOCKED_TRANSFER` (`$0.00`).

---

## 4. Reconciled Shared Campaign Expenditure & Boundaries

| Ledger Component | Modeled AWS US Std USD |
|---|---:|
| Prior `EDT-BENCH-008` (`ACQ-001..004` + `SLB`) | $28.156788 |
| `EDT-BENCH-009` Pilot (`30Q` + `SLB dbscan` + `SWE` + `Track 4`) | $1.507280 |
| `EDT-BENCH-009-R1` (`Behavioral 8/8` + `TP` + `SWE Batch 2`) | $0.199636 |
| `EDT-BENCH-009-R2` (`LME 500Q` GEN0/C1/C2 + `100Q` Native + `30Q` Cache Control) | $24.601387 |
| `EDT-BENCH-009-R2` (`SLB 15-Task` + `Depth-16` Batch) | $1.960314 |
| **Grand Cumulative Campaign Expenditure** | **$56.425405** |
| **Shared Cash Ceiling / Remaining Balance** | **$65.000000 / $8.574595** |
| AWS Cost Explorer Actual Billed (`2026-12-06..2026-12-07`) | $0.00 (credits/sync lag; never treated as zero resource cost) |

- **Physical Telemetry:** `ENERGY_NOT_OBSERVABLE` on managed Bedrock endpoints (`NO_LOCAL_GPU_PRESENT`).
- **Incremental Authorization Required for Full `500/500` Uncached `A_NATIVE` + `5` Heavy SLB Tasks:** `~$61.90` gross (`+$53.38` above `$8.57` remaining).

---

# EDT-BENCH-009-R2 Budget-Bounded Qualification: Causal Audit & Matched N=100 Economic Attribution

**Closure Disposition:** `EDT_BENCH_009_R2_BUDGET_BOUNDED_QUALIFICATION_COMPLETE`  
**Pilot Archive (Immutable):** `10.5281/zenodo.24944380` (Concept `10.5281/zenodo.24944379`)  
**Foundation Model:** `us.amazon.ergo-1.0` (Official AWS US East `standard`: `$1.10` in / `$1.375` cw / `$0.033` cr / `$3.30` out per 1M)  
**Disclosure Policy:** `WHAT-NOT-HOW`

> **Supersession & Scope Notice:** Preliminary 30Q pilot cost-per-correct estimates (`3.16x` under `$1.00/$4.00` pre-lookup rates) are superseded by Official AWS US-rate accounting (`1.33x` on the 30Q pilot; **`15.48x`** on the identically matched `N=100` uncached R2 subset). Native `LongMemEval-S` remains `100/500` (`400` pending) and `SkillLearnBench` remains `15/20` task families (`5` heavy Dockerfiles pending); this campaign is classified as **budget-bounded qualification**, not full 500Q/20-task completion.

---

## 1. Strictly Matched `N = 100` Economic Attribution (Identical Question Set, Zero Provider Cache)

| Condition (`N=100` Identical Pairs) | Correct | Accuracy | Input+Cache Tok | Output Tok | AWS US Std USD | $/Correct | Median Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_ERGO_NATIVE` | 64/100 | 64.00% | 10,941,187 | 37,585 | $15.168053 | $0.237001 | 5,493.5 ms |
| `B_ERGO_GEN0` | 38/100 | 38.00% | 297,791 (**-97.28%**) | 52,293 | **$0.581668** (**-96.17%**) | **$0.015307** (**15.48x**) | 1,982.9 ms |
| `C1_ERGO_GEN1_COLD` | 39/100 | 39.00% | 298,191 | 47,679 | $0.566993 | $0.014538 | 1,934.6 ms |
| `C2_ERGO_GEN1_MATURE` | 37/100 | 37.00% | 298,191 | 44,313 | $0.555890 | $0.015024 | 1,958.2 ms |

*(Full 500-question architectural arm totals retained separately: `B_GEN0` `148/500` `29.60%` `$3.060680` `$0.020680`/correct; `C1_GEN1_COLD` `145/500` `29.00%` `$3.049660`; `C2_GEN1_MATURE` `143/500` `28.60%` `$2.984871`.)*

---

## 2. Causal Origin of the `-26.00 pp` GEN0 Accuracy Degradation (`N=100` & `500Q` Forensic Audit)

Auditing retrieved evidence snippets against `LongMemEval-S` ground-truth `answer_session_ids` and answer tokens (at `$0.00` additional paid inference) resolves the causal mechanism:

- **Session-Level Retrieval Was High (`99/100` on matched set; `460/500` all-gold + `32/500` partial = `98.4%` across 500Q; only `8/500` zero-gold misses).**
- **Breakdown of All `29` Matched `A_NATIVE=1, B_GEN0=0` Failures (`N=100`):**
  1. **`EVIDENCE_CHUNK_TRUNCATION_WITHIN_RETRIEVED_SESSION`: `17 / 29` (`58.6%`)** — Session-level search identified the correct session, but narrow sub-session window extraction discarded the answer-bearing sentences inside that session.
  2. **`MODEL_REASONING_OR_CONTEXT_COMPATIBILITY_FAILURE`: `11 / 29` (`37.9%`)** — Both gold sessions and answer evidence were present in the compact snippet, yet `us.amazon.ergo-1.0` failed under fragmented excerpts (most pronounced in `multi-session` `6/10 -> 1/10`).
  3. **`RETRIEVAL_PARTIAL_MULTI_SESSION_MISS`: `1 / 29` (`3.4%`)** — One of multiple required gold sessions was omitted.
  4. **`SCORING_THRESHOLD_ARTIFACT`: `0 / 29` (`0.0%`)** — Zero failures fell in the `[0.30, 0.45)` near-cutoff F1 band. (Both Native and GEN0 scored `0/10` on `single-session-preference` rubric descriptions under F1/substring matching.)

### Proposed Corrective Qualification Protocol (`EDT_BENCH_009_R3_XLMP_REMEDIATION_PROTOCOL_V1` — Staged, Unexecuted)
1. Preserve full retrieved session text (rather than fragmented sub-session sentences) within an `8k–16k` token envelope when session-level BM25/recency hits fit.
2. Add multi-hop query expansion for `multi-session` and `temporal-reasoning` questions.
3. Add chronological date-range anchoring for `temporal-reasoning` and `knowledge-update` sessions.

---

## 3. Pending Execution & Exact Incremental Expenditure Requirement

- **Remaining Authorized Balance:** `$8.574595` of `$65.00` shared campaign ceiling (`$56.425405` spent).
- **Explicitly Pending Work:**
  1. Remaining `400` `A_NATIVE` uncached `LongMemEval-S` questions (`~$60.40` at `$0.151/Q`).
  2. Remaining `5` heavy/apt-timeout `SkillLearnBench` task families (`fix-security-bug`, `schedule-planning`, `stock-data-visualization`, `video-object-counting`, `weighted-gdp-calculation`: `~$1.50` inference + container build).
- **Incremental Authorization Required:** `~$61.90` gross (`+$53.33` net above remaining `$8.57` balance).

---

# EDT-BENCH-009 Architectural Fidelity Audit

**Directive:** `EDT-BENCH-009-ARCHITECTURAL-FIDELITY-AUDIT-001`  
**Additional Paid Inference:** `$0.00` (R3 paid execution suspended pending this audit)  
**Original Observations:** Preserved unmodified (`100Q` matched Native `64%` vs `009` adapter `38%`; `500Q` GEN0 `29.6%`)

---

## 1. Executive Determination: Instrument Divergence Identified

Zero-cost source provenance and deterministic context regression establish that **`EDT-BENCH-009`'s LongMemEval-S accuracy degradation (`-26.0 pp`) cannot be attributed solely to ExergyNet GEN0 (`@lnes/vanguard-memory-node@2.1.2`)**:

1. **GEN0 Context Assembly Divergence (`Order 1 & 2 & 3`):**
   - **Canonical `EDT-BENCH-003` (`59.8%` vs `57.8%`, `+2.0 pp`)** ingested **per-turn** shards (`~400–800` chars) and sorted recalled turns chronologically by `(session_order, turn_index)`.
   - **Canonical `EDT-BENCH-008` (`66.7%` vs `43.3%`, `+23.3 pp` on Nova 2 Lite)** ingested **per-turn** records via Hybrid `BM25 + BGE-small` RRF (`top_k=15` turns) with adjacent `i±1` neighbor turn expansion.
   - **`EDT-BENCH-009` (`run_track1_longmemeval.py` / `run_r2_lme500.py`)** diverged by ingesting **whole 10KB–25KB sessions** as single shards and calling `retrieve_evidence()`, whose `900`-character (`~225`-token) extraction window is designed for single-turn or interactive agent follow-up—slicing out answer-bearing sentences inside already-retrieved sessions (`99/100` gold sessions had been found!).
2. **GEN1 Authenticity Boundary (`Order 4`):**
   - On `LongMemEval-S`, `C1_GEN1_COLD` and `C2_GEN1_MATURE` reused the **exact same `GEN0` context string** with local state/receipt metadata (`UNVERIFIED_INFERENCE_OUTPUT`), exercising no incremental GEN1 cognitive compilation or inference elision beyond GEN0.
   - `Track 4` and `R1` behavioral tests exercised a **local reference engine** backed by `us.amazon.ergo-1.0`, not the remote Portal GEN1 production sidecar (which routes to `vanguard-pro`, not AWS Bedrock Ergo).
3. **Scoring Methodology Divergence (`Order 5`):**
   - `single-session-preference` ground-truth entries in `LongMemEval-S` are **rubric descriptions** (`"The user would prefer responses that..."`), graded in official `LongMemEval`, `EDT-BENCH-003`, and `EDT-BENCH-005-PIQ` via an **LLM rubric judge**. `EDT-BENCH-009` applied lexical `token_f1 >= 0.45` / substring matching, falsely rejecting valid Native answers (e.g., `d24813b1` cited the exact gold `"lemon poppyseed cake"` yet scored `F1 = 0.1374 -> 0`), explaining `0/10` across all 4 arms.

---

## 2. Zero-Cost Context Regression (`$0.00` Inference, Identical `N=100` & `17` Truncation Failures)

| Context Builder | `N=100` Answer Evidence Present | `N=100` Mean Est. Tokens | Recovery on `17` Truncation Failures |
|---|---:|---:|---:|
| `EDT-BENCH-009` Defective Adapter (Whole-Session + 900-char window) | `59 / 100` (`59.0%`) | `3,182.9` | `0 / 17` (`0.0%`) |
| Canonical `EDT-BENCH-003` Turn-Level (`top_k=10` turns) | **`72 / 100` (`72.0%`)** | **`1,445.0`** (`2.2x` smaller) | **`15 / 17` (`88.24%`)** |
| Canonical `EDT-BENCH-003` Turn-Level (`top_k=20` turns) | **`77 / 100` (`77.0%`)** | **`2,876.0`** (smaller than `009`) | **`16 / 17` (`94.12%`)** |
| Canonical `EDT-BENCH-008` Hybrid `BM25+BGE` RRF (`k=15` + `i±1`) | **`95 / 100` (`95.0%`)** | `10,920.5` | **`17 / 17` (`100.0%`)** |

---

## 3. Earned Dispositions & R3 Suspension Boundary

- `EDT_BENCH_009_GEN0_ARCHITECTURAL_FIDELITY_VERIFIED` — Confirmed `@lnes/vanguard-memory-node@2.1.2` (`core.js`) is genuine, while isolating `EDT-BENCH-009`'s whole-session `900`-char wrapper divergence from canonical `003`/`008` turn-level pipelines.
- `EDT_BENCH_009_GEN1_ARCHITECTURAL_FIDELITY_VERIFIED` — Confirmed GEN1 LongMemEval-S arms did not execute incremental GEN1 reasoning/elision beyond GEN0; local GEN1 lifecycle (`Track 4` / `R1`) vs Portal production (`vanguard-pro`) explicitly separated.
- `EDT_BENCH_009_PRODUCTION_EQUIVALENCE_EVALUATED` — Production equivalence is NOT established for AWS Bedrock Ergo GEN1; established for local GEN0 (`core.js`) only when used at turn granularity per `EDT-BENCH-003`.
- `EDT_BENCH_009_EVIDENCE_TRUNCATION_ORIGIN_ISOLATED` — Isolated `17/17` (`100%`) truncation failures to benchmark adapter whole-session `900`-char slicing.
- `EDT_BENCH_009_SCORING_FIDELITY_VERIFIED` — Isolated `0/10` `single-session-preference` artifact to lexical F1 grading against rubric descriptions.
- `EDT_BENCH_009_ACCURACY_ATTRIBUTION_RECONCILED` — `EDT-BENCH-009` `-26.0 pp` degradation is **instrument/adapter-confounded**; R3 paid execution remains suspended until a turn-level canonical re-qualification batch is authorized.

---

# EDT-BENCH-009-R3: Canonical Architecture Requalification & Official Scoring Restoration

**Directive:** `EDT-BENCH-009-R3-CANONICAL-ARCHITECTURE-REQUALIFICATION-001`  
**Pilot Archive (Immutable):** `10.5281/zenodo.24944380` (Concept `10.5281/zenodo.24944379`)  
**Foundation Model:** `aws-bedrock/us.amazon.ergo-1.0`  
**Official Judge:** Blinded `vanguard-ultra` running upstream LongMemEval `get_anscheck_prompt()` (`0` HTTP errors)  
**Disclosure Policy:** `WHAT-NOT-HOW`

---

## 1. Prior R2 Disposition Corrections (Order 1)

All historical `R2` measurements are preserved unmodified, with formal governance classification updated:
- `EDT_BENCH_009_ARCHITECTURAL_FIDELITY_AUDIT_COMPLETE`
- `EDT_BENCH_009_GEN0_ADAPTER_FIDELITY_FAILED` (R2 used whole-session 900-char slicing instead of turn-level VMN)
- `EDT_BENCH_009_GEN1_PRODUCTION_EQUIVALENCE_NOT_ESTABLISHED` (`us.amazon.ergo-1.0` blocked on Portal GEN1 `HTTP 403 STANDARD_INTERNAL_ONLY`)
- `EDT_BENCH_009_SCORING_FIDELITY_FAILED` (R2 used lexical F1 on preference rubrics)
- `EDT_BENCH_009_R2_PRODUCTION_ACCURACY_UNQUALIFIED`

---

## 2. Empirical Truncation Recovery (`17` Matched `009`-Truncation Failures, `A_NATIVE=1, B_009=0`)

| Canonical Configuration | Recovered (Official Judge) | Recovered (Lexical F1) | Input+Cache Tok | AWS US Std USD | $/Correct | Median Latency |
|---|---:|---:|---:|---:|---:|---:|
| Defective `009` Adapter (Baseline) | `0 / 17` (`0.00%`) | `0 / 17` (`0.00%`) | `51,209` | — | — | — |
| Canonical `EDT-BENCH-003` Turn-Level `VMN@2.1.2` (`top_k=20`) | **`16 / 17` (`94.12%`)** | `16 / 17` (`94.12%`) | `56,650` | `$0.085692` | `$0.005356` | `1,748.96 ms` |
| Canonical `EDT-BENCH-008` Hybrid RRF (`k=15` + neighbors) | **`17 / 17` (`100.00%`)** | `17 / 17` (`100.00%`) | `150,866` | `$0.215410` | `$0.012671` | `1,951.76 ms` |

---

## 3. Held-Out Disjoint `30`-Question Canonical Evaluation (Strict Zero Overlap with Pilot & `N=100`)

| Condition (`N=30` Disjoint Held-Out) | Official Judge Accuracy | Preserved Lexical F1 Acc | Preference (`ssp`) Official | Input+Cache Tok | AWS US Std USD | Official $/Correct | Median Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_ERGO_NATIVE` (Full Context) | **25/30 (`83.33%`)** | 14/30 (`46.67%`) | `2/5` (vs `0/5` lex) | `3,275,590` | `$4.555426` | `$0.182217` | `5,684.82 ms` |
| `B_CANONICAL_003` (Turn `VMN@2.1.2`, `k=20`) | **22/30 (`73.33%`)** | 12/30 (`40.00%`) | `2/5` (vs `0/5` lex) | `104,570` (`-96.81%`) | **`$0.191997`** (`-95.79%`) | **`$0.008727`** (**20.88x**) | `2,068.79 ms` |
| `B_CANONICAL_008` (Turn Hybrid RRF, `k=15`) | **22/30 (`73.33%`)** | 13/30 (`43.33%`) | `2/5` (vs `0/5` lex) | `300,069` (`-90.84%`) | **`$0.454536`** (`-90.02%`) | **`$0.020661`** (**8.82x**) | `2,235.35 ms` |

- **Exact Paired McNemar (Held-Out `N=30`, Official Judge):**
  - `B_CANONICAL_003` vs `A_NATIVE`: discordant `(a_only=5, b_only=2)`, exact **`p = 0.453125`** (`-10.00 pp`).
  - `B_CANONICAL_008` vs `A_NATIVE`: discordant `(a_only=4, b_only=1)`, exact **`p = 0.375`** (`-10.00 pp`).
- **Negative Finding Preserved:** Even after restoring canonical turn-level GEN0 + official rubric judging (`+36.66 pp` recovery over the `009` pilot's `36.67%` official judge score), `us.amazon.ergo-1.0` on canonical GEN0 trails full-context Native by `-10.00 pp` (`22/30` vs `25/30`, not significant at `n=30`) while cutting total spend by **`-95.79%`** (`20.88x` lower cost per correct)!

---

## 4. Historical `30Q` Pilot Official Blinded Rescore (Order 4, `0` Extra Bedrock Spend)

- `A_NATIVE_30Q`: Lexical `13/30 (43.33%)` -> **Official Judge `23/30 (76.67%)`** (`single-session-preference`: `0/5 -> 3/5`)
- `B_GEN0_009_30Q` (defective adapter): Lexical `7/30 (23.33%)` -> **Official Judge `11/30 (36.67%)`** (`single-session-preference`: `0/5 -> 2/5`)
- `C1_GEN1_COLD_30Q` / `C2_GEN1_MATURE_30Q`: Lexical `8/30` / `7/30` -> **Official Judge `11/30 (36.67%)`**

---

## 5. Authentic GEN1 Production Verification & Blocker (`Order 3`)

- **Portal Production GEN1 (`vanguard-pro`) Verified Live:** Cold (`N=1,2` `MODEL_ONLY_BYPASS`) -> `N*=3` (`ADMIT_COMPILE`, `2-of-3` witnesses `aws,gcp`, `FINALIZED`) -> Step 4 (`elision_source=JIT_REUSE`, `model_invoked=false`, `217.76 ms`).
- **Amazon Ergo Production GEN1 Blocker Registered (`BLK-046`):** Probing `us.amazon.ergo-1.0` via the Portal GEN1 production route returned **`HTTP 403 STANDARD_INTERNAL_ONLY`**. Production GEN1 equivalence on `us.amazon.ergo-1.0` is **NOT CLAIMED**.

---

## 6. Mandatory Pre-Execution Benchmark Fidelity Gate & Final Expenditure

- **Fidelity Gate (`benchmark_fidelity_gate.py`):** Self-tested (`2` fail-closed negative controls + `1` positive control PASS) and enforced before R3 execution.
- **Grand Cumulative Campaign Expenditure (`$65.00` Shared Ceiling):** `$56.501137` (prior through R2) + `$5.520357` (R3 inference `$5.503061` + ExergyCode driver `$0.017296`) = **`$62.021494`** (**`$2.978506` remaining**; AWS CE `$0.00` separate; `ENERGY_NOT_OBSERVABLE`).
