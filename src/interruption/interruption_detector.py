"""
Interruption detection for handling prospect interruptions during agent speech.

Validates: Requirements 3.1, 3.4
"""

import asyncio
import logging
import time
from typing import Callable, Optional

from src.models.data_models import VADResult
from src.vad import VADProcessor

logger = logging.getLogger(__name__)


class InterruptionDetector:
    """
    Monitors for prospect speech during agent output to detect interruptions.
    
    Validates: Requirements 3.1, 3.4
    """
    
    # Target interruption detection time in milliseconds
    DETECTION_TARGET_MS = 200
    
    # Minimum duration of speech to consider it an interruption (ms)
    MIN_INTERRUPTION_DURATION_MS = 300
    
    def __init__(self, vad_processor: VADProcessor):
        """
        Initialize the interruption detector.
        
        Args:
            vad_processor: VAD processor for detecting speech
            
        Validates: Requirements 3.1
        """
        self.vad_processor = vad_processor
        self._monitoring_tasks: dict[str, asyncio.Task] = {}
        self._interruption_callbacks: list[Callable] = []
        self._detection_latencies: list[float] = []
        self._is_monitoring: dict[str, bool] = {}
        self._interruption_start_time: dict[str, Optional[float]] = {}
    
    async def monitor_for_interruption(self, session_id: str) -> None:
        """
        Start monitoring for interruptions during agent speech.
        
        This method runs continuously while the agent is speaking,
        checking for prospect speech that would indicate an interruption.
        
        Args:
            session_id: Session identifier
            
        Validates: Requirements 3.1, 3.4
        """
        self._is_monitoring[session_id] = True
        self._interruption_start_time[session_id] = None
        
        logger.info(
            f"Started interruption monitoring for session {session_id}",
            extra={"session_id": session_id}
        )
        
        try:
            while self._is_monitoring.get(session_id, False):
                # Check for speech activity
                # Note: In real implementation, this would receive audio frames
                # from the audio input stream
                
                # Simulate audio frame processing
                # In production, this would be replaced with actual audio capture
                await asyncio.sleep(0.01)  # 10ms polling interval
                
                # This is a placeholder - actual implementation would:
                # 1. Capture audio from microphone/input stream
                # 2. Process through VAD
                # 3. Detect interruption
                # 4. Trigger callbacks
                
        except asyncio.CancelledError:
            logger.info(
                f"Interruption monitoring cancelled for session {session_id}",
                extra={"session_id": session_id}
            )
        except Exception as e:
            logger.error(
                f"Error in interruption monitoring: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
        finally:
            self._is_monitoring[session_id] = False
    
    async def process_audio_for_interruption(
        self,
        session_id: str,
        audio: bytes
    ) -> bool:
        """
        Process audio frame to check for interruption.
        
        Args:
            session_id: Session identifier
            audio: Audio frame bytes
            
        Returns:
            True if interruption detected, False otherwise
            
        Validates: Requirements 3.1
        """
        if not self._is_monitoring.get(session_id, False):
            return False
        
        try:
            # Process audio through VAD
            vad_result = await self.vad_processor.process_audio_frame(audio)
            
            # Check if speech is detected
            if vad_result.is_speech and vad_result.confidence > 0.5:
                current_time = time.time()
                
                # Track interruption start time
                if self._interruption_start_time[session_id] is None:
                    self._interruption_start_time[session_id] = current_time
                    logger.debug(
                        f"Potential interruption started for session {session_id}",
                        extra={"session_id": session_id}
                    )
                else:
                    # Check if interruption duration exceeds minimum
                    duration_ms = (current_time - self._interruption_start_time[session_id]) * 1000
                    
                    if duration_ms >= self.MIN_INTERRUPTION_DURATION_MS:
                        # Calculate detection latency
                        detection_latency_ms = duration_ms
                        self._detection_latencies.append(detection_latency_ms)
                        
                        logger.info(
                            f"Interruption detected for session {session_id}",
                            extra={
                                "session_id": session_id,
                                "detection_latency_ms": detection_latency_ms,
                                "confidence": vad_result.confidence
                            }
                        )
                        
                        # Trigger callbacks
                        await self._trigger_interruption_callbacks(session_id)
                        
                        # Reset interruption tracking
                        self._interruption_start_time[session_id] = None
                        
                        return True
            else:
                # No speech detected, reset interruption tracking
                self._interruption_start_time[session_id] = None
            
            return False
            
        except Exception as e:
            logger.error(
                f"Error processing audio for interruption: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
            return False
    
    def on_interruption_detected(self, callback: Callable) -> None:
        """
        Register a callback to be called when an interruption is detected.
        
        Args:
            callback: Async function to call on interruption
                     Should accept session_id as parameter
        """
        self._interruption_callbacks.append(callback)
        logger.debug(f"Registered interruption callback: {callback.__name__}")
    
    async def _trigger_interruption_callbacks(self, session_id: str) -> None:
        """
        Trigger all registered interruption callbacks.
        
        Args:
            session_id: Session identifier
        """
        for callback in self._interruption_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(session_id)
                else:
                    callback(session_id)
            except Exception as e:
                logger.error(
                    f"Error in interruption callback {callback.__name__}: {e}",
                    extra={"session_id": session_id},
                    exc_info=True
                )
    
    def get_detection_latency(self) -> float:
        """
        Get the average detection latency in milliseconds.
        
        Returns:
            Average detection latency in ms
            
        Validates: Requirements 3.1
        """
        if not self._detection_latencies:
            return 0.0
        
        return sum(self._detection_latencies) / len(self._detection_latencies)
    
    def start_monitoring(self, session_id: str) -> None:
        """
        Start monitoring for interruptions in a background task.
        
        Args:
            session_id: Session identifier
        """
        if session_id in self._monitoring_tasks:
            logger.warning(
                f"Monitoring already active for session {session_id}",
                extra={"session_id": session_id}
            )
            return
        
        task = asyncio.create_task(self.monitor_for_interruption(session_id))
        self._monitoring_tasks[session_id] = task
        
        logger.info(
            f"Started monitoring task for session {session_id}",
            extra={"session_id": session_id}
        )
    
    def stop_monitoring(self, session_id: str) -> None:
        """
        Stop monitoring for interruptions.
        
        Args:
            session_id: Session identifier
        """
        self._is_monitoring[session_id] = False
        
        if session_id in self._monitoring_tasks:
            task = self._monitoring_tasks[session_id]
            if not task.done():
                task.cancel()
            del self._monitoring_tasks[session_id]
        
        logger.info(
            f"Stopped monitoring for session {session_id}",
            extra={"session_id": session_id}
        )
    
    def is_monitoring(self, session_id: str) -> bool:
        """
        Check if monitoring is active for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if monitoring is active
        """
        return self._is_monitoring.get(session_id, False)
    
    def reset_metrics(self) -> None:
        """Reset detection latency metrics."""
        self._detection_latencies.clear()
        logger.debug("Reset interruption detection metrics")
