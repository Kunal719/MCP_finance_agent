
import unittest

from mcp_hub.agent import FinanceAgent


class TestLiveFinanceAgent(unittest.IsolatedAsyncioTestCase):

    async def test_create_monthly_budget(self):

        agent = FinanceAgent()

        try:
            await agent.initialize()

            response = await agent.run(
                user_input="What are my budgets for December 2026?",
                thread_id="test-finance-session-001"
            )

            print("\nAgent response:")
            print(response)

            self.assertIsInstance(response, str)
            self.assertTrue(response.strip())

        finally:
            await agent.shutdown()


if __name__ == "__main__":
    unittest.main()