import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np

from src.voice.voice_controller import VoiceController
from src.email.gmail_sender import EmailDraft


class TestVoiceApproval(unittest.TestCase):

    def setUp(self):
        self.controller = VoiceController.__new__(
            VoiceController
        )

        self.controller.session_active = False
        self.controller.stop_event = threading.Event()
        self.controller.voice_enabled = False
        self.controller.speaker = Mock()

        self.controller.automatic_listen = Mock(
            return_value=np.ones(1600, dtype=np.float32)
        )

        self.controller.transcribe = Mock(
            side_effect=["Send the email.", "Stop conversation."]
        )

        self.draft = EmailDraft(
            recipient="recruiter@example.com",
            subject="Interview follow-up",
            body="Thank you for your time."
        )

    @patch("src.voice.voice_controller.generate_response")
    def test_email_review_callback_forwarded(self, mock_generate):
        review = Mock(return_value=self.draft)

        def generate(prompt, **kwargs):
            result = kwargs["review_email"](self.draft)
            self.assertEqual(result, self.draft)
            return "Review completed."

        mock_generate.side_effect = generate

        self.controller.run_conversation(
            review_email=review
        )

        review.assert_called_once_with(self.draft)

    @patch("src.voice.voice_controller.generate_response")
    def test_missing_review_callback_blocks_approval(
        self,
        mock_generate
    ):
        def generate(prompt, **kwargs):
            result = kwargs["review_email"](self.draft)
            self.assertIsNone(result)
            return "Approval unavailable."

        mock_generate.side_effect = generate

        self.controller.run_conversation()

    @patch("src.voice.voice_controller.generate_response")
    def test_stop_before_review_blocks_approval(
        self,
        mock_generate
    ):
        review = Mock(return_value=self.draft)

        def generate(prompt, **kwargs):
            self.controller.stop_event.set()

            result = kwargs["review_email"](self.draft)

            self.assertIsNone(result)
            return "Cancelled."

        mock_generate.side_effect = generate

        self.controller.run_conversation(
            review_email=review
        )

        review.assert_not_called()

    @patch("src.voice.voice_controller.generate_response")
    def test_stop_during_review_blocks_approval(
        self,
        mock_generate
    ):
        def review(draft):
            self.controller.stop_event.set()
            return draft

        def generate(prompt, **kwargs):
            result = kwargs["review_email"](self.draft)

            self.assertIsNone(result)
            return "Cancelled."

        mock_generate.side_effect = generate

        self.controller.run_conversation(
            review_email=review
        )

    @patch("src.voice.voice_controller.generate_response")
    def test_cancelled_review_returns_none(self, mock_generate):
        review = Mock(return_value=None)

        def generate(prompt, **kwargs):
            result = kwargs["review_email"](self.draft)

            self.assertIsNone(result)
            return "Cancelled."

        mock_generate.side_effect = generate

        self.controller.run_conversation(
            review_email=review
        )

        review.assert_called_once_with(self.draft)


if __name__ == "__main__":
    unittest.main(verbosity=2)