# Eval Harness: Config-Driven Model Evaluation for FDE Engagements

A reusable evaluation framework for comparing LLM models against customer-specific
requirements. Built for Together AI FDE workflows: swap config files for any new engagement.

## What It Does

1. Loads model configs and pass/fail thresholds from YAML
2. Runs each model against a test case suite (or uses pre-generated mock results)
3. Applies a **latency hard gate** first -- models that fail P95 latency are eliminated
4. Scores surviving models on quality (precision, recall, hallucination rate, JSON compliance)
5. Projects cost at customer-stated volume
6. Generates a per-stakeholder recommendation report

## Quick Start

```bash
# Install dependencies
pip install together pyyaml

# Run with mock results (no API key needed)
python src/harness.py --mock

# Run live against Together AI (requires TOGETHER_API_KEY env var)
export TOGETHER_API_KEY="your-key"
python src/harness.py

# Generate markdown report
python src/harness.py --mock --report
```

## Project Structure

```
config/
  models.yaml          # Models to evaluate (swap per engagement)
  thresholds.yaml      # Pass/fail criteria (swap per engagement)
  schema.json          # JSON constrained decoding schema
data/
  test_cases.csv       # Representative test inputs
  prompts/             # System prompt + few-shot examples
  taxonomy/            # Risk categories
src/
  harness.py           # Main runner
  models.py            # Together AI client wrapper
  metrics.py           # Latency + aggregate scoring
  quality.py           # Precision, recall, hallucination detection
  cost.py              # Cost projections
  report.py            # Stakeholder-view report generator
results/
  FINDINGS.md          # Analysis of live run results + flags
  live_run.json        # Results from 50 live API calls (5 models × 10 cases)
  sample_run.json      # Pre-generated mock results
diagnostic/
  discovery_funnel.md  # Customer discovery questions
  definition_alignment.md  # Terms to align before evaluation
  leading_lagging_indicators.md  # Week 1 vs Month 1 metrics
  decision_framework.md  # If-then decision tree
```

## Sample Results

The `results/` directory contains output from a live evaluation run against Together AI's
serverless tier (April 2026). 5 models were tested across 10 contract-review test cases
(50 total API calls with XGrammar constrained decoding).

**Key findings** (see [`results/FINDINGS.md`](results/FINDINGS.md) for full analysis):

| Model | Score | TTFT P95 | Precision | Halluc Rate | $/mo (50K queries) |
|-------|-------|----------|-----------|-------------|---------------------|
| DeepSeek V3.1 | 89.7 | 933ms | 0.99 | 1.4% | $338 |
| Reflection NJ-1 | 74.0 | 540ms | 0.92 | 8.4% | $62 |
| Qwen2.5 7B Turbo | 72.0 | 471ms | 0.86 | 14.1% | $124 |
| Qwen3-Coder-Next | 68.6 | 1,168ms | 0.90 | 10.5% | $264 |
| Llama 3.3 70B Turbo | — | 4,697ms | — | — | — |

- **Recommendation**: DeepSeek V3.1 — highest quality, within latency gate
- **Eliminated**: Llama 3.3 70B Turbo failed the 1,500ms P95 TTFT hard gate (3.1x over)
- **Thinking model trap**: Qwen3.5-9B (original candidate) produces mandatory reasoning
  tokens — 37s TTFT, cannot be disabled. Previous-gen instruction-tuned models are required
  for latency-sensitive structured output.
- All models achieved 100% JSON compliance via XGrammar constrained decoding

## Reusability

This harness is engagement-agnostic. To adapt for a new customer:

1. **Edit `config/models.yaml`** -- add/remove candidate models
2. **Edit `config/thresholds.yaml`** -- set customer-specific latency, quality, cost gates
3. **Edit `config/schema.json`** -- define the output schema for their use case
4. **Replace `data/test_cases.csv`** -- use representative samples from the customer's domain
5. **Update `data/prompts/`** -- write domain-specific system prompt and few-shot examples

The evaluation logic (`src/`) stays the same across engagements.

## Requirements

- Python 3.10+
- `together` (Together AI Python SDK)
- `pyyaml`
- Optional: `TOGETHER_API_KEY` environment variable (not needed for `--mock` mode)
