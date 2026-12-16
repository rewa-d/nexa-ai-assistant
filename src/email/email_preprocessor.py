import re
from email.utils import parseaddr

def remove_quoted_replies(body: str) -> str:
    """Remove common quoted reply sections."""
    lines = body.splitlines()
    cleaned_lines = []

    for index, line in enumerate(lines):
        stripped = line.strip()

        if stripped.startswith(">"):
            continue

        candidate = " ".join(
            part.strip() for part in lines[index:index + 3]
        )

        if re.match(r"^On\s+.+?\bwrote:\s*$", stripped, re.IGNORECASE):
            break

        if stripped.startswith("On ") and re.match(
            r"^On\s+.+?\bwrote:", candidate, re.IGNORECASE
        ):
            break

        if re.match(
            r"^-{2,}\s*Original Message\s*-{2,}$",
            stripped,
            re.IGNORECASE
        ):
            break

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()

def normalize_whitespace(body: str) -> str:
    """Remove unnecessary whitespace while preserving paragraphs."""
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = body.replace("\u00a0", " ").replace("\u202f", " ")
    body = re.sub(r"[ \t]+", " ", body)
    body = re.sub(r" *\n *", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip()

def clean_email_body(body: str) -> str:
    """Prepare email text for AI analysis."""
    if not body:
        return ""

    body = normalize_whitespace(body)
    body = remove_quoted_replies(body)
    return normalize_whitespace(body)

def preprocess_email(email: dict) -> dict:
    """Prepare a structured email without modifying the original."""
    sender_name, sender_address = parseaddr(email.get("sender", ""))

    return {
        "id": email.get("id", ""),
        "thread_id": email.get("thread_id", ""),
        "sender_name": sender_name,
        "sender_address": sender_address,
        "recipient": email.get("recipient", ""),
        "subject": email.get("subject", ""),
        "date": email.get("date", ""),
        "body": clean_email_body(email.get("body", "")),
        "unread": email.get("unread", False)
    }

def preprocess_thread(thread: list[dict]) -> list[dict]:
    """Prepare messages in their original conversation order."""
    return [preprocess_email(email) for email in thread]