"""
Media sourcing module: Pexels video fetching and Edge-TTS voiceover generation.
Includes retry logic, timeouts, and structured error handling.
"""

import os
import random
import time
import subprocess
from typing import Optional, Tuple, List, Dict, Any

import requests

from .config import VidForgeConfig
from .exceptions import MediaFetchError, VoiceoverError
from .logging_config import get_logger

logger = get_logger(__name__)


class MediaScraper:
    """Fetches background videos from Pexels and generates TTS voiceovers."""

    PEXELS_SEARCH_URL = "https://api.pexels.com/videos/search"
    PEXELS_IMAGE_SEARCH_URL = "https://api.pexels.com/v1/search"

    def __init__(self, config: VidForgeConfig):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({"Authorization": config.pexels_api_key})

    def _request_with_retry(self, url: str, params: Dict[str, Any]) -> requests.Response:
        """Execute an HTTP GET with exponential backoff retries."""
        last_error: Optional[Exception] = None

        for attempt in range(1, self.config.pexels_max_retries + 1):
            try:
                response = self.session.get(
                    url, params=params, timeout=self.config.pexels_timeout
                )
                if response.status_code == 200:
                    return response

                if response.status_code == 401:
                    raise MediaFetchError(
                        "Pexels API key is invalid or expired (HTTP 401)."
                    )
                if response.status_code == 429:
                    wait = 2 ** attempt
                    logger.warning(
                        "Pexels rate limit hit. Retrying in %ds (attempt %d/%d)...",
                        wait, attempt, self.config.pexels_max_retries,
                    )
                    time.sleep(wait)
                    continue

                logger.warning(
                    "Pexels returned HTTP %d (attempt %d/%d)",
                    response.status_code, attempt, self.config.pexels_max_retries,
                )
            except requests.RequestException as exc:
                last_error = exc
                wait = 2 ** attempt
                logger.warning(
                    "Network error: %s. Retrying in %ds (attempt %d/%d)...",
                    exc, wait, attempt, self.config.pexels_max_retries,
                )
                time.sleep(wait)

        raise MediaFetchError(
            f"Failed to reach Pexels after {self.config.pexels_max_retries} attempts."
        ) from last_error

    def _search_media(self, query: str, per_page: int) -> List[Dict[str, Any]]:
        """Search Pexels for media matching a query."""
        if self.config.media_type == "image":
            params = {
                "query": query,
                "orientation": "portrait",
                "per_page": per_page,
            }
            response = self._request_with_retry(self.PEXELS_IMAGE_SEARCH_URL, params)
            return response.json().get("photos", [])
        else:
            params = {
                "query": query,
                "orientation": "portrait",
                "size": "large",
                "per_page": per_page,
            }
            response = self._request_with_retry(self.PEXELS_SEARCH_URL, params)
            return response.json().get("videos", [])

    @staticmethod
    def _pick_best_file(media: Dict[str, Any], is_image: bool) -> Optional[str]:
        """Pick the best-quality, most portrait-friendly file URL from a Pexels media object."""
        if is_image:
            src = media.get("src", {})
            return src.get("large2x") or src.get("large") or src.get("original")

        files = media.get("video_files", [])
        if not files:
            return None

        # Prefer HD files with decent width
        hd_files = [f for f in files if f.get("quality") == "hd" and f.get("width", 0) >= 720]
        pool = hd_files or files
        
        # Score each file: prefer portrait orientation (height > width) AND high resolution
        def score(f):
            w = f.get("width", 0)
            h = f.get("height", 0)
            resolution_score = w * h
            # Heavily reward portrait videos (2x bonus) since output is 1080x1920 vertical
            orientation_bonus = 2.0 if h > w else 1.0
            return resolution_score * orientation_bonus
        
        best = max(pool, key=score)
        return best.get("link")

    def fetch_video(self, query: str, output_path: str) -> str:
        """
        Fetch a background video from Pexels based on a keyword.

        Args:
            query: Search keyword for the background aesthetic.
            output_path: Where to save the downloaded video.

        Returns:
            The output_path on success.

        Raises:
            MediaFetchError: If no video could be fetched at all.
        """
        logger.info("Sourcing media for '%s'...", query)

        videos = self._search_media(query, self.config.pexels_per_page)

        if not videos:
            logger.warning(
                "Pexels found nothing for '%s'. Using fallback query '%s'.",
                query, self.config.pexels_fallback_query,
            )
            videos = self._search_media(self.config.pexels_fallback_query, 5)

        if not videos:
            raise MediaFetchError(
                f"No videos found for '{query}' or fallback "
                f"'{self.config.pexels_fallback_query}'."
            )

        # Shuffle for variety, then try candidates until one downloads
        random.shuffle(videos)
        last_error: Optional[Exception] = None

        for video in videos:
            video_url = self._pick_best_file(video, is_image=(self.config.media_type == "image"))
            if not video_url:
                continue
            try:
                self._download(video_url, output_path)
                logger.info("Downloaded background video to %s", output_path)
                return output_path
            except MediaFetchError as exc:
                last_error = exc
                logger.warning("Download failed, trying next candidate: %s", exc)

        raise MediaFetchError(
            f"All download attempts failed for query '{query}'."
        ) from last_error

    def _download(self, url: str, output_path: str) -> None:
        """Stream-download a file with retries and verification."""
        for attempt in range(1, self.config.pexels_max_retries + 1):
            try:
                with self.session.get(
                    url, stream=True, timeout=self.config.pexels_timeout
                ) as r:
                    r.raise_for_status()
                    with open(output_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=64 * 1024):
                            if chunk:
                                f.write(chunk)

                if os.path.getsize(output_path) == 0:
                    raise MediaFetchError(f"Downloaded file is empty: {url}")
                return
            except (requests.RequestException, OSError) as exc:
                logger.warning(
                    "Download attempt %d/%d failed: %s",
                    attempt, self.config.pexels_max_retries, exc,
                )
                if attempt < self.config.pexels_max_retries:
                    time.sleep(2 ** attempt)

        raise MediaFetchError(f"Failed to download {url}")

    def generate_voiceover(
        self,
        text: str,
        audio_path: str,
        vtt_path: str,
        script_path: str,
    ) -> Tuple[str, str]:
        """
        Generate TTS audio and word-level VTT subtitles via edge-tts.

        Args:
            text: The full narration script.
            audio_path: Output path for the MP3 audio.
            vtt_path: Output path for the VTT subtitles.
            script_path: Temp path for the intermediate script text file.

        Returns:
            Tuple of (audio_path, vtt_path).

        Raises:
            VoiceoverError: If edge-tts is missing or generation fails.
        """
        logger.info("Generating AI voiceover (%s)...", self.config.tts_voice)

        with open(script_path, "w", encoding="utf-8") as f:
            f.write(text)

        cmd = [
            "edge-tts",
            "-f", script_path,
            "--voice", self.config.tts_voice,
            "--rate", self.config.tts_rate,
            "--pitch", self.config.tts_pitch,
            "--write-media", audio_path,
            "--write-subtitles", vtt_path,
        ]

        try:
            subprocess.run(
                cmd, check=True, capture_output=True, text=True, timeout=120
            )
        except FileNotFoundError as exc:
            raise VoiceoverError(
                "edge-tts is not installed. Install it with: pip install edge-tts"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise VoiceoverError("edge-tts timed out after 120 seconds.") from exc
        except subprocess.CalledProcessError as exc:
            raise VoiceoverError(
                f"edge-tts failed (exit {exc.returncode}): {exc.stderr.strip()}"
            ) from exc

        if not os.path.exists(audio_path) or os.path.getsize(audio_path) == 0:
            raise VoiceoverError("edge-tts ran but produced no audio output.")
        if not os.path.exists(vtt_path):
            raise VoiceoverError("edge-tts ran but produced no VTT subtitles.")

        logger.info("Voiceover generated: %s", audio_path)
        return audio_path, vtt_path
