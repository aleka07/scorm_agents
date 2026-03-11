"""FSM state groups for bot conversation flows."""

from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    """Registration flow states."""

    waiting_for_contact = State()


class ConversationStates(StatesGroup):
    """General conversation states (used for routing guards)."""

    chatting = State()
