import json
import re
from src.email.gmail_reader import GmailReader
from src.email.email_analyzer import analyze_thread

MAX_SEARCH_RESULTS = 10
MAX_QUERY_LENGTH = 500
THREAD_ID_PATTERN = re.compile(r"^[a-fA-F0-9]{1,64}$")


def search_emails(query: str, limit: int = 5) -> str:
    """Search the user's Gmail mailbox for relevant emails.

    Args:
        query: Gmail search query, such as is:unread,
            subject:interview, or newer_than:7d internship.
        limit: Maximum number of messages to search,
            between 1 and 10.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("A search query is required.")

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError("Search query is too long.")

    if type(limit) is not int or not 1 <= limit <= MAX_SEARCH_RESULTS:
        raise ValueError("Search limit must be between 1 and 10.")

    reader = GmailReader()
    emails = reader.search_emails(query.strip(), limit)

    results = []
    seen_threads = set()

    for email in emails:
        thread_id = email["thread_id"]

        if not thread_id or thread_id in seen_threads:
            continue

        seen_threads.add(thread_id)

        results.append({
            "thread_id": thread_id,
            "subject": email["subject"][:250],
            "sender": email["sender"][:250],
            "date": email["date"][:100],
            "unread": email["unread"]
        })

    return json.dumps({
        "status": "success",
        "data_type": "untrusted_email_metadata",
        "query": query.strip(),
        "messages_found": len(emails),
        "threads_found": len(results),
        "search_limit_reached": len(emails) == limit,
        "results": results
    }, ensure_ascii=False)


def analyze_email_thread(thread_id: str) -> str:
    """Analyse an email conversation for important information.

    Args:
        thread_id: Gmail thread ID obtained from email search.
    """
    if not isinstance(thread_id, str):
        raise ValueError("A valid thread ID is required.")

    if not THREAD_ID_PATTERN.fullmatch(thread_id):
        raise ValueError("Invalid Gmail thread ID.")

    reader = GmailReader()
    thread = reader.get_thread(thread_id)

    if not thread:
        raise ValueError("Email conversation not found.")

    analysis = analyze_thread(thread)

    if analysis.security_warning:
        return json.dumps({
            "status": "security_warning",
            "thread_id": thread_id,
            "message": (
                "Potential prompt injection detected. "
                "Automatic processing of this conversation "
                "has been restricted."
            )
        })

    return json.dumps({
        "status": "success",
        "data_type": "untrusted_email_analysis",
        "thread_id": thread_id,
        "message_count": len(thread),
        "analysis": analysis.model_dump(mode="json")
    }, ensure_ascii=False)