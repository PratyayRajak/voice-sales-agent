"""
E2E Call Simulator for testing conversation flows, objections, and interruptions.

Validates: All system Happy Path, Objection Handling, and Completion properties.
"""

import logging
from typing import List, Tuple, Optional

from src.models.data_models import ConversationContext
from src.conversation.conversation_manager import ConversationManager

logger = logging.getLogger(__name__)


class ConversationSimulator:
    """
    Simulates complete prospect interactions and scripts call transcripts.
    
    Validates: Requirements 5.1-5.7, 6.1-6.6, 7.1-7.6, 8.1, 8.3, 8.4, 8.6, 9.2, 9.3, 9.4, 11.1, 11.2, 11.4, 11.5, 11.6, 13.1, 13.2
    """
    
    def __init__(self, conversation_manager: ConversationManager):
        """
        Initialize the simulator.
        
        Args:
            conversation_manager: ConversationManager instance
        """
        self.manager = conversation_manager
        
    async def simulate_call(
        self,
        context: ConversationContext,
        prospect_script: List[str]
    ) -> List[Tuple[str, str]]:
        """
        Simulate a complete call turn by turn using the scripted utterances.
        
        Args:
            context: ConversationContext
            prospect_script: List of prospect utterances in order
            
        Returns:
            List of (prospect_utterance, agent_response) tuples
        """
        history = []
        
        # Start of session
        # Initial greeting from state machine is usually requested by sending empty or starting trigger
        initial_agent = await self.manager.process_utterance(context, "")
        history.append(("START_CALL", initial_agent))
        
        for utterance in prospect_script:
            agent_response = await self.manager.process_utterance(context, utterance)
            history.append((utterance, agent_response))
            
            # If closing state reached, stop
            if context.current_phase == "closing":
                break
                
        return history
