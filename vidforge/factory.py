"""
VideoFactory: the main orchestration pipeline that ties together
media scraping, VTT synchronization, and video rendering.
"""

import os
import json
import tempfile
import shutil
from typing import Optional, List, Dict, Any

from .config import VidForgeConfig
from .scraper import MediaScraper
from .sync import VTTSyncEngine
from .engine import RenderingEngine
from .exceptions import ScriptValidationError, VidForgeError
from .logging_config import get_logger

logger = get_logger(__name__)


class VideoFactory:
    """
    Main entry point for the VidForge framework.

    Usage:
        factory = VideoFactory(pexels_api_key="YOUR_KEY")
        factory.create_video("script.json", "output.mp4")
    """

    def __init__(
        self,
        pexels_api_key: Optional[str] = None,
        config: Optional[VidForgeConfig] = None,
    ):
        """
        Initialize the Video Factory.

        Args:
            pexels_api_key: Pexels API key (or set PEXELS_API_KEY env var).
            config: Optional full VidForgeConfig for advanced customization.
        """
        if config is not None:
            self.config = config
        else:
            self.config = VidForgeConfig(
                pexels_api_key=pexels_api_key or os.getenv("PEXELS_API_KEY")
            )

        self.scraper = MediaScraper(self.config)
        self.sync_engine = VTTSyncEngine()
        self.renderer = RenderingEngine(self.config)

    @staticmethod
    def _validate_script(data: Any) -> List[Dict[str, str]]:
        """
        Validate the script JSON structure.

        Raises:
            ScriptValidationError: If the script is malformed.
        """
        if not isinstance(data, dict):
            raise ScriptValidationError(
                "Script JSON must be an object with a 'scenes' array."
            )

        scenes = data.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise ScriptValidationError(
                "Script JSON must contain a non-empty 'scenes' array."
            )

        for i, scene in enumerate(scenes):
            if not isinstance(scene, dict):
                raise ScriptValidationError(f"Scene {i} must be an object.")
            if not scene.get("text", "").strip():
                raise ScriptValidationError(
                    f"Scene {i} is missing a non-empty 'text' field."
                )
            if not scene.get("keyword", "").strip():
                logger.warning(
                    "Scene %d has no 'keyword'; falling back to 'abstract'.", i
                )
                scene["keyword"] = "abstract"

        return scenes

    def create_video(
        self,
        script_json_path: str,
        output_filename: str = "output.mp4",
    ) -> str:
        """
        Run the full pipeline: script -> voiceover -> backgrounds -> render.

        Args:
            script_json_path: Path to the script JSON file.
            output_filename: Destination path for the rendered video.

        Returns:
            The output_filename on success.

        Raises:
            ScriptValidationError: If the script JSON is invalid.
            VidForgeError: For any pipeline failure.
        """
        logger.info("=" * 46)
        print(f"🔥 VidForge Video Factory Started")
        logger.info("=" * 46)

        # 1. Load and validate script
        if not os.path.exists(script_json_path):
            raise ScriptValidationError(
                f"Script file not found: {script_json_path}"
            )

        try:
            with open(script_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as exc:
            raise ScriptValidationError(
                f"Invalid JSON in {script_json_path}: {exc}"
            ) from exc

        scenes = self._validate_script(data)
        full_script = " ".join(s["text"] for s in scenes)
        logger.info("Loaded %d scenes (%d chars of narration)", len(scenes), len(full_script))

        # 2. Create an isolated temp workspace (auto-cleaned, collision-free)
        temp_dir = tempfile.mkdtemp(
            prefix="vidforge_", dir=self.config.temp_dir
        )
        logger.info("Working directory: %s", temp_dir)

        try:
            audio_file = os.path.join(temp_dir, "voiceover.mp3")
            vtt_file = os.path.join(temp_dir, "subs.vtt")
            script_file = os.path.join(temp_dir, "script.txt")

            # 3. Generate voiceover + subtitles
            self.scraper.generate_voiceover(
                full_script, audio_file, vtt_file, script_file
            )

            # 4. Fetch background media
            bg_videos = []
            for i, scene in enumerate(scenes):
                ext = "jpg" if self.config.media_type == "image" else "mp4"
                v_path = os.path.join(temp_dir, f"bg_{i}.{ext}")
                self.scraper.fetch_video(scene["keyword"], v_path)
                bg_videos.append(v_path)

            # 5. Parse subtitle timings
            parsed_subs = self.sync_engine.parse_vtt(vtt_file, words_per_group=self.config.words_per_subtitle)

            # 6. Render
            self.renderer.render_final_video(
                bg_videos, parsed_subs, audio_file, output_filename
            )

            print(f"\n🎉 DONE! VidForge successfully rendered to {output_filename}")
            return output_filename

        except VidForgeError:
            raise
        except Exception as exc:
            raise VidForgeError(f"Pipeline failed unexpectedly: {exc}") from exc
        finally:
            if self.config.cleanup_temp:
                logger.info("Cleaning up temporary files...")
                shutil.rmtree(temp_dir, ignore_errors=True)
