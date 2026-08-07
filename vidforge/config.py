"""
Cross-platform configuration management for VidForge.
Handles auto-detection of system dependencies and user-customizable settings.
"""

import os
import shutil
import platform
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from pathlib import Path


def _find_imagemagick() -> Optional[str]:
    """Auto-detect ImageMagick binary across platforms."""
    # Check common binary names
    for name in ["magick", "convert", "magick.exe", "convert.exe"]:
        path = shutil.which(name)
        if path:
            return path

    # Platform-specific fallbacks
    system = platform.system()
    if system == "Darwin":  # macOS
        candidates = [
            "/opt/homebrew/bin/magick",
            "/usr/local/bin/magick",
            "/opt/local/bin/magick",
        ]
    elif system == "Linux":
        candidates = [
            "/usr/bin/magick",
            "/usr/local/bin/magick",
            "/snap/bin/magick",
        ]
    elif system == "Windows":
        candidates = [
            r"C:\Program Files\ImageMagick-7*\magick.exe",
            r"C:\Program Files (x86)\ImageMagick-7*\magick.exe",
        ]
    else:
        candidates = []

    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    return None


def _find_font() -> Optional[str]:
    """Auto-detect a suitable bold font for text rendering."""
    system = platform.system()

    if system == "Darwin":  # macOS
        candidates = [
            "/Library/Fonts/Arial Unicode.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/SFNSDisplay.ttf",
            "/Library/Fonts/Arial.ttf",
        ]
    elif system == "Linux":
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
    elif system == "Windows":
        candidates = [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
        ]
    else:
        candidates = []

    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    return None


@dataclass
class VidForgeConfig:
    """
    Central configuration for VidForge framework.

    All settings can be overridden via constructor or environment variables.
    """

    # API Keys
    pexels_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("PEXELS_API_KEY")
    )

    # Video Settings
    target_size: Tuple[int, int] = (1080, 1920)  # TikTok/Reels/Shorts format
    fps: int = 30
    video_codec: str = "libx264"
    audio_codec: str = "aac"

    # Text Styling
    font_path: Optional[str] = field(default_factory=_find_font)
    font_size: int = 80
    font_color: str = "yellow"
    stroke_color: str = "black"
    stroke_width: int = 3
    text_box_opacity: float = 0.6
    text_position_y: int = 1600
    text_max_width: int = 950
    words_per_subtitle: int = 4

    # Voice Settings
    tts_voice: str = "en-US-ChristopherNeural"
    tts_rate: str = "+10%"
    tts_pitch: str = "+0Hz"

    # Background Music
    bg_music_path: Optional[str] = None
    bg_music_volume: float = 0.1

    # Pexels Settings
    media_type: str = "video"  # "video" or "image"
    pexels_per_page: int = 15
    pexels_fallback_query: str = "abstract dark"
    pexels_timeout: int = 30
    pexels_max_retries: int = 3

    # System Paths
    imagemagick_binary: Optional[str] = field(default_factory=_find_imagemagick)

    # Temp Management
    temp_dir: Optional[str] = None  # None = use system temp
    cleanup_temp: bool = True

    # Rendering
    bg_color_filter: float = 0.55  # Slightly darker for cinematic look

    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.pexels_api_key is None:
            raise ValueError(
                "PEXELS_API_KEY is required. "
                "Set it via constructor or PEXELS_API_KEY environment variable."
            )

        if self.imagemagick_binary is None:
            raise RuntimeError(
                "ImageMagick not found. Please install ImageMagick:\n"
                "  macOS: brew install imagemagick\n"
                "  Ubuntu: sudo apt install imagemagick\n"
                "  Windows: https://imagemagick.org/script/download.php"
            )

        if self.font_path is None:
            raise RuntimeError(
                "No suitable font found. Please specify font_path manually."
            )

    @classmethod
    def from_env(cls) -> "VidForgeConfig":
        """Create config entirely from environment variables."""
        return cls(
            pexels_api_key=os.getenv("PEXELS_API_KEY"),
            tts_voice=os.getenv("VIDFORGE_TTS_VOICE", "en-US-ChristopherNeural"),
            tts_rate=os.getenv("VIDFORGE_TTS_RATE", "+15%"),
            font_path=os.getenv("VIDFORGE_FONT_PATH"),
            imagemagick_binary=os.getenv("VIDFORGE_IMAGEMAGICK_BINARY"),
        )
