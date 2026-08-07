"""
VTT synchronization engine: parses WebVTT subtitle files into
millisecond-precision timing chunks for text overlay rendering.
"""

import os
import re
from typing import List, Dict

from .exceptions import SyncError
from .logging_config import get_logger

logger = get_logger(__name__)

# Matches "HH:MM:SS.mmm" or "MM:SS.mmm" (with comma or dot decimal separator)
_TIMESTAMP_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})"
)


class VTTSyncEngine:
    """Parses WebVTT files into structured subtitle timing data."""

    @staticmethod
    def _to_seconds(timestamp: str) -> float:
        """
        Convert a VTT timestamp to seconds.

        Handles both "HH:MM:SS.mmm" and "MM:SS.mmm" forms, and both
        comma and dot decimal separators (Microsoft anomaly).
        """
        match = _TIMESTAMP_RE.search(timestamp.strip())
        if not match:
            raise SyncError(f"Unparseable VTT timestamp: '{timestamp}'")

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2))
        seconds = int(match.group(3))
        # Normalize milliseconds: "5" -> 500ms, "50" -> 500ms, "500" -> 500ms
        ms_str = match.group(4).ljust(3, "0")[:3]
        millis = int(ms_str)

        return hours * 3600 + minutes * 60 + seconds + millis / 1000.0

    def parse_vtt(self, vtt_filepath: str, words_per_group: int = 4) -> List[Dict]:
        """
        Parse a WebVTT file into a list of timed text chunks.

        Args:
            vtt_filepath: Path to the .vtt file.
            words_per_group: Number of words to show per subtitle chunk.

        Returns:
            List of dicts with 'start', 'end' (seconds, float) and 'text' keys,
            sorted by start time.

        Raises:
            SyncError: If the file is missing, empty, or contains no valid cues.
        """
        logger.info("Parsing VTT for frame-perfect sync: %s", vtt_filepath)

        if not os.path.exists(vtt_filepath):
            raise SyncError(f"VTT file not found: {vtt_filepath}")

        with open(vtt_filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()

        if not content:
            raise SyncError(f"VTT file is empty: {vtt_filepath}")

        subs: List[Dict] = []
        blocks = re.split(r"\n\s*\n", content)

        for block in blocks:
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            time_line = next((l for l in lines if "-->" in l), None)
            if not time_line:
                continue

            try:
                start_str, end_str = time_line.split("-->")
            except ValueError:
                logger.warning("Skipping malformed cue timing line: %s", time_line)
                continue

            # Strip any positioning metadata after the end timestamp
            end_str = end_str.strip().split()[0]

            try:
                start = self._to_seconds(start_str)
                end = self._to_seconds(end_str)
            except SyncError as exc:
                logger.warning("Skipping cue: %s", exc)
                continue

            text = " ".join(lines[lines.index(time_line) + 1:]).strip()
            # Strip VTT voice/style tags like <v Speaker> or <c.color>
            text = re.sub(r"<[^>]+>", "", text)

            if not text:
                continue
            if end <= start:
                logger.warning(
                    "Skipping cue with non-positive duration (%.2f -> %.2f)",
                    start, end,
                )
                continue

            # Group words based on configured words_per_group
            raw_words = text.split()
            if not raw_words:
                continue
                
            grouped_words = []
            for i in range(0, len(raw_words), words_per_group):
                grouped_words.append(" ".join(raw_words[i:i+words_per_group]))
            
            word_duration = (end - start) / len(grouped_words)
            for i, group in enumerate(grouped_words):
                group_start = start + (i * word_duration)
                group_end = group_start + word_duration
                subs.append({"start": group_start, "end": group_end, "text": group})

        if not subs:
            raise SyncError(
                f"No valid subtitle cues found in {vtt_filepath}. "
                "The TTS engine may have produced an empty or malformed VTT."
            )

        subs.sort(key=lambda s: s["start"])
        logger.info("Parsed %d subtitle cues (%.1fs total)", len(subs), subs[-1]["end"])
        return subs
