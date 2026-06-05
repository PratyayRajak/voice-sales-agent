"""
Speech buffer management for quick interruption stops.

Validates: Requirements 3.2, 3.3
"""

import asyncio
import logging
from collections import deque
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class BufferState(Enum):
    """State of the speech buffer."""
    EMPTY = "empty"
    BUFFERING = "buffering"
    PLAYING = "playing"
    CLEARED = "cleared"


class SpeechBufferManager:
    """
    Manages TTS output buffer for quick stops during interruptions.
    
    Validates: Requirements 3.2, 3.3
    """
    
    # Target stop time in milliseconds
    STOP_TARGET_MS = 300
    
    # Target buffer clear time in milliseconds
    CLEAR_TARGET_MS = 100
    
    def __init__(self):
        """Initialize the speech buffer manager."""
        self._buffers: dict[str, deque] = {}
        self._buffer_states: dict[str, BufferState] = {}
        self._playback_tasks: dict[str, Optional[asyncio.Task]] = {}
        self._stop_times: list[float] = []
    
    async def clear_buffer(self, session_id: str) -> None:
        """
        Immediately clear the speech buffer for a session.
        
        Args:
            session_id: Session identifier
            
        Validates: Requirements 3.3
        """
        import time
        start_time = time.time()
        
        try:
            # Clear the buffer
            if session_id in self._buffers:
                self._buffers[session_id].clear()
            
            # Update state
            self._buffer_states[session_id] = BufferState.CLEARED
            
            # Calculate clear time
            clear_time_ms = (time.time() - start_time) * 1000
            
            logger.info(
                f"Buffer cleared for session {session_id}",
                extra={
                    "session_id": session_id,
                    "clear_time_ms": clear_time_ms
                }
            )
            
            # Verify buffer is empty
            if session_id in self._buffers and len(self._buffers[session_id]) > 0:
                logger.warning(
                    f"Buffer not fully cleared for session {session_id}",
                    extra={"session_id": session_id, "remaining_items": len(self._buffers[session_id])}
                )
            
        except Exception as e:
            logger.error(
                f"Error clearing buffer for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    async def stop_playback(self, session_id: str, max_latency_ms: int = 300) -> None:
        """
        Stop audio playback for a session within the specified latency.
        
        Args:
            session_id: Session identifier
            max_latency_ms: Maximum latency for stop operation (default: 300ms)
            
        Validates: Requirements 3.2
        """
        import time
        start_time = time.time()
        
        try:
            # Cancel playback task if running
            if session_id in self._playback_tasks:
                task = self._playback_tasks[session_id]
                if task and not task.done():
                    task.cancel()
                    try:
                        await asyncio.wait_for(task, timeout=max_latency_ms / 1000.0)
                    except (asyncio.CancelledError, asyncio.TimeoutError):
                        pass
            
            # Clear the buffer
            await self.clear_buffer(session_id)
            
            # Update state
            self._buffer_states[session_id] = BufferState.EMPTY
            
            # Calculate stop time
            stop_time_ms = (time.time() - start_time) * 1000
            self._stop_times.append(stop_time_ms)
            
            logger.info(
                f"Playback stopped for session {session_id}",
                extra={
                    "session_id": session_id,
                    "stop_time_ms": stop_time_ms,
                    "within_target": stop_time_ms <= max_latency_ms
                }
            )
            
            if stop_time_ms > max_latency_ms:
                logger.warning(
                    f"Stop latency exceeded target for session {session_id}",
                    extra={
                        "session_id": session_id,
                        "stop_time_ms": stop_time_ms,
                        "target_ms": max_latency_ms,
                        "exceeded_by_ms": stop_time_ms - max_latency_ms
                    }
                )
            
        except Exception as e:
            logger.error(
                f"Error stopping playback for session {session_id}: {e}",
                extra={"session_id": session_id},
                exc_info=True
            )
    
    def get_buffer_state(self, session_id: str) -> BufferState:
        """
        Get the current buffer state for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Current BufferState
        """
        return self._buffer_states.get(session_id, BufferState.EMPTY)
    
    def add_to_buffer(self, session_id: str, audio_chunk: bytes) -> None:
        """
        Add an audio chunk to the buffer.
        
        Args:
            session_id: Session identifier
            audio_chunk: Audio data to buffer
        """
        if session_id not in self._buffers:
            self._buffers[session_id] = deque()
        
        self._buffers[session_id].append(audio_chunk)
        self._buffer_states[session_id] = BufferState.BUFFERING
        
        logger.debug(
            f"Added audio chunk to buffer for session {session_id}",
            extra={
                "session_id": session_id,
                "chunk_size": len(audio_chunk),
                "buffer_size": len(self._buffers[session_id])
            }
        )
    
    def get_next_chunk(self, session_id: str) -> Optional[bytes]:
        """
        Get the next audio chunk from the buffer.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Next audio chunk or None if buffer is empty
        """
        if session_id not in self._buffers or not self._buffers[session_id]:
            return None
        
        chunk = self._buffers[session_id].popleft()
        
        # Update state
        if not self._buffers[session_id]:
            self._buffer_states[session_id] = BufferState.EMPTY
        else:
            self._buffer_states[session_id] = BufferState.PLAYING
        
        return chunk
    
    def get_buffer_size(self, session_id: str) -> int:
        """
        Get the number of chunks in the buffer.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Number of buffered chunks
        """
        if session_id not in self._buffers:
            return 0
        return len(self._buffers[session_id])
    
    def is_empty(self, session_id: str) -> bool:
        """
        Check if the buffer is empty.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if buffer is empty
        """
        return self.get_buffer_size(session_id) == 0
    
    def set_playback_task(self, session_id: str, task: asyncio.Task) -> None:
        """
        Set the playback task for a session.
        
        Args:
            session_id: Session identifier
            task: Playback task
        """
        self._playback_tasks[session_id] = task
    
    def get_average_stop_time_ms(self) -> float:
        """
        Get the average stop time across all stops.
        
        Returns:
            Average stop time in milliseconds
        """
        if not self._stop_times:
            return 0.0
        return sum(self._stop_times) / len(self._stop_times)
    
    def reset_metrics(self) -> None:
        """Reset stop time metrics."""
        self._stop_times.clear()
        logger.debug("Reset speech buffer metrics")
    
    async def cleanup_session(self, session_id: str) -> None:
        """
        Clean up resources for a session.
        
        Args:
            session_id: Session identifier
        """
        # Stop playback
        await self.stop_playback(session_id)
        
        # Remove session data
        if session_id in self._buffers:
            del self._buffers[session_id]
        if session_id in self._buffer_states:
            del self._buffer_states[session_id]
        if session_id in self._playback_tasks:
            del self._playback_tasks[session_id]
        
        logger.info(
            f"Cleaned up buffer resources for session {session_id}",
            extra={"session_id": session_id}
        )
