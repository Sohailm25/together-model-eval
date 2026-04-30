# ABOUTME: Report generator for model evaluation results.
# ABOUTME: Produces per-stakeholder views and a final recommendation in markdown.

from datetime import datetime


def generate_report(evaluation_results: dict) -> str:
    """Generate a markdown report from evaluation results.

    Args:
        evaluation_results: Full results dict from harness.py.

    Returns:
        Formatted markdown string.
    """
    lines = []
    lines.append("# Model Evaluation Report: Legal Tech Copilot")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")

    # Executive summary
    lines.append("## Executive Summary")
    lines.append("")
    rec = evaluation_results.get("recommendation", {})
    lines.append(f"**Recommended model:** {rec.get('model', 'N/A')}")
    lines.append(f"**Rationale:** {rec.get('rationale', 'N/A')}")
    lines.append("")

    # Latency gate results
    lines.append("## Phase 1: Latency Gate (Hard Requirement)")
    lines.append("")
    lines.append("| Model | TTFT P50 | TTFT P95 | Total P50 | Total P95 | Gate (TTFT) | Status |")
    lines.append("|-------|----------|----------|-----------|-----------|-------------|--------|")

    for model_result in evaluation_results.get("models", []):
        name = model_result["name"]
        gate = model_result.get("latency_gate", {})
        total_lat = model_result.get("total_latency", {})
        p50 = gate.get("p50_ms", "N/A")
        p95 = gate.get("p95_ms", "N/A")
        tp50 = total_lat.get("p50_ms", "N/A")
        tp95 = total_lat.get("p95_ms", "N/A")
        target = gate.get("p95_target_ms", 1500)
        passes = gate.get("passes_gate", False)
        status = "PASS" if passes else "ELIMINATED"
        icon = "+" if passes else "x"
        lines.append(f"| {name} | {p50}ms | {p95}ms | {tp50}ms | {tp95}ms | <{target}ms | {icon} {status} |")

    lines.append("")

    # Quality scores (only for models that passed gate)
    lines.append("## Phase 2: Quality Scoring (Surviving Models)")
    lines.append("")
    passed = [m for m in evaluation_results.get("models", [])
              if m.get("latency_gate", {}).get("passes_gate", False)]
    eliminated = [m for m in evaluation_results.get("models", [])
                  if not m.get("latency_gate", {}).get("passes_gate", True)]

    if eliminated:
        eliminated_names = ", ".join(m["name"] for m in eliminated)
        lines.append(f"*Eliminated at latency gate: {eliminated_names}*")
        lines.append("")

    if passed:
        lines.append("| Model | Precision | Recall | Halluc. Rate | JSON Compliance |")
        lines.append("|-------|-----------|--------|--------------|-----------------|")
        for m in passed:
            q = m.get("quality", {})
            lines.append(
                f"| {m['name']} | {q.get('precision', 'N/A')} | "
                f"{q.get('recall', 'N/A')} | {q.get('hallucination_rate', 'N/A')} | "
                f"{q.get('json_compliance', 'N/A')} |"
            )
        lines.append("")

    # Cost comparison
    lines.append("## Phase 3: Cost Projection")
    lines.append("")
    lines.append("| Model | Per Query | Monthly (165K queries) | Annual |")
    lines.append("|-------|-----------|----------------------|--------|")
    for m in evaluation_results.get("models", []):
        c = m.get("cost", {})
        per_q = c.get("per_query_cost_usd", "N/A")
        monthly = c.get("monthly_cost_usd", "N/A")
        annual = c.get("projected_annual_usd", "N/A")
        per_q_str = f"${per_q}" if per_q != "N/A" else "N/A"
        monthly_str = f"${monthly:,.2f}" if isinstance(monthly, (int, float)) else "N/A"
        annual_str = f"${annual:,.2f}" if isinstance(annual, (int, float)) else "N/A"
        lines.append(f"| {m['name']} | {per_q_str} | {monthly_str} | {annual_str} |")

    lines.append("")

    # Stakeholder views
    lines.append("## Stakeholder Views")
    lines.append("")
    for sv in evaluation_results.get("stakeholder_views", []):
        lines.append(f"### {sv['name']}")
        lines.append(f"*{sv.get('description', '')}*")
        lines.append("")
        lines.append(f"**Priority metrics:** {', '.join(sv.get('priority', []))}")
        lines.append("")
        if sv.get("winner"):
            lines.append(f"**Preferred model:** {sv['winner']}")
        if sv.get("rationale"):
            lines.append(f"**Why:** {sv['rationale']}")
        lines.append("")

    # Aggregate scores
    lines.append("## Aggregate Scores")
    lines.append("")
    lines.append("| Model | Score | Rank |")
    lines.append("|-------|-------|------|")
    scored = sorted(
        [m for m in evaluation_results.get("models", []) if m.get("aggregate_score") is not None],
        key=lambda m: m["aggregate_score"],
        reverse=True,
    )
    for rank, m in enumerate(scored, 1):
        lines.append(f"| {m['name']} | {m['aggregate_score']} | #{rank} |")
    lines.append("")

    # Recommendation
    lines.append("## Recommendation")
    lines.append("")
    lines.append(f"**{rec.get('model', 'N/A')}** on **{rec.get('endpoint', 'serverless')}**")
    lines.append("")
    if rec.get("configuration"):
        lines.append("**Configuration:**")
        for k, v in rec["configuration"].items():
            lines.append(f"- {k}: {v}")
        lines.append("")
    if rec.get("next_steps"):
        lines.append("**Next steps:**")
        for step in rec["next_steps"]:
            lines.append(f"1. {step}")
        lines.append("")

    return "\n".join(lines)


def stakeholder_view(
    model_results: list[dict],
    stakeholder_name: str,
    priority_metrics: list[str],
    description: str,
) -> dict:
    """Generate a single stakeholder's view of the evaluation.

    Args:
        model_results: List of per-model result dicts.
        stakeholder_name: Name of the stakeholder role.
        priority_metrics: Ordered list of metric names this stakeholder cares about.
        description: What this stakeholder optimizes for.

    Returns:
        Dict with stakeholder name, winner, rationale.
    """
    # Only consider models that passed the latency gate
    eligible = [m for m in model_results
                if m.get("latency_gate", {}).get("passes_gate", False)]

    if not eligible:
        return {
            "name": stakeholder_name,
            "description": description,
            "priority": priority_metrics,
            "winner": None,
            "rationale": "No models passed the latency gate.",
        }

    # Simple ranking: pick the model with best score on first priority metric
    winner = _pick_winner(eligible, priority_metrics)

    return {
        "name": stakeholder_name,
        "description": description,
        "priority": priority_metrics,
        "winner": winner["name"],
        "rationale": f"Best performance on {priority_metrics[0]} among eligible models.",
    }


def _pick_winner(models: list[dict], priority_metrics: list[str]) -> dict:
    """Pick the best model based on priority metrics (first metric wins ties)."""
    metric_map = {
        "precision": lambda m: m.get("quality", {}).get("precision", 0),
        "recall": lambda m: m.get("quality", {}).get("recall", 0),
        "hallucination_rate": lambda m: -m.get("quality", {}).get("hallucination_rate", 1),
        "json_compliance": lambda m: m.get("quality", {}).get("json_compliance", 0),
        "latency_p50": lambda m: -m.get("latency_gate", {}).get("p50_ms", 9999),
        "latency_p95": lambda m: -m.get("latency_gate", {}).get("p95_ms", 9999),
        "cost_per_query": lambda m: -m.get("cost", {}).get("per_query_cost_usd", 9999),
        "monthly_cost": lambda m: -m.get("cost", {}).get("monthly_cost_usd", 9999),
        "quality_ceiling": lambda m: m.get("quality", {}).get("precision", 0),
        "fine_tuning_potential": lambda m: m.get("quality", {}).get("recall", 0),
        "scaling_cost": lambda m: -m.get("cost", {}).get("projected_annual_usd", 9999),
    }

    primary = priority_metrics[0] if priority_metrics else "precision"
    key_fn = metric_map.get(primary, lambda m: 0)

    return max(models, key=key_fn)
