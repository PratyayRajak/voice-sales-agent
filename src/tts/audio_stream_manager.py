"""
Audio stream management for TTS playback.

Validates: Requirements 1.1, 1.3
"""

import asyncio
import logging
from typing import AsyncIterator, Optional

logger = logging.getLogger(__name__)


class AudioStreamManager:
    """
    Manages audio streaming and playback for TTS output.
    
    Validates: Requirements 1.1, 1.3
    """
    
    def __init__(self):
        """Initialize the audio stream manager."""
        self._playback_tasks: dict[str, Optional[asyncio.Task]] = {}
        self._is_playing: dict[str, bool] = {}
        self._playback_queues: dict[str, asyncio.Queue] = {}
    
    async def play_audio_stream(
        self,
        session_id: str,
        audio_stream: AsyncIterator[bytes]
    ) -> None:
        """
        Play an audio stream for a session.
        
        Args:
            session_id: Session identifier
            audio_stream: Async iterator of audio chunks
            
        Validates: Requirements 1.1, 1.3
        """
        try:
            self._is_playing[session_id] = True
            
            logger.info(
                f"Started audio playback for session {session_id}",
                extra={"session_id": session_id}
            )
            
            # Create playback queue
            if session_id not in self._playback_queues:
                self._playback_queues[session_id] = asyncio.Queue()
            
            # Process audio stream
            async for audio_chunk in audio_stream:
                if not self._is_playing.get(session_id, False):
                    logger.info(
                        f"Playback stopped for session {session_id}",
                        extra={"session_id": session_id}
                    )
                    break
                
                # In production, this would send audio to the output device
                # For now, we'll just log and simulate playback
                await self._play_chunk(session_id, audio_chunk)
            
            self._is_playing[session_id] = False
            
            logger.info(
                f"Completed audio playback for session {session_id}",
                extra={"session_id": session_id}
            )
            
        except asyncio.CancelledError:
            logger.info(
                f"Audio playback cancelled for session {session_id}",
                extra={"session_id": session_id}
            )
            self._is_playing[session_id] = False
        except Exception as e:
            logger.error(
                f"Error in audio playback for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
            self._is_playing[session_id] = False
    
    async def _play_chunk(self, session_id: str, audio_chunk: bytes) -> None:
        """
        Play a single audio chunk.
        
        In production, this would send the audio to the output device.
        
        Args:
            session_id: Session identifier
            audio_chunk: Audio data to play
        """
        # Simulate playback time based on chunk size
        # At 16kHz, 16-bit, mono: 32000 bytes per second
        chunk_duration_seconds = len(audio_chunk) / 32000.0
        
        logger.debug(
            f"Playing audio chunk for session {session_id}",
            extra={
                "session_id": session_id,
                "chunk_size": len(audio_chunk),
                "duration_seconds": chunk_duration_seconds
            }
        )
        
        # In production, this would be replaced with actual audio output
        # For now, simulate the playback time
        await asyncio.sleep(chunk_duration_seconds)
    
    async def stop_playback(self, session_id: str) -> None:
        """
        Stop audio playback for a session.
        
        Args:
            session_id: Session identifier
            
        Validates: Requirements 1.1, 1.3
        """
        self._is_playing[session_id] = False
        
        # Cancel playback task if running
        if session_id in self._playback_tasks:
            task = self._playback_tasks[session_id]
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        # Clear playback queue
        if session_id in self._playback_queues:
            while not self._playback_queues[session_id].empty():
                try:
                    self._playback_queues[session_id].get_nowait()
                except asyncio.QueueEmpty:
                    break
        
        logger.info(
            f"Stopped audio playback for session {session_id}",
            extra={"session_id": session_id}
        )
    
    def is_playing(self, session_id: str) -> bool:
        """
        Check if audio is currently playing for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if audio is playing
        """
        return self._is_playing.get(session_id, False)
    
    def start_playback_task(
        self,
        session_id: str,
        audio_stream: AsyncIterator[bytes]
    ) -> asyncio.Task:
        """
        Start a playback task in the background.
        
        Args:
            session_id: Session identifier
            audio_stream: Audio stream to play
            
        Returns:
            Playback task
        """
        task = asyncio.create_task(
            self.play_audio_stream(session_id, audio_stream)
        )
        self._playback_tasks[session_id] = task
        
        logger.info(
            f"Started playback task for session {session_id}",
            extra={"session_id": session_id}
        )
        
        return task
    
    async def wait_for_playback(self, session_id: str, timeout: Optional[float] = None) -> bool:
        """
        Wait for playback to complete.
        
        Args:
            session_id: Session identifier
            timeout: Optional timeout in seconds
            
        Returns:
            True if playback completed, False if timeout
        """
        if session_id not in self._playback_tasks:
            return True
        
        task = self._playback_tasks[session_id]
        if not task or task.done():
            return True
        
        try:
            if timeout:
                await asyncio.wait_for(task, timeout=timeout)
            else:
                await task
            return True
        except asyncio.TimeoutError:
            logger.warning(
                f"Playback timeout for session {session_id}",
                extra={"session_id": session_id, "timeout": timeout}
            )
            return False
        except Exception as e:
            logger.error(
                f"Error waiting for playback: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
            return False
    
    async def cleanup_session(self, session_id: str) -> None:
        """
        Clean up resources for a session.
        
        Args:
            session_id: Session identifier
        """
        # Stop playback
        await self.stop_playback(session_id)
        
        # Remove session data
        if session_id in self._is_playing:
            del self._is_playing[session_id]
        if session_id in self._playback_tasks:
            del self._playback_tasks[session_id]
        if session_id in self._playback_queues:
            del self._playback_queues[session_id]
        
        logger.info(
            f"Cleaned up audio resources for session {session_id}",
            extra={"session_id": session_id}
        )
    
    def get_active_sessions(self) -> list[str]:
        """
        Get list of sessions with active playback.
        
        Returns:
            List of session IDs
        """
        return [
            session_id
            for session_id, is_playing in self._is_playing.items()
            if is_playing
        ]
