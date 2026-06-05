"""
Enums for the Ambitio Voice Sales Agent.
"""

from enum import Enum


class EducationLevel(Enum):
    """Education level of the prospect."""
    HIGH_SCHOOL = "high_school"
    BACHELORS = "bachelors"
    MASTERS = "masters"
    OTHER = "other"


class Timeline(Enum):
    """Application timeline for the prospect."""
    IMMEDIATE = "immediate"
    THREE_MONTHS = "three_months"
    SIX_MONTHS = "six_months"
    ONE_YEAR = "one_year"
    EXPLORING = "exploring"


class BudgetRange(Enum):
    """Budget range for education consulting services."""
    UNDER_1K = "under_1k"
    ONE_K_TO_3K = "1k_3k"
    THREE_K_TO_5K = "3k_5k"
    FIVE_K_PLUS = "5k_plus"
    NOT_SURE = "not_sure"


class IntentType(Enum):
    """Types of intents that can be extracted from prospect utterances."""
    PROVIDE_INFO = "provide_info"
    ASK_QUESTION = "ask_question"
    EXPRESS_CONCERN = "express_concern"
    SHOW_INTEREST = "show_interest"
    REQUEST_SCHEDULE = "request_schedule"
    END_CONVERSATION = "end_conversation"
    OFF_TOPIC = "off_topic"
    AFFIRMATIVE = "affirmative"
    NEGATIVE = "negative"


class ConversationPhase(Enum):
    """Phases of the conversation flow."""
    GREETING = "greeting"
    QUALIFYING = "qualifying"
    PRESENTING = "presenting"
    OBJECTION_HANDLING = "objection_handling"
    SCHEDULING = "scheduling"
    CLOSING = "closing"


class OutcomeType(Enum):
    """Possible outcomes of a conversation session."""
    SCHEDULED = "scheduled"
    DECLINED = "declined"
    INCOMPLETE = "incomplete"
    TECHNICAL_FAILURE = "technical_failure"


class VADState(Enum):
    """Voice Activity Detection states."""
    SPEAKING = "speaking"
    SILENT = "silent"
    NOISE = "noise"
