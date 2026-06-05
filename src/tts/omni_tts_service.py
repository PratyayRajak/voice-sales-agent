"""
Omni TTS (Text-to-Speech) service integration.

Validates: Requirements 1.1, 1.3
"""

import asyncio
import logging
import math
import os
import struct
import time
from typing import AsyncIterator, Optional

import aiohttp

logger = logging.getLogger(__name__)


class VoiceConfig:
    """Configuration for TTS voice."""
    
    def __init__(
        self,
        voice_id: str = "default",
        speed: float = 1.0,
        pitch: float = 1.0,
        volume: float = 1.0
    ):
        """
        Initialize voice configuration.
        
        Args:
            voice_id: Voice identifier
            speed: Speech speed (0.5 to 2.0)
            pitch: Voice pitch (0.5 to 2.0)
            volume: Audio volume (0.0 to 1.0)
        """
        self.voice_id = voice_id
        self.speed = speed
        self.pitch = pitch
        self.volume = volume


class OmniTTSService:
    """
    Omni TTS service for natural speech synthesis.
    
    Uses a configured TTS provider when credentials are present and falls back
    to deterministic PCM tone audio for local development and tests.
    
    Validates: Requirements 1.1, 1.3
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None
    ):
        """
        Initialize Omni TTS service.
        
        Args:
            api_key: API key for TTS service
            api_url: API endpoint URL
            
        Validates: Requirements 1.1
        """
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY") or os.getenv("OMNI_TTS_API_KEY")
        self.api_url = api_url or os.getenv("OMNI_TTS_API_URL")
        self.provider = os.getenv("TTS_PROVIDER", "elevenlabs").lower()
        
        # Default voice configuration
        self._voice_config = VoiceConfig(
            voice_id=os.getenv("TTS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM"),
            speed=1.0,
            pitch=1.0,
            volume=1.0
        )
        
        # Audio format configuration
        self._sample_rate = 16000  # 16kHz
        self._bit_depth = 16  # 16-bit
        self._channels = 1  # Mono
        self._format = "pcm"  # PCM format
        
        # Latency tracking
        self._latency_metrics: list[float] = []
        
        logger.info(
            "Omni TTS service initialized",
            extra={"provider": self.provider, "api_configured": bool(self.api_key)}
        )
    
    async def synthesize(self, text: str, voice_config: Optional[VoiceConfig] = None) -> bytes:
        """
        Synthesize speech from text (non-streaming).
        
        Args:
            text: Text to synthesize
            voice_config: Optional voice configuration
            
        Returns:
            Audio data as bytes (PCM format)
            
        Validates: Requirements 1.1, 1.3
        """
        start_time = time.time()
        
        try:
            config = voice_config or self._voice_config
            
            audio_data = await self._synthesize_internal(text, config)
            
            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            self._latency_metrics.append(latency_ms)
            
            logger.info(
                f"Synthesized speech",
                extra={
                    "text_length": len(text),
                    "audio_size": len(audio_data),
                    "latency_ms": latency_ms
                }
            )
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Error synthesizing speech: {e}", exc_info=True)
            raise
    
    async def stream_synthesize(
        self,
        text: str,
        voice_config: Optional[VoiceConfig] = None
    ) -> AsyncIterator[bytes]:
        """
        Synthesize speech with streaming for reduced first-byte latency.
        
        Args:
            text: Text to synthesize
            voice_config: Optional voice configuration
            
        Yields:
            Audio data chunks
            
        Validates: Requirements 1.1, 1.3
        """
        start_time = time.time()
        first_chunk_time = None
        
        try:
            config = voice_config or self._voice_config
            
            audio_data = await self._synthesize_internal(text, config)
            
            # Chunk size: ~100ms of audio at 16kHz, 16-bit, mono
            chunk_size = int(self._sample_rate * (self._bit_depth / 8) * 0.1)
            
            # Stream chunks
            for i in range(0, len(audio_data), chunk_size):
                if first_chunk_time is None:
                    first_chunk_time = time.time()
                    first_chunk_latency_ms = (first_chunk_time - start_time) * 1000
                    logger.debug(f"First TTS chunk latency: {first_chunk_latency_ms:.2f}ms")
                
                chunk = audio_data[i:i + chunk_size]
                yield chunk
                
                # Small delay to simulate streaming
                await asyncio.sleep(0.01)
            
            # Calculate total latency
            total_latency_ms = (time.time() - start_time) * 1000
            self._latency_metrics.append(total_latency_ms)
            
            logger.info(
                f"Completed streaming synthesis",
                extra={
                    "text_length": len(text),
                    "total_latency_ms": total_latency_ms,
                    "first_chunk_latency_ms": first_chunk_latency_ms if first_chunk_time else None
                }
            )
            
        except Exception as e:
            logger.error(f"Error streaming synthesis: {e}", exc_info=True)
            raise
    
    async def _synthesize_internal(self, text: str, config: VoiceConfig) -> bytes:
        """
        Internal synthesis implementation.
        
        Call a configured TTS provider, or generate local PCM demo audio.
        
        Args:
            text: Text to synthesize
            config: Voice configuration
            
        Returns:
            Audio data bytes
        """
        if self.api_key:
            if self.provider == "elevenlabs":
                return await self._synthesize_elevenlabs(text, config)
            if self.api_url:
                return await self._synthesize_http(text, config)

        return self._generate_demo_pcm(text, config)

    async def _synthesize_elevenlabs(self, text: str, config: VoiceConfig) -> bytes:
        """Call ElevenLabs and request 16 kHz PCM output."""
        voice_id = config.voice_id or "21m00Tcm4TlvDq8ikWAM"
        url = (
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"
            "?output_format=pcm_16000"
        )
        headers = {
            "xi-api-key": self.api_key or "",
            "Content-Type": "application/json",
            "Accept": "audio/wav",
        }
        payload = {
            "text": text,
            "model_id": os.getenv("ELEVENLABS_MODEL_ID", "eleven_turbo_v2_5"),
            "voice_settings": {
                "stability": float(os.getenv("TTS_STABILITY", "0.55")),
                "similarity_boost": float(os.getenv("TTS_SIMILARITY_BOOST", "0.75")),
                "style": float(os.getenv("TTS_STYLE", "0.0")),
                "use_speaker_boost": os.getenv("TTS_SPEAKER_BOOST", "true").lower() == "true",
            },
        }

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            async with session.post(url, headers=headers, json=payload) as response:
                body = await response.read()
                if response.status >= 400:
                    raise RuntimeError(
                        f"ElevenLabs TTS failed with status {response.status}: "
                        f"{body[:300].decode(errors='ignore')}"
                    )
                return body

    async def _synthesize_http(self, text: str, config: VoiceConfig) -> bytes:
        """Call a generic TTS endpoint that returns raw audio bytes."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "text": text,
            "voice_id": config.voice_id,
            "speed": config.speed,
            "pitch": config.pitch,
            "sample_rate": self._sample_rate,
            "format": self._format,
        }

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            async with session.post(self.api_url, headers=headers, json=payload) as response:
                body = await response.read()
                if response.status >= 400:
                    raise RuntimeError(
                        f"TTS endpoint failed with status {response.status}: "
                        f"{body[:300].decode(errors='ignore')}"
                    )
                return body

    def _generate_demo_pcm(self, text: str, config: VoiceConfig) -> bytes:
        """Generate non-silent 16-bit PCM audio for local development."""
        words = len(text.split())
        duration_seconds = max(0.35, min(12.0, words / 2.5))
        num_samples = int(self._sample_rate * duration_seconds)
        amplitude = int(12000 * max(0.0, min(1.0, config.volume)))
        frequency = 220.0
        samples = bytearray()

        for i in range(num_samples):
            t = i / self._sample_rate
            envelope = min(1.0, i / (self._sample_rate * 0.03))
            if i > num_samples - int(self._sample_rate * 0.05):
                envelope = max(0.0, (num_samples - i) / (self._sample_rate * 0.05))
            sample = int(amplitude * envelope * math.sin(2 * math.pi * frequency * t))
            samples.extend(struct.pack("<h", sample))

        return bytes(samples)
    
    def set_voice(self, voice_id: str) -> None:
        """
        Set the voice to use for synthesis.
        
        Args:
            voice_id: Voice identifier
        """
        self._voice_config.voice_id = voice_id
        logger.info(f"Set TTS voice to: {voice_id}")
    
    def set_speed(self, speed: float) -> None:
        """
        Set the speech speed.
        
        Args:
            speed: Speed multiplier (0.5 to 2.0, 1.0 = normal)
        """
        if not 0.5 <= speed <= 2.0:
            raise ValueError("Speed must be between 0.5 and 2.0")
        
        self._voice_config.speed = speed
        logger.info(f"Set TTS speed to: {speed}x")
    
    def get_synthesis_latency(self) -> float:
        """
        Get the average synthesis latency.
        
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
        logger.debug("Reset TTS latency metrics")
    
    def get_audio_format(self) -> dict:
        """
        Get the audio format configuration.
        
        Returns:
            Dictionary with audio format details
        """
        return {
            "sample_rate": self._sample_rate,
            "bit_depth": self._bit_depth,
            "channels": self._channels,
            "format": self._format
        }
    
    def get_voice_config(self) -> VoiceConfig:
        """
        Get the current voice configuration.
        
        Returns:
            Current VoiceConfig
        """
        return self._voice_config
