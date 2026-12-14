
import unittest
from unittest.mock import AsyncMock, patch

from mcp_hub.orchestration.budget_orchestrator import (
    execute_with_retry,
)


class TestExecuteWithRetry(unittest.IsolatedAsyncioTestCase):

    async def test_success_on_first_attempt(self):
        """Successful operation should not trigger retries."""

        operation = AsyncMock(return_value="Success")

        result = await execute_with_retry(
            operation,
            retry_allowed=True,
        )

        self.assertEqual(result, "Success")
        operation.assert_awaited_once()

    @patch(
        "mcp_hub.orchestration.budget_orchestrator.asyncio.sleep",
        new_callable=AsyncMock,
    )
    async def test_retry_then_success(self, mock_sleep):
        """Operation should retry after a transient failure."""

        operation = AsyncMock(
            side_effect=[
                TimeoutError("Temporary timeout"),
                "Success",
            ]
        )

        result = await execute_with_retry(
            operation,
            retry_allowed=True,
        )

        self.assertEqual(result, "Success")
        self.assertEqual(operation.await_count, 2)
        mock_sleep.assert_awaited_once_with(0.5)

    @patch(
        "mcp_hub.orchestration.budget_orchestrator.asyncio.sleep",
        new_callable=AsyncMock,
    )
    async def test_retries_exhausted(self, mock_sleep):
        """Operation should raise after exhausting retries."""

        operation = AsyncMock(
            side_effect=TimeoutError("Connection timed out")
        )

        with self.assertRaises(TimeoutError):
            await execute_with_retry(
                operation,
                retry_allowed=True,
            )

        # One initial attempt + two retries.
        self.assertEqual(operation.await_count, 3)
        self.assertEqual(mock_sleep.await_count, 2)

    @patch(
        "mcp_hub.orchestration.budget_orchestrator.asyncio.sleep",
        new_callable=AsyncMock,
    )
    async def test_retry_disabled(self, mock_sleep):
        """Operation should fail immediately when retries are disabled."""

        operation = AsyncMock(
            side_effect=TimeoutError("Connection timed out")
        )

        with self.assertRaises(TimeoutError):
            await execute_with_retry(
                operation,
                retry_allowed=False,
            )

        operation.assert_awaited_once()
        mock_sleep.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
