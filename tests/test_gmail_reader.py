from src.email.gmail_reader import GmailReader

def run_tests():
    reader = GmailReader()
    passed = 0
    failed = 0

    def check(name, condition):
        nonlocal passed, failed
        if condition:
            passed += 1
            print(f"[PASS] {name}")
        else:
            failed += 1
            print(f"[FAIL] {name}")

    print("\nNEXA Gmail Reader Tests\n")

    emails = reader.list_emails(limit=20)
    check("Inbox retrieval", len(emails) >= 6)

    unread = reader.search_emails("is:unread", limit=20)
    check("Unread filtering", len(unread) >= 5 and all(
        email["unread"] for email in unread
    ))

    internships = reader.search_emails("subject:internship")
    check("Internship search", len(internships) >= 3)

    interviews = reader.search_emails("subject:interview")
    check("Interview search", len(interviews) == 1)

    assessments = reader.search_emails("subject:assessment")
    check("Assessment search", len(assessments) == 1)

    newsletters = reader.search_emails("subject:newsletter")
    check("Newsletter search", len(newsletters) == 1)

    empty = reader.search_emails("subject:nexa_no_match_12345")
    check("No matching emails", len(empty) == 0)

    limited = reader.list_emails(limit=2)
    check("Result limit", len(limited) == 2)

    recent = reader.search_emails("newer_than:1d", limit=20)
    check("Date-based filtering", len(recent) >= 5)

    if interviews:
        email = reader.get_email(interviews[0]["id"])
        check("Individual email retrieval",
              email["id"] == interviews[0]["id"])

        check("Email body extraction",
              "17 December 2026" in email["body"])

        thread = reader.get_thread(email["thread_id"])
        check("Thread retrieval",
              any(message["id"] == email["id"] for message in thread))
    else:
        check("Individual email retrieval", False)
        check("Email body extraction", False)
        check("Thread retrieval", False)

    try:
        reader.list_emails(limit=0)
        check("Invalid limit handling", False)
    except ValueError:
        check("Invalid limit handling", True)

    print("\n" + "=" * 45)
    print(f"Total tests: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 45)

if __name__ == "__main__":
    run_tests()