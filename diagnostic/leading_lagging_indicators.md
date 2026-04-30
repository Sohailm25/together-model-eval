# Leading and Lagging Indicators

Distinguish between what you can measure in Week 1 (leading) and what
matters at Month 3 (lagging). Leading indicators predict success;
lagging indicators confirm it.

---

## Leading Indicators (Week 1-2)

Measurable immediately during evaluation and pilot. These predict
whether the deployment will succeed.

| Indicator | Target | How to Measure | Why It Matters |
|-----------|--------|---------------|----------------|
| TTFT distribution | P50 < 400ms, P95 < 800ms | Streaming response timing | Users perceive responsiveness from TTFT, not total latency |
| Total latency P95 | < 1500ms | End-to-end timing per request | Hard gate for user experience |
| JSON compliance rate | > 95% | Parse output, validate against schema | Broken JSON = broken UI. Non-negotiable for production. |
| Test case pass rate | > 85% | Run eval harness against test suite | Baseline quality on representative inputs |
| Prefix cache hit rate | > 70% | Monitor cache metrics on repeated prompts | Determines actual latency and cost in production |
| Hallucination rate | < 2% | Compare extracted clauses to source document | Legal domain: one hallucination = lost trust |
| Error rate (API) | < 0.5% | Count non-200 responses | Reliability signal for production readiness |

### How to Use Leading Indicators

- **Green on all:** Proceed to pilot with real users.
- **Yellow on 1-2:** Investigate root cause. Often fixable with prompt tuning or config changes.
- **Red on any latency or hallucination:** Stop. Re-evaluate model choice or consider dedicated endpoint.

---

## Lagging Indicators (Month 1-3)

Only measurable after deployment with real users. These confirm whether
the tool is delivering value.

| Indicator | Target | How to Measure | Why It Matters |
|-----------|--------|---------------|----------------|
| Lawyer adoption rate | > 60% DAU at day 30 | Active users / total users | If lawyers don't use it, nothing else matters |
| Query volume growth | 10% MoM | Daily query counts, trending | Organic growth signals genuine value |
| Escalation frequency | Decreasing trend | Support tickets tagged "AI output" | High escalations = trust erosion |
| Review time reduction | > 30% | Time tracking on contract reviews (before vs after) | The business case metric |
| False positive rate (production) | < 5% | Lawyer corrections / total extractions | Real-world precision on real documents |
| User override rate | < 15% | Cases where lawyer manually corrects output | Proxy for quality in production |
| Prompt feedback submissions | Increasing | Feedback button clicks | Engagement signal; also feeds fine-tuning pipeline |

### How to Use Lagging Indicators

- **Adoption below 40%:** UX problem or quality problem. Interview non-adopters.
- **Escalations increasing:** Model quality drift or edge cases not covered in eval.
- **Override rate above 20%:** Model is not production-quality for this domain. Consider fine-tuning.

---

## Transition Triggers

When to shift focus from leading to lagging indicators:

| Trigger | Action |
|---------|--------|
| Pilot week 2 complete, all leading indicators green | Shift primary dashboard to lagging indicators |
| First 100 real-document queries processed | Begin tracking production false positive rate |
| 30 days post-deployment | First QBR with stakeholders using lagging metrics |
| Override rate > 15% for 2 consecutive weeks | Pause expansion; investigate quality issues |
| Query volume plateaus for 3+ weeks | Investigate adoption blockers; consider UX changes |
| 500+ feedback submissions collected | Evaluate fine-tuning readiness (sufficient training data?) |

---

## Dashboard Layout

**Week 1-2 Dashboard (Leading):**
- Top row: TTFT P50, Total Latency P95, Error Rate
- Middle row: JSON Compliance, Hallucination Rate, Cache Hit Rate
- Bottom row: Test case results by category

**Month 1+ Dashboard (Lagging):**
- Top row: DAU, Query Volume Trend, Adoption Rate
- Middle row: Override Rate, Escalation Count, Review Time Reduction
- Bottom row: Feedback submissions, Fine-tuning data pipeline status
