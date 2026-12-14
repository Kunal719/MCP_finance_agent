
import json
import asyncio

from fastmcp import FastMCP

from .budget_service import BudgetService
from .database import initialize_database


mcp = FastMCP("BudgetServer")

budget_service = BudgetService()

# ---------------------------
# MCP Tools
# ---------------------------
@mcp.tool()
async def create_budget(month: str, category: str, amount: float) -> dict:
    """Create a monthly budget for a specific expense category.

    Args:
        month: Budget month in YYYY-MM format.
        category: Expense category.
        amount: Budget amount in INR.
    """
    return await budget_service.create_budget(
        month, category, amount
    )


@mcp.tool()
async def get_budgets(month: str) -> list[dict]:
    """Retrieve all category budgets for a given month.

    Args:
        month: Budget month in YYYY-MM format.
    """
    return await budget_service.get_budgets(month)


@mcp.tool()
async def update_budget(
    budget_id: int,
    amount: float,
) -> dict:
    """Update the amount of an existing budget.

    Args:
        budget_id: ID of the budget to update.
        amount: New budget amount in INR.
    """
    return await budget_service.update_budget(
        budget_id, amount
    )


@mcp.tool()
async def delete_budget(budget_id: int) -> dict:
    """Delete an existing budget.

    Args:
        budget_id: ID of the budget to delete.
    """
    return await budget_service.delete_budget(budget_id)


@mcp.tool()
async def analyze_budgets(
    month: str,
    spending_by_category: dict[str, float],
) -> dict:
    """Analyze actual spending against monthly category budgets.

    Args:
        month: Month to analyze in YYYY-MM format.
        spending_by_category: Actual spending grouped by category,
            with amounts represented in INR.
    """
    return await budget_service.analyze_budgets(
        month, spending_by_category
    )


# ---------------------------
# MCP Resources
# ---------------------------

@mcp.resource(
    "budget://guidelines",
    mime_type="application/json",
)
def budget_guidelines() -> str:
    """Provide budget analysis thresholds and guidelines."""

    guidelines = {
        "currency": "INR",
        "warning_threshold": 80,
        "overspending_threshold": 100,
        "statuses": {
            "within_budget": "Spending is below 80% of budget.",
            "warning": "Spending has reached at least 80% of budget.",
            "overspent": "Spending has exceeded the budget.",
            "unbudgeted": "No budget exists for this category.",
        },
    }

    return json.dumps(guidelines, indent=2)


# ---------------------------
# MCP Prompts
# ---------------------------

@mcp.prompt()
def monthly_budget_review(month: str) -> str:
    """Generate instructions for reviewing a month's expenses and budgets."""

    return f"""
    Perform a monthly budget review for {month}.

    Review the expense and budget information provided to you.

    Your responsibilities:

    1. Compare actual spending against allocated budgets.
    2. Identify categories approaching their budget limits.
    3. Highlight categories where spending exceeds the budget.
    4. Identify spending in categories without an allocated budget.
    5. Summarize total budget, total spending and remaining amount.
    6. Suggest practical ways to control unnecessary spending.

    Use INR (₹) for all monetary values.

    Do not invent financial figures. Base your conclusions
    only on the information provided.
    """



if __name__ == "__main__":
    asyncio.run(initialize_database())
    mcp.run(transport="stdio")