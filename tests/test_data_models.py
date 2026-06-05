"""
Unit tests for core data models.

Validates: Requirements 4.7, 9.1
"""

import pytest
from datetime import datetime
from src.models import (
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
    EducationLevel,
    Timeline,
    BudgetRange,
    IntentType,
    ConversationPhase,
    OutcomeType,
    VADState,
)


class TestQualificationData:
    """Test QualificationData dataclass."""
    
    def test_is_complete_with_all_required_fields(self):
        """Test that is_complete returns True when all required fields are filled."""
        data = QualificationData(
            session_id="test-session",
            name="John Doe",
            email="john@example.com",
            education_level=EducationLevel.BACHELORS,
            target_degree="Masters",
            timeline=Timeline.SIX_MONTHS
        )
        assert data.is_complete() is True
    
    def test_is_complete_with_missing_required_fields(self):
        """Test that is_complete returns False when required fields are missing."""
        data = QualificationData(
            session_id="test-session",
            name="John Doe",
            email="john@example.com"
        )
        assert data.is_complete() is False
    
    def test_get_completion_percentage_empty(self):
        """Test completion percentage with no fields filled."""
        data = QualificationData(session_id="test-session")
        assert data.get_completion_percentage() == 0.0
    
    def test_get_completion_percentage_partial(self):
        """Test completion percentage with some fields filled."""
        data = QualificationData(
            session_id="test-session",
            name="John Doe",
            email="john@example.com",
            education_level=EducationLevel.BACHELORS
        )
        # 3 out of 11 fields filled = 27.27%
        assert abs(data.get_completion_percentage() - 27.27) < 0.1
    
    def test_get_completion_percentage_full(self):
        """Test completion percentage with all fields filled."""
        data = QualificationData(
            session_id="test-session",
            name="John Doe",
            email="john@example.com",
            phone="+1234567890",
            education_level=EducationLevel.BACHELORS,
            target_degree="Masters",
            target_countries=["USA", "UK"],
            target_universities=["MIT", "Oxford"],
            timeline=Timeline.SIX_MONTHS,
            intended_start_date="Fall 2025",
            budget_range=BudgetRange.THREE_K_TO_5K,
            primary_concerns=["Visa", "Funding"]
        )
        assert data.get_completion_percentage() == 100.0


class TestConversationContext:
    """Test ConversationContext dataclass."""
    
    def test_add_turn(self):
        """Test adding a turn to conversation history."""
        qual_data = QualificationData(session_id="test-session")
        context = ConversationContext(
            session_id="test-session",
            qualification_data=qual_data
        )
        
        intent = Intent(intent_type=IntentType.PROVIDE_INFO, confidence=0.9)
        context.add_turn("prospect", "I want to study in the USA", intent)
        
        assert len(context.conversation_history) == 1
        assert context.conversation_history[0].speaker == "prospect"
        assert context.conversation_history[0].text == "I want to study in the USA"
        assert context.conversation_history[0].intent == intent
    
    def test_get_recent_history(self):
        """Test retrieving recent conversation history."""
        qual_data = QualificationData(session_id="test-session")
        context = ConversationContext(
            session_id="test-session",
            qualification_data=qual_data
        )
        
        # Add 10 turns
        for i in range(10):
            context.add_turn("prospect", f"Message {i}", None)
        
        recent = context.get_recent_history(5)
        assert len(recent) == 5
        assert recent[0].text == "Message 5"
        assert recent[-1].text == "Message 9"
    
    def test_update_sentiment(self):
        """Test sentiment score update with exponential moving average."""
        qual_data = QualificationData(session_id="test-session")
        context = ConversationContext(
            session_id="test-session",
            qualification_data=qual_data
        )
        
        initial_sentiment = context.sentiment_score
        context.update_sentiment(0.8)
        
        # Should be weighted average: 0.3 * 0.8 + 0.7 * 0.0 = 0.24
        assert abs(context.sentiment_score - 0.24) < 0.01
        
        context.update_sentiment(0.6)
        # Should be: 0.3 * 0.6 + 0.7 * 0.24 = 0.348
        assert abs(context.sentiment_score - 0.348) < 0.01


class TestPipelineMetrics:
    """Test PipelineMetrics dataclass."""
    
    def test_exceeds_threshold_true(self):
        """Test that exceeds_threshold returns True when latency is high."""
        metrics = PipelineMetrics(
            session_id="test-session",
            stt_latency_ms=100.0,
            llm_latency_ms=150.0,
            tts_latency_ms=100.0,
            end_to_end_latency_ms=350.0,
            interruption_detection_ms=50.0,
            interruption_stop_ms=100.0
        )
        assert metrics.exceeds_threshold(300.0) is True
    
    def test_exceeds_threshold_false(self):
        """Test that exceeds_threshold returns False when latency is acceptable."""
        metrics = PipelineMetrics(
            session_id="test-session",
            stt_latency_ms=80.0,
            llm_latency_ms=100.0,
            tts_latency_ms=70.0,
            end_to_end_latency_ms=250.0,
            interruption_detection_ms=50.0,
            interruption_stop_ms=100.0
        )
        assert metrics.exceeds_threshold(300.0) is False


class TestEnums:
    """Test that all enums are properly defined."""
    
    def test_education_level_enum(self):
        """Test EducationLevel enum values."""
        assert EducationLevel.HIGH_SCHOOL.value == "high_school"
        assert EducationLevel.BACHELORS.value == "bachelors"
        assert EducationLevel.MASTERS.value == "masters"
        assert EducationLevel.OTHER.value == "other"
    
    def test_timeline_enum(self):
        """Test Timeline enum values."""
        assert Timeline.IMMEDIATE.value == "immediate"
        assert Timeline.THREE_MONTHS.value == "three_months"
        assert Timeline.SIX_MONTHS.value == "six_months"
        assert Timeline.ONE_YEAR.value == "one_year"
        assert Timeline.EXPLORING.value == "exploring"
    
    def test_budget_range_enum(self):
        """Test BudgetRange enum values."""
        assert BudgetRange.UNDER_1K.value == "under_1k"
        assert BudgetRange.ONE_K_TO_3K.value == "1k_3k"
        assert BudgetRange.THREE_K_TO_5K.value == "3k_5k"
        assert BudgetRange.FIVE_K_PLUS.value == "5k_plus"
        assert BudgetRange.NOT_SURE.value == "not_sure"
    
    def test_intent_type_enum(self):
        """Test IntentType enum values."""
        assert IntentType.PROVIDE_INFO.value == "provide_info"
        assert IntentType.ASK_QUESTION.value == "ask_question"
        assert IntentType.EXPRESS_CONCERN.value == "express_concern"
        assert IntentType.SHOW_INTEREST.value == "show_interest"
        assert IntentType.REQUEST_SCHEDULE.value == "request_schedule"
        assert IntentType.END_CONVERSATION.value == "end_conversation"
        assert IntentType.OFF_TOPIC.value == "off_topic"
        assert IntentType.AFFIRMATIVE.value == "affirmative"
        assert IntentType.NEGATIVE.value == "negative"
    
    def test_conversation_phase_enum(self):
        """Test ConversationPhase enum values."""
        assert ConversationPhase.GREETING.value == "greeting"
        assert ConversationPhase.QUALIFYING.value == "qualifying"
        assert ConversationPhase.PRESENTING.value == "presenting"
        assert ConversationPhase.OBJECTION_HANDLING.value == "objection_handling"
        assert ConversationPhase.SCHEDULING.value == "scheduling"
        assert ConversationPhase.CLOSING.value == "closing"
    
    def test_outcome_type_enum(self):
        """Test OutcomeType enum values."""
        assert OutcomeType.SCHEDULED.value == "scheduled"
        assert OutcomeType.DECLINED.value == "declined"
        assert OutcomeType.INCOMPLETE.value == "incomplete"
        assert OutcomeType.TECHNICAL_FAILURE.value == "technical_failure"
    
    def test_vad_state_enum(self):
        """Test VADState enum values."""
        assert VADState.SPEAKING.value == "speaking"
        assert VADState.SILENT.value == "silent"
        assert VADState.NOISE.value == "noise"


class TestDataclassInstantiation:
    """Test that all dataclasses can be instantiated."""
    
    def test_intent_instantiation(self):
        """Test Intent dataclass instantiation."""
        intent = Intent(
            intent_type=IntentType.PROVIDE_INFO,
            confidence=0.95,
            entities={"country": "USA"}
        )
        assert intent.intent_type == IntentType.PROVIDE_INFO
        assert intent.confidence == 0.95
        assert intent.entities["country"] == "USA"
    
    def test_turn_instantiation(self):
        """Test Turn dataclass instantiation."""
        intent = Intent(intent_type=IntentType.ASK_QUESTION, confidence=0.9)
        turn = Turn(
            speaker="prospect",
            text="What are your services?",
            intent=intent,
            timestamp=datetime.utcnow(),
            confidence=0.95,
            latency_ms=250.0
        )
        assert turn.speaker == "prospect"
        assert turn.text == "What are your services?"
        assert turn.intent == intent
    
    def test_vad_result_instantiation(self):
        """Test VADResult dataclass instantiation."""
        vad = VADResult(
            is_speech=True,
            confidence=0.98,
            audio_level_db=-35.0
        )
        assert vad.is_speech is True
        assert vad.confidence == 0.98
        assert vad.audio_level_db == -35.0
    
    def test_endpoint_decision_instantiation(self):
        """Test EndpointDecision dataclass instantiation."""
        decision = EndpointDecision(
            should_endpoint=False,
            confidence=0.85,
            is_complete_thought=False,
            recommended_wait_ms=500,
            reasoning="Trailing conjunction detected"
        )
        assert decision.should_endpoint is False
        assert decision.recommended_wait_ms == 500
    
    def test_conversation_outcome_instantiation(self):
        """Test ConversationOutcome dataclass instantiation."""
        outcome = ConversationOutcome(
            session_id="test-session",
            outcome_type=OutcomeType.SCHEDULED,
            duration_seconds=300,
            qualification_complete=True,
            scheduled_call=True,
            appointment_id="appt-123",
            crm_lead_id="lead-456",
            final_sentiment=0.7,
            total_turns=25,
            interruption_count=3,
            objections_raised=["price", "time"],
            objections_resolved=["price"]
        )
        assert outcome.outcome_type == OutcomeType.SCHEDULED
        assert outcome.qualification_complete is True
        assert len(outcome.objections_raised) == 2
    
    def test_appointment_instantiation(self):
        """Test Appointment dataclass instantiation."""
        appointment = Appointment(
            session_id="test-session",
            prospect_email="john@example.com",
            prospect_name="John Doe",
            sales_exec_id="exec-123",
            start_time=datetime.utcnow(),
            duration_minutes=30,
            timezone="America/New_York",
            meeting_link="https://meet.example.com/abc123"
        )
        assert appointment.prospect_name == "John Doe"
        assert appointment.duration_minutes == 30
    
    def test_activity_instantiation(self):
        """Test Activity dataclass instantiation."""
        activity = Activity(
            activity_type="voice_call",
            timestamp=datetime.utcnow(),
            notes="Initial qualification call",
            conversation_transcript="Full transcript here...",
            sentiment_score=0.6
        )
        assert activity.activity_type == "voice_call"
        assert activity.sentiment_score == 0.6
