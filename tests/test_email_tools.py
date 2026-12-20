import json
import unittest
from unittest.mock import patch

from src.tools.registry import (
    AVAILABLE_TOOLS,
    EMAIL_TOOLS,
    APPROVAL_REQUIRED,
    get_tool_definitions,
    execute_tool
)

class TestEmailToolRegistry(unittest.TestCase):

    def test_search_registered(self):
        self.assertIn("search_emails", AVAILABLE_TOOLS)

    def test_analysis_registered(self):
        self.assertIn("analyze_email_thread", AVAILABLE_TOOLS)

    def test_existing_tools_preserved(self):
        expected = {
            "calculate",
            "convert_currency",
            "get_current_datetime",
            "search_files",
            "open_application"
        }

        self.assertTrue(
            expected.issubset(AVAILABLE_TOOLS)
        )

    def test_tool_definitions(self):
        names = {
            tool.__name__
            for tool in get_tool_definitions()
        }

        self.assertIn("search_emails", names)
        self.assertIn("analyze_email_thread", names)

    def test_sending_not_registered(self):
        self.assertNotIn("send_email", AVAILABLE_TOOLS)
        self.assertNotIn("send_email_draft", AVAILABLE_TOOLS)

    def test_email_tool_group(self):
        self.assertEqual(
            EMAIL_TOOLS,
            {"search_emails", "analyze_email_thread"}
        )

    def test_application_approval_preserved(self):
        self.assertIn(
            "open_application",
            APPROVAL_REQUIRED
        )

    def test_search_execution(self):
        expected = json.dumps({
            "status": "success",
            "threads_found": 1
        })

        with patch.dict(
            AVAILABLE_TOOLS,
            {"search_emails": lambda **kwargs: expected}
        ):
            result = execute_tool(
                "search_emails",
                {"query": "subject:interview"}
            )

        self.assertEqual(json.loads(result)["status"], "success")

    def test_analysis_execution(self):
        expected = json.dumps({
            "status": "success",
            "analysis": {
                "category": "interview_invitation"
            }
        })

        with patch.dict(
            AVAILABLE_TOOLS,
            {"analyze_email_thread": lambda **kwargs: expected}
        ):
            result = execute_tool(
                "analyze_email_thread",
                {"thread_id": "abc123"}
            )

        self.assertEqual(
            json.loads(result)["analysis"]["category"],
            "interview_invitation"
        )

    def test_unknown_tool_rejected(self):
        result = execute_tool("send_email", {})

        self.assertIn("Unknown tool", result)

    def test_invalid_arguments_rejected(self):
        result = execute_tool("search_emails", [])

        self.assertIn(
            "Arguments must be a dictionary",
            result
        )

    def test_email_error_redaction(self):
        def failing_tool(**kwargs):
            raise RuntimeError("sensitive-test-information")

        with patch.dict(
            AVAILABLE_TOOLS,
            {"search_emails": failing_tool}
        ):
            result = execute_tool(
                "search_emails",
                {"query": "is:unread"}
            )

        self.assertIn("Tool error", result)
        self.assertNotIn(
            "sensitive-test-information",
            result
        )

    def test_application_without_approval(self):
        result = execute_tool(
            "open_application",
            {"app_name": "calculator"}
        )

        self.assertTrue(
            result.startswith("Action cancelled")
        )

    def test_application_non_boolean_approval(self):
        result = execute_tool(
            "open_application",
            {"app_name": "calculator"},
            request_approval=lambda description: "yes"
        )

        self.assertTrue(
            result.startswith("Action cancelled")
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)