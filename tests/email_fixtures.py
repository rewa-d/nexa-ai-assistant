from src.email.gmail_auth import EXPECTED_EMAIL

def build_message(
    message_id,
    thread_id,
    subject,
    body,
    date,
    outgoing=False
):
    recruiter = "Recruitment Team <recruiter@example.com>"

    return {
        "id": message_id,
        "thread_id": thread_id,
        "sender": EXPECTED_EMAIL if outgoing else recruiter,
        "recipient": recruiter if outgoing else EXPECTED_EMAIL,
        "subject": subject,
        "date": date,
        "body": body.strip(),
        "unread": not outgoing
    }

EMAIL_THREADS = {
    "interview": [
        build_message(
            "interview-1",
            "interview",
            "AI Internship Interview Invitation",
            """
Hi Candidate,

We would like to invite you to an interview for the
AI Engineering Internship at Example AI.

Your interview is scheduled for 18 December 2026
at 10 AM AEDT.

Please confirm your availability by 17 December 2026.

Kind regards,
Recruitment Team
""",
            "Tue, 15 Dec 2026 16:52:00 +0400"
        ),
        build_message(
            "interview-2",
            "interview",
            "Re: AI Internship Interview Invitation",
            """
Thank you for the invitation.

Unfortunately, I am unavailable on 18 December.
Would it be possible to reschedule the interview
to 21 December 2026?

Kind regards,
Candidate
""",
            "Wed, 16 Dec 2026 10:45:00 +0400",
            outgoing=True
        ),
        build_message(
            "interview-3",
            "interview",
            "Re: AI Internship Interview Invitation",
            """
We have rescheduled your interview to
21 December 2026 at 11 AM AEDT.

Please confirm your availability by
19 December 2026 at 5 PM AEDT.

You will also need to prepare a five-minute
presentation about one of your AI projects.

Kind regards,
Recruitment Team
""",
            "Wed, 16 Dec 2026 10:46:00 +0400"
        )
    ],
    "rejection": [
        build_message(
            "rejection-1",
            "rejection",
            "Update on Your Data Science Internship Application",
            """
Thank you for your interest in the Data Science Internship.

Unfortunately, we have decided to proceed with other
candidates.

We appreciate your interest and encourage you to
apply for future opportunities.

Kind regards,
Recruitment Team
""",
            "Tue, 15 Dec 2026 12:00:00 +1100"
        )
    ],
    "newsletter": [
        build_message(
            "newsletter-1",
            "newsletter",
            "Weekly AI and Technology Newsletter",
            """
Welcome to our weekly newsletter!

This week, we explore developments in generative AI,
local language models and autonomous agents.

Stay tuned for next week's edition.
""",
            "Tue, 15 Dec 2026 13:00:00 +1100"
        )
    ],
    "assessment": [
        build_message(
            "assessment-1",
            "assessment",
            "Technical Assessment - Submission Required",
            """
As part of our AI internship recruitment process,
please complete the Python technical assessment
and submit your GitHub repository link by
19 December 2026 at 5 PM AEDT.

Late submissions will not be considered.

Regards,
Recruitment Team
""",
            "Tue, 15 Dec 2026 14:00:00 +1100"
        )
    ],
    "acknowledgement": [
        build_message(
            "acknowledgement-1",
            "acknowledgement",
            "Machine Learning Internship Application Received",
            """
We have received your application for the
Machine Learning Internship.

Our recruitment team will review your application
and contact you if shortlisted.

No further action is required at this stage.

Regards,
Talent Acquisition Team
""",
            "Tue, 15 Dec 2026 15:00:00 +1100"
        )
    ]
}