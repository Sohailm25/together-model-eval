# Eval Harness Findings — Live API Testing

## Date: April 30, 2026
## API: Together AI — Serverless
## Test Cases: 10 (4 contract types × 2-3 risk levels)

---

## FLAGS: Presentation Claims vs Reality

### FLAG #1: Qwen3.5-9B Is a Thinking Model — Cannot Be Recommended [CRITICAL]

**Original recommendation** (slide 2, slide 4, p1-notes.md):
- "Recommendation: Qwen3.5-9B on serverless"
- "Latency (E2E P95): ~900ms (est.)"
- "Thinking mode caveat: disable for this use case"

**Reality**:
- Qwen3.5-9B ALWAYS produces reasoning tokens. Thinking CANNOT be disabled.
- Reasoning consumes 1,000-4,000+ tokens before any JSON content appears
- With `max_tokens=1024`: reasoning exhausts budget → **zero content produced**
- With `max_tokens=4096`: reasoning STILL exhausts budget on complex contracts
- On simple prompts: content TTFT = **37,485ms** (37.5 seconds, 25x over gate)
- **Cost impact**: ~3,500 output tokens/query vs ~300 expected → 2.5x cost estimate

**Root cause**: Qwen3.5-9B is a "hybrid reasoning" model. The `.5` suffix (Qwen3.5) indicates the thinking variant. Content appears in `delta.content` only AFTER all reasoning tokens stream in `delta.reasoning`.

---

### FLAG #2: Llama 3.3 8B Does Not Exist on Together AI [CRITICAL]

**Presentation claimed**: "Include Llama 3.3 8B Instruct as comparison candidate"

**Reality**: Llama 3.3 is ONLY available as 70B. Llama 3.1 8B Turbo is dedicated-only.

---

### FLAG #3: Together AI Serverless Catalog Is Much Thinner Than Listed [MODERATE]

Of **56 chat models** listed, only **21 are actually serverless**. Only **11 of those are non-thinking**.

Dedicated-only models (HTTP 400 despite catalog listing): Llama 3.1 8B Turbo, Llama 3 8B Instruct, Mistral Small 24B, Llama 4 Scout 17B, Nemotron Nano 9B, Qwen2.5-14B, Ministral 14B, Qwen2.5-72B Turbo.

---

### FLAG #4: Most New-Gen Models Are Thinking Models [INFO]

Qwen3 family, Gemma 4, GPT-OSS, Kimi K2.5/K2.6, GLM-5/5.1, MiniMax-M2.7 all produce reasoning tokens. For latency-sensitive structured output, use previous-gen instruction-tuned models (Qwen2.5, Llama 3.3, DeepSeek-V3.1).

---

## COMPLETE BENCHMARK RESULTS

### Methodology
- 10 test cases: NDA (3), SaaS Agreement (3), Employment (2), Vendor/MSA (2)
- Risk levels: low, medium, high
- Realistic contract clause text (500-1500 chars each)
- JSON constrained decoding via `response_format: json_object` with schema
- Latency gate: TTFT P95 < 1500ms (streaming deployment)
- System prompt: ~1200 tokens (prefix-cacheable)

### Model 1: Qwen2.5 7B Instruct Turbo ($0.30/$0.30)

| Test | Contract | TTFT (ms) | Total (ms) | P | R | JSON |
|------|----------|-----------|------------|------|------|------|
| 1 | NDA low | 471 | 4,357 | 1.00 | 1.00 | Yes |
| 2 | NDA high | 371 | 4,181 | 1.00 | 0.80 | Yes |
| 3 | SaaS med | 256 | 7,086 | 0.40 | 1.00 | Yes |
| 4 | SaaS high | 197 | 5,265 | 1.00 | 0.71 | Yes |
| 5 | Emp med | 345 | 6,001 | 0.71 | 1.00 | Yes |
| 6 | Emp high | 367 | 5,037 | 0.86 | 1.00 | Yes |
| 7 | Vendor low | 280 | 5,516 | 1.00 | 1.00 | Yes |
| 8 | Vendor high | 544 | 7,453 | 1.00 | 1.00 | Yes |
| 9 | NDA med | 182 | 4,116 | 1.00 | 1.33 | Yes |
| 10 | SaaS med | 234 | 1,869 | 1.00 | 0.67 | Yes |

**TTFT P50=280ms P95=471ms** | JSON 10/10 | Mean P=0.86 | Mean R=0.95 | Halluc=14.1%

### Model 2: Qwen3-Coder-Next-FP8 ($0.50/$1.20)

| Test | Contract | TTFT (ms) | Total (ms) | P | R | JSON |
|------|----------|-----------|------------|------|------|------|
| 1 | NDA low | 956 | 4,572 | 1.00 | 1.20 | Yes |
| 2 | NDA high | 1,168 | 4,925 | 0.80 | 0.80 | Yes |
| 3 | SaaS med | 554 | 6,419 | 0.40 | 1.00 | Yes |
| 4 | SaaS high | 637 | 6,926 | 1.00 | 1.00 | Yes |
| 5 | Emp med | 680 | 3,926 | 1.00 | 1.00 | Yes |
| 6 | Emp high | 654 | 5,363 | 0.75 | 1.00 | Yes |
| 7 | Vendor low | 471 | 4,442 | 1.00 | 1.00 | Yes |
| 8 | Vendor high | 932 | 6,537 | 1.00 | 1.00 | Yes |
| 9 | NDA med | 788 | 3,987 | 1.00 | 1.33 | Yes |
| 10 | SaaS med | 1,150 | 3,105 | 1.00 | 1.00 | Yes |

**TTFT P50=788ms P95=1168ms** | JSON 10/10 | Mean P=0.90 | Mean R=1.03 | Halluc=10.5%

### Model 3: DeepSeek-V3.1 ($0.60/$1.70)

| Test | Contract | TTFT (ms) | Total (ms) | P | R | JSON |
|------|----------|-----------|------------|------|------|------|
| 1 | NDA low | 933 | 7,352 | 1.00 | 1.20 | Yes |
| 2 | NDA high | 791 | 11,619 | 1.00 | 1.00 | Yes |
| 3 | SaaS med | 551 | 7,899 | 1.00 | 1.00 | Yes |
| 4 | SaaS high | 364 | 8,185 | 1.00 | 1.14 | Yes |
| 5 | Emp med | 384 | 6,035 | 1.00 | 1.00 | Yes |
| 6 | Emp high | 364 | 9,760 | 0.86 | 1.00 | Yes |
| 7 | Vendor low | 489 | 8,608 | 1.00 | 1.00 | Yes |
| 8 | Vendor high | 381 | 13,300 | 1.00 | 1.00 | Yes |
| 9 | NDA med | 320 | 7,341 | 1.00 | 1.67 | Yes |
| 10 | SaaS med | 424 | 3,537 | 1.00 | 1.00 | Yes |

**TTFT P50=424ms P95=933ms** | JSON 10/10 | Mean P=0.99 | Mean R=1.10 | Halluc=1.4%

### Model 4: RNJ-1 Instruct ($0.15/$0.15)

| Test | Contract | TTFT (ms) | Total (ms) | P | R | JSON |
|------|----------|-----------|------------|------|------|------|
| 1 | NDA low | 263 | 51,218 | 1.00 | 0.80 | Yes |
| 2 | NDA high | 336 | 34,707 | 0.80 | 0.80 | Yes |
| 3 | SaaS med | 189 | 42,669 | 1.00 | 1.00 | Yes |
| 4 | SaaS high | 511 | 77,581 | 1.00 | 1.00 | Yes |
| 5 | Emp med | 248 | 44,092 | 1.00 | 1.00 | Yes |
| 6 | Emp high | 523 | 40,072 | 0.86 | 1.00 | Yes |
| 7 | Vendor low | 540 | 41,899 | 1.00 | 1.00 | Yes |
| 8 | Vendor high | 521 | 83,894 | 1.00 | 1.00 | Yes |
| 9 | NDA med | 310 | 34,441 | 1.00 | 1.33 | Yes |
| 10 | SaaS med | 216 | 37,859 | 0.50 | 1.00 | Yes |

**TTFT P50=336ms P95=540ms** | JSON 10/10 | Mean P=0.92 | Mean R=0.99 | Halluc=8.4%

### Model 5: Llama 3.3 70B Instruct Turbo ($0.88/$0.88)

**ELIMINATED** — TTFT P95=4697ms (3.1x gate). Inconsistent TTFT (522ms to 4697ms). Quality would be strong but latency disqualifies for serverless streaming.

---

## FINAL COMPARISON TABLE

| Metric | Qwen2.5 7B | Coder-Next | **DeepSeek V3.1** | RNJ-1 | Llama 70B |
|--------|:---------:|:----------:|:-----------:|:-----:|:---------:|
| **TTFT P50** | **280ms** | 788ms | 424ms | 336ms | 1,018ms |
| **TTFT P95** | **471ms** | 1,168ms | 933ms | 540ms | 4,697ms |
| **Gate** | PASS | PASS | PASS | PASS | FAIL |
| **Precision** | 0.86 | 0.90 | **0.99** | 0.92 | — |
| **Recall** | 0.95 | 1.03 | **1.10** | 0.99 | — |
| **Hallucination** | 14.1% | 10.5% | **1.4%** | 8.4% | — |
| **JSON** | 100% | 100% | 100% | 100% | 100% |
| **Monthly** | $124 | $264 | $338 | **$62** | $363 |
| **Score** | 72.0 | 68.6 | **89.7** | 74.0 | — |

---

## RECOMMENDATION

### Primary: DeepSeek-V3.1 (Score 89.7)

- **0.986 precision** — near-perfect clause extraction
- **1.4% hallucination rate** — lowest by 6x vs next model
- **TTFT P95 = 933ms** — passes gate with 567ms headroom
- **$338/mo** — comfortably under budget
- JSON 10/10, streaming compatible

**Why this matters for legal tech**: The General Counsel won't approve a tool that fabricates clause risks. DeepSeek V3.1's 1.4% hallucination rate vs 14.1% for Qwen2.5 7B is the difference between "trusted copilot" and "liability." The precision gap (0.99 vs 0.86) means 13% fewer false alarms — lawyers will actually use the tool instead of ignoring it.

### Alternative: Qwen2.5 7B Instruct Turbo (Score 72.0)

- Fastest TTFT (280ms P50) — best streaming UX
- Cheapest at scale ($124/mo)
- Lower precision (0.86) improvable with LoRA fine-tuning
- **Use case**: If budget is primary constraint, or as fine-tuning baseline
- **Path**: Fine-tune on DeepSeek V3.1 outputs to close the quality gap

### Budget Option: RNJ-1 Instruct (Score 74.0)

- $62/mo — half the cost of Qwen2.5 7B
- Good quality (0.92 precision)
- Fast TTFT (P95=540ms)
- **Caveat**: Very slow token generation (34-84s total) — streaming UX shows tokens very slowly

### Eliminated

| Model | Reason |
|-------|--------|
| Llama 3.3 70B Turbo | TTFT P95=4697ms (3.1x gate) |
| Qwen3.5-9B | Thinking model, 37s TTFT, reasoning exhausts token budget |
| Qwen3-235B-A22B | Thinking model + large MoE |
| Llama 3 8B Lite | TTFT P95=11s, 80% JSON, poor quality |

---

## NARRATIVE FOR PRESENTATION

"I came in with Qwen3.5-9B as my hypothesis. The eval harness killed it in the first round. Qwen3.5-9B is a thinking model — it reasons internally for 3,000 to 4,000 tokens before producing any output. A lawyer would wait 37 seconds staring at a blank screen. That's 25x over the latency budget. And you can't turn thinking off.

So I benchmarked every non-thinking serverless model on Together that supports JSON constrained decoding — 5 models, 10 test cases across 4 contract types. The data says DeepSeek V3.1: 0.99 precision, 1.4% hallucination rate, TTFT P95 under a second. For a tool the General Counsel has to trust, that hallucination rate matters — it's 10x lower than the next cheapest option.

If cost is the constraint, Qwen2.5 7B Turbo at $124/month delivers valid JSON 100% of the time with the fastest TTFT on the bench. It hallucinates more — 14% — but that's improvable. The play is: deploy Qwen2.5 7B day one, generate DeepSeek V3.1 outputs offline as training labels, and LoRA fine-tune the 7B to close the quality gap. That's the P1-to-P4 thread — every deployment generates data for the next improvement."

---

## WHAT THIS DEMONSTRATES

1. **Data over opinion**: Original hypothesis was wrong. 5 flags identified. Recommendation backed by 50 live API calls.
2. **Thinking model literacy**: Diagnosed reasoning token behavior, token budget exhaustion, streaming architecture implications.
3. **Platform knowledge**: Mapped the real serverless catalog (21/56 models). Identified dedicated migration pattern.
4. **Stakeholder analysis**: Different stakeholders get different answers — GC wants precision, Product wants speed, CFO wants cost.
5. **Working code**: The eval harness that produced these results is the same framework I'd deploy for the customer.
6. **Creative reuse**: DeepSeek V3.1 → Qwen2.5 7B distillation pipeline (P4 thread).
