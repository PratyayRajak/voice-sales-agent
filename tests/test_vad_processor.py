"""
Unit tests for VADProcessor class.

Validates: Requirements 2.1, 2.5
"""

import asyncio
import numpy as np
import pytest
import torch
from unittest.mock import Mock, patch, MagicMock

from src.vad.vad_processor import VADProcessor
from src.models.data_models import VADResult
from src.models.enums import VADState


class TestVADProcessorInitialization:
    """Test VADProcessor initialization."""
    
    def test_initialization_with_defaults(self):
        """Test VADProcessor initializes with default parameters."""
        processor = VADProcessor()
        
        assert processor.sensitivity_threshold_db == -40.0
        assert processor.sample_rate == 16000
        assert processor.detection_target_ms == 100
        assert processor._current_state == VADState.SILENT
    
    def test_initialization_with_custom_parameters(self):
        """Test VADProcessor initializes with custom parameters."""
        processor = VADProcessor(
            sensitivity_threshold_db=-35.0,
            sample_rate=8000,
            detection_target_ms=150
        )
        
        assert processor.sensitivity_threshold_db == -35.0
        assert processor.sample_rate == 8000
        assert processor.detection_target_ms == 150
    
    @patch('torch.hub.load')
    def test_silero_model_loading_success(self, mock_load):
        """Test successful Silero VAD model loading."""
        mock_model = Mock()
        mock_model.eval = Mock()
        mock_utils = Mock()
        mock_load.return_value = (mock_model, mock_utils)
        
        processor = VADProcessor()
        
        assert processor.model is not None
        assert processor.utils is not None
        mock_model.eval.assert_called_once()
    
    @patch('torch.hub.load')
    def test_silero_model_loading_failure(self, mock_load):
        """Test graceful handling of Silero VAD model loading failure."""
        mock_load.side_effect = Exception("Model loading failed")
        
        processor = VADProcessor()
        
        # Should still initialize but with None model
        assert processor.model is None
        assert processor.utils is None


class TestVADProcessorAudioProcessing:
    """Test audio frame processing."""
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_with_speech(self):
        """Test processing audio frame containing speech."""
        processor = VADProcessor()
        
        # Create audio with high amplitude (speech-like)
        audio_array = np.random.randint(-10000, 10000, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        assert isinstance(result, VADResult)
        assert isinstance(result.is_speech, bool)
        assert 0.0 <= result.confidence <= 1.0
        assert result.audio_level_db > -100.0
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_with_silence(self):
        """Test processing audio frame with silence."""
        processor = VADProcessor()
        
        # Create silent audio (very low amplitude)
        audio_array = np.zeros(1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        assert isinstance(result, VADResult)
        assert result.is_speech is False
        assert result.audio_level_db < processor.sensitivity_threshold_db
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_with_noise(self):
        """Test processing audio frame with background noise below threshold."""
        processor = VADProcessor(sensitivity_threshold_db=-40.0)
        
        # Create low-amplitude noise (below threshold)
        audio_array = np.random.randint(-100, 100, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        # Should be filtered as noise
        assert result.is_speech is False
        assert processor.get_current_state() == VADState.NOISE
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_updates_state(self):
        """Test that processing audio updates the internal state."""
        processor = VADProcessor()
        
        # Process speech
        speech_audio = np.random.randint(-10000, 10000, size=1600, dtype=np.int16)
        await processor.process_audio_frame(speech_audio.tobytes())
        
        # State should be updated (either SPEAKING or SILENT depending on detection)
        state = processor.get_current_state()
        assert state in [VADState.SPEAKING, VADState.SILENT, VADState.NOISE]
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_with_empty_audio(self):
        """Test processing empty audio frame."""
        processor = VADProcessor()
        
        empty_audio = b''
        result = await processor.process_audio_frame(empty_audio)
        
        # Should handle gracefully
        assert isinstance(result, VADResult)
        assert result.is_speech is False
    
    @pytest.mark.asyncio
    async def test_process_audio_frame_with_corrupted_audio(self):
        """Test processing corrupted audio data that causes an exception."""
        processor = VADProcessor()
        
        # Create audio that will cause processing issues (odd number of bytes for int16)
        corrupted_audio = b'x' * 3  # 3 bytes cannot be properly converted to int16 array
        result = await processor.process_audio_frame(corrupted_audio)
        
        # Should handle gracefully - the error handler returns safe defaults
        assert isinstance(result, VADResult)


class TestVADProcessorWithSileroModel:
    """Test VADProcessor with Silero model."""
    
    @pytest.mark.asyncio
    @patch('torch.hub.load')
    async def test_process_with_silero_model_speech_detected(self, mock_load):
        """Test processing with Silero model detecting speech."""
        # Mock Silero model
        mock_model = Mock()
        mock_model.eval = Mock()
        mock_tensor = Mock()
        mock_tensor.item = Mock(return_value=0.85)  # High speech probability
        mock_model.return_value = mock_tensor
        mock_utils = Mock()
        mock_load.return_value = (mock_model, mock_utils)
        
        processor = VADProcessor()
        
        # Create audio with sufficient amplitude
        audio_array = np.random.randint(-5000, 5000, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        assert result.is_speech is True
        assert result.confidence == 0.85
        assert processor.get_current_state() == VADState.SPEAKING
    
    @pytest.mark.asyncio
    @patch('torch.hub.load')
    async def test_process_with_silero_model_no_speech(self, mock_load):
        """Test processing with Silero model not detecting speech."""
        # Mock Silero model
        mock_model = Mock()
        mock_model.eval = Mock()
        mock_tensor = Mock()
        mock_tensor.item = Mock(return_value=0.3)  # Low speech probability
        mock_model.return_value = mock_tensor
        mock_utils = Mock()
        mock_load.return_value = (mock_model, mock_utils)
        
        processor = VADProcessor()
        
        # Create audio with sufficient amplitude
        audio_array = np.random.randint(-5000, 5000, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        assert result.is_speech is False
        assert result.confidence == 0.3
        assert processor.get_current_state() == VADState.SILENT


class TestVADProcessorFallbackMode:
    """Test VADProcessor fallback mode when Silero model is unavailable."""
    
    @pytest.mark.asyncio
    @patch('torch.hub.load')
    async def test_fallback_energy_based_detection_speech(self, mock_load):
        """Test fallback energy-based detection for speech."""
        # Force model loading to fail
        mock_load.side_effect = Exception("Model unavailable")
        
        processor = VADProcessor(sensitivity_threshold_db=-40.0)
        
        # Create loud audio (above threshold + 10dB)
        audio_array = np.full(1600, 15000, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        # Fallback should detect speech based on energy
        assert result.is_speech is True
        assert result.confidence > 0.0
    
    @pytest.mark.asyncio
    @patch('torch.hub.load')
    async def test_fallback_energy_based_detection_no_speech(self, mock_load):
        """Test fallback energy-based detection for non-speech."""
        # Force model loading to fail
        mock_load.side_effect = Exception("Model unavailable")
        
        processor = VADProcessor(sensitivity_threshold_db=-40.0)
        
        # Create quiet audio (below threshold)
        audio_array = np.random.randint(-50, 50, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        # Fallback should not detect speech
        assert result.is_speech is False


class TestVADProcessorSensitivity:
    """Test sensitivity threshold configuration."""
    
    def test_set_sensitivity(self):
        """Test setting sensitivity threshold."""
        processor = VADProcessor(sensitivity_threshold_db=-40.0)
        
        processor.set_sensitivity(-35.0)
        
        assert processor.sensitivity_threshold_db == -35.0
    
    @pytest.mark.asyncio
    async def test_sensitivity_affects_noise_filtering(self):
        """Test that sensitivity threshold affects noise filtering."""
        processor = VADProcessor(sensitivity_threshold_db=-30.0)
        
        # Create audio with level around -35dB
        audio_array = np.random.randint(-500, 500, size=1600, dtype=np.int16)
        audio_bytes = audio_array.tobytes()
        
        result = await processor.process_audio_frame(audio_bytes)
        
        # With -30dB threshold, -35dB audio should be filtered as noise
        if result.audio_level_db < -30.0:
            assert result.is_speech is False
            assert processor.get_current_state() == VADState.NOISE


class TestVADProcessorState:
    """Test VAD state management."""
    
    def test_get_current_state_initial(self):
        """Test getting initial state."""
        processor = VADProcessor()
        
        state = processor.get_current_state()
        
        assert state == VADState.SILENT
    
    @pytest.mark.asyncio
    async def test_state_transitions(self):
        """Test state transitions during audio processing."""
        processor = VADProcessor()
        
        # Start with SILENT
        assert processor.get_current_state() == VADState.SILENT
        
        # Process noise (below threshold)
        noise_audio = np.random.randint(-50, 50, size=1600, dtype=np.int16)
        await processor.process_audio_frame(noise_audio.tobytes())
        assert processor.get_current_state() == VADState.NOISE
        
        # Process silence
        silent_audio = np.zeros(1600, dtype=np.int16)
        await processor.process_audio_frame(silent_audio.tobytes())
        # State should be NOISE or SILENT
        assert processor.get_current_state() in [VADState.NOISE, VADState.SILENT]
    
    @pytest.mark.asyncio
    async def test_reset_state(self):
        """Test resetting VAD processor state."""
        processor = VADProcessor()
        
        # Process some audio to change state
        audio_array = np.random.randint(-5000, 5000, size=1600, dtype=np.int16)
        await processor.process_audio_frame(audio_array.tobytes())
        
        # Reset
        await processor.reset()
        
        # State should be back to SILENT
        assert processor.get_current_state() == VADState.SILENT
        assert processor._last_speech_time is None


class TestVADProcessorAudioLevelCalculation:
    """Test audio level calculation in dB."""
    
    def test_calculate_audio_level_db_silence(self):
        """Test audio level calculation for silence."""
        processor = VADProcessor()
        
        silent_audio = np.zeros(1600, dtype=np.int16)
        db_level = processor._calculate_audio_level_db(silent_audio)
        
        # Silence should be very low dB
        assert db_level == -100.0
    
    def test_calculate_audio_level_db_loud_audio(self):
        """Test audio level calculation for loud audio."""
        processor = VADProcessor()
        
        # Create loud audio (near max amplitude)
        loud_audio = np.full(1600, 20000, dtype=np.int16)
        db_level = processor._calculate_audio_level_db(loud_audio)
        
        # Loud audio should have higher dB level
        assert db_level > -20.0
    
    def test_calculate_audio_level_db_empty_array(self):
        """Test audio level calculation for empty array."""
        processor = VADProcessor()
        
        empty_audio = np.array([], dtype=np.int16)
        db_level = processor._calculate_audio_level_db(empty_audio)
        
        # Empty array should return minimum dB
        assert db_level == -100.0
    
    def test_calculate_audio_level_db_various_amplitudes(self):
        """Test audio level calculation for various amplitudes."""
        processor = VADProcessor()
        
        # Test different amplitude levels
        amplitudes = [100, 1000, 5000, 10000, 20000]
        db_levels = []
        
        for amp in amplitudes:
            audio = np.full(1600, amp, dtype=np.int16)
            db = processor._calculate_audio_level_db(audio)
            db_levels.append(db)
        
        # dB levels should increase with amplitude
        for i in range(len(db_levels) - 1):
            assert db_levels[i] < db_levels[i + 1]


class TestVADProcessorEdgeCases:
    """Test edge cases and error handling."""
    
    @pytest.mark.asyncio
    async def test_process_very_short_audio(self):
        """Test processing very short audio frame."""
        processor = VADProcessor()
        
        # Very short audio (10 samples)
        short_audio = np.random.randint(-1000, 1000, size=10, dtype=np.int16)
        result = await processor.process_audio_frame(short_audio.tobytes())
        
        # Should handle gracefully
        assert isinstance(result, VADResult)
    
    @pytest.mark.asyncio
    async def test_process_very_long_audio(self):
        """Test processing very long audio frame."""
        processor = VADProcessor()
        
        # Very long audio (10 seconds at 16kHz)
        long_audio = np.random.randint(-5000, 5000, size=160000, dtype=np.int16)
        result = await processor.process_audio_frame(long_audio.tobytes())
        
        # Should handle gracefully
        assert isinstance(result, VADResult)
    
    @pytest.mark.asyncio
    async def test_process_max_amplitude_audio(self):
        """Test processing audio at maximum amplitude."""
        processor = VADProcessor()
        
        # Maximum amplitude audio
        max_audio = np.full(1600, 32767, dtype=np.int16)
        result = await processor.process_audio_frame(max_audio.tobytes())
        
        # Should handle without overflow
        assert isinstance(result, VADResult)
        assert result.audio_level_db < 10.0  # Should be close to 0 dB
    
    @pytest.mark.asyncio
    async def test_process_min_amplitude_audio(self):
        """Test processing audio at minimum amplitude."""
        processor = VADProcessor()
        
        # Minimum amplitude audio
        min_audio = np.full(1600, -32768, dtype=np.int16)
        result = await processor.process_audio_frame(min_audio.tobytes())
        
        # Should handle without underflow
        assert isinstance(result, VADResult)
        assert result.audio_level_db < 10.0
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self):
        """Test concurrent audio frame processing."""
        processor = VADProcessor()
        
        # Create multiple audio frames
        audio_frames = [
            np.random.randint(-5000, 5000, size=1600, dtype=np.int16).tobytes()
            for _ in range(10)
        ]
        
        # Process concurrently
        results = await asyncio.gather(
            *[processor.process_audio_frame(frame) for frame in audio_frames]
        )
        
        # All should complete successfully
        assert len(results) == 10
        assert all(isinstance(r, VADResult) for r in results)


class TestVADProcessorRequirementValidation:
    """Test that VADProcessor meets specific requirements."""
    
    @pytest.mark.asyncio
    async def test_detection_latency_target(self):
        """Test that detection target is 100ms (Requirement 2.1)."""
        processor = VADProcessor()
        
        # Verify detection target is set correctly
        assert processor.detection_target_ms == 100
    
    def test_noise_filtering_threshold(self):
        """Test that noise filtering uses -40dB threshold (Requirement 2.5)."""
        processor = VADProcessor()
        
        # Verify default threshold is -40dB
        assert processor.sensitivity_threshold_db == -40.0
    
    @pytest.mark.asyncio
    async def test_noise_filtering_below_threshold(self):
        """Test that audio below -40dB is filtered as noise (Requirement 2.5)."""
        processor = VADProcessor(sensitivity_threshold_db=-40.0)
        
        # Create audio that should be below -40dB
        quiet_audio = np.random.randint(-10, 10, size=1600, dtype=np.int16)
        result = await processor.process_audio_frame(quiet_audio.tobytes())
        
        # If audio level is below threshold, should be filtered
        if result.audio_level_db < -40.0:
            assert result.is_speech is False
            assert processor.get_current_state() == VADState.NOISE
    
    @pytest.mark.asyncio
    async def test_vad_result_structure(self):
        """Test that VADResult contains all required fields."""
        processor = VADProcessor()
        
        audio_array = np.random.randint(-5000, 5000, size=1600, dtype=np.int16)
        result = await processor.process_audio_frame(audio_array.tobytes())
        
        # Verify all required fields are present
        assert hasattr(result, 'is_speech')
        assert hasattr(result, 'confidence')
        assert hasattr(result, 'audio_level_db')
        assert hasattr(result, 'timestamp')
        
        # Verify field types
        assert isinstance(result.is_speech, bool)
        assert isinstance(result.confidence, float)
        assert isinstance(result.audio_level_db, float)


class TestVADProcessorIntegration:
    """Integration tests for VADProcessor."""
    
    @pytest.mark.asyncio
    async def test_realistic_speech_sequence(self):
        """Test processing a realistic sequence of speech and silence."""
        processor = VADProcessor()
        
        # Simulate: silence -> speech -> silence
        silence = np.zeros(1600, dtype=np.int16)
        speech = np.random.randint(-8000, 8000, size=1600, dtype=np.int16)
        
        # Process silence
        result1 = await processor.process_audio_frame(silence.tobytes())
        assert result1.is_speech is False
        
        # Process speech
        result2 = await processor.process_audio_frame(speech.tobytes())
        # May or may not detect speech depending on model
        assert isinstance(result2.is_speech, bool)
        
        # Process silence again
        result3 = await processor.process_audio_frame(silence.tobytes())
        assert result3.is_speech is False
    
    @pytest.mark.asyncio
    async def test_continuous_processing(self):
        """Test continuous audio processing over multiple frames."""
        processor = VADProcessor()
        
        results = []
        for _ in range(50):
            # Generate random audio
            audio = np.random.randint(-5000, 5000, size=1600, dtype=np.int16)
            result = await processor.process_audio_frame(audio.tobytes())
            results.append(result)
        
        # All frames should be processed successfully
        assert len(results) == 50
        assert all(isinstance(r, VADResult) for r in results)
        
        # Confidence should always be in valid range
        assert all(0.0 <= r.confidence <= 1.0 for r in results)
