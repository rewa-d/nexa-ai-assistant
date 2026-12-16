import sys
from PySide6.QtWidgets import QApplication, QDialog
from src.desktop.email_preview import EmailPreviewDialog
from src.email.gmail_auth import EXPECTED_EMAIL
from src.email.gmail_sender import EmailDraft
from src.email.email_workflow import EmailSendWorkflow

def main():
    app = QApplication(sys.argv)

    draft = EmailDraft(
        recipient=EXPECTED_EMAIL,
        subject="NEXA Phase 9 Approval Test",
        body=(
            "This is a controlled test of NEXA's "
            "human-in-the-loop email sending workflow."
        )
    )

    workflow = EmailSendWorkflow(draft)
    dialog = EmailPreviewDialog(draft)

    result = dialog.exec()

    reviewed_draft = (
        dialog.approved_draft
        if result == QDialog.DialogCode.Accepted
        else None
    )

    try:
        outcome = workflow.complete_review(reviewed_draft)

        print("\nWORKFLOW RESULT")
        print("=" * 50)
        print("Status:", outcome["status"])
        print("Workflow state:", workflow.state)

        if outcome["status"] == "sent":
            print("Message ID:", outcome["message_id"])
            print("Recipient:", outcome["recipient"])
            print("Subject:", outcome["subject"])

        try:
            workflow.complete_review(reviewed_draft)
            print("FAIL: Repeated execution was allowed.")
        except PermissionError:
            print("PASS: Repeated execution blocked.")

    except Exception as error:
        print("Workflow error:", error)
        print("Workflow state:", workflow.state)
        print("Check Gmail before attempting another send.")

if __name__ == "__main__":
    main()