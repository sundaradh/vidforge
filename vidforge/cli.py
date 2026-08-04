import argparse
import os
import sys
from vidforge.factory import VideoFactory
from vidforge.config import VidForgeConfig

def main():
    parser = argparse.ArgumentParser(description="VidForge CLI: AI-powered short-form video generator")
    parser.add_argument("--script", required=True, help="Path to the JSON script file")
    parser.add_argument("--pexels", help="Pexels API Key (can also be set via PEXELS_API_KEY env var)")
    parser.add_argument("--output", default="output.mp4", help="Output video filename")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="Edge TTS Voice ID")
    parser.add_argument("--font-color", default="yellow", help="Subtitle font color")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second")
    parser.add_argument("--media-type", default="video", choices=["video", "image", "any"], help="Type of background media")
    parser.add_argument("--tts-rate", default="+0%", help="TTS speed rate (e.g. +10%, -5%)")
    parser.add_argument("--tts-pitch", default="+0Hz", help="TTS pitch (e.g. +5Hz, -5Hz)")
    
    args = parser.parse_args()

    pexels_key = args.pexels or os.environ.get('PEXELS_API_KEY')
    if not pexels_key:
        print("Error: Pexels API Key is required. Pass --pexels or set PEXELS_API_KEY env var.")
        sys.exit(1)

    if not os.path.exists(args.script):
        print(f"Error: Script file '{args.script}' not found.")
        sys.exit(1)

    config = VidForgeConfig(
        pexels_api_key=pexels_key,
        tts_voice=args.voice,
        font_color=args.font_color,
        fps=args.fps,
        media_type=args.media_type,
        tts_rate=args.tts_rate,
        tts_pitch=args.tts_pitch
    )

    print(f"Initializing VidForge (Voice: {args.voice}, Media: {args.media_type})")
    factory = VideoFactory(config=config)
    
    print(f"Generating video from {args.script}...")
    try:
        factory.create_video(
            script_json_path=args.script,
            output_filename=args.output
        )
        print(f"Success! Video saved to {args.output}")
    except Exception as e:
        print(f"Failed to generate video: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
