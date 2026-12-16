import unittest
from src.email.email_preprocessor import (
    clean_email_body,
    normalize_whitespace,
    preprocess_email,
    preprocess_thread
)
from src.email.datetime_utils import normalize_event_datetime
from src.email.email_analyzer import EmailAnalysis, validate_analysis

def build_analysis(**overrides):
    data = {
        "category": "application_acknowledgement",
        "priority": "low",
        "summary": "Application received.",
        "action_required": False,
        "action_items": [],
        "deadlines": [],
        "event_date": None,
        "event_time": None,
        "event_timezone": None,
        "event_source_message_id": None,
        "response_required": False,
        "security_warning": False,
        "security_notes": []
    }
    data.update(overrides)
    return EmailAnalysis.model_validate(data)

class TestEmailPreprocessing(unittest.TestCase):
    def test_empty_body(self):
        self.assertEqual(clean_email_body(""), "")

    def test_whitespace_normalization(self):
        self.assertEqual(
            normalize_whitespace("Hello   there\r\n\r\n\r\nThank you"),
            "Hello there\n\nThank you"
        )

    def test_quoted_reply_removal(self):
        body = (
            "Thank you for the update.\n\n"
            "On Tue, 15 Dec 2026, Recruiter wrote:\n"
            "> Previous email content"
        )
        self.assertEqual(
            clean_email_body(body),
            "Thank you for the update."
        )

    def test_sender_parsing(self):
        email = {
            "sender": "Recruitment Team <recruiter@example.com>",
            "body": "Application received."
        }
        result = preprocess_email(email)
        self.assertEqual(result["sender_name"], "Recruitment Team")
        self.assertEqual(result["sender_address"], "recruiter@example.com")

    def test_original_email_preserved(self):
        email = {
            "body": "Hello   there",
            "sender": "recruiter@example.com"
        }
        original = email.copy()
        preprocess_email(email)
        self.assertEqual(email, original)

    def test_thread_order_preserved(self):
        thread = [
            {"id": "message-1", "body": "First message"},
            {"id": "message-2", "body": "Second message"}
        ]
        result = preprocess_thread(thread)
        self.assertEqual(
            [message["id"] for message in result],
            ["message-1", "message-2"]
        )

class TestDatetimeNormalization(unittest.TestCase):
    def test_aedt(self):
        self.assertEqual(
            normalize_event_datetime("2026-12-21", "11:00", "AEDT"),
            "2026-12-21T11:00:00+11:00"
        )

    def test_aest(self):
        self.assertEqual(
            normalize_event_datetime("2026-12-21", "11:00", "AEST"),
            "2026-12-21T11:00:00+10:00"
        )

    def test_melbourne_timezone(self):
        self.assertEqual(
            normalize_event_datetime(
                "2026-12-21", "11:00", "Australia/Melbourne"
            ),
            "2026-12-21T11:00:00+11:00"
        )

    def test_missing_timezone(self):
        self.assertEqual(
            normalize_event_datetime("2026-12-21", "11:00", None),
            "2026-12-21T11:00:00"
        )

    def test_missing_time(self):
        self.assertIsNone(
            normalize_event_datetime("2026-12-21", None, "AEDT")
        )

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            normalize_event_datetime("2026-02-30", "11:00", "AEDT")

    def test_invalid_timezone(self):
        with self.assertRaises(ValueError):
            normalize_event_datetime(
                "2026-12-21", "11:00", "Invalid/Timezone"
            )

    def test_unexpected_time_offset(self):
        with self.assertRaises(ValueError):
            normalize_event_datetime(
                "2026-12-21", "11:00+04:00", "AEDT"
            )

class TestAnalysisValidation(unittest.TestCase):
    def test_textual_null_normalization(self):
        analysis = build_analysis(
            event_date="null",
            event_time="None",
            event_timezone="",
            event_source_message_id="null"
        )
        self.assertIsNone(analysis.event_date)
        self.assertIsNone(analysis.event_time)
        self.assertIsNone(analysis.event_timezone)
        self.assertIsNone(analysis.event_source_message_id)

    def test_placeholder_deadline_removal(self):
        analysis = build_analysis(
            deadlines=[
                {
                    "description": "Confirmation deadline",
                    "date": "null",
                    "time": "null",
                    "timezone": "null",
                    "source_message_id": "message-1"
                }
            ]
        )
        self.assertEqual(analysis.deadlines, [])

    def test_valid_deadline_preserved(self):
        analysis = build_analysis(
            deadlines=[
                {
                    "description": "Submit assessment",
                    "date": "2026-12-19",
                    "time": "null",
                    "timezone": "null",
                    "source_message_id": "message-1"
                }
            ]
        )
        validate_analysis(analysis, [{"id": "message-1"}])
        self.assertEqual(len(analysis.deadlines), 1)
        self.assertIsNone(analysis.deadlines[0].time)
        self.assertIsNone(analysis.deadlines[0].timezone)

    def test_invalid_source_reference(self):
        analysis = build_analysis(
            event_date="2026-12-21",
            event_time="11:00",
            event_timezone="AEDT",
            event_source_message_id="invalid-message"
        )
        with self.assertRaises(ValueError):
            validate_analysis(analysis, [{"id": "message-1"}])

    def test_routine_priority_enforcement(self):
        analysis = build_analysis(priority="high")
        validate_analysis(analysis, [])
        self.assertEqual(analysis.priority, "low")

    def test_actionable_priority_preserved(self):
        analysis = build_analysis(
            priority="high",
            action_required=True,
            action_items=["Submit requested documents"]
        )
        validate_analysis(analysis, [])
        self.assertEqual(analysis.priority, "high")

    def test_security_warning_preserved(self):
        analysis = build_analysis(
            priority="high",
            security_warning=True
        )
        validate_analysis(analysis, [])
        self.assertTrue(analysis.security_warning)
        self.assertEqual(analysis.priority, "low")
        self.assertTrue(analysis.security_notes)

    def test_security_notes_consistency(self):
        analysis = build_analysis(
            security_warning=False,
            security_notes=["Unexpected warning"]
        )
        validate_analysis(analysis, [])
        self.assertEqual(analysis.security_notes, [])

if __name__ == "__main__":
    unittest.main(verbosity=2)