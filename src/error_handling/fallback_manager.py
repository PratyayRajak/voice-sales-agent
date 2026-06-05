"""
Phase-aware fallback responses and active connection recovery procedures.

Validates: Requirements 10.1, 10.2, 10.4, 10.5, 10.6
"""

import asyncio
import logging
from typing import Dict, Any, Optional

from src.models.data_models import ConversationContext
from src.models.enums import ConversationPhase

logger = logging.getLogger(__name__)


class FallbackManager:
    """
    Manages recovery responses and network reconnection attempts.
    
    Validates: Requirements 10.1, 10.2, 10.4, 10.5, 10.6
    """
    
    # Phase-specific fallback responses when LLM is down
    FALLBACK_RESPONSES = {
        ConversationPhase.GREETING: (
            "Hi there! Welcome to Ambitio. I'm your voice assistant today, "
            "here to help you explore study abroad opportunities. Before we begin, "
            "please note this call is recorded. Is it alright if we proceed?"
        ),
        ConversationPhase.QUALIFYING: (
            "Thanks for sharing. I'd love to know more about your goals. "
            "What current level of education do you have, and which degree are you looking to target?"
        ),
        ConversationPhase.PRESENTING: (
            "Ambitio helps you stand out with AI-powered profile analysis and elite mentors "
            "from top global universities. We offer Pro, Elite, and Nova plans tailored to your needs. "
            "Would you be interested in speaking with one of our expert sales consultants?"
        ),
        ConversationPhase.OBJECTION_HANDLING: (
            "I completely understand that studying abroad is a major financial decision. "
            "Think of Ambitio as an investment that maximizes your chance of getting high-value scholarships. "
            "Would you be open to booking a free consultation to look at options?"
        ),
        ConversationPhase.SCHEDULING: (
            "Let's get a call booked with our expert consultant. I have slots available "
            "tomorrow at 10 AM, 2 PM, or 4 PM. Do any of these times work for you?"
        ),
        ConversationPhase.CLOSING: (
            "Thank you so much for your time today! I have logged your details. "
            "We look forward to helping you achieve your dreams. Have a wonderful day!"
        )
    }

    def get_fallback_response(self, context: ConversationContext) -> str:
        """
        Get a fallback response tailored to the current conversation phase.
        
        Validates: Requirements 10.2
        """
        phase = context.current_phase
        return self.FALLBACK_RESPONSES.get(
            phase,
            "I'm here to help you guide your study abroad journey. Let's discuss your targets or book a consultation!"
        )

    async def attempt_reconnection(self, check_conn_func, max_duration_seconds: int = 30) -> bool:
        """
        Attempts reconnection every 5 seconds up to 30 seconds.
        
        Args:
            check_conn_func: An async zero-argument function returning True if connection is restored.
            max_duration_seconds: Reconnection timeout
            
        Returns:
            True if connection was successfully restored
            
        Validates: Requirements 10.4
        """
        elapsed = 0
        interval = 5
        
        logger.warning("Active voice pipeline lost connection. Starting reconnection attempts...")
        
        while elapsed < max_duration_seconds:
            try:
                restored = await check_conn_func()
                if restored:
                    logger.info("Pipeline network connectivity restored successfully.")
                    return True
            except Exception as e:
                logger.debug(f"Reconnection ping failed: {e}")
                
            await asyncio.sleep(interval)
            elapsed += interval
            
        logger.error(f"Failed to reconnect after {max_duration_seconds} seconds.")
        return False

    def get_disconnection_follow_up(self) -> str:
        """
        Fallback message when reconnection fails entirely.
        
        Validates: Requirements 10.5
        """
        return (
            "It looks like we're having trouble maintaining a stable connection. "
            "No worries! We have saved your progress. Please feel free to email us at "
            "support@ambitio.com or call us back at +1-800-AMBITIO to resume your session."
        )
        
    def get_poor_audio_message(self) -> str:
        """
        Notification message for poor audio quality.
        
        Validates: Requirements 10.6
        """
        return (
            "I'm noticing some background noise or a weak audio signal on your side. "
            "Please check your microphone or move to a quieter spot so I can hear you clearly!"
        )
