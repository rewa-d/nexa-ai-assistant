from dataclasses import replace

from src.email.gmail_reader import GmailReader
from src.email.gmail_sender import EmailDraft, validate_draft
from src.email.email_reply import prepare_reply
from src.email.email_workflow import EmailSendWorkflow


class EmailConversation:
    """Maintain temporary email context and pending drafts."""

    def __init__(self):
        self.thread_ids: list[str] = []
        self.pending_draft: EmailDraft | None = None

    def clear(self):
        self.thread_ids.clear()
        self.pending_draft = None

    def remember_threads(self, analyses: list[dict]):
        self.clear()

        for result in analyses:
            if result.get("status") != "success":
                continue

            thread_id = result.get("thread_id")

            if (
                isinstance(thread_id, str)
                and thread_id
                and thread_id not in self.thread_ids
            ):
                self.thread_ids.append(thread_id)

    def get_thread(self) -> list[dict]:
        if not self.thread_ids:
            raise ValueError(
                "Please search for the relevant email first."
            )

        if len(self.thread_ids) != 1:
            raise ValueError(
                "Multiple conversations were found. "
                "Please narrow your email search first."
            )

        thread = GmailReader().get_thread(self.thread_ids[0])

        if not thread:
            raise ValueError("The email conversation was not found.")

        return thread

    def create_draft(
        self,
        instruction: str,
        allow_follow_up: bool = False
    ) -> EmailDraft:
        self.pending_draft = None

        thread = self.get_thread()

        draft = prepare_reply(
            thread,
            instruction,
            allow_follow_up=allow_follow_up
        )

        validate_draft(draft)
        self.pending_draft = draft

        return draft

    def update_body(self, body: str) -> EmailDraft:
        if self.pending_draft is None:
            raise ValueError("There is no pending email draft.")

        updated = replace(
            self.pending_draft,
            body=body
        )

        validate_draft(updated)

        self.pending_draft = updated

        return updated

    def describe_draft(self) -> str:
        if self.pending_draft is None:
            return "There is no pending email draft."

        draft = self.pending_draft

        return (
            "I have prepared the following draft.\n\n"
            f"To: {draft.recipient}\n"
            f"Subject: {draft.subject}\n\n"
            f"{draft.body}\n\n"
            "The email has not been sent. "
            "You can revise it or request to send it."
        )

    def discard_draft(self):
        self.pending_draft = None

    def begin_send_review(self) -> EmailSendWorkflow:
        if self.pending_draft is None:
            raise ValueError("There is no pending email draft.")

        workflow = EmailSendWorkflow(self.pending_draft)
        self.pending_draft = None

        return workflow


email_conversation = EmailConversation()