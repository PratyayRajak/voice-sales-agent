"""
Logging configuration for the Ambitio Voice Sales Agent.

This module provides configuration settings for structured logging.
"""

import os
from typing import Dict, Any


def get_logging_config() -> Dict[str, Any]:
    """
    Get logging configuration from environment variables or defaults.
    
    Returns:
        Dictionary with logging configuration
    """
    return {
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        "log_dir": os.getenv("LOG_DIR", "logs"),
        "enable_console": os.getenv("LOG_ENABLE_CONSOLE", "true").lower() == "true",
        "enable_file": os.getenv("LOG_ENABLE_FILE", "true").lower() == "true",
        "json_format": os.getenv("LOG_JSON_FORMAT", "true").lower() == "true",
    }


# Log level mappings
LOG_LEVELS = {
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "WARNING": "WARNING",
    "ERROR": "ERROR",
    "CRITICAL": "CRITICAL",
}


# Component names for structured logging
COMPONENTS = {
    "STT": "speech_to_text",
    "LLM": "language_model",
    "TTS": "text_to_speech",
    "VAD": "voice_activity_detection",
    "PIPELINE": "pipeline_orchestrator",
    "CONVERSATION": "conversation_manager",
    "DATA_COLLECTOR": "data_collector",
    "STATE_MANAGER": "state_manager",
    "CALENDAR": "calendar_service",
    "CRM": "crm_service",
    "ERROR_HANDLER": "error_handler",
    "METRICS": "metrics_collector",
}
