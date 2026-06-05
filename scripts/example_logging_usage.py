"""
Example script demonstrating logging and monitoring infrastructure usage.

This script shows how to:
1. Set up structured logging with JSON format
2. Use the logger with contextual information
3. Log errors with the ErrorLog dataclass
4. Collect metrics with MetricsCollector
5. Generate metrics summaries

Validates: Requirements 10.7, 14.1
"""

import asyncio
import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from monitoring import (
    ConversationEvent,
    ErrorLog,
    get_logger,
    get_metrics_collector,
    log_error,
    setup_logging,
)


async def main():
    """Demonstrate logging and monitoring infrastructure."""
    
    # 1. Set up structured logging
    print("=" * 70)
    print("Setting up structured logging...")
    print("=" * 70)
    
    setup_logging(
        log_level="INFO",
        log_dir="logs",
        enable_console=True,
        enable_file=True,
        json_format=True
    )
    
    # 2. Get a logger instance
    logger = get_logger(__name__)
    
    # 3. Log messages with context
    print("\n" + "=" * 70)
    print("Logging messages with context...")
    print("=" * 70)
    
    logger.info(
        "Voice agent session started",
        extra={
            "session_id": "demo-session-123",
            "component": "PIPELINE",
            "prospect_id": "prospect-456"
        }
    )
    
    logger.debug(
        "Processing audio frame",
        extra={
            "session_id": "demo-session-123",
            "component": "VAD",
            "audio_level_db": -35.5
        }
    )
    
    logger.warning(
        "Latency threshold exceeded",
        extra={
            "session_id": "demo-session-123",
            "component": "LLM",
            "latency_ms": 450.0,
            "threshold_ms": 300.0
        }
    )
    
    # 4. Log errors using ErrorLog dataclass
    print("\n" + "=" * 70)
    print("Logging errors with ErrorLog...")
    print("=" * 70)
    
    error_log = ErrorLog(
        session_id="demo-session-123",
        error_type="STT_TIMEOUT",
        error_message="Deepgram API timeout after 5 seconds",
        component="STT",
        conversation_context={
            "phase": "qualifying",
            "turns": 5,
            "last_utterance": "I'm interested in studying in..."
        },
        severity="error"
    )
    
    log_error(logger, error_log)
    
    # 5. Collect metrics
    print("\n" + "=" * 70)
    print("Collecting metrics...")
    print("=" * 70)
    
    collector = get_metrics_collector()
    
    # Record latency metrics
    collector.record_latency("STT", 120.5, session_id="demo-session-123")
    collector.record_latency("LLM", 180.3, session_id="demo-session-123")
    collector.record_latency("TTS", 95.7, session_id="demo-session-123")
    collector.record_latency("end_to_end", 396.5, session_id="demo-session-123")
    
    print("✓ Recorded latency metrics for STT, LLM, TTS, and end-to-end")
    
    # Record conversation events
    event1 = ConversationEvent(
        session_id="demo-session-123",
        event_type="session_started",
        event_data={"prospect_id": "prospect-456"}
    )
    await collector.record_conversation_event("demo-session-123", event1)
    
    event2 = ConversationEvent(
        session_id="demo-session-123",
        event_type="phase_change",
        event_data={"from": "greeting", "to": "qualifying"}
    )
    await collector.record_conversation_event("demo-session-123", event2)
    
    event3 = ConversationEvent(
        session_id="demo-session-123",
        event_type="objection_raised",
        event_data={"objection_type": "price_concern"}
    )
    await collector.record_conversation_event("demo-session-123", event3)
    
    event4 = ConversationEvent(
        session_id="demo-session-123",
        event_type="sentiment_update",
        event_data={"sentiment_score": 0.65}
    )
    await collector.record_conversation_event("demo-session-123", event4)
    
    print("✓ Recorded conversation events: session_started, phase_change, objection_raised, sentiment_update")
    
    # Record conversation outcome
    outcome = {
        "outcome_type": "scheduled",
        "duration_seconds": 420,
        "qualification_time_seconds": 240,
        "qualification_complete": True,
        "scheduled_call": True,
        "final_sentiment": 0.75,
        "total_turns": 18,
        "interruption_count": 2,
        "objections_raised": ["price_concern"],
        "objections_resolved": ["price_concern"]
    }
    await collector.record_outcome("demo-session-123", outcome)
    
    print("✓ Recorded conversation outcome: scheduled")
    
    # 6. Get metrics summary
    print("\n" + "=" * 70)
    print("Generating metrics summary...")
    print("=" * 70)
    
    summary = await collector.get_metrics_summary()
    
    print("\nConversation Metrics:")
    print(f"  Total conversations: {summary['conversation_metrics']['total_conversations']}")
    print(f"  Scheduled calls: {summary['conversation_metrics']['scheduled_calls']}")
    print(f"  Completion rate: {summary['conversation_metrics']['completion_rate_percent']}%")
    print(f"  Scheduled call rate: {summary['conversation_metrics']['scheduled_call_rate_percent']}%")
    print(f"  Avg duration: {summary['conversation_metrics']['avg_duration_seconds']}s")
    print(f"  Avg qualification time: {summary['conversation_metrics']['avg_qualification_time_seconds']}s")
    
    print("\nLatency Metrics:")
    for component, stats in summary['latency_metrics'].items():
        print(f"  {component}:")
        print(f"    Avg: {stats['avg_ms']:.2f}ms")
        print(f"    Min: {stats['min_ms']:.2f}ms")
        print(f"    Max: {stats['max_ms']:.2f}ms")
        print(f"    Count: {stats['count']}")
        print(f"    Exceeds threshold: {stats['exceeds_threshold_count']}")
    
    print("\nObjection Metrics:")
    print(f"  Total objections: {summary['objection_metrics']['total_objections']}")
    print(f"  Objections by type: {summary['objection_metrics']['objections_by_type']}")
    print(f"  Most common: {summary['objection_metrics']['most_common_objection']}")
    
    print("\nSentiment Metrics:")
    print(f"  Avg sentiment: {summary['sentiment_metrics']['avg_sentiment']}")
    print(f"  Total measurements: {summary['sentiment_metrics']['total_sentiment_measurements']}")
    
    # 7. Get component-specific stats
    print("\n" + "=" * 70)
    print("Component-specific latency stats...")
    print("=" * 70)
    
    stt_stats = collector.get_latency_stats("STT")
    print(f"\nSTT Latency: {stt_stats['avg_ms']:.2f}ms (count: {stt_stats['count']})")
    
    llm_stats = collector.get_latency_stats("LLM")
    print(f"LLM Latency: {llm_stats['avg_ms']:.2f}ms (count: {llm_stats['count']})")
    
    tts_stats = collector.get_latency_stats("TTS")
    print(f"TTS Latency: {tts_stats['avg_ms']:.2f}ms (count: {tts_stats['count']})")
    
    # 8. Get session-specific sentiment
    print("\n" + "=" * 70)
    print("Session-specific sentiment...")
    print("=" * 70)
    
    sentiments = collector.get_session_sentiment("demo-session-123")
    print(f"\nSentiment scores for demo-session-123: {sentiments}")
    
    print("\n" + "=" * 70)
    print("Demo completed successfully!")
    print("=" * 70)
    print("\nCheck the 'logs' directory for:")
    print("  - voice_agent.log (all logs in JSON format)")
    print("  - errors.log (error logs only)")


if __name__ == "__main__":
    asyncio.run(main())
