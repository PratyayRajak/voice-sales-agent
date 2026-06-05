"""
Centralized error handling and logging system for voice pipeline components.

Validates: Requirements 10.1, 10.2, 10.3, 10.4, 10.7
"""

import traceback
import logging
from datetime import datetime
from typing import Dict, Any, Optional

from src.monitoring.models import ErrorLog
from src.monitoring.logger import log_error
from src.monitoring.metrics import get_metrics_collector
from src.database.postgres_manager import PostgresManager

logger = logging.getLogger(__name__)


class ErrorHandler:
    """
    Detects and logs technical failures during voice interactions.
    
    Validates: Requirements 10.1, 10.2, 10.3, 10.4, 10.7
    """
    
    def __init__(self, db: Optional[PostgresManager] = None):
        """
        Initialize the error handler.
        
        Args:
            db: Optional database manager to save errors to PostgreSQL
        """
        self.db = db
        self.metrics = get_metrics_collector()
        
    async def log_and_record_error(
        self,
        session_id: Optional[str],
        error_type: str,
        message: str,
        component: str,
        context: Optional[Dict[str, Any]] = None,
        severity: str = "ERROR"
    ) -> ErrorLog:
        """
        Logs error context and saves it to PostgreSQL error log.
        
        Validates: Requirements 10.7
        """
        tb = traceback.format_exc()
        
        # Create ErrorLog model
        err_log = ErrorLog(
            session_id=session_id or "system",
            error_type=error_type,
            error_message=message,
            component=component,
            context=context or {},
            stack_trace=tb,
            severity=severity,
            timestamp=datetime.utcnow()
        )
        
        # Log to structured JSON logs
        log_error(logger, err_log)
        
        # Increment metrics
        self.metrics.record_latency(f"error_{error_type}", 1.0, session_id=session_id)
        
        # Save to database if available
        if self.db and self.db.is_initialized():
            try:
                query = """
                    INSERT INTO error_logs (
                        session_id, error_type, error_message, error_context, stack_trace, occurred_at
                    ) VALUES ($1, $2, $3, $4, $5, $6);
                """
                # Handle nullable session_id
                db_session = session_id if session_id and session_id != "system" else None
                await self.db.execute(
                    query,
                    db_session,
                    error_type,
                    message,
                    json.dumps(context or {}),
                    tb,
                    datetime.utcnow()
                )
            except Exception as db_err:
                logger.error(f"Failed to save error log to DB: {db_err}")
                
        return err_log

    async def handle_stt_error(self, session_id: str, error: Exception) -> str:
        """STT service error handling. Validates: Requirements 10.1"""
        await self.log_and_record_error(
            session_id=session_id,
            error_type="STT_FAILURE",
            message=str(error),
            component="STT"
        )
        return "I'm sorry, I didn't quite catch that. Could you please repeat what you said?"

    async def handle_llm_error(self, session_id: str, error: Exception) -> str:
        """LLM service error handling. Validates: Requirements 10.2"""
        await self.log_and_record_error(
            session_id=session_id,
            error_type="LLM_FAILURE",
            message=str(error),
            component="LLM"
        )
        return "I'm experiencing a small glitch on my end, but let's keep going. Can you tell me more about your target degree or intake?"

    async def handle_tts_error(self, session_id: str, error: Exception) -> None:
        """TTS service error handling. Validates: Requirements 10.3"""
        await self.log_and_record_error(
            session_id=session_id,
            error_type="TTS_FAILURE",
            message=str(error),
            component="TTS"
        )

    async def handle_network_error(self, session_id: str, error: Exception) -> None:
        """Network connectivity error handling. Validates: Requirements 10.4"""
        await self.log_and_record_error(
            session_id=session_id,
            error_type="NETWORK_FAILURE",
            message=str(error),
            component="NETWORK"
        )
