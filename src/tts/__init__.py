"""Text-to-Speech components."""

from .audio_stream_manager import AudioStreamManager
from .omni_tts_service import OmniTTSService, VoiceConfig

__all__ = ["OmniTTSService", "VoiceConfig", "AudioStreamManager"]
