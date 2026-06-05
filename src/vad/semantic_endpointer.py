"""
Semantic endpointing for detecting natural conversation turn boundaries.

Validates: Requirements 2.3, 2.4
"""

import asyncio
import logging
import re
from typing import Optional

from src.models.data_models import ConversationContext, EndpointDecision

logger = logging.getLogger(__name__)


class SemanticEndpointer:
    """
    Analyzes utterance completeness to distinguish between natural pauses
    and turn completion.
    
    Validates: Requirements 2.3, 2.4
    """
    
    # Base endpointing timeout in milliseconds
    BASE_TIMEOUT_MS = 700
    
    # Extended timeout for incomplete thoughts
    EXTENDED_TIMEOUT_MS = 500
    
    # Trailing conjunctions that indicate incomplete thoughts
    TRAILING_CONJUNCTIONS = [
        "and", "but", "or", "so", "because", "however", "although",
        "while", "if", "when", "where", "which", "that"
    ]
    
    # Question words that indicate questions
    QUESTION_WORDS = [
        "what", "when", "where", "who", "whom", "whose", "why", "how",
        "can", "could", "would", "should", "will", "do", "does", "did",
        "is", "are", "was", "were"
    ]
    
    def __init__(self):
        """Initialize the semantic endpointer."""
        self._analysis_timeout_ms = 200  # Maximum time for semantic analysis
    
    async def analyze_utterance(
        self,
        text: str,
        context: Optional[ConversationContext] = None
    ) -> EndpointDecision:
        """
        Analyze utterance completeness to determine if turn should end.
        
        Args:
            text: Transcribed text to analyze
            context: Optional conversation context for better analysis
            
        Returns:
            EndpointDecision with recommendation
            
        Validates: Requirements 2.3, 2.4
        """
        try:
            # Run analysis with timeout
            decision = await asyncio.wait_for(
                self._analyze_internal(text, context),
                timeout=self._analysis_timeout_ms / 1000.0
            )
            return decision
            
        except asyncio.TimeoutError:
            logger.warning(
                f"Semantic analysis timeout after {self._analysis_timeout_ms}ms",
                extra={"text": text[:50]}
            )
            # Default to incomplete on timeout
            return EndpointDecision(
                should_endpoint=False,
                confidence=0.5,
                is_complete_thought=False,
                recommended_wait_ms=self.EXTENDED_TIMEOUT_MS,
                reasoning="Analysis timeout - defaulting to incomplete"
            )
        except Exception as e:
            logger.error(f"Error in semantic analysis: {e}", exc_info=True)
            # Default to complete on error to avoid blocking
            return EndpointDecision(
                should_endpoint=True,
                confidence=0.5,
                is_complete_thought=True,
                recommended_wait_ms=0,
                reasoning=f"Analysis error - defaulting to complete: {str(e)}"
            )
    
    async def _analyze_internal(
        self,
        text: str,
        context: Optional[ConversationContext]
    ) -> EndpointDecision:
        """
        Internal analysis logic.
        
        Args:
            text: Text to analyze
            context: Optional conversation context
            
        Returns:
            EndpointDecision
        """
        if not text or not text.strip():
            return EndpointDecision(
                should_endpoint=False,
                confidence=1.0,
                is_complete_thought=False,
                recommended_wait_ms=self.BASE_TIMEOUT_MS,
                reasoning="Empty text"
            )
        
        text_clean = text.strip()
        text_lower = text_clean.lower()
        
        # Check for complete thought indicators
        is_complete = self.is_complete_thought(text_clean)
        
        if is_complete:
            return EndpointDecision(
                should_endpoint=True,
                confidence=0.9,
                is_complete_thought=True,
                recommended_wait_ms=0,
                reasoning="Complete thought detected"
            )
        else:
            return EndpointDecision(
                should_endpoint=False,
                confidence=0.8,
                is_complete_thought=False,
                recommended_wait_ms=self.EXTENDED_TIMEOUT_MS,
                reasoning="Incomplete thought - waiting for continuation"
            )
    
    def is_complete_thought(self, text: str) -> bool:
        """
        Check if the text represents a complete thought.
        
        Args:
            text: Text to check
            
        Returns:
            True if complete thought, False otherwise
            
        Validates: Requirements 2.3
        """
        if not text or not text.strip():
            return False
        
        text_clean = text.strip()
        text_lower = text_clean.lower()
        
        # Check for sentence-ending punctuation
        if text_clean[-1] in ['.', '!', '?']:
            # Check if it's not a trailing conjunction before punctuation
            words = text_lower.split()
            if len(words) > 1:
                second_last_word = words[-2] if len(words) > 1 else ""
                if second_last_word in self.TRAILING_CONJUNCTIONS:
                    return False
            return True
        
        # Check for trailing conjunctions (incomplete)
        words = text_lower.split()
        if words:
            last_word = words[-1].rstrip('.,!?;:')
            if last_word in self.TRAILING_CONJUNCTIONS:
                return False
        
        # Check for questions (usually complete)
        if self._is_question(text_clean):
            return True
        
        # Check for very short utterances (likely incomplete)
        if len(words) < 3:
            return False
        
        # Check for common incomplete patterns
        if self._has_incomplete_pattern(text_lower):
            return False
        
        # Default: if it has reasonable length and no incomplete indicators,
        # consider it complete
        if len(words) >= 5:
            return True
        
        return False
    
    def _is_question(self, text: str) -> bool:
        """
        Check if the text is a question.
        
        Args:
            text: Text to check
            
        Returns:
            True if question, False otherwise
        """
        text_lower = text.lower()
        
        # Check for question mark
        if '?' in text:
            return True
        
        # Check for question words at the start
        words = text_lower.split()
        if words and words[0] in self.QUESTION_WORDS:
            return True
        
        return False
    
    def _has_incomplete_pattern(self, text_lower: str) -> bool:
        """
        Check for common incomplete sentence patterns.
        
        Args:
            text_lower: Lowercase text to check
            
        Returns:
            True if incomplete pattern detected
        """
        incomplete_patterns = [
            r'\bi\s+want\s+to\s*$',  # "I want to"
            r'\bi\s+need\s+to\s*$',  # "I need to"
            r'\bi\s+would\s+like\s+to\s*$',  # "I would like to"
            r'\bi\s+am\s+going\s+to\s*$',  # "I am going to"
            r'\blet\s+me\s*$',  # "let me"
            r'\bcan\s+you\s*$',  # "can you"
            r'\bcould\s+you\s*$',  # "could you"
            r'\bwill\s+you\s*$',  # "will you"
            r'\bshould\s+i\s*$',  # "should I"
        ]
        
        for pattern in incomplete_patterns:
            if re.search(pattern, text_lower):
                return True
        
        return False
    
    def get_base_timeout_ms(self) -> int:
        """
        Get the base endpointing timeout.
        
        Returns:
            Base timeout in milliseconds
        """
        return self.BASE_TIMEOUT_MS
    
    def get_extended_timeout_ms(self) -> int:
        """
        Get the extended timeout for incomplete thoughts.
        
        Returns:
            Extended timeout in milliseconds
        """
        return self.EXTENDED_TIMEOUT_MS
