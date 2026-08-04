"""
VidForge - The ultimate Python video automation framework.
"""

from .factory import VideoFactory
from .config import VidForgeConfig
from .exceptions import (
    VidForgeError,
    ConfigurationError,
    ScriptValidationError,
    MediaFetchError,
    VoiceoverError,
    SyncError,
    RenderError,
)

__version__ = "0.2.0"
__all__ = [
    "VideoFactory",
    "VidForgeConfig",
    "VidForgeError",
    "ConfigurationError",
    "ScriptValidationError",
    "MediaFetchError",
    "VoiceoverError",
    "SyncError",
    "RenderError",
]
