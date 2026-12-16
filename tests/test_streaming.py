import unittest
from unittest.mock import patch

from src.streaming_api.services.llm_service import streaming_llm_service


class StreamingTests(unittest.IsolatedAsyncioTestCase):
    async def test_response_is_sent_as_complete_sse_data_events(self):
        with patch("src.streaming_api.services.llm_service.asyncio.sleep"):
            events = [event async for event in streaming_llm_service("completed")]

        self.assertTrue(all(event.startswith("data: ") and event.endswith("\n\n") for event in events))
        self.assertIn("data: completed\n\n", events)
        self.assertEqual(events[-1], "data: End of streaming response.\n\n")


if __name__ == "__main__":
    unittest.main()
