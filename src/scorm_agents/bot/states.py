"""FSM state groups for bot conversation flows."""

from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    """Registration flow states."""

    waiting_for_contact = State()


class ConversationStates(StatesGroup):
    """General conversation states (used for routing guards)."""

    chatting = State()


class UploadStates(StatesGroup):
    """Document upload flow states."""

    collecting = State()  # user is uploading files, waiting for more or "done"


class LanguageStates(StatesGroup):
    """Language selection flow states.

    Flow: UploadStates.collecting → LanguageStates.selecting → SyllabusConfigStates.asking_hours
    """

    selecting = State()  # User choosing between Russian/Kazakh


class SyllabusConfigStates(StatesGroup):
    """Syllabus configuration flow states."""

    asking_hours = State()  # waiting for course duration
    asking_sections = State()  # waiting for section count


class StructureGuidanceStates(StatesGroup):
    """Structure guidance and approval workflow states.

    Flow: SyllabusConfigStates.asking_sections → collecting → reviewing → (modifying → reviewing loop) → approved
    """

    collecting = State()  # User entering guidance text or uploading file
    reviewing = State()  # User viewing proposed structure from Architect
    modifying = State()  # User requesting changes to proposed structure
