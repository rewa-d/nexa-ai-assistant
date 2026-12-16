from dataclasses import replace
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QMessageBox
)
from src.email.gmail_auth import EXPECTED_EMAIL
from src.email.gmail_sender import (
    EmailDraft,
    validate_draft,
    MAX_BODY_LENGTH
)

class EmailPreviewDialog(QDialog):

    def __init__(self, draft: EmailDraft, parent=None):
        super().__init__(parent)

        self.original_draft = draft
        self.approved_draft = None

        self.setWindowTitle("NEXA | Email Approval")
        self.resize(600, 450)
        self.setModal(True)

        layout = QVBoxLayout(self)

        description = QLabel(
            "NEXA has prepared an email. Review it before sending."
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        for label, value in (
            ("From", EXPECTED_EMAIL),
            ("To", draft.recipient),
            ("Subject", draft.subject)
        ):
            layout.addWidget(QLabel(label))

            field = QLineEdit(value)
            field.setReadOnly(True)
            layout.addWidget(field)

        layout.addWidget(QLabel("Message"))

        self.body_input = QPlainTextEdit(draft.body)
        layout.addWidget(self.body_input)

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        cancel_button.setDefault(True)

        self.send_button = QPushButton("Approve && Send")
        self.send_button.setAutoDefault(False)
        self.send_button.clicked.connect(self.approve_draft)

        buttons.addWidget(cancel_button)
        buttons.addWidget(self.send_button)
        layout.addLayout(buttons)

        self.body_input.textChanged.connect(self.validate_body)
        self.validate_body()

    def validate_body(self):
        body = self.body_input.toPlainText()

        self.send_button.setEnabled(
            bool(body.strip())
            and len(body) <= MAX_BODY_LENGTH
        )

    def approve_draft(self):
        updated_draft = replace(
            self.original_draft,
            body=self.body_input.toPlainText()
        )

        try:
            validate_draft(updated_draft)
        except ValueError as error:
            QMessageBox.warning(
                self,
                "Invalid Draft",
                str(error)
            )
            return

        self.approved_draft = updated_draft
        self.accept()

    def reject(self):
        self.approved_draft = None
        super().reject()