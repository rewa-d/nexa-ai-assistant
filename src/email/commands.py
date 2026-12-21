import re
from collections.abc import Callable

from src.email.conversation import email_conversation
from src.email.email_reply import ClarificationRequired
from src.email.email_revision import revise_email_body
from src.email.gmail_sender import EmailDraft


def handle_email_command(
    prompt: str,
    review_email: Callable[[EmailDraft], EmailDraft | None] | None = None
) -> str | None:
    """Handle explicit conversational email commands."""

    command = prompt.strip().lower()
    command = re.sub(r"[.!?]+$", "", command)
    command = re.sub(r"^(?:(?:could|can|would) you\s+)?(?:please\s+)?", "", command)
    command = re.sub(r"\s+please$", "", command)
    command = " ".join(command.split())

    if command in {
        "discard draft",
        "discard the draft",
        "cancel draft",
        "cancel the email",
        "discard email draft"
    }:
        email_conversation.discard_draft()
        return "The email draft has been discarded."

    if command in {
        "show draft",
        "show the draft",
        "read the draft",
        "read my email draft",
        "read it aloud",
        "read the email",
        "read the draft aloud",
        "show me the draft"
    }:
        return email_conversation.describe_draft()

    if command in {
        "send email",
        "send an email",
        "send the email",
        "send this email",
        "send it",
        "send draft",
        "send the draft",
        "send my draft",
        "send my email",
        "send this draft",
        "send that email",
        "send that draft"
    }:
        draft = email_conversation.pending_draft

        if draft is None:
            return "There is no pending email draft."

        if review_email is None:
            return (
                "Visual approval is required before sending. "
                "Please use the desktop interface."
            )

        workflow = email_conversation.begin_send_review()

        try:
            reviewed_draft = review_email(draft)

        except Exception:
            workflow.complete_review(None)
            return (
                "Email approval could not be obtained. "
                "Nothing was sent."
            )

        if reviewed_draft is None:
            workflow.complete_review(None)
            return "Email sending was cancelled. Nothing was sent."

        try:
            result = workflow.complete_review(reviewed_draft)

            if result.get("status") == "sent":
                return "Your email has been sent successfully."

            return "Gmail did not confirm that the email was sent."

        except Exception:
            return (
                "I could not confirm that the email was sent. "
                "Please check your Gmail Sent folder before trying again."
            )

    draft_request = re.match(
        r"^(?:draft|write|prepare|compose)\s+"
        r"(?:me\s+)?(?:a\s+|an\s+|the\s+)?"
        r"(?:(?:professional|formal|informal|polite|friendly|short|brief|concise|detailed|appropriate|courteous|clear)\s+)*"
        r"(?:reply|response|follow[- ]?up|email)\b",
        command
    )

    if draft_request:
        allow_follow_up = bool(
            re.search(r"\bfollow[- ]?up\b", command)
        )

        try:
            email_conversation.create_draft(
                prompt,
                allow_follow_up=allow_follow_up
            )

            return email_conversation.describe_draft()

        except ClarificationRequired as error:
            return str(error)

        except PermissionError:
            return "Email drafting was blocked by security checks."

        except ValueError:
            return (
                "I could not prepare the draft. "
                "Please ensure you have selected one valid email conversation."
            )

        except Exception:
            return (
                "I could not prepare the email draft. "
                "Please check your connection and try again."
            )

    revision_request = re.match(
        r"^(?:"
        r"make\s+(?:it|the draft|the email|the reply)\b"
        r"|(?:revise|rewrite|shorten|improve|polish|edit)"
        r"\s+(?:it|the draft|the email|the reply)\b"
        r"|(?:add|remove|change|replace|include|mention|delete)"
        r"\s+.*\b(?:draft|email|reply|paragraph|sentence|"
        r"greeting|sign-off|closing|salutation)\b"
        r")",
        command
    )

    if revision_request and email_conversation.pending_draft is not None:
        original_draft = email_conversation.pending_draft

        try:
            revised_body = revise_email_body(
                original_draft.body,
                prompt
            )

            email_conversation.update_body(revised_body)

            return (
                "I have revised your email draft.\n\n"
                f"{revised_body}\n\n"
                "The email has not been sent."
            )

        except Exception:
            return (
                "I could not revise the draft. "
                "Your original draft has been preserved."
            )

    return None