import os
from dotenv import load_dotenv

# Load the Pexels API Key
load_dotenv("/Users/sundar/Desktop/projects/dose_nutrition_automator/.env")

from vidforge import VideoFactory

try:
    print("🎬 Initializing VidForge Demo Generator...")
    # Initialize without complex config to show how simple the API is
    factory = VideoFactory()
    
    # Generate the demo video
    factory.create_video(
        script_json_path="demo_script.json",
        output_filename="vidforge_demo.mp4"
    )
    
except Exception as e:
    print(f"❌ Error during demo generation: {str(e)}")
