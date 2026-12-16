from threading import Lock
from src.email.gmail_sender import (
    EmailDraft,
    GmailSender,
    validate_draft
)

class EmailSendWorkflow:
    """Single-use workflow for reviewing and sending a draft."""

    def __init__(self, draft: EmailDraft):
        validate_draft(draft)

        self._original_draft = draft
        self._state = "pending"
        self._lock = Lock()

    @property
    def state(self):
        return self._state

    def complete_review(
        self,
        reviewed_draft: EmailDraft | None
    ) -> dict:

        with self._lock:
            if self._state != "pending":
                raise PermissionError(
                    "This workflow has already been resolved."
                )

            if reviewed_draft is None:
                self._state = "cancelled"
                return {"status": "cancelled"}

            validate_draft(reviewed_draft)

            protected_fields = (
                "recipient",
                "subject",
                "thread_id",
                "in_reply_to",
                "references"
            )

            for field in protected_fields:
                if (
                    getattr(reviewed_draft, field)
                    != getattr(self._original_draft, field)
                ):
                    self._state = "cancelled"
                    raise PermissionError(
                        f"Protected draft field changed: {field}"
                    )

            self._state = "sending"

        try:
            result = GmailSender().send_email(
                reviewed_draft,
                approved=True
            )
        except Exception:
            with self._lock:
                self._state = "failed"
            raise

        with self._lock:
            self._state = "sent"

        return result