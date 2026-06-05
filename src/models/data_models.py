"""
Core data models for the Ambitio Voice Sales Agent.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from .enums import (
    BudgetRange,
    ConversationPhase,
    EducationLevel,
    IntentType,
    OutcomeType,
    Timeline,
)


@dataclass
class QualificationData:
    """
    Qualification data collected from the prospect during the conversation.
    
    Validates: Requirements 4.7, 9.1
    """
    session_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    education_level: Optional[EducationLevel] = None
    target_degree: Optional[str] = None
    target_countries: List[str] = field(default_factory=list)
    target_universities: List[str] = field(default_factory=list)
    timeline: Optional[Timeline] = None
    intended_start_date: Optional[str] = None
    budget_range: Optional[BudgetRange] = None
    primary_concerns: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def is_complete(self) -> bool:
        """
        Check if all required qualification fields are filled.
        
        Required fields: name, email, education_level, target_degree, timeline
        
        Returns:
            bool: True if all required fields are filled, False otherwise
        """
        required_fields = [
            self.name,
            self.email,
            self.education_level,
            self.target_degree,
            self.timeline
        ]
        return all(field is not None for field in required_fields)
    
    def get_completion_percentage(self) -> float:
        """
        Calculate the percentage of qualification fields that are filled.
        
        Returns:
            float: Completion percentage (0.0 to 100.0)
        """
        total_fields = 11
        filled_fields = sum([
            self.name is not None,
            self.email is not None,
            self.phone is not None,
            self.education_level is not None,
            self.target_degree is not None,
            len(self.target_countries) > 0,
            len(self.target_universities) > 0,
            self.timeline is not None,
            self.intended_start_date is not None,
            self.budget_range is not None,
            len(self.primary_concerns) > 0
        ])
        return (filled_fields / total_fields) * 100.0


@dataclass
class Intent:
    """
    Intent extracted from a prospect's utterance.
    """
    intent_type: IntentType
    confidence: float
    entities: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Turn:
    """
    A single turn in the conversation (either prospect or agent speaking).
    """
    speaker: str  # "prospect" or "agent"
    text: str
    intent: Optional[Intent]
    timestamp: datetime
    confidence: Optional[float] = None  # For STT confidence
    latency_ms: Optional[float] = None  # Response latency


@dataclass
class ConversationContext:
    """
    Complete conversation state and context.
    
    Validates: Requirements 9.1
    """
    session_id: str
    qualification_data: QualificationData
    conversation_history: List[Turn] = field(default_factory=list)
    discussed_topics: Set[str] = field(default_factory=set)
    raised_objections: Set[str] = field(default_factory=set)
    addressed_objections: Set[str] = field(default_factory=set)
    mentioned_service_tiers: Set[str] = field(default_factory=set)
    current_phase: ConversationPhase = ConversationPhase.GREETING
    sentiment_score: float = 0.0  # -1.0 to 1.0
    engagement_level: float = 0.5  # 0.0 to 1.0
    interruption_count: int = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    last_activity_at: datetime = field(default_factory=datetime.utcnow)
    
    def add_turn(self, speaker: str, text: str, intent: Optional[Intent] = None) -> None:
        """
        Add a new turn to the conversation history.
        
        Args:
            speaker: "prospect" or "agent"
            text: The spoken text
            intent: Optional intent extracted from the utterance
        """
        turn = Turn(
            speaker=speaker,
            text=text,
            intent=intent,
            timestamp=datetime.utcnow()
        )
        self.conversation_history.append(turn)
        self.last_activity_at = datetime.utcnow()
    
    def get_recent_history(self, num_turns: int = 5) -> List[Turn]:
        """
        Get the most recent conversation turns.
        
        Args:
            num_turns: Number of recent turns to retrieve
            
        Returns:
            List of recent Turn objects
        """
        return self.conversation_history[-num_turns:]
    
    def update_sentiment(self, new_sentiment: float) -> None:
        """
        Update sentiment score using exponential moving average.
        
        Args:
            new_sentiment: New sentiment value (-1.0 to 1.0)
        """
        alpha = 0.3
        self.sentiment_score = alpha * new_sentiment + (1 - alpha) * self.sentiment_score


@dataclass
class VADResult:
    """
    Result from Voice Activity Detection system.
    """
    is_speech: bool
    confidence: float
    audio_level_db: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EndpointDecision:
    """
    Decision from semantic endpointing system about whether to end the turn.
    """
    should_endpoint: bool
    confidence: float
    is_complete_thought: bool
    recommended_wait_ms: int  # Additional wait time if incomplete
    reasoning: str  # For debugging


@dataclass
class PipelineMetrics:
    """
    Performance metrics for the voice pipeline.
    """
    session_id: str
    stt_latency_ms: float
    llm_latency_ms: float
    tts_latency_ms: float
    end_to_end_latency_ms: float
    interruption_detection_ms: float
    interruption_stop_ms: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def exceeds_threshold(self, threshold_ms: float = 300.0) -> bool:
        """
        Check if end-to-end latency exceeds the threshold.
        
        Args:
            threshold_ms: Latency threshold in milliseconds (default: 300ms)
            
        Returns:
            bool: True if latency exceeds threshold
        """
        return self.end_to_end_latency_ms > threshold_ms


@dataclass
class ConversationOutcome:
    """
    Final outcome of a conversation session.
    """
    session_id: str
    outcome_type: OutcomeType
    duration_seconds: int
    qualification_complete: bool
    scheduled_call: bool
    appointment_id: Optional[str] = None
    crm_lead_id: Optional[str] = None
    final_sentiment: float = 0.0
    total_turns: int = 0
    interruption_count: int = 0
    objections_raised: List[str] = field(default_factory=list)
    objections_resolved: List[str] = field(default_factory=list)


@dataclass
class Appointment:
    """
    Scheduled appointment with a sales executive.
    """
    session_id: str
    prospect_email: str
    prospect_name: str
    sales_exec_id: str
    start_time: datetime
    duration_minutes: int
    timezone: str
    meeting_link: Optional[str] = None


@dataclass
class Activity:
    """
    Activity record for CRM integration.
    """
    activity_type: str  # "voice_call", "scheduled_meeting"
    timestamp: datetime
    notes: str
    conversation_transcript: Optional[str] = None
    sentiment_score: Optional[float] = None
