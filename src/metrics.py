# ABOUTME: Latency metric calculations and aggregate scoring.
# ABOUTME: Computes p50, p95, and stakeholder-weighted model scores.

import statistics
from dataclasses import dataclass


@dataclass
class LatencyMetrics:
    """Latency statistics for a model across all test cases."""
    p50_ms: float
    p95_ms: float
    mean_ms: float
    std_ms: float
    min_ms: float
    max_ms: float
    sample_count: int


def compute_latency_metrics(latencies_ms: list[float]) -> LatencyMetrics:
    """Compute latency percentiles from a list of measurements.

    Args:
        latencies_ms: List of total latency values in milliseconds.

    Returns:
        LatencyMetrics with p50, p95, mean, std, min, max.
    """
    if not latencies_ms:
        return LatencyMetrics(0, 0, 0, 0, 0, 0, 0)

    sorted_vals = sorted(latencies_ms)
    n = len(sorted_vals)

    p50 = sorted_vals[int(n * 0.50)] if n > 1 else sorted_vals[0]
    p95 = sorted_vals[int(n * 0.95)] if n > 1 else sorted_vals[0]

    return LatencyMetrics(
        p50_ms=round(p50, 1),
        p95_ms=round(p95, 1),
        mean_ms=round(statistics.mean(sorted_vals), 1),
        std_ms=round(statistics.stdev(sorted_vals), 1) if n > 1 else 0.0,
        min_ms=round(min(sorted_vals), 1),
        max_ms=round(max(sorted_vals), 1),
        sample_count=n,
    )


def check_latency_gate(
    metrics: LatencyMetrics,
    p50_target_ms: float,
    p95_target_ms: float,
) -> dict:
    """Check if a model passes the latency hard gate.

    Returns:
        Dict with pass/fail status and details.
    """
    p50_pass = metrics.p50_ms <= p50_target_ms
    p95_pass = metrics.p95_ms <= p95_target_ms

    return {
        "passes_gate": p50_pass and p95_pass,
        "p50_pass": p50_pass,
        "p95_pass": p95_pass,
        "p50_ms": metrics.p50_ms,
        "p95_ms": metrics.p95_ms,
        "p50_target_ms": p50_target_ms,
        "p95_target_ms": p95_target_ms,
        "p50_headroom_ms": round(p50_target_ms - metrics.p50_ms, 1),
        "p95_headroom_ms": round(p95_target_ms - metrics.p95_ms, 1),
    }


def compute_aggregate_score(
    quality_scores: dict,
    cost_per_query: float,
    latency_p50: float,
    weights: dict | None = None,
) -> float:
    """Compute a weighted aggregate score for model comparison.

    Default weights reflect a balanced FDE engagement. Override per stakeholder.

    Args:
        quality_scores: Dict with precision, recall, hallucination_rate, json_compliance.
        cost_per_query: Cost in USD per query.
        latency_p50: Median latency in ms.
        weights: Optional weight overrides.

    Returns:
        Score between 0 and 100.
    """
    if weights is None:
        weights = {
            "precision": 0.25,
            "recall": 0.20,
            "hallucination": 0.20,
            "json_compliance": 0.10,
            "cost": 0.10,
            "latency": 0.15,
        }

    # Normalize each metric to 0-1 scale
    precision_score = quality_scores.get("precision", 0)
    recall_score = quality_scores.get("recall", 0)
    # Hallucination: lower is better. 0% = 1.0, 5% = 0.0
    hallucination_score = max(0, 1.0 - quality_scores.get("hallucination_rate", 0) / 0.05)
    json_score = quality_scores.get("json_compliance", 0)
    # Cost: lower is better. $0 = 1.0, $0.01 = 0.0
    cost_score = max(0, 1.0 - cost_per_query / 0.01)
    # Latency: lower is better. 0ms = 1.0, 1500ms = 0.0
    latency_score = max(0, 1.0 - latency_p50 / 1500)

    total = (
        weights["precision"] * precision_score
        + weights["recall"] * recall_score
        + weights["hallucination"] * hallucination_score
        + weights["json_compliance"] * json_score
        + weights["cost"] * cost_score
        + weights["latency"] * latency_score
    )

    return round(total * 100, 1)
