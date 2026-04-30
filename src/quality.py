# ABOUTME: Quality evaluation for contract clause extraction.
# ABOUTME: Measures precision, recall, hallucination rate, and JSON compliance.

import json
from dataclasses import dataclass


@dataclass
class QualityScores:
    """Quality metrics for a single model inference result."""
    precision: float        # What % of extracted clauses are actually present
    recall: float           # What % of expected clauses were found
    hallucination_rate: float  # % of extracted clauses not in source
    json_compliance: bool   # Does output match schema structure
    clause_count: int       # Number of clauses extracted
    expected_count: int     # Number of expected clauses
    hallucinated_count: int # Number of hallucinated clauses


def evaluate_quality(
    model_output: str,
    expected_clauses: list[str],
    contract_text: str,
    schema: dict | None = None,
) -> QualityScores:
    """Evaluate the quality of a model's clause extraction output.

    Args:
        model_output: Raw model output string (should be JSON).
        expected_clauses: List of expected clause_type values.
        contract_text: Original contract text for hallucination check.
        schema: JSON schema for compliance check.

    Returns:
        QualityScores with precision, recall, hallucination rate.
    """
    # Parse output
    parsed = _parse_output(model_output)
    if parsed is None:
        return QualityScores(
            precision=0.0, recall=0.0, hallucination_rate=1.0,
            json_compliance=False, clause_count=0,
            expected_count=len(expected_clauses), hallucinated_count=0,
        )

    # Check JSON compliance
    json_ok = _check_json_compliance(parsed, schema)

    # Extract clause types from output
    extracted = _extract_clause_types(parsed)

    # Precision: of extracted clauses, how many were expected
    true_positives = [c for c in extracted if c in expected_clauses]
    precision = len(true_positives) / len(extracted) if extracted else 0.0

    # Recall: of expected clauses, how many were extracted
    recall = len(true_positives) / len(expected_clauses) if expected_clauses else 0.0

    # Hallucination: clauses that appear in output but not in expected set
    # A stricter check would verify against the contract text, but for eval
    # we treat unexpected clause types as potential hallucinations
    hallucinated = [c for c in extracted if c not in expected_clauses]
    hallucination_rate = len(hallucinated) / len(extracted) if extracted else 0.0

    return QualityScores(
        precision=round(precision, 4),
        recall=round(recall, 4),
        hallucination_rate=round(hallucination_rate, 4),
        json_compliance=json_ok,
        clause_count=len(extracted),
        expected_count=len(expected_clauses),
        hallucinated_count=len(hallucinated),
    )


def aggregate_quality(scores: list[QualityScores]) -> dict:
    """Aggregate quality scores across multiple test cases.

    Returns:
        Dict with mean precision, recall, hallucination rate, JSON compliance rate.
    """
    if not scores:
        return {"precision": 0, "recall": 0, "hallucination_rate": 0, "json_compliance": 0}

    n = len(scores)
    return {
        "precision": round(sum(s.precision for s in scores) / n, 4),
        "recall": round(sum(s.recall for s in scores) / n, 4),
        "hallucination_rate": round(sum(s.hallucination_rate for s in scores) / n, 4),
        "json_compliance": round(sum(1 for s in scores if s.json_compliance) / n, 4),
    }


def _parse_output(output: str) -> dict | None:
    """Try to parse model output as JSON."""
    try:
        return json.loads(output.strip())
    except (json.JSONDecodeError, ValueError):
        # Try to extract JSON from markdown code blocks
        if "```" in output:
            start = output.find("{")
            end = output.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(output[start:end])
                except (json.JSONDecodeError, ValueError):
                    pass
        return None


def _check_json_compliance(parsed: dict, schema: dict | None) -> bool:
    """Check if parsed output has the required schema fields."""
    required_keys = {"clauses", "summary", "risk_level"}
    if not required_keys.issubset(parsed.keys()):
        return False

    if not isinstance(parsed.get("clauses"), list):
        return False

    if parsed.get("risk_level") not in ("high", "medium", "low"):
        return False

    # Check clause structure
    for clause in parsed["clauses"]:
        if not isinstance(clause, dict):
            return False
        clause_required = {"clause_type", "text", "risk_category", "confidence"}
        if not clause_required.issubset(clause.keys()):
            return False

    return True


def _extract_clause_types(parsed: dict) -> list[str]:
    """Extract clause_type values from parsed output."""
    clauses = parsed.get("clauses", [])
    return [c.get("clause_type", "") for c in clauses if isinstance(c, dict)]
