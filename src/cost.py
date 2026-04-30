# ABOUTME: Cost calculator for model evaluation.
# ABOUTME: Projects per-query, monthly, and annual costs from pricing and volume assumptions.


def cost_per_query(
    input_tokens: int,
    output_tokens: int,
    input_price_per_million: float,
    output_price_per_million: float,
) -> float:
    """Calculate cost for a single query.

    Args:
        input_tokens: Number of input tokens.
        output_tokens: Number of output tokens.
        input_price_per_million: Price per million input tokens (USD).
        output_price_per_million: Price per million output tokens (USD).

    Returns:
        Cost in USD.
    """
    input_cost = (input_tokens / 1_000_000) * input_price_per_million
    output_cost = (output_tokens / 1_000_000) * output_price_per_million
    return round(input_cost + output_cost, 6)


def monthly_projection(
    per_query_cost: float,
    lawyers: int,
    queries_per_lawyer_per_day: int,
    working_days_per_month: int,
) -> dict:
    """Project monthly costs from volume assumptions.

    Returns:
        Dict with daily queries, monthly queries, daily cost, monthly cost.
    """
    daily_queries = lawyers * queries_per_lawyer_per_day
    monthly_queries = daily_queries * working_days_per_month
    daily_cost = daily_queries * per_query_cost
    monthly_cost = monthly_queries * per_query_cost

    return {
        "daily_queries": daily_queries,
        "monthly_queries": monthly_queries,
        "per_query_cost_usd": round(per_query_cost, 6),
        "daily_cost_usd": round(daily_cost, 2),
        "monthly_cost_usd": round(monthly_cost, 2),
    }


def annual_tco(
    monthly_cost: float,
    growth_rate: float = 0.10,
    months: int = 12,
) -> dict:
    """Calculate annual total cost of ownership with growth.

    Assumes monthly growth rate applied linearly (not compounding)
    to represent gradual adoption increase.

    Args:
        monthly_cost: Baseline monthly cost.
        growth_rate: Expected annual growth in query volume (e.g. 0.10 = 10%).
        months: Number of months to project.

    Returns:
        Dict with year 1 cost, year 1 cost with growth, monthly breakdown.
    """
    monthly_growth = growth_rate / months
    monthly_costs = []

    for month in range(months):
        scale = 1.0 + (monthly_growth * month)
        monthly_costs.append(round(monthly_cost * scale, 2))

    return {
        "baseline_annual_usd": round(monthly_cost * months, 2),
        "projected_annual_usd": round(sum(monthly_costs), 2),
        "growth_rate": growth_rate,
        "month_1_usd": monthly_costs[0],
        "month_12_usd": monthly_costs[-1],
    }
