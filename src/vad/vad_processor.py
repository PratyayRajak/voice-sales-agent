"""
Voice Activity Detection (VAD) processor using Silero VAD.

Validates: Requirements 2.1, 2.5
"""

import asyncio
import logging
from typing import Optional

import numpy as np
import torch

from src.models.data_models import VADResult
from src.models.enums import VADState

logger = logging.getLogger(__name__)


class VADProcessor:
    """
    Voice Activity Detection processor using Silero VAD model.
    
    Detects when the prospect is speaking and filters background noise.
    
    Validates: Requirements 2.1, 2.5
    """
    
    def __init__(
        self,
        sensitivity_threshold_db: float = -40.0,
        sample_rate: int = 16000,
        detection_target_ms: int = 100
    ):
        """
        Initialize the VAD processor.
        
        Args:
            sensitivity_threshold_db: Audio level threshold in dB (default: -40dB)
            sample_rate: Audio sample rate in Hz (default: 16000)
            detection_target_ms: Target detection time in milliseconds (default: 100ms)
            
        Validates: Requirements 2.1, 2.5
        """
        self.sensitivity_threshold_db = sensitivity_threshold_db
        self.sample_rate = sample_rate
        self.detection_target_ms = detection_target_ms
        
        # Load Silero VAD model
        try:
            self.model, self.utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False,
                onnx=False
            )
            self.model.eval()
            logger.info("Silero VAD model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Silero VAD model: {e}")
            self.model = None
            self.utils = None
        
        # Current state
        self._current_state = VADState.SILENT
        self._last_speech_time: Optional[float] = None
    
    async def process_audio_frame(self, audio: bytes) -> VADResult:
        """
        Process an audio frame and detect voice activity.
        
        Args:
            audio: Raw audio bytes (PCM format)
            
        Returns:
            VADResult with detection results
            
        Validates: Requirements 2.1
        """
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio, dtype=np.int16)
            
            # Calculate audio level in dB
            audio_level_db = self._calculate_audio_level_db(audio_array)
            
            # Filter background noise below threshold
            if audio_level_db < self.sensitivity_threshold_db:
                self._current_state = VADState.NOISE
                return VADResult(
                    is_speech=False,
                    confidence=0.0,
                    audio_level_db=audio_level_db
                )
            
            # Run VAD model if available
            if self.model is not None:
                # Normalize audio to float32 [-1, 1]
                audio_float = audio_array.astype(np.float32) / 32768.0
                
                # Convert to torch tensor
                audio_tensor = torch.from_numpy(audio_float)
                
                # Run VAD model
                with torch.no_grad():
                    speech_prob = self.model(audio_tensor, self.sample_rate).item()
                
                # Determine if speech is detected
                is_speech = speech_prob > 0.5
                
                if is_speech:
                    self._current_state = VADState.SPEAKING
                else:
                    self._current_state = VADState.SILENT
                
                return VADResult(
                    is_speech=is_speech,
                    confidence=speech_prob,
                    audio_level_db=audio_level_db
                )
            else:
                # Fallback: use simple energy-based detection
                is_speech = audio_level_db > (self.sensitivity_threshold_db + 10)
                confidence = min(1.0, (audio_level_db - self.sensitivity_threshold_db) / 40.0)
                
                if is_speech:
                    self._current_state = VADState.SPEAKING
                else:
                    self._current_state = VADState.SILENT
                
                return VADResult(
                    is_speech=is_speech,
                    confidence=max(0.0, confidence),
                    audio_level_db=audio_level_db
                )
                
        except Exception as e:
            logger.error(f"Error processing audio frame: {e}", exc_info=True)
            return VADResult(
                is_speech=False,
                confidence=0.0,
                audio_level_db=-100.0
            )
    
    def set_sensitivity(self, threshold_db: float) -> None:
        """
        Set the sensitivity threshold for voice detection.
        
        Args:
            threshold_db: Audio level threshold in dB
            
        Validates: Requirements 2.5
        """
        self.sensitivity_threshold_db = threshold_db
        logger.info(f"VAD sensitivity threshold set to {threshold_db} dB")
    
    def get_current_state(self) -> VADState:
        """
        Get the current VAD state.
        
        Returns:
            Current VADState (SPEAKING, SILENT, or NOISE)
        """
        return self._current_state
    
    def _calculate_audio_level_db(self, audio_array: np.ndarray) -> float:
        """
        Calculate audio level in decibels (dB).
        
        Args:
            audio_array: Audio samples as numpy array
            
        Returns:
            Audio level in dB
        """
        if len(audio_array) == 0:
            return -100.0
        
        # Calculate RMS (Root Mean Square)
        rms = np.sqrt(np.mean(audio_array.astype(np.float32) ** 2))
        
        # Avoid log(0)
        if rms < 1e-10:
            return -100.0
        
        # Convert to dB (reference: 32768 for 16-bit audio)
        db = 20 * np.log10(rms / 32768.0)
        
        return float(db)
    
    async def reset(self) -> None:
        """Reset the VAD processor state."""
        self._current_state = VADState.SILENT
        self._last_speech_time = None
        logger.debug("VAD processor reset")
