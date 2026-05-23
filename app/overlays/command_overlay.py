# app/overlays/command_overlay.py

from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor

class CommandOverlay(QWidget):
    """
    Semi-transparent floating overlay shown during active interactions.
    Position: configurable. Default: bottom-right corner of primary screen.
    Size: 320×120 px.
    Visibility: hidden in IDLE state, visible in all other states.
    """

    STATUS_TEXT = {
        "LISTENING":  "Listening...",
        "VERIFYING":  "Verifying your voice...",
        "THINKING":   "Thinking...",
        "EXECUTING":  "Working on it...",
        "RESPONDING": "Done.",
        "ERROR":      "Something went wrong.",
    }

    def __init__(self, bus, config=None):
        super().__init__()
        auto_hide_sec = 3
        if config:
            auto_hide_sec = config.get("overlay_auto_hide_sec", 3)
        self._auto_hide_sec = auto_hide_sec
        self._hide_timer = QTimer()
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(320, 120)
        self._position_overlay()
        self._build_ui()

        bus.subscribe("STATE_CHANGED", self.on_state_changed)
        bus.subscribe("COMMAND_RECEIVED", self.on_command_received)
        bus.subscribe("TOOL_EXECUTION_COMPLETED", self.on_tool_completed)
        bus.subscribe("TOOL_EXECUTION_STARTED", self.on_tool_started)

    def _position_overlay(self):
        from PyQt6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 340, screen.height() - 160)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        self._status_label = QLabel("JARVIS — Online", self)
        self._status_label.setStyleSheet("color: white; font-size: 13px; font-weight: bold;")
        self._transcript_label = QLabel("Standing by...", self)
        self._transcript_label.setStyleSheet("color: #cccccc; font-size: 11px;")
        self._transcript_label.setWordWrap(True)
        layout.addWidget(self._status_label)
        layout.addWidget(self._transcript_label)
        self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(20, 20, 30, 210))  # Dark, semi-transparent
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 12, 12)

    async def on_state_changed(self, payload: dict):
        state = payload["state"]
        if state == "IDLE":
            self._hide_timer.start(self._auto_hide_sec * 1000)
        else:
            self._hide_timer.stop()
            self._status_label.setText(self.STATUS_TEXT.get(state, state))
            self.show()

    async def on_command_received(self, payload: dict):
        self._transcript_label.setText(f'"{payload["transcript"]}"')

    async def on_tool_started(self, payload: dict):
        self._status_label.setText(f'Running: {payload["tool_name"]}...')

    async def on_tool_completed(self, payload: dict):
        if payload["success"]:
            self._status_label.setText("Done.")
            self._transcript_label.setText(str(payload.get("result", "")))
        else:
            self._status_label.setText("Failed.")
            self._transcript_label.setText(str(payload.get("error", "")))