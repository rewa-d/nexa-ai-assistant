import base64
from html.parser import HTMLParser
from src.email.gmail_auth import authenticate_gmail

MAX_EMAILS = 50

class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif tag in {"br", "p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

    def get_text(self):
        return "".join(self.parts).strip()

def decode_body(data: str) -> str:
    """Decode Gmail's Base64 URL-safe message content."""
    if not data:
        return ""

    padding = "=" * (-len(data) % 4)
    decoded = base64.urlsafe_b64decode(data + padding)
    return decoded.decode("utf-8", errors="replace")

def extract_body(payload: dict) -> str:
    """Extract readable text from a Gmail message."""
    plain_parts = []
    html_parts = []

    def collect_parts(part):
        mime_type = part.get("mimeType", "")
        filename = part.get("filename", "")
        data = part.get("body", {}).get("data", "")

        if filename:
            return

        if data and mime_type == "text/plain":
            plain_parts.append(decode_body(data))
        elif data and mime_type == "text/html":
            html_parts.append(decode_body(data))

        for child in part.get("parts", []):
            collect_parts(child)

    collect_parts(payload)

    if plain_parts:
        return "\n".join(plain_parts).strip()

    if html_parts:
        parser = HTMLTextExtractor()
        parser.feed("\n".join(html_parts))
        parser.close()
        return parser.get_text()

    return ""

def parse_email(message: dict) -> dict:
    """Convert a Gmail API message into structured data."""
    payload = message.get("payload", {})
    headers = {
        header["name"].lower(): header["value"]
        for header in payload.get("headers", [])
    }

    return {
        "id": message.get("id", ""),
        "thread_id": message.get("threadId", ""),
        "message_id": headers.get("message-id", ""),
        "in_reply_to": headers.get("in-reply-to", ""),
        "references": headers.get("references", ""),
        "reply_to": headers.get("reply-to", ""),
        "sender": headers.get("from", ""),
        "recipient": headers.get("to", ""),
        "subject": headers.get("subject", "(No subject)"),
        "date": headers.get("date", ""),
        "snippet": message.get("snippet", ""),
        "body": extract_body(payload),
        "labels": message.get("labelIds", []),
        "unread": "UNREAD" in message.get("labelIds", [])
    }

class GmailReader:
    def __init__(self):
        self.service = authenticate_gmail()

    def get_email(self, message_id: str) -> dict:
        """Retrieve a complete individual email."""
        message = self.service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        return parse_email(message)

    def search_emails(self, query: str, limit: int = 10) -> list[dict]:
        """Search Gmail using its native search syntax."""
        if not isinstance(limit, int) or not 1 <= limit <= MAX_EMAILS:
            raise ValueError(f"Limit must be between 1 and {MAX_EMAILS}.")

        emails = []
        page_token = None

        while len(emails) < limit:
            response = self.service.users().messages().list(
                userId="me",
                q=query,
                maxResults=limit - len(emails),
                pageToken=page_token
            ).execute()

            for message in response.get("messages", []):
                emails.append(self.get_email(message["id"]))

            page_token = response.get("nextPageToken")

            if not page_token:
                break

        return emails[:limit]

    def list_emails(self, limit: int = 10) -> list[dict]:
        """Retrieve recent inbox emails."""
        return self.search_emails("in:inbox", limit)

    def get_thread(self, thread_id: str) -> list[dict]:
        """Retrieve all messages in a conversation."""
        thread = self.service.users().threads().get(
            userId="me",
            id=thread_id,
            format="full"
        ).execute()

        return [
            parse_email(message)
            for message in thread.get("messages", [])
        ]

def test_reader():
    reader = GmailReader()
    emails = reader.list_emails(limit=5)

    print(f"Retrieved {len(emails)} email(s).")

    for email in emails:
        print("\n" + "-" * 50)
        print(f"ID: {email['id']}")
        print(f"Thread ID: {email['thread_id']}")
        print(f"From: {email['sender']}")
        print(f"To: {email['recipient']}")
        print(f"Subject: {email['subject']}")
        print(f"Date: {email['date']}")
        print(f"Unread: {email['unread']}")
        print(f"Body:\n{email['body'][:500]}")

if __name__ == "__main__":
    test_reader()