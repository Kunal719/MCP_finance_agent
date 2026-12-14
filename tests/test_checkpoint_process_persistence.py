
import asyncio
import json
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

from mcp_hub.agent import FinanceAgent


async def run_agent(mode: str, thread_id: str, test_code: str):
    agent = FinanceAgent()

    try:
        await agent.initialize()

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        if mode == "write":
            response = await agent.run(
                user_input=(
                    f"This is a checkpoint persistence test. "
                    f"Please acknowledge this marker: {test_code}. "
                    "Reply with READY."
                ),
                thread_id=thread_id,
            )

            return {"response": response}

        elif mode == "read":
            # Read the persisted graph state directly.
            snapshot = await agent.graph.aget_state(config)

            messages = [
                {
                    "type": getattr(message, "type", "unknown"),
                    "content": message.content,
                }
                for message in snapshot.values.get("messages", [])
            ]

            return {"messages": messages}

        else:
            raise ValueError(f"Unknown mode: {mode}")

    finally:
        await agent.shutdown()


def worker(mode: str, thread_id: str, test_code: str):
    result = asyncio.run(
        run_agent(mode, thread_id, test_code)
    )

    print(
        "RESULT_JSON:" + json.dumps(result),
        flush=True,
    )


class TestCheckpointProcessPersistence(unittest.TestCase):

    def run_worker(self, mode: str, thread_id: str, test_code: str):
        test_file = str(Path(__file__).resolve())

        result = subprocess.run(
            [
                sys.executable,
                test_file,
                "--worker",
                mode,
                thread_id,
                test_code,
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )

        if result.returncode != 0:
            self.fail(
                f"{mode} process failed.\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            )

        result_lines = [
            line
            for line in result.stdout.splitlines()
            if line.startswith("RESULT_JSON:")
        ]

        self.assertTrue(
            result_lines,
            f"No result returned by {mode} process.\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}",
        )

        return json.loads(
            result_lines[-1].removeprefix("RESULT_JSON:")
        )

    def test_checkpoint_survives_process_restart(self):
        thread_id = f"process-persistence-{uuid.uuid4()}"
        test_code = f"MCP-{uuid.uuid4().hex[:8].upper()}"

        print(f"\nTest thread ID: {thread_id}")
        print(f"Expected test code: {test_code}")

        # Process 1: Run the graph and persist its state.
        print("\nStarting first independent process...")

        first_result = self.run_worker(
            "write",
            thread_id,
            test_code,
        )

        print("First process response:", first_result["response"])

        # Process 1 has now exited completely.

        # Process 2: Restore the state directly from PostgreSQL.
        print("\nStarting second independent process...")

        second_result = self.run_worker(
            "read",
            thread_id,
            test_code,
        )

        messages = second_result["messages"]

        print("\nRestored messages:")
        for message in messages:
            print(f"{message['type']}: {message['content']}")

        # Verify that the original user message was restored.
        recovered = any(
            test_code in str(message["content"])
            for message in messages
        )

        self.assertTrue(
            recovered,
            f"Checkpoint did not restore the original marker: {test_code}",
        )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        _, _, mode, thread_id, test_code = sys.argv
        worker(mode, thread_id, test_code)
    else:
        unittest.main()
