# Definition Alignment: Terms to Define Before Evaluation

Misaligned definitions cause wasted evaluation cycles. Agree on these
terms with the customer BEFORE running any benchmarks.

---

## 1. Latency

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| TTFT | "How fast it starts" | Time from request sent to first token received. Excludes network. |
| Total latency | "How fast it finishes" | Time from request sent to last token received. Excludes client-side parse. |
| E2E latency | "How fast the user sees it" | TTFT + generation + network round-trip + client parse/render (~100-200ms). |
| Streaming latency | "It feels instant" | User perceives TTFT, not total. But structured output (JSON) may not be streamable until complete. |

**Key question:** "When you say sub-1.5s, do you mean the user sees the first result in 1.5s, or the full analysis is complete in 1.5s?"

## 2. Accuracy

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Precision | "It's accurate" | Of the things the model extracted, what % are correct? |
| Recall | "It found everything" | Of the things that exist, what % did the model find? |
| F1 | "Overall accuracy" | Harmonic mean of precision and recall. Penalizes imbalance. |
| Per-clause vs per-document | "90% accurate" | 90% of clauses correct, or 90% of documents fully correct? Very different bars. |

**Key question:** "Would you rather miss a clause or hallucinate one?" (Determines precision vs recall priority.)

## 3. Production-Ready

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| SLA | "It needs to be reliable" | What uptime? 99.9% = 8.7 hours downtime/year. 99.99% = 52 minutes. |
| Fallback | "It can't go down" | What happens when the model is unavailable? Queue? Degrade? Manual? |
| Scaling | "It needs to handle load" | Peak concurrent users? Burst patterns? Auto-scaling budget? |
| Monitoring | "We need visibility" | Latency dashboards? Error alerting? Quality drift detection? |

**Key question:** "What does your on-call process look like for model degradation?"

## 4. Cost

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Per-query cost | "How much per call" | Input + output tokens at model pricing. Varies by prompt length. |
| Monthly cost | "Our budget" | Per-query x volume. But volume grows -- use projected volume. |
| TCO | "Total cost" | Inference + engineering time + monitoring + fine-tuning + retraining. Budget 2-5x compute. |
| Budget flexibility | "We have $5K/month" | Hard cap or flexible with demonstrated ROI? |

**Key question:** "Is the $5K/month a hard limit or a starting point?"

## 5. Quality

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Hallucination | "It made something up" | Model output that has no basis in the input. Not the same as "wrong classification." |
| Confidence | "How sure the model is" | Model's self-reported certainty. NOT the same as actual accuracy. Requires calibration. |
| JSON compliance | "Valid output" | Syntactically valid JSON? Matches schema? All required fields present? |
| Edge cases | "It works most of the time" | What % of inputs are edge cases? Missing clauses, ambiguous language, multi-jurisdictional? |

## 6. Fine-Tuning Readiness

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Training data | "We have lots of data" | Labeled, structured, representative data? Or raw documents needing annotation? |
| Eval set | "We can test it" | Held-out test set separate from training? Covers edge cases? |
| Drift | "It stopped working" | Model quality degradation over time as input distribution changes. Requires monitoring. |

## 7. Regulatory / Compliance

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Model risk | "We need approval" | Is the LLM subject to model risk management (MRM)? SR 11-7 scope? |
| Explainability | "We need to explain decisions" | Regulatory explanation (auditable) vs user explanation (helpful)? Very different bars. |
| Data classification | "It's sensitive" | PII? PHI? Confidential business information? Each has different handling requirements. |

## 8. Success Metrics

| Term | Common Confusion | Align On |
|------|-----------------|----------|
| Adoption | "People are using it" | DAU? Queries per user? Feature adoption? Retention after 30 days? |
| Time saved | "It's faster" | Per-document review time reduction? Measured how? Self-reported vs instrumented? |
| Error reduction | "Fewer mistakes" | Compared to what baseline? Human-only error rate documented? |

---

**Process:** Walk through this document in the kickoff meeting. Record agreed definitions
in a shared doc. Reference it whenever a stakeholder says "accurate" or "fast" without
qualifying.
