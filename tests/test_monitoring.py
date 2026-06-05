"""
Unit tests for logging and monitoring infrastructure.

Validates: Requirements 10.7, 14.1
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.monitoring import (
    ConversationEvent,
    ErrorLog,
    LogLevel,
    MetricEntry,
    MetricType,
    MetricsCollector,
    get_logger,
    get_metrics_collector,
    log_error,
    reset_metrics_collector,
    setup_logging,
)


class TestLoggingSetup:
    """Test logging configuration and setup."""
    
    def test_setup_logging_creates_log_directory(self, tmp_path):
        """Test that setup_logging creates the log directory."""
        log_dir = tmp_path / "test_logs"
        setup_logging(log_dir=str(log_dir), enable_console=False)
        
        assert log_dir.exists()
        assert (log_dir / "voice_agent.log").exists()
        assert (log_dir / "errors.log").exists()
    
    def test_get_logger_returns_logger(self):
        """Test that get_logger returns a logger instance."""
        logger = get_logger("test_module")
        
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"
    
    def test_json_formatter_formats_log_record(self, tmp_path):
        """Test that JSON formatter produces valid JSON."""
        log_dir = tmp_path / "test_logs"
        setup_logging(log_dir=str(log_dir), enable_console=False, json_format=True)
        
        logger = get_logger("test_json")
        logger.info("Test message", extra={"session_id": "test-123", "component": "TEST"})
        
        # Read the log file and verify JSON format
        log_file = log_dir / "voice_agent.log"
        with open(log_file, "r") as f:
            log_lines = f.readlines()
        
        # Parse the last log line as JSON
        last_log = json.loads(log_lines[-1])
        
        assert last_log["message"] == "Test message"
        assert last_log["session_id"] == "test-123"
        assert last_log["component"] == "TEST"
        assert "timestamp" in last_log


class TestErrorLog:
    """Test ErrorLog dataclass."""
    
    def test_error_log_creation(self):
        """Test creating an ErrorLog instance."""
        error_log = ErrorLog(
            session_id="test-session",
            error_type="STT_ERROR",
            error_message="Failed to transcribe audio",
            component="STT",
            severity="error"
        )
        
        assert error_log.session_id == "test-session"
        assert error_log.error_type == "STT_ERROR"
        assert error_log.error_message == "Failed to transcribe audio"
        assert error_log.component == "STT"
        assert error_log.severity == "error"
        assert isinstance(error_log.timestamp, datetime)
    
    def test_error_log_to_dict(self):
        """Test converting ErrorLog to dictionary."""
        error_log = ErrorLog(
            session_id="test-session",
            error_type="LLM_ERROR",
            error_message="API timeout",
            component="LLM",
            conversation_context={"phase": "qualifying"},
            stack_trace="Traceback...",
            severity="critical"
        )
        
        error_dict = error_log.to_dict()
        
        assert error_dict["session_id"] == "test-session"
        assert error_dict["error_type"] == "LLM_ERROR"
        assert error_dict["component"] == "LLM"
        assert error_dict["conversation_context"] == {"phase": "qualifying"}
        assert error_dict["stack_trace"] == "Traceback..."
        assert error_dict["severity"] == "critical"
    
    def test_log_error_function(self, tmp_path):
        """Test log_error function."""
        log_dir = tmp_path / "test_logs"
        setup_logging(log_dir=str(log_dir), enable_console=False)
        
        logger = get_logger("test_error")
        error_log = ErrorLog(
            session_id="test-session",
            error_type="NETWORK_ERROR",
            error_message="Connection lost",
            component="Network"
        )
        
        log_error(logger, error_log)
        
        # Verify error was logged to errors.log
        error_log_file = log_dir / "errors.log"
        assert error_log_file.exists()


class TestMetricEntry:
    """Test MetricEntry dataclass."""
    
    def test_metric_entry_creation(self):
        """Test creating a MetricEntry instance."""
        metric = MetricEntry(
            metric_type=MetricType.LATENCY,
            metric_name="stt_latency",
            value=150.5,
            session_id="test-session",
            tags={"component": "STT"},
            metadata={"threshold_ms": 300.0}
        )
        
        assert metric.metric_type == MetricType.LATENCY
        assert metric.metric_name == "stt_latency"
        assert metric.value == 150.5
        assert metric.session_id == "test-session"
        assert metric.tags == {"component": "STT"}
        assert metric.metadata == {"threshold_ms": 300.0}
    
    def test_metric_entry_to_dict(self):
        """Test converting MetricEntry to dictionary."""
        metric = MetricEntry(
            metric_type=MetricType.CONVERSATION_EVENT,
            metric_name="phase_change",
            value=1.0,
            session_id="test-session"
        )
        
        metric_dict = metric.to_dict()
        
        assert metric_dict["metric_type"] == "conversation_event"
        assert metric_dict["metric_name"] == "phase_change"
        assert metric_dict["value"] == 1.0
        assert metric_dict["session_id"] == "test-session"


class TestConversationEvent:
    """Test ConversationEvent dataclass."""
    
    def test_conversation_event_creation(self):
        """Test creating a ConversationEvent instance."""
        event = ConversationEvent(
            session_id="test-session",
            event_type="objection_raised",
            event_data={"objection_type": "price_concern"}
        )
        
        assert event.session_id == "test-session"
        assert event.event_type == "objection_raised"
        assert event.event_data == {"objection_type": "price_concern"}
        assert isinstance(event.timestamp, datetime)
    
    def test_conversation_event_to_dict(self):
        """Test converting ConversationEvent to dictionary."""
        event = ConversationEvent(
            session_id="test-session",
            event_type="phase_change",
            event_data={"from": "greeting", "to": "qualifying"}
        )
        
        event_dict = event.to_dict()
        
        assert event_dict["session_id"] == "test-session"
        assert event_dict["event_type"] == "phase_change"
        assert event_dict["event_data"] == {"from": "greeting", "to": "qualifying"}


class TestMetricsCollector:
    """Test MetricsCollector class."""
    
    @pytest.fixture(autouse=True)
    def reset_collector(self):
        """Reset metrics collector before each test."""
        reset_metrics_collector()
        yield
        reset_metrics_collector()
    
    def test_record_latency(self):
        """Test recording latency metrics."""
        collector = get_metrics_collector()
        
        collector.record_latency("STT", 150.0, session_id="test-session")
        collector.record_latency("LLM", 200.0, session_id="test-session")
        collector.record_latency("TTS", 100.0, session_id="test-session")
        
        stats = collector.get_latency_stats("STT")
        assert stats["avg_ms"] == 150.0
        assert stats["count"] == 1
    
    def test_record_latency_exceeds_threshold(self, caplog):
        """Test that exceeding latency threshold is logged."""
        collector = get_metrics_collector()
        
        with caplog.at_level(logging.WARNING):
            collector.record_latency("LLM", 500.0, session_id="test-session", threshold_ms=300.0)
        
        assert "Latency threshold exceeded" in caplog.text
        assert "LLM" in caplog.text
    
    @pytest.mark.asyncio
    async def test_record_conversation_event(self):
        """Test recording conversation events."""
        collector = get_metrics_collector()
        
        event = ConversationEvent(
            session_id="test-session",
            event_type="objection_raised",
            event_data={"objection_type": "price_concern"}
        )
        
        await collector.record_conversation_event("test-session", event)
        
        objections = collector.get_objection_counts()
        assert objections["price_concern"] == 1
    
    @pytest.mark.asyncio
    async def test_record_sentiment_event(self):
        """Test recording sentiment events."""
        collector = get_metrics_collector()
        
        event = ConversationEvent(
            session_id="test-session",
            event_type="sentiment_update",
            event_data={"sentiment_score": 0.75}
        )
        
        await collector.record_conversation_event("test-session", event)
        
        sentiments = collector.get_session_sentiment("test-session")
        assert len(sentiments) == 1
        assert sentiments[0] == 0.75
    
    @pytest.mark.asyncio
    async def test_record_outcome(self):
        """Test recording conversation outcomes."""
        collector = get_metrics_collector()
        
        outcome = {
            "outcome_type": "scheduled",
            "duration_seconds": 300,
            "qualification_complete": True,
            "scheduled_call": True
        }
        
        await collector.record_outcome("test-session", outcome)
        
        summary = await collector.get_metrics_summary()
        assert summary["conversation_metrics"]["total_conversations"] == 1
        assert summary["conversation_metrics"]["scheduled_calls"] == 1
    
    @pytest.mark.asyncio
    async def test_get_metrics_summary(self):
        """Test getting aggregated metrics summary."""
        collector = get_metrics_collector()
        
        # Record some metrics
        collector.record_latency("STT", 150.0)
        collector.record_latency("LLM", 200.0)
        collector.record_latency("TTS", 100.0)
        
        event1 = ConversationEvent(
            session_id="session-1",
            event_type="objection_raised",
            event_data={"objection_type": "price_concern"}
        )
        await collector.record_conversation_event("session-1", event1)
        
        event2 = ConversationEvent(
            session_id="session-1",
            event_type="sentiment_update",
            event_data={"sentiment_score": 0.8}
        )
        await collector.record_conversation_event("session-1", event2)
        
        outcome = {
            "outcome_type": "scheduled",
            "duration_seconds": 300,
            "qualification_time_seconds": 180
        }
        await collector.record_outcome("session-1", outcome)
        
        # Get summary
        summary = await collector.get_metrics_summary()
        
        assert "conversation_metrics" in summary
        assert "latency_metrics" in summary
        assert "objection_metrics" in summary
        assert "sentiment_metrics" in summary
        
        assert summary["conversation_metrics"]["total_conversations"] == 1
        assert summary["conversation_metrics"]["scheduled_calls"] == 1
        assert summary["latency_metrics"]["STT"]["avg_ms"] == 150.0
        assert summary["objection_metrics"]["total_objections"] == 1
        assert summary["sentiment_metrics"]["avg_sentiment"] == 0.8
    
    @pytest.mark.asyncio
    async def test_get_metrics_summary_with_time_range(self):
        """Test getting metrics summary for a specific time range."""
        collector = get_metrics_collector()
        
        # Record outcome in the past
        past_outcome = {
            "outcome_type": "declined",
            "duration_seconds": 120,
            "timestamp": datetime.utcnow() - timedelta(hours=48)
        }
        await collector.record_outcome("old-session", past_outcome)
        
        # Record recent outcome
        recent_outcome = {
            "outcome_type": "scheduled",
            "duration_seconds": 300,
            "timestamp": datetime.utcnow()
        }
        await collector.record_outcome("new-session", recent_outcome)
        
        # Get summary for last 24 hours
        start_time = datetime.utcnow() - timedelta(hours=24)
        summary = await collector.get_metrics_summary(start_time=start_time)
        
        # Should only include recent outcome
        assert summary["conversation_metrics"]["total_conversations"] == 1
        assert summary["conversation_metrics"]["scheduled_calls"] == 1
    
    def test_get_latency_stats_empty(self):
        """Test getting latency stats for component with no data."""
        collector = get_metrics_collector()
        
        stats = collector.get_latency_stats("UNKNOWN")
        
        assert stats["avg_ms"] == 0.0
        assert stats["count"] == 0
    
    def test_get_objection_counts_empty(self):
        """Test getting objection counts when none recorded."""
        collector = get_metrics_collector()
        
        objections = collector.get_objection_counts()
        
        assert objections == {}
    
    def test_get_session_sentiment_empty(self):
        """Test getting sentiment for session with no data."""
        collector = get_metrics_collector()
        
        sentiments = collector.get_session_sentiment("unknown-session")
        
        assert sentiments == []
    
    @pytest.mark.asyncio
    async def test_clear_metrics(self):
        """Test clearing all metrics."""
        collector = get_metrics_collector()
        
        # Record some data
        collector.record_latency("STT", 150.0)
        event = ConversationEvent(
            session_id="test-session",
            event_type="objection_raised",
            event_data={"objection_type": "price_concern"}
        )
        await collector.record_conversation_event("test-session", event)
        
        # Clear metrics
        await collector.clear_metrics()
        
        # Verify everything is cleared
        stats = collector.get_latency_stats("STT")
        assert stats["count"] == 0
        
        objections = collector.get_objection_counts()
        assert objections == {}
    
    @pytest.mark.asyncio
    async def test_multiple_objections_tracking(self):
        """Test tracking multiple objections of different types."""
        collector = get_metrics_collector()
        
        objection_types = ["price_concern", "time_constraint", "price_concern", "competitor"]
        
        for obj_type in objection_types:
            event = ConversationEvent(
                session_id="test-session",
                event_type="objection_raised",
                event_data={"objection_type": obj_type}
            )
            await collector.record_conversation_event("test-session", event)
        
        objections = collector.get_objection_counts()
        
        assert objections["price_concern"] == 2
        assert objections["time_constraint"] == 1
        assert objections["competitor"] == 1
    
    @pytest.mark.asyncio
    async def test_completion_and_scheduled_rates(self):
        """Test calculation of completion and scheduled call rates."""
        collector = get_metrics_collector()
        
        # Record various outcomes
        outcomes = [
            {"outcome_type": "scheduled", "duration_seconds": 300},
            {"outcome_type": "scheduled", "duration_seconds": 250},
            {"outcome_type": "declined", "duration_seconds": 200},
            {"outcome_type": "incomplete", "duration_seconds": 100},
        ]
        
        for i, outcome in enumerate(outcomes):
            await collector.record_outcome(f"session-{i}", outcome)
        
        summary = await collector.get_metrics_summary()
        
        # 3 completed (scheduled + declined) out of 4 total = 75%
        assert summary["conversation_metrics"]["completion_rate_percent"] == 75.0
        
        # 2 scheduled out of 4 total = 50%
        assert summary["conversation_metrics"]["scheduled_call_rate_percent"] == 50.0
