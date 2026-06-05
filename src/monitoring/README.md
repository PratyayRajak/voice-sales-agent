# Monitoring and Logging Infrastructure

This module provides structured logging and metrics collection infrastructure for the Ambitio Voice Sales Agent.

**Validates: Requirements 10.7, 14.1**

## Features

### Structured Logging
- JSON-formatted logs for easy parsing and analysis
- Contextual logging with session IDs, components, and custom fields
- Separate log files for all logs and errors only
- Configurable log levels and output destinations

### Metrics Collection
- Latency tracking for pipeline components (STT, LLM, TTS, end-to-end)
- Conversation event tracking (phase changes, objections, sentiment)
- Outcome recording (scheduled, declined, incomplete)
- Aggregated metrics summaries with time range filtering

### Error Logging
- Structured error logging with ErrorLog dataclass
- Error context including session ID, component, and conversation state
- Stack trace capture for debugging

## Quick Start

### Setting Up Logging

```python
from monitoring import setup_logging, get_logger

# Set up logging (call once at application startup)
setup_logging(
    log_level="INFO",
    log_dir="logs",
    enable_console=True,
    enable_file=True,
    json_format=True
)

# Get a logger for your module
logger = get_logger(__name__)

# Log with context
logger.info(
    "Processing audio frame",
    extra={
        "session_id": "session-123",
        "component": "VAD",
        "audio_level_db": -35.5
    }
)
```

### Logging Errors

```python
from monitoring import ErrorLog, log_error, get_logger

logger = get_logger(__name__)

# Create an error log
error_log = ErrorLog(
    session_id="session-123",
    error_type="STT_TIMEOUT",
    error_message="Deepgram API timeout after 5 seconds",
    component="STT",
    conversation_context={"phase": "qualifying", "turns": 5},
    severity="error"
)

# Log the error
log_error(logger, error_log)
```

### Collecting Metrics

```python
from monitoring import get_metrics_collector, ConversationEvent

# Get the global metrics collector
collector = get_metrics_collector()

# Record latency
collector.record_latency("STT", 120.5, session_id="session-123")
collector.record_latency("LLM", 180.3, session_id="session-123")

# Record conversation events
event = ConversationEvent(
    session_id="session-123",
    event_type="objection_raised",
    event_data={"objection_type": "price_concern"}
)
await collector.record_conversation_event("session-123", event)

# Record conversation outcome
outcome = {
    "outcome_type": "scheduled",
    "duration_seconds": 420,
    "qualification_complete": True,
    "scheduled_call": True
}
await collector.record_outcome("session-123", outcome)
```

### Getting Metrics Summary

```python
from monitoring import get_metrics_collector
from datetime import datetime, timedelta

collector = get_metrics_collector()

# Get summary for last 24 hours
summary = await collector.get_metrics_summary()

print(f"Total conversations: {summary['conversation_metrics']['total_conversations']}")
print(f"Scheduled calls: {summary['conversation_metrics']['scheduled_calls']}")
print(f"Avg STT latency: {summary['latency_metrics']['STT']['avg_ms']}ms")

# Get summary for custom time range
start_time = datetime.utcnow() - timedelta(hours=48)
end_time = datetime.utcnow()
summary = await collector.get_metrics_summary(start_time=start_time, end_time=end_time)
```

## Configuration

### Environment Variables

Configure logging through environment variables in your `.env` file:

```bash
# Logging Configuration
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_DIR=logs                # Directory for log files
LOG_ENABLE_CONSOLE=true     # Enable console logging
LOG_ENABLE_FILE=true        # Enable file logging
LOG_JSON_FORMAT=true        # Use JSON format for logs
```

### Log Levels

- **DEBUG**: Detailed information for debugging
- **INFO**: General informational messages
- **WARNING**: Warning messages (e.g., latency threshold exceeded)
- **ERROR**: Error messages
- **CRITICAL**: Critical errors that may cause system failure

## Components

### Logger Module (`logger.py`)

- `setup_logging()`: Initialize logging configuration
- `get_logger()`: Get a logger instance for a module
- `log_error()`: Log an error using ErrorLog dataclass
- `JSONFormatter`: Custom JSON formatter for structured logging

### Metrics Module (`metrics.py`)

- `MetricsCollector`: Main metrics collection class
  - `record_latency()`: Record component latency
  - `record_conversation_event()`: Record conversation events
  - `record_outcome()`: Record conversation outcomes
  - `get_metrics_summary()`: Get aggregated metrics
  - `get_latency_stats()`: Get latency stats for a component
  - `get_objection_counts()`: Get objection counts by type
  - `get_session_sentiment()`: Get sentiment scores for a session

### Models Module (`models.py`)

- `ErrorLog`: Structured error log entry
- `MetricEntry`: Generic metric entry
- `ConversationEvent`: Conversation event data
- `MetricType`: Enum for metric types
- `LogLevel`: Enum for log levels

## Log Files

When file logging is enabled, logs are written to:

- `logs/voice_agent.log`: All logs (INFO, WARNING, ERROR, CRITICAL)
- `logs/errors.log`: Error logs only (ERROR, CRITICAL)

## Metrics Tracked

### Latency Metrics
- STT (Speech-to-Text) latency
- LLM (Language Model) latency
- TTS (Text-to-Speech) latency
- End-to-end latency
- Threshold exceedance tracking

### Conversation Metrics
- Total conversations
- Completion rate
- Scheduled call rate
- Average duration
- Average qualification time

### Objection Metrics
- Total objections
- Objections by type
- Most common objection

### Sentiment Metrics
- Average sentiment score
- Sentiment trajectory per session

## Example Usage

See `scripts/example_logging_usage.py` for a complete example demonstrating:
- Setting up logging
- Logging with context
- Error logging
- Metrics collection
- Generating metrics summaries

Run the example:
```bash
python scripts/example_logging_usage.py
```

## Testing

Run the monitoring tests:
```bash
pytest tests/test_monitoring.py -v
```

## Best Practices

1. **Always include session_id**: Include session_id in log extra fields for traceability
2. **Use appropriate log levels**: Use DEBUG for detailed info, INFO for general events, WARNING for issues, ERROR for failures
3. **Add context**: Include relevant context in log extra fields (component, phase, etc.)
4. **Record all latencies**: Record latency for all pipeline components to identify bottlenecks
5. **Track conversation events**: Record all significant conversation events for analytics
6. **Use structured errors**: Use ErrorLog dataclass for consistent error logging

## Requirements Validation

This module validates the following requirements:

- **Requirement 10.7**: Error logging with timestamps, error types, and conversation context
- **Requirement 14.1**: Conversation metrics logging including duration, completion rate, and scheduled call rate
- **Requirement 14.2**: Objection tracking across conversations
- **Requirement 14.3**: Qualification data collection time measurement
- **Requirement 14.4**: Sentiment tracking throughout conversations
- **Requirement 14.7**: Latency measurement for pipeline components with threshold comparison
