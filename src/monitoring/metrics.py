"""
Metrics collection infrastructure for monitoring system performance.

Validates: Requirements 14.1, 14.2, 14.3, 14.4, 14.7
"""

import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .models import ConversationEvent, MetricEntry, MetricType

logger = logging.getLogger(__name__)


class MetricsCollector:
    """
    Collects and aggregates metrics for performance monitoring and analytics.
    
    Validates: Requirements 14.1, 14.2, 14.3, 14.4, 14.7
    """
    
    def __init__(self) -> None:
        """Initialize the metrics collector."""
        self._latency_metrics: Dict[str, List[float]] = defaultdict(list)
        self._conversation_events: List[ConversationEvent] = []
        self._outcomes: List[Dict[str, Any]] = []
        self._objections: Dict[str, int] = defaultdict(int)
        self._sentiment_scores: Dict[str, List[float]] = defaultdict(list)
        self._session_start_times: Dict[str, datetime] = {}
        self._lock = asyncio.Lock()
    
    def record_latency(
        self,
        component: str,
        latency_ms: float,
        session_id: Optional[str] = None,
        threshold_ms: float = 300.0
    ) -> None:
        """
        Record latency measurement for a pipeline component.
        
        Args:
            component: Component name (e.g., "STT", "LLM", "TTS", "end_to_end")
            latency_ms: Latency in milliseconds
            session_id: Optional session identifier
            threshold_ms: Latency threshold for comparison (default: 300ms)
            
        Validates: Requirements 14.7
        """
        self._latency_metrics[component].append(latency_ms)
        
        # Log if latency exceeds threshold
        if latency_ms > threshold_ms:
            logger.warning(
                f"Latency threshold exceeded for {component}",
                extra={
                    "component": component,
                    "latency_ms": latency_ms,
                    "threshold_ms": threshold_ms,
                    "session_id": session_id,
                    "exceeded_by_ms": latency_ms - threshold_ms,
                }
            )
        
        # Create metric entry
        metric = MetricEntry(
            metric_type=MetricType.LATENCY,
            metric_name=f"{component}_latency",
            value=latency_ms,
            session_id=session_id,
            tags={"component": component},
            metadata={
                "threshold_ms": threshold_ms,
                "exceeds_threshold": latency_ms > threshold_ms,
            }
        )
        
        logger.debug(
            f"Recorded latency for {component}: {latency_ms:.2f}ms",
            extra=metric.to_dict()
        )
    
    async def record_conversation_event(
        self,
        session_id: str,
        event: ConversationEvent
    ) -> None:
        """
        Record a conversation event.
        
        Args:
            session_id: Session identifier
            event: Conversation event to record
            
        Validates: Requirements 14.1, 14.2
        """
        async with self._lock:
            self._conversation_events.append(event)
            
            # Track objections
            if event.event_type == "objection_raised":
                objection_type = event.event_data.get("objection_type", "unknown")
                self._objections[objection_type] += 1
            
            # Track sentiment
            if event.event_type == "sentiment_update":
                sentiment = event.event_data.get("sentiment_score", 0.0)
                self._sentiment_scores[session_id].append(sentiment)
            
            # Track session start
            if event.event_type == "session_started":
                self._session_start_times[session_id] = event.timestamp
        
        logger.debug(
            f"Recorded conversation event: {event.event_type}",
            extra={
                "session_id": session_id,
                "event_type": event.event_type,
                "event_data": event.event_data,
            }
        )
    
    async def record_outcome(
        self,
        session_id: str,
        outcome: Dict[str, Any]
    ) -> None:
        """
        Record conversation outcome.
        
        Args:
            session_id: Session identifier
            outcome: Outcome data including type, duration, metrics
            
        Validates: Requirements 14.1, 14.3
        """
        async with self._lock:
            outcome_with_session = {
                "session_id": session_id,
                "timestamp": datetime.utcnow(),
                **outcome
            }
            self._outcomes.append(outcome_with_session)
        
        logger.info(
            f"Recorded conversation outcome: {outcome.get('outcome_type', 'unknown')}",
            extra={
                "session_id": session_id,
                "outcome": outcome,
            }
        )
    
    async def get_metrics_summary(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get aggregated metrics summary for a time range.
        
        Args:
            start_time: Start of time range (default: 24 hours ago)
            end_time: End of time range (default: now)
            
        Returns:
            Dictionary containing aggregated metrics
            
        Validates: Requirements 14.1, 14.2, 14.3, 14.4, 14.7
        """
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if end_time is None:
            end_time = datetime.utcnow()
        
        async with self._lock:
            # Filter outcomes by time range
            filtered_outcomes = [
                o for o in self._outcomes
                if start_time <= o["timestamp"] <= end_time
            ]
            
            # Calculate conversation metrics
            total_conversations = len(filtered_outcomes)
            completed_conversations = sum(
                1 for o in filtered_outcomes
                if o.get("outcome_type") in ["scheduled", "declined"]
            )
            scheduled_calls = sum(
                1 for o in filtered_outcomes
                if o.get("outcome_type") == "scheduled"
            )
            
            completion_rate = (
                (completed_conversations / total_conversations * 100)
                if total_conversations > 0 else 0.0
            )
            scheduled_call_rate = (
                (scheduled_calls / total_conversations * 100)
                if total_conversations > 0 else 0.0
            )
            
            # Calculate average duration
            durations = [
                o.get("duration_seconds", 0)
                for o in filtered_outcomes
                if "duration_seconds" in o
            ]
            avg_duration = sum(durations) / len(durations) if durations else 0.0
            
            # Calculate average qualification time
            qualification_times = [
                o.get("qualification_time_seconds", 0)
                for o in filtered_outcomes
                if "qualification_time_seconds" in o
            ]
            avg_qualification_time = (
                sum(qualification_times) / len(qualification_times)
                if qualification_times else 0.0
            )
            
            # Calculate latency statistics
            latency_stats = {}
            for component, latencies in self._latency_metrics.items():
                if latencies:
                    latency_stats[component] = {
                        "avg_ms": sum(latencies) / len(latencies),
                        "min_ms": min(latencies),
                        "max_ms": max(latencies),
                        "count": len(latencies),
                        "exceeds_threshold_count": sum(
                            1 for l in latencies if l > 300.0
                        ),
                    }
            
            # Calculate sentiment statistics
            all_sentiments = []
            for sentiments in self._sentiment_scores.values():
                all_sentiments.extend(sentiments)
            
            avg_sentiment = (
                sum(all_sentiments) / len(all_sentiments)
                if all_sentiments else 0.0
            )
            
            return {
                "time_range": {
                    "start": start_time.isoformat(),
                    "end": end_time.isoformat(),
                },
                "conversation_metrics": {
                    "total_conversations": total_conversations,
                    "completed_conversations": completed_conversations,
                    "scheduled_calls": scheduled_calls,
                    "completion_rate_percent": round(completion_rate, 2),
                    "scheduled_call_rate_percent": round(scheduled_call_rate, 2),
                    "avg_duration_seconds": round(avg_duration, 2),
                    "avg_qualification_time_seconds": round(avg_qualification_time, 2),
                },
                "latency_metrics": latency_stats,
                "objection_metrics": {
                    "total_objections": sum(self._objections.values()),
                    "objections_by_type": dict(self._objections),
                    "most_common_objection": (
                        max(self._objections.items(), key=lambda x: x[1])[0]
                        if self._objections else None
                    ),
                },
                "sentiment_metrics": {
                    "avg_sentiment": round(avg_sentiment, 3),
                    "total_sentiment_measurements": len(all_sentiments),
                },
                "generated_at": datetime.utcnow().isoformat(),
            }
    
    def get_latency_stats(self, component: str) -> Dict[str, float]:
        """
        Get latency statistics for a specific component.
        
        Args:
            component: Component name
            
        Returns:
            Dictionary with latency statistics
            
        Validates: Requirements 14.7
        """
        latencies = self._latency_metrics.get(component, [])
        
        if not latencies:
            return {
                "avg_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "count": 0,
            }
        
        return {
            "avg_ms": sum(latencies) / len(latencies),
            "min_ms": min(latencies),
            "max_ms": max(latencies),
            "count": len(latencies),
        }
    
    def get_objection_counts(self) -> Dict[str, int]:
        """
        Get counts of objections by type.
        
        Returns:
            Dictionary mapping objection types to counts
            
        Validates: Requirements 14.2
        """
        return dict(self._objections)
    
    def get_session_sentiment(self, session_id: str) -> List[float]:
        """
        Get sentiment scores for a specific session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of sentiment scores
            
        Validates: Requirements 14.4
        """
        return self._sentiment_scores.get(session_id, [])
    
    async def clear_metrics(self) -> None:
        """Clear all collected metrics (useful for testing)."""
        async with self._lock:
            self._latency_metrics.clear()
            self._conversation_events.clear()
            self._outcomes.clear()
            self._objections.clear()
            self._sentiment_scores.clear()
            self._session_start_times.clear()
        
        logger.info("Cleared all metrics")


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """
    Get the global metrics collector instance.
    
    Returns:
        MetricsCollector instance
    """
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


def reset_metrics_collector() -> None:
    """Reset the global metrics collector (useful for testing)."""
    global _metrics_collector
    _metrics_collector = None
