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
