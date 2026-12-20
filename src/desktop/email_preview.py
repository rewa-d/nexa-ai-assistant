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
        self.resize(600, 550)
        self.setMinimumSize(550, 500)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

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
        self.body_input.setMinimumHeight(180)

        self.body_input.setStyleSheet("""
            QPlainTextEdit {
                background-color: #0B111C;
                color: #E6EDF3;
                border: 1px solid #294357;
                border-radius: 10px;
                padding: 12px;
                font-size: 13px;
                selection-background-color: #00CFEF;
                selection-color: #0B111C;
            }

            QPlainTextEdit:focus {
                border: 1px solid #00CFEF;
            }

            QScrollBar:vertical {
                background: #0B111C;
                width: 8px;
                margin: 4px 0;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background: #294357;
                min-height: 25px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical:hover {
                background: #00CFEF;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        layout.addWidget(self.body_input, 1)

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