# Decision Framework: Model Selection Outcomes

A decision tree for interpreting evaluation results and choosing the
right path forward. Each node has a condition and two branches.

---

## Decision Tree

```
START: Run evaluation harness
  |
  v
[1] Does ANY model pass the latency hard gate (P95 < threshold)?
  |
  +-- NO --> [A] No model meets latency requirements
  |           |
  |           v
  |          [A1] Is the latency miss within 20% of threshold?
  |           +-- YES --> Consider dedicated endpoint (ATLAS) for top quality model
  |           +-- NO  --> Re-evaluate requirements with customer. Is the threshold correct?
  |
  +-- YES --> [2] How many models passed the gate?
               |
               +-- ONE --> [B] Single candidate. Evaluate quality.
               |            |
               |            v
               |           [B1] Does it meet quality minimums (precision, recall, hallucination)?
               |            +-- YES --> Recommend with confidence. Proceed to pilot.
               |            +-- NO  --> [B2] Is fine-tuning viable?
               |                         +-- YES --> Recommend with fine-tuning roadmap
               |                         +-- NO  --> Escalate: no viable model in current catalog
               |
               +-- MULTIPLE --> [C] Compare on quality, then cost.
                                 |
                                 v
                                [C1] Is there a clear quality winner?
                                 +-- YES --> [D] Is the quality winner within cost budget?
                                 |            +-- YES --> Recommend quality winner
                                 |            +-- NO  --> [D1] Is the cost delta < 2x?
                                 |                         +-- YES --> Present ROI case for quality winner
                                 |                         +-- NO  --> Recommend cost-effective option with caveats
                                 |
                                 +-- NO (tied) --> [E] Differentiate on secondary criteria
                                                    |
                                                    v
                                                   [E1] Which has better fine-tuning potential?
                                                   [E2] Which has more latency headroom for growth?
                                                   [E3] Which aligns with customer's existing stack?
                                                        --> Recommend based on tiebreaker
```

---

## Decision Nodes Explained

### Node 1: Latency Gate

The latency gate is non-negotiable. A model that produces perfect output in 5 seconds
is useless if the requirement is 1.5 seconds.

**Do not score quality for models that fail the gate.** This prevents stakeholders from
saying "but look how good the slow model is." Latency is table stakes.

### Node A: No Models Pass

This is a valuable finding, not a failure. Possible paths:

- **Dedicated endpoint:** ATLAS on Together AI provides 1.5-3x speedup with dedicated
  capacity. The slow model might pass on dedicated.
- **Smaller model + fine-tuning:** A smaller model fine-tuned on domain data often
  matches larger model quality at fraction of the latency.
- **Re-examine threshold:** Sometimes the stated requirement is aspirational, not
  actual. "Sub-1.5s" might really mean "sub-3s for most queries."

### Node C1: Quality Comparison

"Best quality" means different things to different stakeholders. Use the
stakeholder_views from thresholds.yaml:

- **General Counsel** cares about precision and hallucination rate
- **Head of Product** cares about latency and JSON compliance
- **ML Lead** cares about recall and fine-tuning potential
- **CFO** cares about cost per query and scaling cost

Present the winner from each stakeholder's perspective. Let THEM resolve conflicts.

### Node D1: Cost Delta

When the best model costs more:

- **< 2x cost difference:** Make the ROI case. "Model A costs $200/month more but
  catches 15% more clauses. Each missed clause in a $1M contract costs how much?"
- **> 2x cost difference:** Hard to justify without concrete ROI data. Recommend the
  cheaper option with a path to upgrade.

### Node E: Tiebreaker Criteria

When models are tied on primary metrics:

1. **Fine-tuning potential:** Which model has a stronger LoRA ecosystem? Which has
   more architecture flexibility? (This determines the 6-month quality ceiling.)
2. **Latency headroom:** If volume grows 50%, which model still passes the gate?
   More headroom = more time before forced migration.
3. **Stack alignment:** Does the customer already use one model family? Switching
   costs are real.
4. **Vendor support:** Which model has better documentation, community, and Together AI
   engineering support?

---

## Edge Case Decisions

### Customer Wants "The Best Model"

Redirect: "Best for your workload. Let me show you why Model X, which is 10x cheaper
than GPT-4, outperforms it on YOUR specific task after fine-tuning."

### Multiple Stakeholders Disagree

Present each stakeholder's preferred model with their priority metrics. Let them
negotiate. The FDE's job is to provide the data, not to arbitrate organizational politics.

### Requirements Change Mid-Evaluation

Common. When it happens:
1. Document the change
2. Re-run only the affected portion of the evaluation
3. Present before/after comparison so stakeholders understand the impact

### Model Performs Well on Test Cases But Poorly on Real Documents

Test cases may not be representative. Action:
1. Audit test case distribution against actual document distribution
2. Add 10-20 real documents to the eval suite
3. Re-run evaluation with mixed test set
