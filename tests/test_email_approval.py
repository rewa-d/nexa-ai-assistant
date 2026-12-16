import unittest
from dataclasses import replace
from unittest.mock import patch
from src.email.gmail_sender import EmailDraft
from src.email.email_workflow import EmailSendWorkflow

class TestEmailApproval(unittest.TestCase):

    def setUp(self):
        self.draft = EmailDraft(
            recipient="recruiter@example.com",
            subject="Re: Interview Invitation",
            body="I confirm my availability.",
            thread_id="test-thread",
            in_reply_to="<message-2@example.com>",
            references="<message-1@example.com> <message-2@example.com>"
        )

    @patch("src.email.email_workflow.GmailSender")
    def test_cancel_prevents_sending(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        result = workflow.complete_review(None)

        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(workflow.state, "cancelled")
        sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_approved_draft_sent(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        sender.return_value.send_email.return_value = {
            "status": "sent"
        }

        result = workflow.complete_review(self.draft)

        self.assertEqual(result["status"], "sent")
        self.assertEqual(workflow.state, "sent")

        sender.return_value.send_email.assert_called_once_with(
            self.draft,
            approved=True
        )

    @patch("src.email.email_workflow.GmailSender")
    def test_edited_body_preserved(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        edited = replace(
            self.draft,
            body="Thank you. I confirm my availability."
        )

        sender.return_value.send_email.return_value = {
            "status": "sent"
        }

        workflow.complete_review(edited)

        sender.return_value.send_email.assert_called_once_with(
            edited,
            approved=True
        )

    @patch("src.email.email_workflow.GmailSender")
    def test_protected_fields_cannot_change(self, sender):
        changes = {
            "recipient": "other@example.com",
            "subject": "Different subject",
            "thread_id": "different-thread",
            "in_reply_to": "<different@example.com>",
            "references": "<different@example.com>"
        }

        for field, value in changes.items():
            with self.subTest(field=field):
                workflow = EmailSendWorkflow(self.draft)

                modified = replace(
                    self.draft,
                    **{field: value}
                )

                with self.assertRaises(PermissionError):
                    workflow.complete_review(modified)

                self.assertEqual(
                    workflow.state,
                    "cancelled"
                )

        sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_duplicate_send_blocked(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        sender.return_value.send_email.return_value = {
            "status": "sent"
        }

        workflow.complete_review(self.draft)

        with self.assertRaises(PermissionError):
            workflow.complete_review(self.draft)

        sender.return_value.send_email.assert_called_once()

    @patch("src.email.email_workflow.GmailSender")
    def test_cancelled_workflow_cannot_send(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        workflow.complete_review(None)

        with self.assertRaises(PermissionError):
            workflow.complete_review(self.draft)

        sender.assert_not_called()

    @patch("src.email.email_workflow.GmailSender")
    def test_failed_send_cannot_retry(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        sender.return_value.send_email.side_effect = (
            RuntimeError("Simulated network failure")
        )

        with self.assertRaises(RuntimeError):
            workflow.complete_review(self.draft)

        self.assertEqual(workflow.state, "failed")

        with self.assertRaises(PermissionError):
            workflow.complete_review(self.draft)

        sender.return_value.send_email.assert_called_once()

    @patch("src.email.email_workflow.GmailSender")
    def test_invalid_body_prevents_sending(self, sender):
        workflow = EmailSendWorkflow(self.draft)

        invalid = replace(self.draft, body="")

        with self.assertRaises(ValueError):
            workflow.complete_review(invalid)

        sender.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)