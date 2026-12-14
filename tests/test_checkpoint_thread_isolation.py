
import unittest
import uuid

from mcp_hub.agent import FinanceAgent


class TestCheckpointThreadIsolation(unittest.IsolatedAsyncioTestCase):

    async def test_threads_have_isolated_conversations(self):
        agent = FinanceAgent()

        thread_a = f"thread-A-{uuid.uuid4()}"
        thread_b = f"thread-B-{uuid.uuid4()}"

        marker_a = f"MARKER-A-{uuid.uuid4().hex[:8]}"
        marker_b = f"MARKER-B-{uuid.uuid4().hex[:8]}"

        try:
            await agent.initialize()

            # Thread A: Create its own conversation.
            print("\nWriting conversation A...")

            await agent.run(
                user_input=(
                    f"This is conversation A. "
                    f"Its unique marker is {marker_a}. "
                    "Acknowledge this message."
                ),
                thread_id=thread_a,
            )

            # Thread B: Create a separate conversation.
            print("\nWriting conversation B...")

            await agent.run(
                user_input=(
                    f"This is conversation B. "
                    f"Its unique marker is {marker_b}. "
                    "Acknowledge this message."
                ),
                thread_id=thread_b,
            )

            # Read both checkpoint states directly.
            print("\nReading checkpoint state A...")

            snapshot_a = await agent.graph.aget_state({
                "configurable": {"thread_id": thread_a}
            })

            print("\nReading checkpoint state B...")

            snapshot_b = await agent.graph.aget_state({
                "configurable": {"thread_id": thread_b}
            })

            messages_a = snapshot_a.values.get("messages", [])
            messages_b = snapshot_b.values.get("messages", [])

            # Extract message contents.
            content_a = [
                str(message.content)
                for message in messages_a
            ]

            content_b = [
                str(message.content)
                for message in messages_b
            ]

            print("\nConversation A:")
            for message in content_a:
                print(message)

            print("\nConversation B:")
            for message in content_b:
                print(message)

            # Verify each marker exists in its own thread.
            self.assertTrue(
                any(marker_a in message for message in content_a),
                "Thread A did not contain its own marker.",
            )

            self.assertTrue(
                any(marker_b in message for message in content_b),
                "Thread B did not contain its own marker.",
            )

            # Verify markers do not leak into the other thread.
            self.assertFalse(
                any(marker_b in message for message in content_a),
                "Thread B's marker leaked into Thread A.",
            )

            self.assertFalse(
                any(marker_a in message for message in content_b),
                "Thread A's marker leaked into Thread B.",
            )

            print("\nThread isolation verified successfully!")

        finally:
            await agent.shutdown()


if __name__ == "__main__":
    unittest.main()
