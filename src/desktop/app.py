import sys
import threading
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont, QFontMetrics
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
    QSizePolicy,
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
        request.event.wait()
        return request.approved


class MessageBubble(QFrame):
    """Responsive chat bubble with complete text wrapping."""

    def __init__(self, sender: str, content: str):
        super().__init__()
        self.sender = sender
        self.content = content
        styles = {
            "You": "userMessage",
            "System": "systemMessage",
        }
        self.setObjectName(
            styles.get(sender, "message")
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )
        self.bubble_layout = QVBoxLayout(self)
        self.bubble_layout.setContentsMargins(
            13, 10, 13, 12
        )
        self.bubble_layout.setSpacing(6)
        self.heading = QLabel(sender.upper())
        self.heading.setObjectName("sender")
        self.body = QLabel(content)
        self.body.setWordWrap(True)
        self.body.setTextFormat(
            Qt.TextFormat.PlainText
        )
        self.body.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.body.setAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignTop
        )
        self.bubble_layout.addWidget(self.heading)
        self.bubble_layout.addWidget(self.body)

    def update_size(self, available_width: int):
        """Calculate bubble width and height from its content."""
        self.ensurePolished()
        self.body.ensurePolished()
        self.heading.ensurePolished()
        available_width = max(80, available_width)
        metrics = QFontMetrics(self.body.font())
        lines = self.content.splitlines() or [""]
        natural_width = max(
            metrics.horizontalAdvance(line)
            for line in lines
        )
        heading_width = self.heading.sizeHint().width()
        horizontal_padding = 30
        preferred_width = max(
            natural_width + horizontal_padding,
            heading_width + horizontal_padding,
            110,
        )
        bubble_width = min(
            preferred_width,
            available_width,
        )
        text_width = max(
            30,
            bubble_width - horizontal_padding,
        )
        self.setFixedWidth(bubble_width)
        self.body.setFixedWidth(text_width)
        text_height = self.body.heightForWidth(
            text_width
        )
        if text_height < 0:
            text_height = metrics.lineSpacing()
        text_height = max(
            text_height,
            metrics.lineSpacing(),
        )
        self.body.setFixedHeight(
            text_height + 4
        )
        self.setFixedHeight(
            self.heading.sizeHint().height()
            + self.body.height()
            + 30
        )
        self.updateGeometry()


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
            QMainWindow, QDialog, QMessageBox {
                background: #090E17;
            }
            QWidget {
                color: #E8F1FA;
                font-family: Arial;
                font-size: 13px;
            }
            QLabel {
                background: transparent;
            }
            QLabel#title {
                color: #00D9FF;
                font-size: 30px;
                font-weight: bold;
            }
            QLabel#subtitle, QLabel#muted {
                color: #91A5BB;
                font-size: 11px;
            }
            QLabel#sectionTitle {
                color: #00D9FF;
                font-size: 12px;
                font-weight: bold;
            }
            QLabel#modelValue {
                color: #E8F1FA;
                background: #1B2A40;
                border-radius: 8px;
                padding: 12px;
            }
            QLabel#toolLabel {
                color: #B9CADD;
                padding: 6px 2px;
            }
            QFrame#panel {
                background: #111B2B;
                border: 1px solid #25364B;
                border-radius: 16px;
            }
            QFrame#message {
                background: #182638;
                border: 1px solid #293E53;
                border-radius: 14px;
            }
            QFrame#userMessage {
                background: #12394A;
                border: 1px solid #236477;
                border-radius: 14px;
            }
            QFrame#systemMessage {
                background: #34232D;
                border: 1px solid #784454;
                border-radius: 14px;
            }
            QLabel#sender {
                color: #00D9FF;
                font-size: 11px;
                font-weight: bold;
            }
            QLineEdit {
                background: #090E17;
                border: 1px solid #30445C;
                border-radius: 12px;
                padding: 12px;
                selection-background-color: #236477;
            }
            QLineEdit:focus {
                border: 1px solid #00D9FF;
            }
            QPushButton {
                background: #00D9FF;
                color: #090E17;
                border: 1px solid #00D9FF;
                border-radius: 10px;
                padding: 10px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #69E8FF;
            }
            QPushButton:pressed {
                background: #009AB8;
            }
            QPushButton:disabled {
                background: #263547;
                color: #8494A6;
                border-color: #263547;
            }
            QPushButton#modeButton,
            QPushButton#cancelButton {
                background: #182638;
                color: #D4E4F3;
                border: 1px solid #344B62;
            }
            QPushButton#modeButton:hover,
            QPushButton#cancelButton:hover {
                background: #263D52;
                border-color: #00D9FF;
            }
            QPushButton#modeButton:disabled {
                color: #73869B;
            }
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollArea > QWidget > QWidget {
                background: transparent;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #39536B;
                border-radius: 2px;
                min-height: 24px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
            QMessageBox QLabel {
                color: #E8F1FA;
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
        title_area.setSpacing(4)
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
            "color: #65E0B5; font-weight: bold;"
        )
        header.addWidget(self.status)
        self.clear_button = QPushButton("Clear Chat")
        self.clear_button.setObjectName("modeButton")
        self.clear_button.clicked.connect(
            self.clear_chat
        )
        header.addWidget(self.clear_button)
        self.mode_button = QPushButton("Compact Mode")
        self.mode_button.setObjectName("modeButton")
        self.mode_button.clicked.connect(
            self.toggle_mode
        )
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
        system_layout = QVBoxLayout(
            self.system_panel
        )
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
        self.model_value.setObjectName("modelValue")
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
            tool_label.setObjectName("toolLabel")
            tool_label.setWordWrap(True)
            system_layout.addWidget(tool_label)
        system_layout.addStretch()
        self.system_panel.setFixedWidth(215)
        self.dashboard_row.addWidget(
            self.system_panel
        )
        # CENTRE PANEL: CHAT
        self.chat_panel = self.create_panel()
        chat_panel_layout = QVBoxLayout(
            self.chat_panel
        )
        chat_panel_layout.setContentsMargins(
            14, 16, 14, 14
        )
        chat_panel_layout.setSpacing(12)
        self.chat_title = QLabel("CONVERSATION")
        self.chat_title.setObjectName("sectionTitle")
        chat_panel_layout.addWidget(self.chat_title)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(
            self.chat_container
        )
        self.chat_layout.setContentsMargins(
            2, 4, 8, 4
        )
        self.chat_layout.setSpacing(12)
        self.chat_layout.addStretch()
        self.scroll.setWidget(self.chat_container)
        chat_panel_layout.addWidget(self.scroll)
        self.scroll.viewport().installEventFilter(self)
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
        activity_layout = QVBoxLayout(
            self.activity_panel
        )
        activity_layout.setContentsMargins(
            16, 18, 16, 18
        )
        activity_layout.setSpacing(12)
        activity_title = QLabel("TOOL ACTIVITY")
        activity_title.setObjectName("sectionTitle")
        activity_layout.addWidget(activity_title)
        self.activity_scroll = QScrollArea()
        self.activity_scroll.setWidgetResizable(True)
        self.activity_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.activity_container = QWidget()
        self.activity_items = QVBoxLayout(
            self.activity_container
        )
        self.activity_items.setContentsMargins(
            0, 4, 6, 4
        )
        self.activity_items.setSpacing(10)
        self.activity_items.addStretch()
        self.activity_scroll.setWidget(
            self.activity_container
        )
        activity_layout.addWidget(
            self.activity_scroll
        )
        self.activity_panel.setFixedWidth(240)
        self.dashboard_row.addWidget(
            self.activity_panel
        )
        self.main_layout.addLayout(
            self.dashboard_row, 1
        )

    # RESPONSIVE CHAT MESSAGES
    def get_message_width(self):
        viewport_width = self.scroll.viewport().width()
        if viewport_width <= 100:
            viewport_width = (
                350 if self.compact_mode else 500
            )
        width_ratio = (
            0.90 if self.compact_mode else 0.85
        )
        return max(
            80,
            min(
                int((viewport_width - 24) * width_ratio),
                340 if self.compact_mode else 700,
            )
        )

    def update_message_sizes(self):
        if not hasattr(self, "scroll"):
            return
        available_width = self.get_message_width()
        for _, _, bubble in self.messages:
            bubble.update_size(available_width)
        self.chat_layout.invalidate()
        self.chat_layout.activate()
        self.chat_container.updateGeometry()

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent
        if (
                hasattr(self, "scroll")
                and watched is self.scroll.viewport()
                and event.type() == QEvent.Type.Resize
        ):
            QTimer.singleShot(
                0,
                self.update_message_sizes,
            )
        return super().eventFilter(watched, event)

    def add_message(self, sender: str, content: str):
        bubble = MessageBubble(sender, content)
        alignment = (
            Qt.AlignmentFlag.AlignRight
            if sender == "You"
            else Qt.AlignmentFlag.AlignLeft
        )
        self.chat_layout.insertWidget(
            self.chat_layout.count() - 1,
            bubble,
            0,
            alignment,
        )
        self.messages.append(
            (sender, content, bubble)
        )
        bubble.update_size(
            self.get_message_width()
        )
        QTimer.singleShot(
            0,
            self.update_message_sizes
        )
        QTimer.singleShot(
            50,
            self.scroll_to_bottom
        )

    # TOOL ACTIVITY
    def add_tool_event(self, name: str, result: str):
        self.tool_events.append(
            (name, result)
        )
        item = QFrame()
        item.setObjectName("message")
        layout = QVBoxLayout(item)
        layout.setContentsMargins(
            10, 10, 10, 10
        )
        layout.setSpacing(6)
        heading = QLabel(
            name.replace("_", " ").upper()
        )
        heading.setObjectName("sender")
        heading.setWordWrap(True)
        body = QLabel(result)
        body.setWordWrap(True)
        body.setTextFormat(
            Qt.TextFormat.PlainText
        )
        body.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        body.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Minimum,
        )
        layout.addWidget(heading)
        layout.addWidget(body)
        self.activity_items.insertWidget(
            self.activity_items.count() - 1,
            item
        )
        QTimer.singleShot(
            50,
            self.scroll_activity_to_bottom
        )

    def scroll_to_bottom(self):
        scrollbar = self.scroll.verticalScrollBar()
        scrollbar.setValue(
            scrollbar.maximum()
        )

    def scroll_activity_to_bottom(self):
        scrollbar = (
            self.activity_scroll.verticalScrollBar()
        )
        scrollbar.setValue(
            scrollbar.maximum()
        )

    def set_status(self, text: str, color: str):
        self.status.setText(text)
        self.status.setStyleSheet(
            f"color: {color}; font-weight: bold;"
        )

    # ASSISTANT REQUESTS
    def send_message(self):
        prompt = self.input.text().strip()
        if not prompt or self.worker is not None:
            return
        self.input.clear()
        self.add_message("You", prompt)
        self.input.setEnabled(False)
        self.send_button.setEnabled(False)
        self.clear_button.setEnabled(False)
        self.set_status(
            "Thinking...",
            "#E5C58D"
        )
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

    # ACTION APPROVAL
    def handle_approval_request(
            self,
            description: str,
            request: ApprovalRequest,
    ):
        self.set_status(
            "Awaiting approval...",
            "#E5C58D",
        )
        try:
            dialog = QMessageBox(self)
            dialog.setWindowTitle(
                "NEXA - Action Approval"
            )
            dialog.setTextFormat(
                Qt.TextFormat.PlainText
            )
            dialog.setText(description)
            dialog.setIcon(
                QMessageBox.Icon.Question
            )
            allow_button = dialog.addButton(
                "Allow",
                QMessageBox.ButtonRole.AcceptRole,
            )
            cancel_button = dialog.addButton(
                "Cancel",
                QMessageBox.ButtonRole.RejectRole,
            )
            cancel_button.setObjectName(
                "cancelButton"
            )
            dialog.setDefaultButton(cancel_button)
            dialog.setEscapeButton(cancel_button)
            dialog.exec()
            request.approved = (
                    dialog.clickedButton() is allow_button
            )
        finally:
            request.event.set()
        self.set_status(
            "Thinking...",
            "#E5C58D",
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
            "#FF8F8F",
        )

    def worker_finished(self):
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()
        self.input.setEnabled(True)
        self.send_button.setEnabled(True)
        self.clear_button.setEnabled(True)
        if self.status.text() != "Error":
            self.set_status(
                "Ready",
                "#65E0B5",
            )
        self.input.setFocus()

    # CLEAR CONVERSATION
    def clear_chat(self):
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
        for _, _, bubble in self.messages:
            self.chat_layout.removeWidget(bubble)
            bubble.hide()
            bubble.deleteLater()
        self.messages.clear()
        while self.activity_items.count() > 1:
            item = self.activity_items.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self.tool_events.clear()
        self.add_message(
            "NEXA",
            "Conversation cleared. How can I help?",
        )
        self.set_status(
            "Ready",
            "#65E0B5",
        )

    # WINDOW MODES
    def toggle_mode(self):
        if self.compact_mode:
            self.expand_window()
        else:
            self.enable_compact_mode()

    def enable_compact_mode(self):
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
            0,
            self.update_message_sizes
        )
        QTimer.singleShot(
            50,
            self.scroll_to_bottom
        )

    def expand_window(self):
        self.compact_mode = False
        self.setWindowFlag(
            Qt.WindowType.WindowStaysOnTopHint,
            False,
        )
        self.setMaximumSize(
            16777215, 16777215
        )
        self.setMinimumSize(850, 500)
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
        if self.full_geometry is not None:
            self.setGeometry(self.full_geometry)
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(
            0,
            self.update_message_sizes
        )
        QTimer.singleShot(
            50,
            self.scroll_to_bottom
        )

    # SAFE APPLICATION CLOSING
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
    app.setFont(
        QFont("Arial", 12)
    )
    window = NexaWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
