"""
Intent classification and entity extraction for prospect utterances.

Validates: Requirements 12.1, 12.3, 12.4, 12.7
"""

import asyncio
import logging
import re
from typing import Any, Dict, Optional

from src.llm import GeminiService
from src.models.data_models import ConversationContext, Intent
from src.models.enums import IntentType

logger = logging.getLogger(__name__)


class IntentClassifier:
    """
    Classifies prospect intents and extracts entities from utterances.
    
    Validates: Requirements 12.1, 12.3, 12.4, 12.7
    """
    
    # Keyword patterns for intent classification
    INTENT_KEYWORDS = {
        IntentType.PROVIDE_INFO: [
            "my name is", "i'm", "i am", "my email", "my phone",
            "i want to", "i'm interested in", "i'm looking for"
        ],
        IntentType.ASK_QUESTION: [
            "what", "when", "where", "who", "why", "how",
            "can you", "could you", "would you", "do you", "is it"
        ],
        IntentType.EXPRESS_CONCERN: [
            "worried", "concerned", "not sure", "hesitant", "doubt",
            "problem", "issue", "expensive", "too much", "can't afford"
        ],
        IntentType.SHOW_INTEREST: [
            "interested", "sounds good", "tell me more", "that's great",
            "i like", "perfect", "yes please", "definitely"
        ],
        IntentType.REQUEST_SCHEDULE: [
            "schedule", "book", "appointment", "call", "meeting",
            "talk to someone", "speak with", "consultation"
        ],
        IntentType.END_CONVERSATION: [
            "goodbye", "bye", "thanks bye", "gotta go", "have to go",
            "talk later", "call back", "not interested"
        ],
        IntentType.OFF_TOPIC: [
            "weather", "sports", "politics", "news", "movie",
            "cricket", "football", "basketball", "soccer", "tennis",
            "match", "game", "score", "team", "player", "watch",
            "restaurant", "food", "recipe", "travel", "vacation",
            "music", "song", "artist", "concert", "show"
        ],
        IntentType.AFFIRMATIVE: [
            "yes", "yeah", "yep", "sure", "okay", "ok", "alright",
            "definitely", "absolutely", "sounds good", "that works"
        ],
        IntentType.NEGATIVE: [
            "no", "nope", "nah", "not really", "don't think so",
            "maybe not", "probably not", "not interested"
        ],
    }
    
    # Entity extraction patterns
    ENTITY_PATTERNS = {
        "email": r"[\w\.-]+@[\w\.-]+\.\w+",
        "phone": r"\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
        "name": r"(?:my name is|i'm|i am|this is|call me)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        "country": r"(?:in|to|from)\s+(United States|USA|UK|United Kingdom|Canada|Australia|Germany|France|India|China|Japan|Singapore)",
        "degree": r"\b(master'?s?|bachelor'?s?|phd|mba|ms|ma|bs|ba)\b(?:\s+(?:degree|program))?",
        "university": r"(?:university of|at)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
    }
    
    # Topic keywords for question classification
    TOPIC_KEYWORDS = {
        "pricing": ["price", "cost", "fee", "expensive", "afford", "budget", "payment"],
        "features": ["feature", "offer", "provide", "include", "service", "tool", "help"],
        "timeline": ["when", "timeline", "how long", "duration", "start", "deadline"],
        "process": ["how", "process", "work", "step", "procedure", "apply"],
    }
    
    def __init__(self, llm_service: Optional[GeminiService] = None):
        """
        Initialize the intent classifier.
        
        Args:
            llm_service: Optional LLM service for advanced classification
        """
        self.llm_service = llm_service
    
    async def classify(
        self,
        text: str,
        context: Optional[ConversationContext] = None
    ) -> Intent:
        """
        Classify the intent of a prospect's utterance.
        
        Args:
            text: Prospect's utterance
            context: Optional conversation context
            
        Returns:
            Intent object with classification and confidence
            
        Validates: Requirements 12.1, 12.3, 12.4
        """
        if not text or not text.strip():
            return Intent(
                intent_type=IntentType.OFF_TOPIC,
                confidence=1.0,
                entities={}
            )
        
        text_lower = text.lower().strip()
        
        # First, try keyword-based classification
        intent_type, confidence = self._classify_by_keywords(text_lower)
        
        # Extract entities
        entities = self.extract_entities(text, intent_type)
        
        # If confidence is low and LLM is available, use LLM for classification
        if confidence < 0.7 and self.llm_service:
            try:
                llm_intent = await self._classify_with_llm(text, context)
                if llm_intent:
                    intent_type = llm_intent
                    confidence = 0.8
            except Exception as e:
                logger.warning(f"LLM classification failed: {e}")
        
        logger.debug(
            f"Classified intent: {intent_type.value}",
            extra={
                "text": text[:50],
                "intent": intent_type.value,
                "confidence": confidence,
                "entities": entities
            }
        )
        
        return Intent(
            intent_type=intent_type,
            confidence=confidence,
            entities=entities
        )
    
    def _classify_by_keywords(self, text_lower: str) -> tuple[IntentType, float]:
        """
        Classify intent using keyword matching.
        
        Args:
            text_lower: Lowercase text
            
        Returns:
            Tuple of (intent_type, confidence)
        """
        # Check each intent type
        scores = {}
        
        for intent_type, keywords in self.INTENT_KEYWORDS.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                scores[intent_type] = score
        
        # Return intent with highest score
        if scores:
            best_intent = max(scores.items(), key=lambda x: x[1])
            confidence = min(1.0, best_intent[1] / 3.0)  # Normalize to 0-1
            return best_intent[0], confidence
        
        # Default to PROVIDE_INFO if no match
        return IntentType.PROVIDE_INFO, 0.5
    
    async def _classify_with_llm(
        self,
        text: str,
        context: Optional[ConversationContext]
    ) -> Optional[IntentType]:
        """
        Use LLM for intent classification.
        
        Args:
            text: Text to classify
            context: Conversation context
            
        Returns:
            IntentType or None if classification fails
        """
        if not self.llm_service:
            return None
        
        prompt = f"""Classify the intent of this prospect's utterance:

"{text}"

Intent types:
- PROVIDE_INFO: Sharing information (name, email, goals, etc.)
- ASK_QUESTION: Asking a question
- EXPRESS_CONCERN: Expressing worry or objection
- SHOW_INTEREST: Showing interest or enthusiasm
- REQUEST_SCHEDULE: Wanting to schedule a call
- END_CONVERSATION: Wanting to end the conversation
- AFFIRMATIVE: Agreeing or saying yes
- NEGATIVE: Disagreeing or saying no
- OFF_TOPIC: Unrelated to study abroad

Respond with only the intent type name."""
        
        try:
            response = await self.llm_service.generate_response(prompt, context)
            response_upper = response.strip().upper()
            
            # Map response to IntentType
            for intent_type in IntentType:
                if intent_type.name in response_upper:
                    return intent_type
            
            return None
            
        except Exception as e:
            logger.error(f"Error in LLM intent classification: {e}")
            return None
    
    def extract_entities(self, text: str, intent: IntentType) -> Dict[str, Any]:
        """
        Extract entities from the text.
        
        Args:
            text: Text to extract entities from
            intent: Classified intent type
            
        Returns:
            Dictionary of extracted entities
            
        Validates: Requirements 12.1
        """
        entities = {}
        
        # Extract email
        email_match = re.search(self.ENTITY_PATTERNS["email"], text)
        if email_match:
            entities["email"] = email_match.group(0)
        
        # Extract phone
        phone_match = re.search(self.ENTITY_PATTERNS["phone"], text)
        if phone_match:
            entities["phone"] = phone_match.group(0)
        
        # Extract name
        name_match = re.search(self.ENTITY_PATTERNS["name"], text, re.IGNORECASE)
        if name_match:
            entities["name"] = name_match.group(1).title()
        
        # Extract country
        country_match = re.search(self.ENTITY_PATTERNS["country"], text, re.IGNORECASE)
        if country_match:
            entities["country"] = country_match.group(1)
        
        # Extract degree
        degree_match = re.search(self.ENTITY_PATTERNS["degree"], text, re.IGNORECASE)
        if degree_match:
            entities["degree"] = degree_match.group(1)
        
        # Extract university
        university_match = re.search(self.ENTITY_PATTERNS["university"], text, re.IGNORECASE)
        if university_match:
            entities["university"] = university_match.group(1)
        
        # Extract question topic if it's a question
        if intent == IntentType.ASK_QUESTION:
            topic = self._classify_question_topic(text.lower())
            if topic:
                entities["question_topic"] = topic
        
        return entities
    
    def _classify_question_topic(self, text_lower: str) -> Optional[str]:
        """
        Classify the topic of a question.
        
        Args:
            text_lower: Lowercase question text
            
        Returns:
            Topic name or None
            
        Validates: Requirements 12.7
        """
        for topic, keywords in self.TOPIC_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                return topic
        
        return None
    
    def is_affirmative(self, text: str) -> bool:
        """
        Check if the text is an affirmative response.
        
        Args:
            text: Text to check
            
        Returns:
            True if affirmative
            
        Validates: Requirements 12.3
        """
        import re
        text_lower = text.lower().strip()
        
        affirmative_words = [
            "yes", "yeah", "yep", "yup", "sure", "okay", "ok",
            "alright", "definitely", "absolutely", "sounds good",
            "that works", "perfect", "great", "fine", "agree", "i agree"
        ]
        
        # Check exact match or word boundary match (handles "yes," or "yes!", etc.)
        for word in affirmative_words:
            if text_lower == word:
                return True
            # Check if the text starts with the word followed by a non-alphanumeric character
            pattern = r'^' + re.escape(word) + r'(\s|,|!|\.|$)'
            if re.match(pattern, text_lower):
                return True
        return False
    
    def is_negative(self, text: str) -> bool:
        """
        Check if the text is a negative response.
        
        Args:
            text: Text to check
            
        Returns:
            True if negative
            
        Validates: Requirements 12.4
        """
        text_lower = text.lower().strip()
        
        negative_words = [
            "no", "nope", "nah", "not really", "don't think so",
            "maybe not", "probably not", "not interested", "no thanks"
        ]
        
        return any(word == text_lower or text_lower.startswith(word + " ") 
                  for word in negative_words)
    
    def classify_question_topic(self, text: str) -> Optional[str]:
        """
        Classify the topic of a question.
        
        Args:
            text: Question text
            
        Returns:
            Topic name (pricing, features, timeline, process) or None
            
        Validates: Requirements 12.7
        """
        return self._classify_question_topic(text.lower())
