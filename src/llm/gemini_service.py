"""
Google Gemini LLM service integration.

Validates: Requirements 1.1, 1.5
"""

import asyncio
import logging
import time
from typing import AsyncIterator, Optional

import google.generativeai as genai
from google.generativeai.types import GenerationConfig

from src.models.data_models import ConversationContext

logger = logging.getLogger(__name__)


class GeminiService:
    """
    Google Gemini LLM service for conversational AI.
    
    Validates: Requirements 1.1, 1.5
    """
    
    def __init__(self, api_key: str, model_name: str = "gemini-1.5-flash"):
        """
        Initialize Gemini service.
        
        Args:
            api_key: Google AI API key
            model_name: Model to use (default: gemini-1.5-flash for low latency)
            
        Validates: Requirements 1.1
        """
        self.api_key = api_key
        self.model_name = model_name
        
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        # Default generation config
        self._temperature = 0.7
        self._max_tokens = 150  # Concise responses for voice
        self._top_p = 0.9
        
        # Create model
        self.model = genai.GenerativeModel(model_name)
        
        # Latency tracking
        self._latency_metrics: list[float] = []
        
        logger.info(f"Gemini service initialized with model: {model_name}")
    
    async def generate_response(
        self,
        prompt: str,
        context: Optional[ConversationContext] = None
    ) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: Input prompt
            context: Optional conversation context
            
        Returns:
            Generated response text
            
        Validates: Requirements 1.1, 1.5
        """
        start_time = time.time()
        
        try:
            # Create generation config
            generation_config = GenerationConfig(
                temperature=self._temperature,
                max_output_tokens=self._max_tokens,
                top_p=self._top_p,
            )
            
            # Generate response
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            # Extract text
            if response and response.text:
                response_text = response.text.strip()
            else:
                logger.warning("Empty response from Gemini")
                response_text = ""
            
            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            self._latency_metrics.append(latency_ms)
            
            logger.info(
                f"Generated response from Gemini",
                extra={
                    "latency_ms": latency_ms,
                    "response_length": len(response_text),
                    "prompt_length": len(prompt)
                }
            )
            
            return response_text
            
        except Exception as e:
            logger.error(f"Error generating response from Gemini: {e}", exc_info=True)
            raise
    
    async def stream_response(
        self,
        prompt: str,
        context: Optional[ConversationContext] = None
    ) -> AsyncIterator[str]:
        """
        Generate a streaming response from the LLM.
        
        Streaming reduces perceived latency by returning text as it's generated.
        
        Args:
            prompt: Input prompt
            context: Optional conversation context
            
        Yields:
            Response text chunks
            
        Validates: Requirements 1.1, 1.5
        """
        start_time = time.time()
        first_chunk_time = None
        
        try:
            # Create generation config
            generation_config = GenerationConfig(
                temperature=self._temperature,
                max_output_tokens=self._max_tokens,
                top_p=self._top_p,
            )
            
            # Generate streaming response
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt,
                generation_config=generation_config,
                stream=True
            )
            
            # Stream chunks
            for chunk in response:
                if first_chunk_time is None:
                    first_chunk_time = time.time()
                    first_chunk_latency_ms = (first_chunk_time - start_time) * 1000
                    logger.debug(f"First chunk latency: {first_chunk_latency_ms:.2f}ms")
                
                if chunk.text:
                    yield chunk.text
            
            # Calculate total latency
            total_latency_ms = (time.time() - start_time) * 1000
            self._latency_metrics.append(total_latency_ms)
            
            logger.info(
                f"Completed streaming response from Gemini",
                extra={
                    "total_latency_ms": total_latency_ms,
                    "first_chunk_latency_ms": first_chunk_latency_ms if first_chunk_time else None,
                    "prompt_length": len(prompt)
                }
            )
            
        except Exception as e:
            logger.error(f"Error streaming response from Gemini: {e}", exc_info=True)
            raise
    
    def set_temperature(self, temperature: float) -> None:
        """
        Set the temperature for response generation.
        
        Args:
            temperature: Temperature value (0.0 to 1.0)
                        Lower = more deterministic, Higher = more creative
        """
        if not 0.0 <= temperature <= 1.0:
            raise ValueError("Temperature must be between 0.0 and 1.0")
        
        self._temperature = temperature
        logger.info(f"Set Gemini temperature to {temperature}")
    
    def set_max_tokens(self, max_tokens: int) -> None:
        """
        Set the maximum number of tokens to generate.
        
        Args:
            max_tokens: Maximum tokens (must be positive)
        """
        if max_tokens <= 0:
            raise ValueError("Max tokens must be positive")
        
        self._max_tokens = max_tokens
        logger.info(f"Set Gemini max tokens to {max_tokens}")
    
    def get_average_latency_ms(self) -> float:
        """
        Get the average response generation latency.
        
        Returns:
            Average latency in milliseconds
        """
        if not self._latency_metrics:
            return 0.0
        
        return sum(self._latency_metrics) / len(self._latency_metrics)
    
    def get_latency_stats(self) -> dict:
        """
        Get detailed latency statistics.
        
        Returns:
            Dictionary with latency statistics
        """
        if not self._latency_metrics:
            return {
                "avg_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "count": 0
            }
        
        return {
            "avg_ms": sum(self._latency_metrics) / len(self._latency_metrics),
            "min_ms": min(self._latency_metrics),
            "max_ms": max(self._latency_metrics),
            "count": len(self._latency_metrics)
        }
    
    def reset_metrics(self) -> None:
        """Reset latency metrics."""
        self._latency_metrics.clear()
        logger.debug("Reset Gemini latency metrics")
    
    def get_config(self) -> dict:
        """
        Get current configuration.
        
        Returns:
            Dictionary with current configuration
        """
        return {
            "model_name": self.model_name,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
            "top_p": self._top_p
        }
