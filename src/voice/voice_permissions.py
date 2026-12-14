import re

ALLOW_PHRASES = {
    "yes",
    "allow",
    "click allow",
    "yes allow",
    "yes please",
    "go ahead",
    "proceed",
    "confirm",
    "open it",
    "yes open it",
    "allow it",
    "i approve",
    "approved",
    "you can open it",
    "yes go ahead",
}

CANCEL_PHRASES = {
    "no",
    "cancel",
    "click cancel",
    "no cancel",
    "no thanks",
    "deny",
    "reject",
    "stop",
    "do not open it",
    "don't open it",
    "cancel it",
    "do not allow",
    "don't allow",
    "never mind",
    "no don't open it",
    "stop listening",
}


def normalize_confirmation(text: str) -> str:
    text = text.lower().strip()
    text = text.replace("’", "'")
    text = re.sub(r"[^\w\s']", " ", text)
    text = " ".join(text.split())

    if text.startswith("hey nexa "):
        text = text[9:]
    elif text.startswith("nexa "):
        text = text[5:]

    return text.strip()


def interpret_confirmation(text: str) -> bool | None:
    normalized = normalize_confirmation(text)

    if normalized in CANCEL_PHRASES:
        return False

    if normalized in ALLOW_PHRASES:
        return True

    return None