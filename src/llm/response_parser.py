"""
Response parsing for extracting structured data from LLM outputs.

Validates: Requirements 5.3, 12.1
"""

import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class ResponseParser:
    """
    Parses LLM responses to extract structured information.
    
    Validates: Requirements 5.3, 12.1
    """
    
    # Patterns for detecting data collection opportunities
    DATA_COLLECTION_PATTERNS = {
        "name": [
            r"my name is (\w+)",
            r"i'm (\w+)",
            r"this is (\w+)",
            r"call me (\w+)"
        ],
        "email": [
            r"[\w\.-]+@[\w\.-]+\.\w+",
        ],
        "phone": [
            r"\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
        ],
        "country": [
            r"(?:in|to|from)\s+(united states|usa|uk|united kingdom|canada|australia|germany|france|india|china|japan|singapore)",
        ],
        "degree": [
            r"(?:master|bachelor|phd|mba|ms|ma|bs|ba)(?:'?s)?",
        ],
    }
    
    # Intent signal keywords
    INTENT_SIGNALS = {
        "interest": ["interested", "sounds good", "tell me more", "that's great", "i like", "perfect"],
        "concern": ["worried", "concerned", "not sure", "hesitant", "doubt", "problem"],
        "question": ["what", "how", "when", "where", "why", "can you", "could you", "would you"],
        "affirmative": ["yes", "yeah", "sure", "okay", "alright", "definitely", "absolutely"],
        "negative": ["no", "nope", "not really", "don't think so", "maybe not"],
        "schedule": ["schedule", "book", "appointment", "call", "meeting", "talk to someone"],
    }
    
    def extract_response_text(self, llm_output: str) -> str:
        """
        Extract clean response text from LLM output.
        
        Removes any metadata, formatting, or artifacts.
        
        Args:
            llm_output: Raw LLM output
            
        Returns:
            Clean response text
            
        Validates: Requirements 5.3
        """
        if not llm_output:
            return ""
        
        # Remove common artifacts
        text = llm_output.strip()
        
        # Remove markdown formatting
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # Bold
        text = re.sub(r'\*(.+?)\*', r'\1', text)  # Italic
        text = re.sub(r'`(.+?)`', r'\1', text)  # Code
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def extract_intent_signals(self, llm_output: str) -> Dict[str, Any]:
        """
        Extract intent signals from LLM output.
        
        Args:
            llm_output: LLM output text
            
        Returns:
            Dictionary with detected intent signals
            
        Validates: Requirements 12.1
        """
        text_lower = llm_output.lower()
        signals = {}
        
        for intent_type, keywords in self.INTENT_SIGNALS.items():
            # Check if any keyword is present
            detected = any(keyword in text_lower for keyword in keywords)
            if detected:
                signals[intent_type] = True
        
        return signals
    
    def detect_data_collection_opportunity(self, llm_output: str) -> Optional[str]:
        """
        Detect if the LLM response is asking for specific data.
        
        Args:
            llm_output: LLM output text
            
        Returns:
            Field name if data collection opportunity detected, None otherwise
            
        Validates: Requirements 5.3
        """
        text_lower = llm_output.lower()
        
        # Check for name collection
        if any(phrase in text_lower for phrase in [
            "what's your name",
            "what is your name",
            "may i have your name",
            "can i get your name",
            "your name"
        ]):
            return "name"
        
        # Check for email collection
        if any(phrase in text_lower for phrase in [
            "email address",
            "email",
            "send you",
            "reach you"
        ]):
            return "email"
        
        # Check for phone collection
        if any(phrase in text_lower for phrase in [
            "phone number",
            "contact number",
            "call you"
        ]):
            return "phone"
        
        # Check for country/location
        if any(phrase in text_lower for phrase in [
            "which country",
            "where do you want",
            "which countries",
            "study abroad"
        ]):
            return "country"
        
        # Check for degree
        if any(phrase in text_lower for phrase in [
            "what degree",
            "which degree",
            "what program",
            "studying"
        ]):
            return "degree"
        
        # Check for timeline
        if any(phrase in text_lower for phrase in [
            "when",
            "timeline",
            "start date",
            "planning to apply"
        ]):
            return "timeline"
        
        # Check for budget
        if any(phrase in text_lower for phrase in [
            "budget",
            "afford",
            "cost",
            "price",
            "investment"
        ]):
            return "budget"
        
        return None
    
    def extract_entities_from_text(self, text: str) -> Dict[str, Any]:
        """
        Extract entities (name, email, phone, etc.) from text.
        
        Args:
            text: Text to extract entities from
            
        Returns:
            Dictionary with extracted entities
            
        Validates: Requirements 12.1
        """
        entities = {}
        text_lower = text.lower()
        
        # Extract email
        email_match = re.search(self.DATA_COLLECTION_PATTERNS["email"][0], text)
        if email_match:
            entities["email"] = email_match.group(0)
        
        # Extract phone
        phone_match = re.search(self.DATA_COLLECTION_PATTERNS["phone"][0], text)
        if phone_match:
            entities["phone"] = phone_match.group(0)
        
        # Extract name
        for pattern in self.DATA_COLLECTION_PATTERNS["name"]:
            name_match = re.search(pattern, text_lower)
            if name_match:
                entities["name"] = name_match.group(1).title()
                break
        
        # Extract country
        for pattern in self.DATA_COLLECTION_PATTERNS["country"]:
            country_match = re.search(pattern, text_lower)
            if country_match:
                entities["country"] = country_match.group(1).title()
                break
        
        # Extract degree
        for pattern in self.DATA_COLLECTION_PATTERNS["degree"]:
            degree_match = re.search(pattern, text_lower)
            if degree_match:
                entities["degree"] = degree_match.group(0).title()
                break
        
        return entities
    
    def detect_objection_type(self, text: str) -> Optional[str]:
        """
        Detect the type of objection in the text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Objection type or None
        """
        text_lower = text.lower()
        
        # Price concerns
        if any(word in text_lower for word in [
            "expensive", "cost", "price", "afford", "budget", "too much", "cheaper"
        ]):
            return "price_concern"
        
        # Time constraints
        if any(word in text_lower for word in [
            "busy", "time", "no time", "rushed", "quick"
        ]):
            return "time_constraint"
        
        # Need to think
        if any(phrase in text_lower for phrase in [
            "think about", "consider", "let me think", "need time", "get back to you"
        ]):
            return "need_to_think"
        
        # Competitor comparison
        if any(word in text_lower for word in [
            "other", "competitor", "alternative", "compared to", "versus"
        ]):
            return "competitor_comparison"
        
        # Goal uncertainty
        if any(phrase in text_lower for phrase in [
            "not sure", "don't know", "uncertain", "haven't decided", "still exploring"
        ]):
            return "goal_uncertainty"
        
        return None
    
    def is_question(self, text: str) -> bool:
        """
        Check if the text is a question.
        
        Args:
            text: Text to check
            
        Returns:
            True if question detected
        """
        text_lower = text.lower().strip()
        
        # Check for question mark
        if '?' in text:
            return True
        
        # Check for question words at start
        question_words = ["what", "when", "where", "who", "why", "how", "can", "could", "would", "should", "is", "are", "do", "does"]
        first_word = text_lower.split()[0] if text_lower.split() else ""
        
        return first_word in question_words
