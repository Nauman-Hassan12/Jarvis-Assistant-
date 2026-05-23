# core/event_bus/bus.py

import asyncio
from collections import defaultdict
from typing import Callable, Any
import structlog

logger = structlog.get_logger(__name__)

class EventBus:
    """
    Async publish/subscribe event bus. All inter-module communication
    in JARVIS goes through this class. Modules never import each other directly.

    Usage:
        bus = EventBus()
        bus.subscribe("MY_EVENT", my_async_handler)
        await bus.emit("MY_EVENT", {"key": "value"})
    """

    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)

    def subscribe(self, event: str, handler: Callable) -> None:
        """Register an async handler for an event type."""
        if not asyncio.iscoroutinefunction(handler):
            raise TypeError(f"Handler for '{event}' must be an async function (async def).")
        self._subscribers[event].append(handler)
        logger.debug("event_subscribed", event_type=event, handler=handler.__qualname__)

    async def emit(self, event: str, payload: dict | None = None) -> None:
        """
        Fire an event. All registered handlers are called concurrently.
        Handlers that raise exceptions are caught and logged — they do not
        crash the emitter or other handlers.
        """
        payload = payload or {}
        handlers = self._subscribers.get(event, [])

        if not handlers:
            logger.debug("event_no_subscribers", event_type=event)
            return

        logger.debug("event_emitting", event_type=event, payload=payload,
                     subscriber_count=len(handlers))

        async def safe_call(handler: Callable) -> None:
            try:
                await handler(payload)
            except Exception as e:
                logger.error("event_handler_error",
                             event_type=event,
                             handler=handler.__qualname__,
                             error=str(e),
                             exc_info=True)

        await asyncio.gather(*[safe_call(h) for h in handlers])