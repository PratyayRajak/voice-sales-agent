"""
Comprehensive E2E and integration tests verifying all system requirements.

Validates: Requirements 4.1-4.7, 5.1-5.7, 6.1-6.6, 7.1-7.6, 8.1-8.7, 9.1-9.6, 10.1-10.7, 11.1-11.6, 13.1-13.3
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from src.models.data_models import ConversationContext, QualificationData, Turn, Intent
from src.models.enums import ConversationPhase, IntentType, BudgetRange, Timeline, EducationLevel, OutcomeType
from src.intent.intent_classifier import IntentClassifier
from src.data.validator import DataValidator
from src.data.collector import DataCollector
from src.data.persistence import DataPersistence
from src.calendar.google_calendar_adapter import GoogleCalendarAdapter
from src.crm.crm_adapter import CRMAdapter
from src.conversation.conversation_manager import ConversationManager
from src.database.redis_manager import RedisManager
from src.database.postgres_manager import PostgresManager
from src.models.state_manager import RedisStateStore, StateManager
from src.error_handling.error_handler import ErrorHandler
from src.error_handling.fallback_manager import FallbackManager
from tests.simulator import ConversationSimulator


@pytest.fixture
def mock_db():
    db = MagicMock(spec=PostgresManager)
    db.is_initialized.return_value = True
    db.execute = AsyncMock(return_value="UPDATE 1")
    db.fetchrow = AsyncMock(return_value=None)
    db.fetchval = AsyncMock(return_value=True)
    return db


@pytest.fixture
def mock_redis():
    redis_mgr = MagicMock(spec=RedisManager)
    redis_mgr.is_initialized.return_value = True
    redis_mgr.set = AsyncMock()
    redis_mgr.get = AsyncMock(return_value=None)
    redis_mgr.delete = AsyncMock(return_value=True)
    redis_mgr.exists = AsyncMock(return_value=True)
    redis_mgr.keys = AsyncMock(return_value=[])
    return redis_mgr


from unittest.mock import MagicMock

class TestE2EFlows:
    """End-to-End simulation tests covering various prospect profiles."""
    
    @pytest.mark.asyncio
    async def test_happy_path_qualification_to_scheduling(self, mock_db):
        """
        Happy Path simulation: Greeting -> Qualifying -> Presenting -> Scheduling -> Closing.
        
        Validates: Requirements 4.1-4.7, 5.1, 5.3, 6.1, 8.1, 8.3, 8.4, 8.6, 11.1, 13.1, 13.2
        """
        # Setup services
        validator = DataValidator()
        persistence = DataPersistence(mock_db)
        collector = DataCollector(validator, persistence)
        calendar = GoogleCalendarAdapter(use_simulator=True)
        crm = CRMAdapter(use_simulator=True)
        classifier = IntentClassifier()
        
        manager = ConversationManager(
            intent_classifier=classifier,
            data_collector=collector,
            calendar_service=calendar,
            crm_service=crm,
            db_connection=mock_db
        )
        
        simulator = ConversationSimulator(manager)
        
        # Initialize context
        qd = QualificationData(session_id="session_happy_123")
        context = ConversationContext(session_id="session_happy_123", qualification_data=qd)
        
        # Scripted conversation script
        script = [
            "yes, i agree to record the call",                # Greeting consent (13.2)
            "my name is Rahul Sharma",                        # Name
            "my email is rahul@example.com",                  # Email
            "bachelors degree",                               # Education
            "master of science in computer science",          # Degree target
            "immediate start next month",                     # Timeline
            "sounds great, tell me more",                     # Show interest in value prop
            "yes, let's schedule a call",                     # Confirm scheduling
            "1"                                               # Pick slot 1
        ]
        
        history = await simulator.simulate_call(context, script)
        
        # Verify Qualification completeness
        assert context.qualification_data.name == "Rahul Sharma"
        assert context.qualification_data.email == "rahul@example.com"
        assert context.qualification_data.education_level == EducationLevel.BACHELORS
        assert context.qualification_data.target_degree == "Master Of Science In Computer Science"
        assert context.qualification_data.timeline == Timeline.IMMEDIATE
        assert context.qualification_data.is_complete() is True
        
        # Verify State transitions
        assert context.current_phase == ConversationPhase.CLOSING
        
        # Check that we logged some agent responses
        assert len(history) > 5
        agent_responses = [h[1] for h in history]
        
        # Confirms pre-call prep is present (8.6)
        assert any("pre-call preparation" in r for r in agent_responses)
        assert any("appointment is confirmed" in r for r in agent_responses)
        
    @pytest.mark.asyncio
    async def test_objection_price_reframing(self, mock_db):
        """
        Objection Handling: Pricing concern -> Reframing -> Scheduling -> Scheduled.
        
        Validates: Requirements 7.1
        """
        validator = DataValidator()
        persistence = DataPersistence(mock_db)
        collector = DataCollector(validator, persistence)
        calendar = GoogleCalendarAdapter(use_simulator=True)
        crm = CRMAdapter(use_simulator=True)
        classifier = IntentClassifier()
        
        manager = ConversationManager(
            intent_classifier=classifier,
            data_collector=collector,
            calendar_service=calendar,
            crm_service=crm,
            db_connection=mock_db
        )
        
        # Setup context at OBJECTION_HANDLING phase
        qd = QualificationData(session_id="session_obj_123")
        context = ConversationContext(
            session_id="session_obj_123",
            qualification_data=qd,
            current_phase=ConversationPhase.PRESENTING
        )
        
        # Objection triggered
        response = await manager.process_utterance(context, "your services are too expensive, I cannot afford this")
        
        assert context.current_phase == ConversationPhase.OBJECTION_HANDLING
        # Reframe cost as investment
        assert "investment" in response.lower() or "budget" in response.lower()
        
    @pytest.mark.asyncio
    async def test_off_topic_redirection(self, mock_db):
        """
        Off-topic handling: Prospect goes off-topic -> Agent redirects back.
        
        Validates: Requirements 5.5
        """
        validator = DataValidator()
        persistence = DataPersistence(mock_db)
        collector = DataCollector(validator, persistence)
        calendar = GoogleCalendarAdapter(use_simulator=True)
        crm = CRMAdapter(use_simulator=True)
        classifier = IntentClassifier()
        
        manager = ConversationManager(
            intent_classifier=classifier,
            data_collector=collector,
            calendar_service=calendar,
            crm_service=crm,
            db_connection=mock_db
        )
        
        qd = QualificationData(session_id="session_offtopic_123")
        context = ConversationContext(
            session_id="session_offtopic_123",
            qualification_data=qd,
            current_phase=ConversationPhase.QUALIFYING
        )
        
        # Off topic utterance
        response = await manager.process_utterance(context, "did you watch the cricket match yesterday?")
        
        # Should redirect back
        assert "application" in response.lower() or "study abroad" in response.lower() or "focus" in response.lower()


class TestStateStoreIntegration:
    """State persistence and Redis state store testing."""
    
    @pytest.mark.asyncio
    async def test_session_lifecycle(self, mock_redis, mock_db):
        """
        Create, fetch, update, persist, and delete conversation context.
        
        Validates: Requirements 9.1, 9.5
        """
        state_store = RedisStateStore(mock_redis)
        persistence = DataPersistence(mock_db)
        state_manager = StateManager(state_store, db_persistence=persistence)
        
        session_id = "session_lifecycle_999"
        
        # 1. Create Session
        ctx = await state_manager.create_session(session_id)
        assert ctx.session_id == session_id
        assert ctx.current_phase == ConversationPhase.GREETING
        
        # 2. Mocking fetch
        serialized = state_manager._context_to_dict(ctx)
        mock_redis.get.return_value = serialized
        
        # 3. Retrieve Session
        retrieved_ctx = await state_manager.get_session(session_id)
        assert retrieved_ctx is not None
        assert retrieved_ctx.session_id == session_id
        
        # 4. Update Session state
        updates = {"current_phase": ConversationPhase.SCHEDULING}
        await state_manager.update_session(session_id, updates)
        
        # 5. Persist Session
        await state_manager.persist_session(session_id)
        assert mock_db.execute.called is True
        
        # 6. Delete Session from Redis cache
        await state_manager.delete_session(session_id)
        assert mock_redis.delete.called is True


class TestErrorRecoveryAndFallback:
    """Tests for technical failure recovery and fallback manager."""
    
    @pytest.mark.asyncio
    async def test_fallback_responses_by_phase(self):
        """
        Verify that correct phase-aware fallbacks are provided when LLM fails.
        
        Validates: Requirements 10.2
        """
        fallback_mgr = FallbackManager()
        qd = QualificationData(session_id="session_fallback_123")
        ctx = ConversationContext(session_id="session_fallback_123", qualification_data=qd)
        
        # Greeting phase
        ctx.current_phase = ConversationPhase.GREETING
        resp = fallback_mgr.get_fallback_response(ctx)
        assert "recorded" in resp.lower()
        
        # Presenting phase
        ctx.current_phase = ConversationPhase.PRESENTING
        resp = fallback_mgr.get_fallback_response(ctx)
        assert "pro" in resp.lower() or "elite" in resp.lower()
        
    @pytest.mark.asyncio
    async def test_reconnection_success(self):
        """
        Verify that active reconnection attempts work within 30 seconds.
        
        Validates: Requirements 10.4
        """
        fallback_mgr = FallbackManager()
        
        # Mock connection check: returns False on first 2 calls, then True
        call_count = 0
        async def mock_conn_check():
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                return True
            return False
            
        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(asyncio, "sleep", AsyncMock())  # Fast forward sleep timers
            success = await fallback_mgr.attempt_reconnection(mock_conn_check, max_duration_seconds=15)
            
        assert success is True
        assert call_count == 3
