import re
from email.utils import getaddresses

from src.email.gmail_auth import EXPECTED_EMAIL
from src.email.gmail_sender import EmailDraft, validate_draft
from src.email.email_drafter import generate_reply_body


MESSAGE_ID_PATTERN = re.compile(r"<[^<>\s@]+@[^<>\s@]+>")


class ClarificationRequired(Exception):
    """Raised when additional user instructions are needed."""


def extract_single_address(value: str) -> str:
    """Extract exactly one email address from a header."""

    if not value or "\r" in value or "\n" in value:
        raise ValueError("Invalid email address header.")

    addresses = getaddresses([value])

    if len(addresses) != 1:
        raise ValueError("Multiple email addresses are not supported.")

    _, address = addresses[0]

    if not address or address.count("@") != 1:
        raise ValueError("Invalid email address.")

    return address


def select_reply_message(
    thread: list[dict],
    allow_follow_up: bool = False
) -> dict:
    """Select the latest incoming message for a reply."""

    if not thread:
        raise ValueError("Cannot reply to an empty thread.")

    thread_ids = {
        message.get("thread_id")
        for message in thread
    }

    if len(thread_ids) != 1 or not next(iter(thread_ids)):
        raise ValueError("Messages must belong to one valid thread.")

    latest_message = thread[-1]

    sender = extract_single_address(
        latest_message.get("sender", "")
    )

    if sender.lower() != EXPECTED_EMAIL.lower():
        return latest_message

    if not allow_follow_up:
        raise ClarificationRequired(
            "The latest message was sent by you. "
            "Please explicitly request a follow-up email."
        )

    for message in reversed(thread[:-1]):
        sender = extract_single_address(
            message.get("sender", "")
        )

        if sender.lower() != EXPECTED_EMAIL.lower():
            return message

    raise ClarificationRequired(
        "No incoming message was found for this follow-up."
    )


def build_reply_subject(subject: str) -> str:
    """Preserve the original subject with a reply prefix."""

    subject = subject.strip()

    if not subject:
        raise ValueError("Original email subject is missing.")

    if subject.lower().startswith("re:"):
        return subject

    return f"Re: {subject}"


def build_reply_references(message: dict) -> tuple[str, str]:
    """Construct validated RFC reply reference headers."""

    message_id = message.get("message_id", "").strip()

    if not MESSAGE_ID_PATTERN.fullmatch(message_id):
        raise ValueError("Original email has an invalid Message-ID.")

    existing_references = (
        message.get("references")
        or message.get("in_reply_to")
        or ""
    )

    if "\r" in existing_references or "\n" in existing_references:
        raise ValueError("Invalid email reference header.")

    references = existing_references.split()

    for reference in references:
        if not MESSAGE_ID_PATTERN.fullmatch(reference):
            raise ValueError("Invalid message reference.")

    if message_id not in references:
        references.append(message_id)

    return message_id, " ".join(references)


def prepare_reply(
    thread: list[dict],
    user_instruction: str,
    allow_follow_up: bool = False
) -> EmailDraft:
    """Prepare a thread-aware reply without sending it."""

    original_message = select_reply_message(
        thread,
        allow_follow_up=allow_follow_up
    )

    sender = extract_single_address(
        original_message.get("sender", "")
    )

    recipient = extract_single_address(
        original_message.get("reply_to") or sender
    )

    if recipient.lower() != sender.lower():
        raise ClarificationRequired(
            "The Reply-To address differs from the sender. "
            "Manual recipient verification is required."
        )

    subject = build_reply_subject(
        original_message.get("subject", "")
    )

    in_reply_to, references = build_reply_references(
        original_message
    )

    generated = generate_reply_body(
        thread,
        user_instruction
    )

    if generated.clarification_required:
        raise ClarificationRequired(
            generated.clarification_question
            or "Additional instructions are required."
        )

    draft = EmailDraft(
        recipient=recipient,
        subject=subject,
        body=generated.body,
        thread_id=original_message["thread_id"],
        in_reply_to=in_reply_to,
        references=references
    )

    validate_draft(draft)

    return draft