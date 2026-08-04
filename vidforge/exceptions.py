"""
Custom exceptions for VidForge framework.
"""


class VidForgeError(Exception):
    """Base exception for all VidForge errors."""
    pass


class ConfigurationError(VidForgeError):
    """Raised when configuration is invalid or missing."""
    pass


class ScriptValidationError(VidForgeError):
    """Raised when script JSON fails validation."""
    pass


class MediaFetchError(VidForgeError):
    """Raised when media cannot be fetched from external APIs."""
    pass


class VoiceoverError(VidForgeError):
    """Raised when TTS voiceover generation fails."""
    pass


class SyncError(VidForgeError):
    """Raised when VTT synchronization fails."""
    pass


class RenderError(VidForgeError):
    """Raised when video rendering fails."""
    pass
