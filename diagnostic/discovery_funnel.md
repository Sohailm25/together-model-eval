# Discovery Funnel: Business Context to Evaluation Criteria

Use this question bank before building an evaluation. The answers determine
what goes into `thresholds.yaml` and `models.yaml`.

---

## Business Context

1. **What problem are you solving?** What does the user do today without this tool, and what breaks?
2. **Who are the end users?** Role, technical sophistication, daily workflow.
3. **What is the expected query volume?** Users x queries/day x working days. Peak vs steady state.
4. **What is the deployment timeline?** When does this need to be in production? Pilot vs GA.
5. **Is this replacing an existing solution?** If so, what are its known failure modes?

## Current State

6. **What model or service are they using today?** OpenAI, internal, rule-based, manual?
7. **What is the current latency experience?** Do users wait seconds, minutes, or is it async?
8. **What data do they have?** Volume, format, sensitivity, labeling status.
9. **What has broken in the past?** Outages, hallucinations, compliance incidents?

## Success Criteria

10. **What does "good enough for v1" look like?** Not aspirational -- minimum viable.
11. **What is the latency budget?** End-to-end: from click to rendered result, including network and parse.
12. **What accuracy metric matters?** Precision (no false positives), recall (no missed items), or F1?
13. **How will they measure success at 30/60/90 days?** Adoption rate? Error rate? Time saved?
14. **Who signs off on "production-ready"?** Engineering, legal, compliance, product?

## Constraints

15. **What is the monthly budget?** Hard cap or flexible based on demonstrated value?
16. **Are there regulatory requirements?** SOC2, HIPAA, GDPR, industry-specific (SR 11-7, ECOA)?
17. **Data residency requirements?** Must data stay in a specific region?
18. **Existing infrastructure?** Cloud provider, orchestration layer, monitoring stack.

## Expectations Alignment

19. **What does the team expect from model selection?** A single winner or a ranked shortlist?
20. **Is fine-tuning on the roadmap?** If so, eval data becomes training data -- design accordingly.
21. **What is the fallback if no model meets all thresholds?** Dedicated endpoint? Hybrid routing? Manual review?
22. **Who are the stakeholders and what do they each optimize for?** (Map to stakeholder_views in thresholds.yaml)
