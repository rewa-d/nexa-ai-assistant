import unittest
import base64
from dataclasses import replace
from email import policy
from email.parser import BytesParser
from src.email.gmail_auth import EXPECTED_EMAIL
from src.email.gmail_sender import (
    EmailDraft,
    GmailSender,
    validate_draft,
    build_gmail_payload
)
from src.email.email_reply import (
    ClarificationRequired,
    extract_single_address,
    select_reply_message,
    build_reply_subject,
    build_reply_references
)

class TestDraftValidation(unittest.TestCase):

    def setUp(self):
        self.draft = EmailDraft(
            recipient="recruiter@example.com",
            subject="Re: Interview Invitation",
            body="Thank you. I confirm my availability.",
            thread_id="test-thread-1",
            in_reply_to="<message-2@example.com>",
            references=(
                "<message-1@example.com> "
                "<message-2@example.com>"
            )
        )

    def test_valid_draft(self):
        validate_draft(self.draft)

    def test_empty_recipient(self):
        with self.assertRaises(ValueError):
            validate_draft(replace(self.draft, recipient=""))

    def test_invalid_recipient(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(self.draft, recipient="invalid-email")
            )

    def test_multiple_recipients(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(
                    self.draft,
                    recipient="one@example.com,two@example.com"
                )
            )

    def test_recipient_header_injection(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(
                    self.draft,
                    recipient=(
                        "recruiter@example.com\n"
                        "Bcc: other@example.com"
                    )
                )
            )

    def test_empty_subject(self):
        with self.assertRaises(ValueError):
            validate_draft(replace(self.draft, subject=""))

    def test_subject_header_injection(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(
                    self.draft,
                    subject="Interview\nBcc: other@example.com"
                )
            )

    def test_subject_length_limit(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(self.draft, subject="a" * 251)
            )

    def test_empty_body(self):
        with self.assertRaises(ValueError):
            validate_draft(replace(self.draft, body="   "))

    def test_body_length_limit(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(self.draft, body="a" * 20001)
            )

    def test_missing_reply_headers(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(self.draft, in_reply_to=None)
            )

    def test_reference_header_injection(self):
        with self.assertRaises(ValueError):
            validate_draft(
                replace(
                    self.draft,
                    references="<id@example.com>\nBcc: other@example.com"
                )
            )

    def test_payload_thread_id(self):
        payload = build_gmail_payload(self.draft)
        self.assertEqual(
            payload["threadId"],
            self.draft.thread_id
        )

    def test_encoded_email_content(self):
        payload = build_gmail_payload(self.draft)

        raw_message = base64.urlsafe_b64decode(
            payload["raw"]
        )

        message = BytesParser(
            policy=policy.default
        ).parsebytes(raw_message)

        self.assertEqual(
            str(message["From"]),
            EXPECTED_EMAIL
        )
        self.assertEqual(
            str(message["To"]),
            self.draft.recipient
        )
        self.assertEqual(
            str(message["Subject"]),
            self.draft.subject
        )
        self.assertEqual(
            str(message["In-Reply-To"]),
            self.draft.in_reply_to
        )
        self.assertEqual(
            str(message["References"]),
            self.draft.references
        )
        self.assertEqual(
            message.get_content().strip(),
            self.draft.body
        )
        self.assertIsNone(message["Bcc"])
        self.assertIsNone(message["Cc"])

    def test_send_without_approval(self):
        with self.assertRaises(PermissionError):
            GmailSender().send_email(self.draft)

    def test_send_with_rejected_approval(self):
        with self.assertRaises(PermissionError):
            GmailSender().send_email(
                self.draft,
                approved=False
            )

    def test_send_with_non_boolean_approval(self):
        with self.assertRaises(PermissionError):
            GmailSender().send_email(
                self.draft,
                approved="yes"
            )


class TestReplyConstruction(unittest.TestCase):

    def setUp(self):
        self.message = {
            "id": "gmail-message-2",
            "thread_id": "test-thread-1",
            "sender": "Recruiter <recruiter@example.com>",
            "subject": "Interview Invitation",
            "message_id": "<message-2@example.com>",
            "references": "<message-1@example.com>",
            "in_reply_to": "<message-1@example.com>"
        }

    def test_extract_sender(self):
        address = extract_single_address(
            self.message["sender"]
        )
        self.assertEqual(
            address,
            "recruiter@example.com"
        )

    def test_multiple_sender_addresses(self):
        with self.assertRaises(ValueError):
            extract_single_address(
                "one@example.com, two@example.com"
            )

    def test_reply_subject(self):
        self.assertEqual(
            build_reply_subject("Interview Invitation"),
            "Re: Interview Invitation"
        )

    def test_existing_reply_subject(self):
        self.assertEqual(
            build_reply_subject("Re: Interview Invitation"),
            "Re: Interview Invitation"
        )

    def test_select_latest_message(self):
        earlier = dict(self.message, id="gmail-message-1")
        selected = select_reply_message(
            [earlier, self.message]
        )
        self.assertEqual(selected, self.message)

    def test_empty_thread(self):
        with self.assertRaises(ValueError):
            select_reply_message([])

    def test_mixed_threads(self):
        other = dict(
            self.message,
            thread_id="different-thread"
        )
        with self.assertRaises(ValueError):
            select_reply_message([self.message, other])

    def test_latest_message_is_outgoing(self):
        outgoing = dict(
            self.message,
            sender=EXPECTED_EMAIL
        )
        with self.assertRaises(ClarificationRequired):
            select_reply_message(
                [self.message, outgoing]
            )

    def test_reply_references(self):
        in_reply_to, references = build_reply_references(
            self.message
        )

        self.assertEqual(
            in_reply_to,
            "<message-2@example.com>"
        )
        self.assertEqual(
            references,
            "<message-1@example.com> <message-2@example.com>"
        )

    def test_invalid_message_id(self):
        invalid = dict(
            self.message,
            message_id="invalid-id"
        )
        with self.assertRaises(ValueError):
            build_reply_references(invalid)

    def test_invalid_reference(self):
        invalid = dict(
            self.message,
            references="invalid-reference"
        )
        with self.assertRaises(ValueError):
            build_reply_references(invalid)


if __name__ == "__main__":
    unittest.main(verbosity=2)