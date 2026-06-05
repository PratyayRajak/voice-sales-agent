"""Error handling and connection recovery package."""

from .error_handler import ErrorHandler
from .fallback_manager import FallbackManager

__all__ = ["ErrorHandler", "FallbackManager"]
