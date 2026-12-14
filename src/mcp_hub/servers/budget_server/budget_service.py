
from datetime import datetime
from decimal import Decimal, InvalidOperation

import aiosqlite

from .database import get_connection


def _validate_month(month: str) -> None:
    """Validate month in YYYY-MM format."""

    try:
        datetime.strptime(month, "%Y-%m")
        if len(month) != 7:
            raise ValueError
    except ValueError:
        raise ValueError("Month must be in YYYY-MM format.")


def _validate_category(category: str) -> str:
    """Validate and normalize a category."""

    if not category or not category.strip():
        raise ValueError("Category cannot be empty.")

    return category.strip()


def _to_paise(amount, allow_zero: bool = False) -> int:
    """Convert rupees to integer paise without precision loss."""

    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Amount must be a valid number.")

    if not value.is_finite():
        raise ValueError("Amount must be finite.")

    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError("Amount must be positive.")

    paise = value * 100

    if paise != paise.to_integral_value():
        raise ValueError("Amount cannot have more than two decimal places.")

    return int(paise)


def _to_rupees(paise: int) -> float:
    """Convert paise to rupees for API responses."""

    return paise / 100


class BudgetService:
    """Business logic for managing monthly budgets."""

    async def create_budget(self, month: str, category: str, amount: float) -> dict:
        _validate_month(month)
        category = _validate_category(category)
        amount_paise = _to_paise(amount)

        db = await get_connection()

        try:
            cursor = await db.execute(
                """
                INSERT INTO budgets (month, category, amount_paise)
                VALUES (?, ?, ?)
                """,
                (month, category, amount_paise),
            )

            await db.commit()

            return {
                "id": cursor.lastrowid,
                "month": month,
                "category": category,
                "amount": _to_rupees(amount_paise),
                "currency": "INR",
            }

        except aiosqlite.IntegrityError:
            raise ValueError(
                f"A budget already exists for {category} in {month}."
            )
        finally:
            await db.close()

    async def get_budgets(self, month: str) -> list[dict]:
        _validate_month(month)

        db = await get_connection()

        try:
            cursor = await db.execute(
                """
                SELECT id, month, category, amount_paise,
                       created_at, updated_at
                FROM budgets
                WHERE month = ?
                ORDER BY category
                """,
                (month,),
            )

            rows = await cursor.fetchall()

            return [
                {
                    "id": row["id"],
                    "month": row["month"],
                    "category": row["category"],
                    "amount": _to_rupees(row["amount_paise"]),
                    "currency": "INR",
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
                for row in rows
            ]
        finally:
            await db.close()

    async def update_budget(
        self, budget_id: int, amount: float
    ) -> dict:
        if budget_id <= 0:
            raise ValueError("Budget ID must be positive.")

        amount_paise = _to_paise(amount)

        db = await get_connection()

        try:
            cursor = await db.execute(
                """
                UPDATE budgets
                SET amount_paise = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (amount_paise, budget_id),
            )

            await db.commit()

            if cursor.rowcount == 0:
                raise ValueError(f"Budget {budget_id} not found.")

            return {
                "status": "success",
                "id": budget_id,
                "updated_amount": _to_rupees(amount_paise),
                "currency": "INR",
            }
        finally:
            await db.close()

    async def delete_budget(self, budget_id: int) -> dict:
        if budget_id <= 0:
            raise ValueError("Budget ID must be positive.")

        db = await get_connection()

        try:
            cursor = await db.execute(
                "DELETE FROM budgets WHERE id = ?",
                (budget_id,),
            )

            await db.commit()

            if cursor.rowcount == 0:
                raise ValueError(f"Budget {budget_id} not found.")

            return {
                "status": "success",
                "message": f"Budget {budget_id} deleted.",
            }
        finally:
            await db.close()

    async def analyze_budgets(self, month: str, spending_by_category: dict[str, float]) -> dict:
        _validate_month(month)

        budgets = await self.get_budgets(month)

        budget_map = {
            item["category"]: item["amount"]
            for item in budgets
        }

        spending_map = {}

        for category, amount in spending_by_category.items():
            category = _validate_category(category)
            spending_map[category] = _to_paise(
                amount, allow_zero=True
            )

        budget_paise_map = {
            category: _to_paise(amount)
            for category, amount in budget_map.items()
        }

        all_categories = sorted(
            set(budget_paise_map) | set(spending_map)
        )

        results = []

        for category in all_categories:
            budget = budget_paise_map.get(category, 0)
            spent = spending_map.get(category, 0)
            remaining = budget - spent

            if budget == 0:
                status = "unbudgeted"
                utilization = None
            else:
                utilization = round(spent / budget * 100, 2)

                if spent > budget:
                    status = "overspent"
                elif utilization >= 80:
                    status = "warning"
                else:
                    status = "within_budget"

            results.append({
                "category": category,
                "budget": _to_rupees(budget),
                "spent": _to_rupees(spent),
                "remaining": _to_rupees(remaining),
                "utilization_percent": utilization,
                "status": status,
                "currency": "INR",
            })

        total_budget = sum(budget_paise_map.values())
        total_spent = sum(spending_map.values())

        return {
            "month": month,
            "total_budget": _to_rupees(total_budget),
            "total_spent": _to_rupees(total_spent),
            "remaining": _to_rupees(total_budget - total_spent),
            "categories": results,
            "currency": "INR",
        }