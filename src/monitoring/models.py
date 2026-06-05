"""Data models for monitoring and logging."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional


class MetricType(Enum):
    """Types of metrics that can be collected."""
    LATENCY = "latency"
    CONVERSATION_EVENT = "conversation_event"
    OUTCOME = "outcome"
    ERROR = "error"
    SYSTEM = "system"


class LogLevel(Enum):
    """Log levels for structured logging."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ErrorLog:
    """
    Structured error log entry.
    
    Validates: Requirements 10.7
    """
    session_id: str
    error_type: str
    error_message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    component: Optional[str] = None  # e.g., "STT", "LLM", "TTS", "Network"
    conversation_context: Optional[Dict[str, Any]] = None
    stack_trace: Optional[str] = None
    severity: str = "error"  # "error", "warning", "critical"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert error log to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the error log
        """
        return {
            "session_id": self.session_id,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat(),
            "component": self.component,
            "conversation_context": self.conversation_context,
            "stack_trace": self.stack_trace,
            "severity": self.severity,
        }


@dataclass
class MetricEntry:
    """
    Generic metric entry for various types of measurements.
    
    Validates: Requirements 14.1
    """
    metric_type: MetricType
    metric_name: str
    value: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    session_id: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert metric entry to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the metric entry
        """
        return {
            "metric_type": self.metric_type.value,
            "metric_name": self.metric_name,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "session_id": self.session_id,
            "tags": self.tags,
            "metadata": self.metadata,
        }


@dataclass
class ConversationEvent:
    """
    Event that occurs during a conversation.
    
    Validates: Requirements 14.1
    """
    session_id: str
    event_type: str  # e.g., "phase_change", "objection_raised", "data_collected"
    event_data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert conversation event to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the conversation event
        """
        return {
            "session_id": self.session_id,
            "event_type": self.event_type,
            "event_data": self.event_data,
            "timestamp": self.timestamp.isoformat(),
        }
