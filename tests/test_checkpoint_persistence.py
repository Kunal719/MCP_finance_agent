
import unittest

from mcp_hub.agent import FinanceAgent
import asyncio


class TestCheckpointPersistence(unittest.IsolatedAsyncioTestCase):

    async def test_conversation_persistence(self):

        agent = FinanceAgent()
        thread_id = "checkpoint-persistence-test-002"

        try:
            await agent.initialize()

            # First interaction
            response1 = await agent.run(
                user_input=(
                    "Remember this test code: MCP-7320. "
                    "Reply with confirmation."
                ),
                thread_id=thread_id
            )

            print("\nFirst response:", response1)

            # Second interaction using the same thread
            response2 = await agent.run(
                user_input="What was the test code I asked you to remember?",
                thread_id=thread_id
            )

            print("\nSecond response:", response2)

            self.assertIn("MCP-7320", response2)

        finally:
            await agent.shutdown()
            
            # # Inspect remaining asyncio tasks
            # current_task = asyncio.current_task()

            # pending_tasks = [
            #     task for task in asyncio.all_tasks()
            #     if task is not current_task and not task.done()
            # ]

            # print(f"\nRemaining asyncio tasks: {len(pending_tasks)}")

            # for task in pending_tasks:
            #     print(f"\nTask name: {task.get_name()}")
            #     print(f"Task coroutine: {task.get_coro()}")
            #     task.print_stack()


if __name__ == "__main__":
    unittest.main()