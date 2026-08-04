"""
Example: generate a short-form video with VidForge.

Usage:
    export PEXELS_API_KEY="your_key_here"
    python3 examples/generate.py
"""

import os
import sys

# Allow running from the repo root without installing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from vidforge import VideoFactory, VidForgeConfig, VidForgeError


def main():
    # Basic usage (reads PEXELS_API_KEY from environment):
    factory = VideoFactory()

    # Advanced usage with full customization:
    # config = VidForgeConfig(
    #     pexels_api_key="YOUR_KEY",
    #     tts_voice="en-US-ChristopherNeural",
    #     tts_rate="+15%",
    #     font_size=80,
    #     font_color="yellow",
    #     text_position_y=1400,
    #     bg_color_filter=0.5,
    # )
    # factory = VideoFactory(config=config)

    script_path = os.path.join(os.path.dirname(__file__), "script.json")

    try:
        output = factory.create_video(
            script_json_path=script_path,
            output_filename="viral_video.mp4",
        )
        print(f"\nSuccess! Video saved to: {output}")
    except VidForgeError as exc:
        print(f"\nPipeline failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
