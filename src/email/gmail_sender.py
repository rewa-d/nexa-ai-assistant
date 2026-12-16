import base64
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr
from src.email.gmail_auth import authenticate_gmail, EXPECTED_EMAIL

MAX_SUBJECT_LENGTH = 250
MAX_BODY_LENGTH = 20000

@dataclass(frozen=True)
class EmailDraft:
    recipient: str
    subject: str
    body: str
    thread_id: str | None = None
    in_reply_to: str | None = None
    references: str | None = None

def validate_draft(draft: EmailDraft):
    """Validate email content before constructing a message."""
    recipient = draft.recipient.strip()

    if not recipient:
        raise ValueError("Email recipient is required.")

    if "\r" in recipient or "\n" in recipient:
        raise ValueError("Invalid recipient header.")

    name, address = parseaddr(recipient)

    if (
        not address
        or address != recipient
        or address.count("@") != 1
        or any(char.isspace() for char in address)
        or any(char in address for char in ",;<>")
    ):
        raise ValueError("A single valid email address is required.")

    local_part, domain = address.split("@")

    if not local_part or not domain or "." not in domain:
        raise ValueError("Invalid email address.")

    if not draft.subject.strip():
        raise ValueError("Email subject is required.")

    if "\r" in draft.subject or "\n" in draft.subject:
        raise ValueError("Invalid subject header.")

    if len(draft.subject) > MAX_SUBJECT_LENGTH:
        raise ValueError("Email subject exceeds the length limit.")

    if not draft.body.strip():
        raise ValueError("Email body is required.")

    if len(draft.body) > MAX_BODY_LENGTH:
        raise ValueError("Email body exceeds the length limit.")

    for header in (draft.in_reply_to, draft.references):
        if header and ("\r" in header or "\n" in header):
            raise ValueError("Invalid reply header.")

    if draft.thread_id and (
        not draft.in_reply_to or not draft.references
    ):
        raise ValueError(
            "Thread replies require message reference headers."
        )

def build_email_message(draft: EmailDraft) -> EmailMessage:
    """Convert a validated draft into an email message."""
    validate_draft(draft)

    message = EmailMessage()

    message["From"] = EXPECTED_EMAIL
    message["To"] = draft.recipient.strip()
    message["Subject"] = draft.subject.strip()

    if draft.in_reply_to:
        message["In-Reply-To"] = draft.in_reply_to

    if draft.references:
        message["References"] = draft.references

    message.set_content(draft.body)

    return message

def build_gmail_payload(draft: EmailDraft) -> dict:
    """Encode an email into the Gmail API message format."""
    message = build_email_message(draft)

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("ascii")

    payload = {"raw": encoded_message}

    if draft.thread_id:
        payload["threadId"] = draft.thread_id

    return payload

class GmailSender:
    """Send validated emails after application-level approval."""

    def send_email(
        self,
        draft: EmailDraft,
        *,
        approved: bool = False
    ) -> dict:
        if approved is not True:
            raise PermissionError(
                "Explicit user approval is required before sending."
            )

        payload = build_gmail_payload(draft)

        service = authenticate_gmail()

        result = service.users().messages().send(
            userId="me",
            body=payload
        ).execute()

        return {
            "status": "sent",
            "message_id": result.get("id"),
            "thread_id": result.get("threadId"),
            "recipient": draft.recipient,
            "subject": draft.subject
        }