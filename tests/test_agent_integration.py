
import unittest

from mcp_hub.agent import FinanceAgent


class TestFinanceAgentIntegration(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.agent = FinanceAgent()
        await self.agent.initialize()

    async def asyncTearDown(self):
        await self.agent.shutdown()

    async def test_agent_can_answer_user(self):
        response = await self.agent.run(
            "What expense and budget management tools are available?"
        )

        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)

    async def test_agent_can_retrieve_budgets(self):
        response = await self.agent.run(
            "Retrieve my budgets for November 2026."
        )

        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)


if __name__ == "__main__":
    unittest.main()
