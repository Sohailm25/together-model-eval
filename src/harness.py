# ABOUTME: Main evaluation runner for config-driven model comparison.
# ABOUTME: Loads configs, runs inference (or mock), applies gates, scores, and reports.

import argparse
import csv
import json
import sys
from pathlib import Path

import yaml

# Support running as `python src/harness.py` or `python -m src.harness`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.cost import annual_tco, cost_per_query, monthly_projection
from src.metrics import check_latency_gate, compute_aggregate_score, compute_latency_metrics
from src.quality import QualityScores, aggregate_quality, evaluate_quality
from src.report import generate_report, stakeholder_view


BASE_DIR = Path(__file__).resolve().parent.parent


def load_config():
    """Load all configuration files."""
    with open(BASE_DIR / "config" / "models.yaml") as f:
        models_cfg = yaml.safe_load(f)

    with open(BASE_DIR / "config" / "thresholds.yaml") as f:
        thresholds_cfg = yaml.safe_load(f)

    with open(BASE_DIR / "config" / "schema.json") as f:
        schema = json.load(f)

    return models_cfg, thresholds_cfg, schema


def load_test_cases():
    """Load test cases from CSV."""
    cases = []
    with open(BASE_DIR / "data" / "test_cases.csv", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["expected_clauses"] = row["expected_clauses"].split(";")
            cases.append(row)
    return cases


def load_mock_results():
    """Load pre-generated mock results."""
    with open(BASE_DIR / "results" / "sample_run.json") as f:
        return json.load(f)


def run_live_evaluation(models_cfg, thresholds_cfg, schema, test_cases):
    """Run live evaluation against Together AI API.

    Returns results in the same format as sample_run.json, with quality
    scores computed from model output against expected clauses.
    """
    from src.models import get_client, run_inference

    client = get_client()
    if client is None:
        print("ERROR: Together AI client unavailable.")
        print("  Set TOGETHER_API_KEY env var or use --mock mode.")
        sys.exit(1)

    # Load system prompt
    with open(BASE_DIR / "data" / "prompts" / "system_prompt.txt") as f:
        system_prompt = f.read()

    results = {"models": [], "thresholds": thresholds_cfg}

    for model in models_cfg["models"]:
        print(f"\nEvaluating: {model['name']} ({model['model_id']})")
        model_result = {
            "name": model["name"],
            "model_id": model["model_id"],
            "endpoint": model["endpoint"],
            "test_results": [],
        }

        for case in test_cases:
            print(f"  Test case {case['id']}: {case['contract_type']} ({case['risk_level']})...")
            user_prompt = case["description"]

            model_max_tokens = model.get("max_tokens", 1024)
            result = run_inference(
                client=client,
                model_id=model["model_id"],
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                schema=schema,
                max_tokens=model_max_tokens,
                temperature=0.1,
            )

            # Compute quality scores from live output
            quality = evaluate_quality(
                model_output=result.output,
                expected_clauses=case["expected_clauses"],
                contract_text=case["description"],
                schema=schema,
            )

            test_result = {
                "test_id": case["id"],
                "success": result.success,
                "output": result.output,
                "ttft_ms": result.ttft_ms,
                "total_ms": result.total_ms,
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "reasoning_tokens": result.reasoning_tokens,
                "reasoning_ttft_ms": result.reasoning_ttft_ms,
                "error": result.error,
                "precision": quality.precision,
                "recall": quality.recall,
                "hallucination_rate": quality.hallucination_rate,
                "json_compliance": quality.json_compliance,
                "clause_count": quality.clause_count,
                "hallucinated_count": quality.hallucinated_count,
            }

            status = "OK" if result.success else f"FAIL: {result.error}"
            reasoning_info = f" Think={result.reasoning_ttft_ms:.0f}ms/{result.reasoning_tokens}tok" if result.reasoning_tokens else ""
            print(f"    {status} | TTFT={result.ttft_ms:.0f}ms Total={result.total_ms:.0f}ms{reasoning_info} | "
                  f"P={quality.precision:.2f} R={quality.recall:.2f} JSON={quality.json_compliance}")

            model_result["test_results"].append(test_result)

        results["models"].append(model_result)

    return results


def evaluate(raw_results, models_cfg, thresholds_cfg, test_cases):
    """Apply latency gate, quality scoring, and cost projection.

    Takes raw results (from mock or live) and produces final evaluation.
    """
    latency_cfg = thresholds_cfg["latency"]
    cost_cfg = thresholds_cfg["cost"]
    vol = cost_cfg["volume_assumption"]

    evaluated_models = []

    for model_raw in raw_results["models"]:
        model_cfg = next(
            (m for m in models_cfg["models"] if m["name"] == model_raw["name"]),
            None,
        )
        if model_cfg is None:
            continue

        # Collect latencies — TTFT for streaming gate, total for reference
        ttft_latencies = [tr["ttft_ms"] for tr in model_raw["test_results"] if tr["success"]]
        total_latencies = [tr["total_ms"] for tr in model_raw["test_results"] if tr["success"]]
        ttft_metrics = compute_latency_metrics(ttft_latencies)
        total_metrics = compute_latency_metrics(total_latencies)

        # Gate on TTFT (streaming: "click-to-first-rendered-content")
        gate = check_latency_gate(
            ttft_metrics,
            p50_target_ms=latency_cfg["p50_target_ms"],
            p95_target_ms=latency_cfg["p95_target_ms"],
        )
        # Keep reference to latency_metrics for aggregate score
        latency_metrics = ttft_metrics

        # Quality scoring
        quality_scores_list = []
        for tr in model_raw["test_results"]:
            if not tr["success"]:
                continue
            case = next((c for c in test_cases if c["id"] == tr["test_id"]), None)
            if case is None:
                continue

            qs = QualityScores(
                precision=tr.get("precision", 0),
                recall=tr.get("recall", 0),
                hallucination_rate=tr.get("hallucination_rate", 0),
                json_compliance=tr.get("json_compliance", True),
                clause_count=tr.get("clause_count", 0),
                expected_count=len(case["expected_clauses"]),
                hallucinated_count=tr.get("hallucinated_count", 0),
            )
            quality_scores_list.append(qs)

        quality = aggregate_quality(quality_scores_list)

        # Cost projection
        pricing = model_cfg["pricing"]
        per_query = cost_per_query(
            input_tokens=vol["tokens_per_query_input"],
            output_tokens=vol["tokens_per_query_output"],
            input_price_per_million=pricing["input_per_million"],
            output_price_per_million=pricing["output_per_million"],
        )
        monthly = monthly_projection(
            per_query_cost=per_query,
            lawyers=vol["lawyers"],
            queries_per_lawyer_per_day=vol["queries_per_lawyer_per_day"],
            working_days_per_month=vol["working_days_per_month"],
        )
        annual = annual_tco(monthly["monthly_cost_usd"])

        # Aggregate score (only meaningful if passed gate)
        agg_score = None
        if gate["passes_gate"]:
            agg_score = compute_aggregate_score(
                quality_scores=quality,
                cost_per_query=per_query,
                latency_p50=latency_metrics.p50_ms,
            )

        evaluated_models.append({
            "name": model_raw["name"],
            "model_id": model_raw.get("model_id", model_cfg["model_id"]),
            "endpoint": model_raw.get("endpoint", model_cfg["endpoint"]),
            "latency_gate": gate,
            "total_latency": {
                "p50_ms": total_metrics.p50_ms,
                "p95_ms": total_metrics.p95_ms,
            },
            "quality": quality,
            "cost": {**monthly, **annual},
            "aggregate_score": agg_score,
        })

    # Generate stakeholder views
    sv_configs = thresholds_cfg.get("stakeholder_views", [])
    sv_results = []
    for sv in sv_configs:
        sv_results.append(stakeholder_view(
            model_results=evaluated_models,
            stakeholder_name=sv["name"],
            priority_metrics=sv["priority"],
            description=sv["description"],
        ))

    # Pick recommendation (highest aggregate score among gate-passers)
    passers = [m for m in evaluated_models if m["latency_gate"]["passes_gate"]]
    if passers:
        best = max(passers, key=lambda m: m.get("aggregate_score", 0))
        recommendation = {
            "model": best["name"],
            "endpoint": best["endpoint"],
            "rationale": (
                f"Passes latency gate (P95={best['latency_gate']['p95_ms']}ms < "
                f"{best['latency_gate']['p95_target_ms']}ms) with highest aggregate "
                f"score ({best['aggregate_score']}). "
                f"Monthly cost ${best['cost']['monthly_cost_usd']:,.2f} is within budget."
            ),
            "configuration": {
                "json_constrained_decoding": True,
                "prefix_caching": True,
                "streaming": True,
                "temperature": 0.1,
            },
            "next_steps": [
                "Run 50-case pilot with real contract documents",
                "Measure prefix cache hit rate on production prompt",
                "Set up latency monitoring dashboard (P50, P95, P99)",
                "Establish feedback pipeline for LoRA fine-tuning data collection",
            ],
        }
    else:
        recommendation = {
            "model": None,
            "rationale": "No models passed the latency gate. Consider dedicated endpoints.",
        }

    return {
        "models": evaluated_models,
        "stakeholder_views": sv_results,
        "recommendation": recommendation,
    }


def main():
    parser = argparse.ArgumentParser(description="Model Evaluation Harness")
    parser.add_argument("--mock", action="store_true", help="Use pre-generated mock results")
    parser.add_argument("--report", action="store_true", help="Output markdown report")
    parser.add_argument("--output", type=str, help="Write results JSON to file")
    args = parser.parse_args()

    print("=" * 60)
    print("  Model Evaluation Harness: Legal Tech Copilot")
    print("=" * 60)

    # Load configs
    models_cfg, thresholds_cfg, schema = load_config()
    test_cases = load_test_cases()

    print(f"\nModels: {len(models_cfg['models'])}")
    print(f"Test cases: {len(test_cases)}")
    print(f"Latency gate: P95 < {thresholds_cfg['latency']['p95_target_ms']}ms")
    print(f"Mode: {'MOCK' if args.mock else 'LIVE'}")

    # Get raw results
    if args.mock:
        print("\nLoading mock results from results/sample_run.json...")
        raw_results = load_mock_results()
    else:
        print("\nRunning live evaluation against Together AI...")
        raw_results = run_live_evaluation(models_cfg, thresholds_cfg, schema, test_cases)

    # Evaluate
    print("\nApplying latency gate and scoring...")
    results = evaluate(raw_results, models_cfg, thresholds_cfg, test_cases)

    # Display results
    print("\n" + "-" * 60)
    print("RESULTS")
    print("-" * 60)

    for m in results["models"]:
        gate = m["latency_gate"]
        total_lat = m.get("total_latency", {})
        status = "PASS" if gate["passes_gate"] else "ELIMINATED"
        print(f"\n  {m['name']}: {status}")
        print(f"    TTFT: P50={gate['p50_ms']}ms  P95={gate['p95_ms']}ms  (gate: <{gate['p95_target_ms']}ms)")
        if total_lat:
            print(f"    Total: P50={total_lat['p50_ms']}ms  P95={total_lat['p95_ms']}ms")

        if gate["passes_gate"]:
            q = m["quality"]
            print(f"    Precision={q['precision']}  Recall={q['recall']}  "
                  f"Halluc={q['hallucination_rate']}  JSON={q['json_compliance']}")
            print(f"    Cost: ${m['cost']['per_query_cost_usd']}/query  "
                  f"${m['cost']['monthly_cost_usd']:,.2f}/month")
            print(f"    Aggregate Score: {m['aggregate_score']}")

    rec = results["recommendation"]
    print(f"\n  RECOMMENDATION: {rec.get('model', 'None')}")
    print(f"  {rec.get('rationale', '')}")

    # Report
    if args.report:
        report = generate_report(results)
        print("\n" + "=" * 60)
        print(report)

    # Save output
    if args.output:
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults saved to {output_path}")

    return results


if __name__ == "__main__":
    main()
