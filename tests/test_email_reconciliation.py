
import unittest
from src.email.email_analyzer import (
    EmailAnalysis,
    EmailDeadline,
    validate_analysis,
    reconcile_confirmation_deadlines
)


def build_deadline(
    description="Confirm availability for interview",
    deadline_date="2026-12-19"
):
    return EmailDeadline(
        description=description,
        date=deadline_date,
        time="17:00",
        timezone="AEDT",
        source_message_id="message-3"
    )


def build_analysis(**overrides):
    data = {
        "category": "interview_invitation",
        "priority": "high",
        "summary": (
            "Interview availability has been confirmed. "
            "Presentation preparation remains outstanding."
        ),
        "action_required": True,
        "action_items": [
            "Prepare a five-minute AI project presentation"
        ],
        "deadlines": [build_deadline()],
        "event_date": "2026-12-21",
        "event_time": "11:00",
        "event_timezone": "AEDT",
        "event_source_message_id": "message-3",
        "response_required": False,
        "security_warning": False,
        "security_notes": []
    }

    data.update(overrides)
    return EmailAnalysis(**data)


class TestDeadlineReconciliation(unittest.TestCase):

    def test_completed_confirmation_deadline_removed(self):
        analysis = build_analysis()

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(analysis.deadlines, [])

    def test_pending_confirmation_deadline_preserved(self):
        analysis = build_analysis(
            response_required=True,
            action_items=["Confirm interview availability"]
        )

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(len(analysis.deadlines), 1)

    def test_independent_deadline_preserved(self):
        analysis = build_analysis(
            deadlines=[
                build_deadline(),
                build_deadline(
                    "Submit presentation slides",
                    "2026-12-20"
                )
            ]
        )

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(len(analysis.deadlines), 1)
        self.assertEqual(
            analysis.deadlines[0].description,
            "Submit presentation slides"
        )

    def test_interview_datetime_preserved(self):
        analysis = build_analysis()

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(
            analysis.event_datetime,
            "2026-12-21T11:00:00+11:00"
        )

    def test_presentation_action_preserved(self):
        analysis = build_analysis()

        reconcile_confirmation_deadlines(analysis)

        self.assertTrue(analysis.action_required)
        self.assertEqual(
            analysis.action_items,
            ["Prepare a five-minute AI project presentation"]
        )

    def test_non_interview_deadline_preserved(self):
        analysis = build_analysis(
            category="administrative"
        )

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(len(analysis.deadlines), 1)

    def test_confirmation_action_prevents_removal(self):
        analysis = build_analysis(
            response_required=False,
            action_items=["Confirm interview availability"]
        )

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(len(analysis.deadlines), 1)

    def test_confirmation_description_variations(self):
        descriptions = [
            "Confirm availability",
            "Confirm availability for interview",
            "Confirm interview availability",
            "  CONFIRM AVAILABILITY  "
        ]

        for description in descriptions:
            with self.subTest(description=description):
                analysis = build_analysis(
                    deadlines=[build_deadline(description)]
                )

                reconcile_confirmation_deadlines(analysis)

                self.assertEqual(analysis.deadlines, [])

    def test_empty_deadlines_remain_empty(self):
        analysis = build_analysis(deadlines=[])

        reconcile_confirmation_deadlines(analysis)

        self.assertEqual(analysis.deadlines, [])

    def test_validation_applies_reconciliation(self):
        analysis = build_analysis()
        messages = [{"id": "message-3"}]

        validate_analysis(analysis, messages)

        self.assertEqual(analysis.deadlines, [])

    def test_invalid_source_not_hidden_by_reconciliation(self):
        analysis = build_analysis()

        analysis.deadlines[0].source_message_id = "invalid-id"

        with self.assertRaises(ValueError):
            validate_analysis(
                analysis,
                [{"id": "message-3"}]
            )

    def test_reconciliation_is_idempotent(self):
        analysis = build_analysis()

        reconcile_confirmation_deadlines(analysis)
        first_result = analysis.model_dump()

        reconcile_confirmation_deadlines(analysis)
        second_result = analysis.model_dump()

        self.assertEqual(first_result, second_result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
