"""
Deepgram Speech-to-Text service integration.

Validates: Requirements 1.1, 1.3
"""

import asyncio
import logging
import time
from typing import Callable, Optional

from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    LiveOptions,
    LiveTranscriptionEvents,
)

logger = logging.getLogger(__name__)


class Transcription:
    """Transcription result from STT service."""
    
    def __init__(
        self,
        text: str,
        is_final: bool,
        confidence: float,
        latency_ms: Optional[float] = None
    ):
        """
        Initialize transcription result.
        
        Args:
            text: Transcribed text
            is_final: Whether this is a final transcription
            confidence: Confidence score (0.0 to 1.0)
            latency_ms: Transcription latency in milliseconds
        """
        self.text = text
        self.is_final = is_final
        self.confidence = confidence
        self.latency_ms = latency_ms


class DeepgramSTTService:
    """
    Deepgram streaming Speech-to-Text service.
    
    Validates: Requirements 1.1, 1.3
    """
    
    def __init__(self, api_key: str):
        """
        Initialize Deepgram STT service.
        
        Args:
            api_key: Deepgram API key
            
        Validates: Requirements 1.1
        """
        self.api_key = api_key
        
        # Configure Deepgram client
        config = DeepgramClientOptions(
            options={"keepalive": "true"}
        )
        self.client = DeepgramClient(api_key, config)
        
        # Active connections
        self._connections: dict[str, any] = {}
        self._transcription_callbacks: list[Callable] = []
        self._latency_metrics: dict[str, list[float]] = {}
        
        logger.info("Deepgram STT service initialized")
    
    async def start_stream(self, session_id: str) -> None:
        """
        Start a streaming transcription session.
        
        Args:
            session_id: Session identifier
            
        Validates: Requirements 1.1, 1.3
        """
        try:
            # Configure live transcription options
            options = LiveOptions(
                model="nova-2",  # Best latency/accuracy balance
                language="en-US",
                encoding="linear16",
                sample_rate=16000,
                channels=1,
                interim_results=True,  # Enable for low latency
                punctuate=True,
                smart_format=True,
                utterance_end_ms=1000,
                vad_events=True,
            )
            
            # Create live transcription connection
            connection = self.client.listen.live.v("1")
            
            # Set up event handlers
            connection.on(LiveTranscriptionEvents.Open, lambda: self._on_open(session_id))
            connection.on(LiveTranscriptionEvents.Transcript, lambda result: self._on_transcript(session_id, result))
            connection.on(LiveTranscriptionEvents.Error, lambda error: self._on_error(session_id, error))
            connection.on(LiveTranscriptionEvents.Close, lambda: self._on_close(session_id))
            
            # Start connection
            if await connection.start(options):
                self._connections[session_id] = connection
                self._latency_metrics[session_id] = []
                
                logger.info(
                    f"Started Deepgram stream for session {session_id}",
                    extra={"session_id": session_id}
                )
            else:
                logger.error(
                    f"Failed to start Deepgram stream for session {session_id}",
                    extra={"session_id": session_id}
                )
                
        except Exception as e:
            logger.error(
                f"Error starting Deepgram stream for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    async def send_audio(self, session_id: str, audio: bytes) -> None:
        """
        Send audio data to the streaming transcription.
        
        Args:
            session_id: Session identifier
            audio: Audio data bytes (PCM format, 16kHz, 16-bit)
            
        Validates: Requirements 1.1, 1.3
        """
        if session_id not in self._connections:
            logger.warning(
                f"No active connection for session {session_id}",
                extra={"session_id": session_id}
            )
            return
        
        try:
            connection = self._connections[session_id]
            await connection.send(audio)
            
        except Exception as e:
            logger.error(
                f"Error sending audio for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    async def stop_stream(self, session_id: str) -> None:
        """
        Stop the streaming transcription session.
        
        Args:
            session_id: Session identifier
            
        Validates: Requirements 1.1, 1.3
        """
        if session_id not in self._connections:
            logger.warning(
                f"No active connection to stop for session {session_id}",
                extra={"session_id": session_id}
            )
            return
        
        try:
            connection = self._connections[session_id]
            await connection.finish()
            
            # Remove connection
            del self._connections[session_id]
            
            logger.info(
                f"Stopped Deepgram stream for session {session_id}",
                extra={"session_id": session_id}
            )
            
        except Exception as e:
            logger.error(
                f"Error stopping Deepgram stream for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    def on_transcription(self, callback: Callable[[Transcription], None]) -> None:
        """
        Register a callback for transcription results.
        
        Args:
            callback: Function to call with Transcription objects
        """
        self._transcription_callbacks.append(callback)
        logger.debug(f"Registered transcription callback: {callback.__name__}")
    
    def get_latency_metrics(self, session_id: str) -> dict:
        """
        Get latency metrics for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dictionary with latency statistics
            
        Validates: Requirements 1.2
        """
        if session_id not in self._latency_metrics:
            return {
                "avg_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "count": 0
            }
        
        latencies = self._latency_metrics[session_id]
        
        if not latencies:
            return {
                "avg_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "count": 0
            }
        
        return {
            "avg_ms": sum(latencies) / len(latencies),
            "min_ms": min(latencies),
            "max_ms": max(latencies),
            "count": len(latencies)
        }
    
    def _on_open(self, session_id: str) -> None:
        """Handle connection open event."""
        logger.info(
            f"Deepgram connection opened for session {session_id}",
            extra={"session_id": session_id}
        )
    
    def _on_transcript(self, session_id: str, result: any) -> None:
        """
        Handle transcription result.
        
        Args:
            session_id: Session identifier
            result: Deepgram transcription result
        """
        try:
            # Extract transcription data
            if not result or not result.channel:
                return
            
            channel = result.channel
            if not channel.alternatives:
                return
            
            alternative = channel.alternatives[0]
            
            # Get transcript text
            text = alternative.transcript
            if not text or not text.strip():
                return
            
            # Get confidence
            confidence = alternative.confidence if hasattr(alternative, 'confidence') else 1.0
            
            # Determine if final
            is_final = result.is_final if hasattr(result, 'is_final') else False
            
            # Calculate latency (if available)
            latency_ms = None
            if hasattr(result, 'duration') and result.duration:
                latency_ms = result.duration * 1000
                self._latency_metrics[session_id].append(latency_ms)
            
            # Create transcription object
            transcription = Transcription(
                text=text,
                is_final=is_final,
                confidence=confidence,
                latency_ms=latency_ms
            )
            
            # Log transcription
            logger.debug(
                f"Transcription for session {session_id}: {text[:50]}...",
                extra={
                    "session_id": session_id,
                    "is_final": is_final,
                    "confidence": confidence,
                    "latency_ms": latency_ms
                }
            )
            
            # Trigger callbacks
            for callback in self._transcription_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        asyncio.create_task(callback(transcription))
                    else:
                        callback(transcription)
                except Exception as e:
                    logger.error(
                        f"Error in transcription callback: {e}",
                        exc_info=True
                    )
                    
        except Exception as e:
            logger.error(
                f"Error processing transcript for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    def _on_error(self, session_id: str, error: any) -> None:
        """
        Handle connection error.
        
        Args:
            session_id: Session identifier
            error: Error object
        """
        logger.error(
            f"Deepgram error for session {session_id}: {error}",
            extra={"session_id": session_id}
        )
    
    def _on_close(self, session_id: str) -> None:
        """Handle connection close event."""
        logger.info(
            f"Deepgram connection closed for session {session_id}",
            extra={"session_id": session_id}
        )
        
        # Clean up
        if session_id in self._connections:
            del self._connections[session_id]
    
    def is_connected(self, session_id: str) -> bool:
        """
        Check if a session has an active connection.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if connected
        """
        return session_id in self._connections
    
    async def cleanup(self) -> None:
        """Clean up all connections."""
        session_ids = list(self._connections.keys())
        
        for session_id in session_ids:
            await self.stop_stream(session_id)
        
        logger.info("Deepgram STT service cleaned up")
