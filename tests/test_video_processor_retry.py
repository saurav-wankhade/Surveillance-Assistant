import unittest
from unittest.mock import patch

from google.genai.errors import ServerError

from src.video_processor import generate_content_with_retry


class FlakyModels:
    def __init__(self):
        self.calls = 0

    def generate_content(self, **request):
        self.calls += 1
        if self.calls < 3:
            raise ServerError(
                503,
                {"error": {"message": "temporarily unavailable"}},
            )
        return "analysis result"


class VideoProcessorRetryTests(unittest.TestCase):
    def test_retries_temporary_gemini_overload(self):
        models = FlakyModels()
        client = type("Client", (), {"models": models})()

        with patch("src.video_processor.time.sleep") as sleep:
            result = generate_content_with_retry(client, model="test")

        self.assertEqual(result, "analysis result")
        self.assertEqual(models.calls, 3)
        self.assertEqual(
            [call.args[0] for call in sleep.call_args_list],
            [5, 10],
        )

    def test_does_not_retry_other_server_errors(self):
        class UnavailableModels:
            calls = 0

            def generate_content(self, **request):
                self.calls += 1
                raise ServerError(
                    500,
                    {"error": {"message": "internal error"}},
                )

        models = UnavailableModels()
        client = type("Client", (), {"models": models})()

        with patch("src.video_processor.time.sleep") as sleep:
            with self.assertRaises(ServerError):
                generate_content_with_retry(client, model="test")

        self.assertEqual(models.calls, 1)
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
