import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from src.email.commands import handle_email_command
from src.email.conversation import (
    EmailConversation,
    email_conversation
)
from src.email.gmail_sender import EmailDraft
from src.email.gmail_auth import EXPECTED_EMAIL
from src.email.email_reply import (
    select_reply_message,
    ClarificationRequired
)


def make_draft():
    return EmailDraft(
        recipient="recruiter@example.com",
        subject="Re: Interview invitation",
        body="Thank you for rescheduling the interview.",
        thread_id="abc123",
        in_reply_to="<original@example.com>",
        references="<original@example.com>"
    )


class TestEmailConversation(unittest.TestCase):

    def setUp(self):
        self.context = EmailConversation()

    def test_initial_state(self):
        self.assertEqual(self.context.thread_ids, [])
        self.assertIsNone(self.context.pending_draft)

    def test_remember_unique_threads(self):
        self.context.remember_threads([
            {"status": "success", "thread_id": "abc123"},
            {"status": "success", "thread_id": "abc123"},
            {"status": "success", "thread_id": "def456"}
        ])

        self.assertEqual(
            self.context.thread_ids,
            ["abc123", "def456"]
        )

    def test_restricted_threads_excluded(self):
        self.context.remember_threads([
            {"status": "security_warning", "thread_id": "abc123"},
            {"status": "error", "thread_id": "def456"},
            {"status": "success", "thread_id": "abc789"}
        ])

        self.assertEqual(self.context.thread_ids, ["abc789"])

    def test_clear_context(self):
        self.context.thread_ids = ["abc123"]
        self.context.pending_draft = make_draft()

        self.context.clear()

        self.assertEqual(self.context.thread_ids, [])
        self.assertIsNone(self.context.pending_draft)

    def test_new_search_clears_previous_draft(self):
        self.context.pending_draft = make_draft()

        self.context.remember_threads([
            {"status": "success", "thread_id": "def456"}
        ])

        self.assertIsNone(self.context.pending_draft)

    def test_missing_thread_rejected(self):
        with self.assertRaises(ValueError):
            self.context.get_thread()

    def test_multiple_threads_rejected(self):
        self.context.thread_ids = ["abc123", "def456"]

        with self.assertRaises(ValueError):
            self.context.get_thread()

    @patch("src.email.conversation.GmailReader")
    def test_selected_thread_retrieved(self, mock_reader):
        self.context.thread_ids = ["abc123"]

        thread = [{"thread_id": "abc123"}]

        mock_reader.return_value.get_thread.return_value = thread

        self.assertEqual(self.context.get_thread(), thread)

        mock_reader.return_value.get_thread.assert_called_once_with(
            "abc123"
        )

    @patch("src.email.conversation.prepare_reply")
    @patch("src.email.conversation.GmailReader")
    def test_create_draft(self, mock_reader, mock_prepare):
        self.context.thread_ids = ["abc123"]

        thread = [{"thread_id": "abc123"}]
        draft = make_draft()

        mock_reader.return_value.get_thread.return_value = thread
        mock_prepare.return_value = draft

        result = self.context.create_draft(
            "Thank the recruiter",
            allow_follow_up=True
        )

        self.assertEqual(result, draft)
        self.assertEqual(self.context.pending_draft, draft)

        mock_prepare.assert_called_once_with(
            thread,
            "Thank the recruiter",
            allow_follow_up=True
        )

    def test_revision_preserves_protected_fields(self):
        original = make_draft()
        self.context.pending_draft = original

        revised = self.context.update_body("Thank you.")

        self.assertEqual(
            revised,
            replace(original, body="Thank you.")
        )

    def test_invalid_revision_preserves_draft(self):
        original = make_draft()
        self.context.pending_draft = original

        with self.assertRaises(ValueError):
            self.context.update_body("")

        self.assertEqual(self.context.pending_draft, original)

    def test_discard_draft(self):
        self.context.pending_draft = make_draft()

        self.context.discard_draft()

        self.assertIsNone(self.context.pending_draft)

    def test_review_consumes_pending_draft(self):
        self.context.pending_draft = make_draft()

        workflow = self.context.begin_send_review()

        self.assertEqual(workflow.state, "pending")
        self.assertIsNone(self.context.pending_draft)

        with self.assertRaises(ValueError):
            self.context.begin_send_review()


class TestEmailCommands(unittest.TestCase):

    def setUp(self):
        email_conversation.clear()

    def tearDown(self):
        email_conversation.clear()

    def test_send_command_variations(self):
        commands = [
            "Send an email.",
            "Send the email.",
            "Send it.",
            "Send my draft.",
            "Could you please send the email?"
        ]

        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(
                    handle_email_command(command),
                    "There is no pending email draft."
                )

    @patch("src.email.commands.revise_email_body")
    def test_general_commands_with_pending_draft(self, mock_revise):
        email_conversation.pending_draft = make_draft()

        commands = [
            "Add 25 and 16.",
            "Calculate 25 times 16.",
            "Remove a file.",
            "Change the application settings.",
            "Open Calculator.",
            "What is machine learning?"
        ]

        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(handle_email_command(command))

        mock_revise.assert_not_called()

    @patch("src.email.commands.revise_email_body")
    def test_revision_command(self, mock_revise):
        email_conversation.pending_draft = make_draft()
        mock_revise.return_value = "Thank you."

        result = handle_email_command("Make it shorter.")

        self.assertIn("revised", result)
        self.assertEqual(
            email_conversation.pending_draft.body,
            "Thank you."
        )

    @patch("src.email.commands.revise_email_body")
    def test_explicit_revision_variations(self, mock_revise):
        email_conversation.pending_draft = make_draft()
        mock_revise.return_value = "Revised email."

        commands = [
            "Remove the last paragraph.",
            "Add a sentence thanking the recruiter.",
            "Change the greeting."
        ]

        for command in commands:
            with self.subTest(command=command):
                self.assertIn(
                    "revised",
                    handle_email_command(command)
                )

        self.assertEqual(mock_revise.call_count, 3)

    @patch("src.email.commands.revise_email_body")
    def test_revision_failure_preserves_draft(self, mock_revise):
        original = make_draft()
        email_conversation.pending_draft = original

        mock_revise.side_effect = RuntimeError("Model unavailable")

        result = handle_email_command("Make it shorter.")

        self.assertIn("preserved", result)
        self.assertEqual(
            email_conversation.pending_draft,
            original
        )

    def test_read_draft(self):
        email_conversation.pending_draft = make_draft()

        result = handle_email_command("Read the draft.")

        self.assertIn("Thank you", result)
        self.assertIn("has not been sent", result)

    def test_discard_command(self):
        email_conversation.pending_draft = make_draft()

        handle_email_command("Discard the draft.")

        self.assertIsNone(email_conversation.pending_draft)

    @patch("src.email.email_workflow.GmailSender")
    def test_visual_approval_required(self, mock_sender):
        email_conversation.pending_draft = make_draft()

        result = handle_email_command("Send the email.")

        self.assertIn("Visual approval is required", result)
        self.assertIsNotNone(email_conversation.pending_draft)

        mock_sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_cancelled_review(self, mock_sender):
        email_conversation.pending_draft = make_draft()

        review = Mock(return_value=None)

        result = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertIn("cancelled", result)
        self.assertIsNone(email_conversation.pending_draft)

        review.assert_called_once()
        mock_sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_approved_send_and_duplicate_prevention(self, mock_sender):
        draft = make_draft()
        email_conversation.pending_draft = draft

        mock_sender.return_value.send_email.return_value = {
            "status": "sent"
        }

        review = Mock(return_value=draft)

        result = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertIn("sent successfully", result)

        duplicate = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertEqual(
            duplicate,
            "There is no pending email draft."
        )

        review.assert_called_once_with(draft)

        mock_sender.return_value.send_email.assert_called_once_with(
            draft,
            approved=True
        )

    @patch("src.email.email_workflow.GmailSender")
    def test_modified_recipient_blocked(self, mock_sender):
        draft = make_draft()
        email_conversation.pending_draft = draft

        review = Mock(return_value=replace(
            draft,
            recipient="different@example.com"
        ))

        result = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertNotIn("sent successfully", result)
        mock_sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_approval_error_blocks_send(self, mock_sender):
        email_conversation.pending_draft = make_draft()

        review = Mock(side_effect=RuntimeError("Dialog error"))

        result = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertIn("Nothing was sent", result)
        self.assertIsNone(email_conversation.pending_draft)

        mock_sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_failed_send_not_retried(self, mock_sender):
        draft = make_draft()
        email_conversation.pending_draft = draft

        mock_sender.return_value.send_email.side_effect = (
            RuntimeError("Connection interrupted")
        )

        review = Mock(return_value=draft)

        result = handle_email_command(
            "Send the email.",
            review_email=review
        )

        self.assertIn("check your Gmail Sent folder", result)

        self.assertEqual(
            handle_email_command(
                "Send the email.",
                review_email=review
            ),
            "There is no pending email draft."
        )

        mock_sender.return_value.send_email.assert_called_once()


class TestExplicitFollowUp(unittest.TestCase):

    def setUp(self):
        self.incoming = {
            "thread_id": "abc123",
            "sender": "Recruiter <recruiter@example.com>"
        }

        self.outgoing = {
            "thread_id": "abc123",
            "sender": EXPECTED_EMAIL
        }

    def test_explicit_follow_up_selects_incoming(self):
        result = select_reply_message(
            [self.incoming, self.outgoing],
            allow_follow_up=True
        )

        self.assertEqual(result, self.incoming)

    def test_implicit_follow_up_requires_clarification(self):
        with self.assertRaises(ClarificationRequired):
            select_reply_message([
                self.incoming,
                self.outgoing
            ])

    def test_follow_up_without_incoming_rejected(self):
        with self.assertRaises(ClarificationRequired):
            select_reply_message(
                [self.outgoing],
                allow_follow_up=True
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)