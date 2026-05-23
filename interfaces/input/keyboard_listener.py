import structlog

logger = structlog.get_logger(__name__)

class KeyboardListener:
    def __init__(self, bus, hotkey: str, bypass_verification: bool):
        self.bus = bus
        self.hotkey = hotkey
        self.bypass_verification = bypass_verification

    def start(self):
        logger.info("keyboard_listener_started", hotkey=self.hotkey)

    def stop(self):
        logger.info("keyboard_listener_stopped")
