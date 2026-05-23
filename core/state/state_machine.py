# core/state/state_machine.py

from enum import Enum, auto
import structlog

logger = structlog.get_logger(__name__)

class State(Enum):
    IDLE = auto()
    LISTENING = auto()
    VERIFYING = auto()
    THINKING = auto()
    EXECUTING = auto()
    RESPONDING = auto()
    ERROR = auto()

class InvalidTransitionError(Exception):
    def __init__(self, from_state: State, to_state: State):
        super().__init__(f"Invalid transition: {from_state.name} → {to_state.name}")
        self.from_state = from_state
        self.to_state = to_state

class StateMachine:
    VALID_TRANSITIONS: dict[State, list[State]] = {
        State.IDLE:       [State.LISTENING, State.THINKING],
        State.LISTENING:  [State.VERIFYING, State.ERROR],
        State.VERIFYING:  [State.THINKING, State.IDLE, State.ERROR],
        State.THINKING:   [State.EXECUTING, State.ERROR],
        State.EXECUTING:  [State.RESPONDING, State.ERROR],
        State.RESPONDING: [State.IDLE],
        State.ERROR:      [State.IDLE],
    }

    def __init__(self, event_bus):
        self.current: State = State.IDLE
        self._bus = event_bus

    async def transition(self, new_state: State) -> None:
        """
        Transitions to new_state if valid. Raises InvalidTransitionError if not.
        Always emits STATE_CHANGED on success.
        """
        allowed = self.VALID_TRANSITIONS.get(self.current, [])
        if new_state not in allowed:
            raise InvalidTransitionError(self.current, new_state)

        logger.info("state_transition",
                    from_state=self.current.name,
                    to_state=new_state.name)
        self.current = new_state
        await self._bus.emit("STATE_CHANGED", {"state": new_state.name})

    async def force_idle(self) -> None:
        """Emergency reset. Used by orchestrator after unhandled errors."""
        self.current = State.IDLE
        await self._bus.emit("STATE_CHANGED", {"state": State.IDLE.name})