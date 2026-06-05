"""
Core data models, enums, and state managers for the Ambitio Voice Sales Agent.
"""

from .enums import (
    EducationLevel,
    Timeline,
    BudgetRange,
    IntentType,
    ConversationPhase,
    OutcomeType,
    VADState,
)

from .data_models import (
    QualificationData,
    ConversationContext,
    Turn,
    Intent,
    VADResult,
    EndpointDecision,
    PipelineMetrics,
    ConversationOutcome,
    Appointment,
    Activity,
)

from .state_manager import RedisStateStore, StateManager

__all__ = [
    # Enums
    "EducationLevel",
    "Timeline",
    "BudgetRange",
    "IntentType",
    "ConversationPhase",
    "OutcomeType",
    "VADState",
    # Data Models
    "QualificationData",
    "ConversationContext",
    "Turn",
    "Intent",
    "VADResult",
    "EndpointDecision",
    "PipelineMetrics",
    "ConversationOutcome",
    "Appointment",
    "Activity",
    # State Managers
    "RedisStateStore",
    "StateManager"
]
