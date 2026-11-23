
import sys
import threading

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.llm import (
    generate_response,
    clear_conversation_history,
    MODEL_NAME,
)
from src.tools.registry import AVAILABLE_TOOLS


class ApprovalRequest:
    """Share an approval decision between GUI and worker."""

    def __init__(self):
        self.event = threading.Event()
        self.approved = False


class AssistantWorker(QThread):
    """Run the assistant without blocking the interface."""

    response_ready = Signal(str)
    error_occurred = Signal(str)
    tool_executed = Signal(str, str)
    approval_requested = Signal(str, object)

    def __init__(self, prompt: str):
        super().__init__()
        self.prompt = prompt

    def run(self):
        try:
            response = generate_response(
                self.prompt,
                on_tool_call=self.report_tool,
                request_approval=self.request_permission,
            )

            self.response_ready.emit(response)

        except Exception as error:
            self.error_occurred.emit(
                f"{type(error).__name__}: {error}"
            )

    def report_tool(self, name: str, result: str):
        self.tool_executed.emit(name, result)

    def request_permission(self, description: str) -> bool:
        request = ApprovalRequest()

        self.approval_requested.emit(
            description,
            request,
        )

        # This wait happens in the worker thread,
        # never in the GUI thread.
        request.event.wait()

        return request.approved


class NexaWindow(QMainWindow):
    """NEXA dashboard with compact floating mode."""

    def __init__(self):
        super().__init__()

        self.worker = None
        self.messages = []
        self.tool_events = []
        self.compact_mode = False
        self.full_geometry = None

        self.setWindowTitle(
            "NEXA | Neural Executive Assistant"
        )

        self.resize(1100, 700)
        self.setMinimumSize(850, 500)

        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #10131c;
                color: #f0f2f7;
                font-family: Arial;
            }

            QLabel#title {
                font-size: 25px;
                font-weight: bold;
                color: #b8a4ff;
            }

            QLabel#subtitle {
                color: #9298ad;
                font-size: 12px;
            }

            QLabel#sectionTitle {
                color: #b8a4ff;
                font-size: 12px;
                font-weight: bold;
            }

            QLabel#muted {
                color: #9298ad;
                font-size: 12px;
            }

            QLabel#message {
                background-color: #242b3c;
                border-radius: 12px;
                padding: 12px;
                font-size: 13px;
            }

            QFrame#panel {
                background-color: #1a2030;
                border: 1px solid #30384c;
                border-radius: 14px;
            }

            QLineEdit {
                background-color: #1c2231;
                border: 1px solid #353c50;
                border-radius: 10px;
                padding: 12px;
                font-size: 13px;
                color: white;
            }

            QLineEdit:focus {
                border: 1px solid #a58cff;
            }

            QPushButton {
                background-color: #8264d8;
                border: none;
                border-radius: 10px;
                padding: 12px 18px;
                color: white;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #9679ec;
            }

            QPushButton:disabled {
                background-color: #48435e;
            }

            QPushButton#modeButton {
                background-color: #252b3b;
                border: 1px solid #454d64;
            }

            QPushButton#modeButton:hover {
                background-color: #353d52;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)

        self.main_layout = QVBoxLayout(central)
        self.main_layout.setContentsMargins(
            20, 20, 20, 20
        )
        self.main_layout.setSpacing(16)

        self.build_header()
        self.build_dashboard()

        self.add_message(
            "NEXA",
            "Neural Executive Assistant is online. "
            "How can I help?"
        )

    def build_header(self):
        header = QHBoxLayout()

        title_area = QVBoxLayout()

        self.title = QLabel("NEXA")
        self.title.setObjectName("title")
        title_area.addWidget(self.title)

        self.subtitle = QLabel(
            "Neural Executive Assistant | Local AI"
        )
        self.subtitle.setObjectName("subtitle")
        title_area.addWidget(self.subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.status = QLabel("Ready")
        self.status.setStyleSheet(
            "color: #8fd9b6; font-weight: bold;"
        )
        header.addWidget(self.status)

        self.clear_button = QPushButton("Clear Chat")
        self.clear_button.setObjectName("modeButton")
        self.clear_button.clicked.connect(self.clear_chat)
        header.addWidget(self.clear_button)

        self.mode_button = QPushButton("Compact Mode")
        self.mode_button.setObjectName("modeButton")
        self.mode_button.clicked.connect(self.toggle_mode)
        header.addWidget(self.mode_button)

        self.main_layout.addLayout(header)

    def create_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        return panel

    def build_dashboard(self):
        self.dashboard_row = QHBoxLayout()
        self.dashboard_row.setSpacing(12)

        # LEFT PANEL: SYSTEM
        self.system_panel = self.create_panel()

        system_layout = QVBoxLayout(self.system_panel)
        system_layout.setContentsMargins(
            16, 18, 16, 18
        )
        system_layout.setSpacing(12)

        system_title = QLabel("SYSTEM")
        system_title.setObjectName("sectionTitle")
        system_layout.addWidget(system_title)

        model_label = QLabel("LOCAL MODEL")
        model_label.setObjectName("muted")
        system_layout.addWidget(model_label)

        self.model_value = QLabel(MODEL_NAME)
        self.model_value.setWordWrap(True)
        system_layout.addWidget(self.model_value)

        tool_count = QLabel(
            f"REGISTERED TOOLS: {len(AVAILABLE_TOOLS)}"
        )
        tool_count.setObjectName("sectionTitle")
        system_layout.addWidget(tool_count)

        for tool_name in AVAILABLE_TOOLS:
            tool_label = QLabel(
                tool_name.replace("_", " ").title()
            )
            tool_label.setWordWrap(True)
            system_layout.addWidget(tool_label)

        system_layout.addStretch()

        self.system_panel.setFixedWidth(215)
        self.dashboard_row.addWidget(self.system_panel)

        # CENTRE PANEL: CHAT
        self.chat_panel = self.create_panel()

        chat_panel_layout = QVBoxLayout(self.chat_panel)
        chat_panel_layout.setContentsMargins(
            14, 16, 14, 14
        )
        chat_panel_layout.setSpacing(12)

        self.chat_title = QLabel("CONVERSATION")
        self.chat_title.setObjectName("sectionTitle")
        chat_panel_layout.addWidget(self.chat_title)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(
            self.chat_container
        )
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()

        self.scroll.setWidget(self.chat_container)
        chat_panel_layout.addWidget(self.scroll)

        input_row = QHBoxLayout()

        self.input = QLineEdit()
        self.input.setPlaceholderText(
            "Ask NEXA anything..."
        )
        self.input.returnPressed.connect(
            self.send_message
        )
        input_row.addWidget(self.input)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(
            self.send_message
        )
        input_row.addWidget(self.send_button)

        chat_panel_layout.addLayout(input_row)

        self.dashboard_row.addWidget(
            self.chat_panel, 1
        )

        # RIGHT PANEL: TOOL ACTIVITY
        self.activity_panel = self.create_panel()

        activity_layout = QVBoxLayout(self.activity_panel)
        activity_layout.setContentsMargins(
            16, 18, 16, 18
        )
        activity_layout.setSpacing(12)

        activity_title = QLabel("TOOL ACTIVITY")
        activity_title.setObjectName("sectionTitle")
        activity_layout.addWidget(activity_title)

        self.activity_scroll = QScrollArea()
        self.activity_scroll.setWidgetResizable(True)

        self.activity_container = QWidget()
        self.activity_items = QVBoxLayout(
            self.activity_container
        )
        self.activity_items.setSpacing(10)
        self.activity_items.addStretch()

        self.activity_scroll.setWidget(
            self.activity_container
        )
        activity_layout.addWidget(self.activity_scroll)

        self.activity_panel.setFixedWidth(240)
        self.dashboard_row.addWidget(
            self.activity_panel
        )

        self.main_layout.addLayout(
            self.dashboard_row, 1
        )

    def add_message(self, sender: str, content: str):
        label = QLabel(f"{sender}\n{content}")

        label.setObjectName("message")
        label.setWordWrap(True)
        label.setTextFormat(
            Qt.TextFormat.PlainText
        )
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        label.setMaximumWidth(
            340 if self.compact_mode else 700
        )

        self.chat_layout.insertWidget(
            self.chat_layout.count() - 1,
            label
        )

        self.messages.append(
            (sender, content, label)
        )

        QTimer.singleShot(
            0, self.scroll_to_bottom
        )

    def add_tool_event(self, name: str, result: str):
        self.tool_events.append((name, result))

        item = QLabel(f"{name}\n{result}")
        item.setWordWrap(True)
        item.setTextFormat(
            Qt.TextFormat.PlainText
        )
        item.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        item.setStyleSheet("""
            background-color: #252d40;
            border: 1px solid #3a455e;
            border-radius: 10px;
            padding: 10px;
            font-size: 12px;
        """)

        self.activity_items.insertWidget(
            self.activity_items.count() - 1,
            item
        )

        QTimer.singleShot(
            0, self.scroll_activity_to_bottom
        )

    def scroll_to_bottom(self):
        scrollbar = self.scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def scroll_activity_to_bottom(self):
        scrollbar = self.activity_scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def set_status(self, text: str, color: str):
        self.status.setText(text)
        self.status.setStyleSheet(
            f"color: {color}; font-weight: bold;"
        )

    def send_message(self):
        prompt = self.input.text().strip()

        if not prompt or self.worker is not None:
            return

        self.input.clear()
        self.add_message("You", prompt)

        self.input.setEnabled(False)
        self.send_button.setEnabled(False)
        self.clear_button.setEnabled(False)

        self.set_status("Thinking...", "#e5c58d")

        self.worker = AssistantWorker(prompt)

        self.worker.response_ready.connect(
            self.handle_response
        )
        self.worker.error_occurred.connect(
            self.handle_error
        )
        self.worker.tool_executed.connect(
            self.add_tool_event
        )
        self.worker.approval_requested.connect(
            self.handle_approval_request
        )
        self.worker.finished.connect(
            self.worker_finished
        )

        self.worker.start()

    def handle_approval_request(
        self,
        description: str,
        request: ApprovalRequest,
    ):
        """Ask permission on the main GUI thread."""

        self.set_status(
            "Awaiting approval...",
            "#e5c58d",
        )

        try:
            dialog = QMessageBox(self)

            dialog.setWindowTitle(
                "NEXA - Action Approval"
            )
            dialog.setText(description)
            dialog.setIcon(
                QMessageBox.Icon.Question
            )

            allow_button = dialog.addButton(
                "Allow",
                QMessageBox.ButtonRole.AcceptRole,
            )

            dialog.addButton(
                "Cancel",
                QMessageBox.ButtonRole.RejectRole,
            )

            dialog.setDefaultButton(
                QMessageBox.StandardButton.NoButton
            )

            dialog.exec()

            request.approved = (
                dialog.clickedButton() is allow_button
            )

        finally:
            # Always release the waiting worker.
            request.event.set()

        self.set_status(
            "Thinking...",
            "#e5c58d",
        )

    def handle_response(self, response: str):
        self.add_message("NEXA", response)

    def handle_error(self, error: str):
        self.add_message(
            "System",
            f"NEXA encountered an error:\n{error}",
        )

        self.set_status(
            "Error",
            "#ff8f8f",
        )

    def worker_finished(self):
        self.worker = None

        self.input.setEnabled(True)
        self.send_button.setEnabled(True)
        self.clear_button.setEnabled(True)

        if self.status.text() != "Error":
            self.set_status(
                "Ready",
                "#8fd9b6",
            )

        self.input.setFocus()

    def clear_chat(self):
        """Clear visible chat, activity, and AI memory."""

        if self.worker is not None:
            QMessageBox.information(
                self,
                "NEXA",
                "Please wait for the current response.",
            )
            return

        confirmation = QMessageBox.question(
            self,
            "Clear Conversation",
            "Clear the conversation and tool activity?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if confirmation != QMessageBox.StandardButton.Yes:
            return

        clear_conversation_history()

        for _, _, label in self.messages:
            self.chat_layout.removeWidget(label)
            label.deleteLater()

        self.messages.clear()

        while self.activity_items.count() > 1:
            item = self.activity_items.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self.tool_events.clear()

        self.add_message(
            "NEXA",
            "Conversation cleared. How can I help?",
        )

        self.set_status(
            "Ready",
            "#8fd9b6",
        )

    def toggle_mode(self):
        if self.compact_mode:
            self.expand_window()
        else:
            self.enable_compact_mode()

    def enable_compact_mode(self):
        """Switch to compact floating mode."""

        self.full_geometry = self.geometry()
        self.compact_mode = True

        self.system_panel.hide()
        self.activity_panel.hide()
        self.chat_title.hide()

        self.setMinimumSize(380, 420)
        self.setMaximumSize(440, 600)

        self.setWindowFlag(
            Qt.WindowType.WindowStaysOnTopHint,
            True,
        )

        self.mode_button.setText("Expand")
        self.clear_button.hide()
        self.subtitle.hide()

        self.main_layout.setContentsMargins(
            10, 12, 10, 12
        )

        self.title.setStyleSheet(
            "font-size: 19px;"
        )

        for _, _, label in self.messages:
            label.setMaximumWidth(340)

        self.resize(420, 500)
        self.show()

        screen = self.screen()

        if screen:
            available = screen.availableGeometry()

            self.move(
                available.right() - self.width() - 20,
                available.bottom() - self.height() - 20,
            )

        self.raise_()
        self.activateWindow()

        QTimer.singleShot(
            0, self.scroll_to_bottom
        )

    def expand_window(self):
        """Restore the expanded dashboard."""

        self.compact_mode = False

        self.setWindowFlag(
            Qt.WindowType.WindowStaysOnTopHint,
            False,
        )

        self.setMinimumSize(850, 500)
        self.setMaximumSize(
            16777215, 16777215
        )

        self.system_panel.show()
        self.activity_panel.show()
        self.chat_title.show()

        self.mode_button.setText("Compact Mode")
        self.clear_button.show()
        self.subtitle.show()

        self.main_layout.setContentsMargins(
            20, 20, 20, 20
        )

        self.title.setStyleSheet("")

        for _, _, label in self.messages:
            label.setMaximumWidth(700)

        if self.full_geometry is not None:
            self.setGeometry(self.full_geometry)

        self.show()
        self.raise_()
        self.activateWindow()

        QTimer.singleShot(
            0, self.scroll_to_bottom
        )

    def closeEvent(self, event):
        if (
            self.worker is not None
            and self.worker.isRunning()
        ):
            event.ignore()

            QMessageBox.information(
                self,
                "NEXA",
                "Please wait for the current request "
                "to finish before closing.",
            )
            return

        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Arial", 12))

    window = NexaWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
