"""
Transcription buffer for managing partial and final transcriptions.

Validates: Requirements 1.1, 1.3
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TranscriptionBuffer:
    """
    Manages partial and final transcriptions from STT service.
    
    Validates: Requirements 1.1, 1.3
    """
    
    def __init__(self):
        """Initialize the transcription buffer."""
        self._partial_text: str = ""
        self._final_text: str = ""
        self._partial_confidence: float = 0.0
        self._final_confidence: float = 0.0
        self._has_partial: bool = False
        self._has_final: bool = False
    
    def add_partial(self, text: str, confidence: float) -> None:
        """
        Add a partial (interim) transcription.
        
        Partial transcriptions are temporary and will be replaced
        by subsequent partials or finalized.
        
        Args:
            text: Partial transcription text
            confidence: Confidence score (0.0 to 1.0)
            
        Validates: Requirements 1.1, 1.3
        """
        self._partial_text = text
        self._partial_confidence = confidence
        self._has_partial = True
        
        logger.debug(
            f"Added partial transcription: {text[:50]}...",
            extra={
                "text_length": len(text),
                "confidence": confidence
            }
        )
    
    def finalize(self, text: str, confidence: float) -> str:
        """
        Finalize the transcription with the final result.
        
        Args:
            text: Final transcription text
            confidence: Confidence score (0.0 to 1.0)
            
        Returns:
            The finalized text
            
        Validates: Requirements 1.1, 1.3
        """
        self._final_text = text
        self._final_confidence = confidence
        self._has_final = True
        
        # Clear partial since we have final
        self._partial_text = ""
        self._partial_confidence = 0.0
        self._has_partial = False
        
        logger.debug(
            f"Finalized transcription: {text[:50]}...",
            extra={
                "text_length": len(text),
                "confidence": confidence
            }
        )
        
        return text
    
    def get_current_text(self) -> str:
        """
        Get the current best transcription text.
        
        Returns partial if available, otherwise final.
        
        Returns:
            Current transcription text
        """
        if self._has_partial:
            return self._partial_text
        elif self._has_final:
            return self._final_text
        else:
            return ""
    
    def get_final_text(self) -> Optional[str]:
        """
        Get the final transcription text if available.
        
        Returns:
            Final text or None if not finalized
        """
        if self._has_final:
            return self._final_text
        return None
    
    def get_partial_text(self) -> Optional[str]:
        """
        Get the partial transcription text if available.
        
        Returns:
            Partial text or None if not available
        """
        if self._has_partial:
            return self._partial_text
        return None
    
    def get_confidence(self) -> float:
        """
        Get the confidence score for the current text.
        
        Returns:
            Confidence score (0.0 to 1.0)
        """
        if self._has_partial:
            return self._partial_confidence
        elif self._has_final:
            return self._final_confidence
        else:
            return 0.0
    
    def has_final(self) -> bool:
        """
        Check if a final transcription is available.
        
        Returns:
            True if final transcription is available
        """
        return self._has_final
    
    def has_partial(self) -> bool:
        """
        Check if a partial transcription is available.
        
        Returns:
            True if partial transcription is available
        """
        return self._has_partial
    
    def is_empty(self) -> bool:
        """
        Check if the buffer is empty.
        
        Returns:
            True if no transcription is available
        """
        return not self._has_partial and not self._has_final
    
    def clear(self) -> None:
        """Clear all transcriptions from the buffer."""
        self._partial_text = ""
        self._final_text = ""
        self._partial_confidence = 0.0
        self._final_confidence = 0.0
        self._has_partial = False
        self._has_final = False
        
        logger.debug("Transcription buffer cleared")
    
    def get_state(self) -> dict:
        """
        Get the current state of the buffer.
        
        Returns:
            Dictionary with buffer state
        """
        return {
            "has_partial": self._has_partial,
            "has_final": self._has_final,
            "partial_text": self._partial_text if self._has_partial else None,
            "final_text": self._final_text if self._has_final else None,
            "partial_confidence": self._partial_confidence if self._has_partial else None,
            "final_confidence": self._final_confidence if self._has_final else None,
            "current_text": self.get_current_text(),
            "is_empty": self.is_empty()
        }
