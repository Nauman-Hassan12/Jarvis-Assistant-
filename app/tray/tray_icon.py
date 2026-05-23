# app/tray/tray_icon.py

from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QObject, pyqtSlot

class TrayIcon(QObject):
    STATE_ICONS = {
        "IDLE":       "assets/icons/tray_idle.png",
        "LISTENING":  "assets/icons/tray_listening.png",
        "VERIFYING":  "assets/icons/tray_listening.png",
        "THINKING":   "assets/icons/tray_thinking.png",
        "EXECUTING":  "assets/icons/tray_executing.png",
        "RESPONDING": "assets/icons/tray_responding.png",
        "ERROR":      "assets/icons/tray_error.png",
    }

    def __init__(self, bus, qt_app=None):
        super().__init__()
        self._tray = QSystemTrayIcon()
        self._build_menu()
        self._tray.show()
        bus.subscribe("STATE_CHANGED", self.on_state_changed)

    def _build_menu(self):
        menu = QMenu()
        menu.addAction("Settings", self._open_settings)
        menu.addAction("Enroll Voice", self._start_enrollment)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        self._tray.setContextMenu(menu)

    async def on_state_changed(self, payload: dict):
        state = payload["state"]
        icon_path = self.STATE_ICONS.get(state, self.STATE_ICONS["IDLE"])
        self._tray.setIcon(QIcon(icon_path))
        self._tray.setToolTip(f"JARVIS — {state}")

    def _open_settings(self):
        pass

    def _start_enrollment(self):
        pass