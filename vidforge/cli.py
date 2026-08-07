import argparse
import os
import sys
import glob
from vidforge.factory import VideoFactory
from vidforge.config import VidForgeConfig

def process_single_script(factory, script_path, output_filename):
    print(f"Generating video from {script_path}...")
    try:
        factory.create_video(
            script_json_path=script_path,
            output_filename=output_filename
        )
        print(f"Success! Video saved to {output_filename}")
        return True
    except Exception as e:
        print(f"Failed to generate video for {script_path}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="VidForge CLI: AI-powered short-form video generator")
    parser.add_argument("--script", required=True, help="Path to a JSON script file OR a directory containing multiple JSON scripts for bulk creation")
    parser.add_argument("--pexels", help="Pexels API Key (can also be set via PEXELS_API_KEY env var)")
    parser.add_argument("--output", help="Output video filename (or output directory if --script is a directory). Defaults to output.mp4 or current directory.")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="Edge TTS Voice ID")
    parser.add_argument("--font-color", default="yellow", help="Subtitle font color")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second")
    parser.add_argument("--media-type", default="video", choices=["video", "image", "any"], help="Type of background media")
    parser.add_argument("--tts-rate", default="+0%", help="TTS speed rate (e.g. +10%, -5%)")
    parser.add_argument("--tts-pitch", default="+0Hz", help="TTS pitch (e.g. +5Hz, -5Hz)")
    parser.add_argument("--bg-music", help="Path to a background music audio file (.mp3, .wav)")
    parser.add_argument("--bg-volume", type=float, default=0.1, help="Volume level for background music (0.0 to 1.0)")
    
    args = parser.parse_args()

    pexels_key = args.pexels or os.environ.get('PEXELS_API_KEY')
    if not pexels_key:
        print("Error: Pexels API Key is required. Pass --pexels or set PEXELS_API_KEY env var.")
        sys.exit(1)

    if not os.path.exists(args.script):
        print(f"Error: Script path '{args.script}' not found.")
        sys.exit(1)
        
    if args.bg_music and not os.path.exists(args.bg_music):
        print(f"Error: Background music file '{args.bg_music}' not found.")
        sys.exit(1)

    config = VidForgeConfig(
        pexels_api_key=pexels_key,
        tts_voice=args.voice,
        font_color=args.font_color,
        fps=args.fps,
        media_type=args.media_type,
        tts_rate=args.tts_rate,
        tts_pitch=args.tts_pitch,
        bg_music_path=args.bg_music,
        bg_music_volume=args.bg_volume
    )

    print(f"Initializing VidForge (Voice: {args.voice}, Media: {args.media_type})")
    factory = VideoFactory(config=config)
    
    if os.path.isdir(args.script):
        # Bulk processing mode
        out_dir = args.output if args.output else os.getcwd()
        os.makedirs(out_dir, exist_ok=True)
        
        json_files = glob.glob(os.path.join(args.script, "*.json"))
        if not json_files:
            print(f"No JSON files found in directory '{args.script}'.")
            sys.exit(1)
            
        print(f"Found {len(json_files)} scripts in '{args.script}'. Starting bulk generation...")
        
        success_count = 0
        for idx, json_file in enumerate(json_files):
            print(f"\n--- Processing {idx+1}/{len(json_files)} ---")
            basename = os.path.splitext(os.path.basename(json_file))[0]
            out_file = os.path.join(out_dir, f"{basename}.mp4")
            
            if process_single_script(factory, json_file, out_file):
                success_count += 1
                
        print(f"\nBulk generation complete! Successfully generated {success_count}/{len(json_files)} videos.")
        if success_count < len(json_files):
            sys.exit(1)
            
    else:
        # Single script mode
        out_file = args.output if args.output else "output.mp4"
        if not process_single_script(factory, args.script, out_file):
            sys.exit(1)

if __name__ == "__main__":
    main()
