"""
Rendering engine: composites background videos, word-pop text overlays,
and voiceover audio into a final TikTok-optimized vertical video.
"""

import os
from typing import List, Dict

import PIL.Image
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    TextClip,
    CompositeVideoClip,
    CompositeAudioClip,
    concatenate_videoclips,
    ImageClip,
)
import moviepy.video.fx.all as vfx
import moviepy.audio.fx.all as afx
from moviepy.config import change_settings

from .config import VidForgeConfig
from .exceptions import RenderError
from .logging_config import get_logger

logger = get_logger(__name__)

# Hotfix for Pillow >= 10.0.0 moviepy compatibility
if not hasattr(PIL.Image, "ANTIALIAS"):
    PIL.Image.ANTIALIAS = getattr(PIL.Image, "Resampling", PIL.Image).LANCZOS


class RenderingEngine:
    """Composites and renders the final video asset."""

    def __init__(self, config: VidForgeConfig):
        self.config = config
        self.target_size = config.target_size

        # Configure ImageMagick at runtime (cross-platform)
        change_settings({"IMAGEMAGICK_BINARY": config.imagemagick_binary})

    def resize_and_crop(self, clip: VideoFileClip) -> VideoFileClip:
        """Resize and center-crop a clip to the target vertical aspect ratio."""
        target_w, target_h = self.target_size
        if clip.aspect_ratio > target_w / target_h:
            clip = clip.resize(height=target_h)
        else:
            clip = clip.resize(width=target_w)
        return clip.crop(
            x_center=clip.w / 2,
            y_center=clip.h / 2,
            width=target_w,
            height=target_h,
        )

    def build_text_clips(self, parsed_subs: List[Dict]) -> List[TextClip]:
        """Convert parsed VTT chunks into word-pop text overlay clips."""
        logger.info("Generating %d word-pop text clips...", len(parsed_subs))
        cfg = self.config
        txt_clips = []

        for sub in parsed_subs:
            try:
                t_clip = TextClip(
                    sub["text"].upper(),
                    fontsize=cfg.font_size,
                    color=cfg.font_color,
                    font=cfg.font_path,
                    method="caption",
                    size=(cfg.text_max_width, None),
                    align="center",
                    stroke_color=cfg.stroke_color,
                    stroke_width=cfg.stroke_width,
                )
            except Exception as exc:
                raise RenderError(
                    f"Failed to render text clip '{sub['text'][:40]}...': {exc}. "
                    "Check that ImageMagick and the configured font are working."
                ) from exc

            # Contrast box behind text
            t_clip = t_clip.on_color(
                size=(cfg.target_size[0], t_clip.h + 50),
                color=(0, 0, 0),
                col_opacity=cfg.text_box_opacity,
            )
            # Calculate dynamic Y position so the text grows UPWARDS, preventing bottom cutoff
            bottom_padding = cfg.target_size[1] - cfg.text_position_y
            y_pos = cfg.target_size[1] - t_clip.h - bottom_padding
            t_clip = t_clip.set_position(("center", y_pos))
            t_clip = t_clip.set_start(sub["start"]).set_end(sub["end"])
            
            # Word Pop Animation (Scale down rapidly when it appears)
            t_clip = t_clip.resize(lambda t: max(1.0, 1.15 - 1.5 * t))
            
            txt_clips.append(t_clip)

        return txt_clips

    def render_final_video(
        self,
        bg_videos: List[str],
        parsed_subs: List[Dict],
        audio_file: str,
        output_filename: str,
    ) -> str:
        """
        Composite all layers and export the final video.

        Args:
            bg_videos: List of background video file paths (one per scene).
            parsed_subs: Parsed VTT subtitle chunks.
            audio_file: Path to the voiceover audio file.
            output_filename: Destination path for the rendered video.

        Returns:
            The output_filename on success.

        Raises:
            RenderError: If compositing or export fails.
        """
        logger.info("Compositing final video layers...")

        if not bg_videos:
            raise RenderError("No background videos provided for rendering.")

        clips_to_close = []
        voice_audio = None
        base_video = None
        final_video = None

        try:
            # --- Audio layer ---
            voice_audio = AudioFileClip(audio_file)
            scene_duration = voice_audio.duration / len(bg_videos)

            # --- Background layer ---
            processed_bgs = []
            for v_file in bg_videos:
                if not os.path.exists(v_file):
                    raise RenderError(f"Background video missing: {v_file}")

                if v_file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                    clip = ImageClip(v_file).set_duration(scene_duration)
                    clips_to_close.append(clip)
                    clip = self.resize_and_crop(clip)
                    
                    # Ken Burns Effect (Slow Cinematic Zoom)
                    clip = clip.resize(lambda t: 1.0 + (0.05 * (t / scene_duration)))
                    
                    # Re-center crop after resize to prevent bleeding outside bounds
                    target_w, target_h = self.target_size
                    clip = clip.crop(x_center=clip.w/2, y_center=clip.h/2, width=target_w, height=target_h)
                else:
                    clip = VideoFileClip(v_file)
                    clips_to_close.append(clip)

                    clip = self.resize_and_crop(clip)
                    if clip.duration < scene_duration:
                        clip = clip.fx(vfx.loop, duration=scene_duration)
                    else:
                        clip = clip.subclip(0, scene_duration)

                clip = clip.fx(vfx.colorx, self.config.bg_color_filter)
                processed_bgs.append(clip.without_audio())

            # Smooth crossfade transitions between scenes
            if len(processed_bgs) > 1:
                transition_duration = min(0.5, scene_duration * 0.1)
                for i in range(1, len(processed_bgs)):
                    processed_bgs[i] = processed_bgs[i].crossfadein(transition_duration)
                base_video = concatenate_videoclips(processed_bgs, method="compose", padding=-transition_duration)
            else:
                base_video = concatenate_videoclips(processed_bgs, method="compose")

            # --- Text layer ---
            text_clips = self.build_text_clips(parsed_subs)

            # --- Final composite ---
            final_video = CompositeVideoClip([base_video] + text_clips)

            # Cinematic fade-in and fade-out
            final_video = final_video.fadein(0.5).fadeout(0.8)
            
            # --- Mix Background Music ---
            final_audio = voice_audio
            if self.config.bg_music_path and os.path.exists(self.config.bg_music_path):
                logger.info("Mixing background music: %s", self.config.bg_music_path)
                bgm = AudioFileClip(self.config.bg_music_path)
                clips_to_close.append(bgm)
                
                # Loop BGM to match voice duration, then lower volume
                bgm = afx.audio_loop(bgm, duration=voice_audio.duration)
                bgm = bgm.volumex(self.config.bg_music_volume)
                
                final_audio = CompositeAudioClip([bgm, voice_audio])
                
            final_video = final_video.set_audio(final_audio)

            logger.info("Exporting video to %s...", output_filename)
            final_video.write_videofile(
                output_filename,
                codec=self.config.video_codec,
                audio_codec=self.config.audio_codec,
                fps=self.config.fps,
                bitrate="8000k",
                preset="slow",
                ffmpeg_params=["-crf", "18"],
                temp_audiofile=os.path.join(
                    os.path.dirname(os.path.abspath(output_filename)),
                    "temp-audio.m4a",
                ),
                remove_temp=True,
                logger=None,
            )

            if not os.path.exists(output_filename):
                raise RenderError(
                    f"Export completed but output file is missing: {output_filename}"
                )

            logger.info("Video rendered successfully: %s", output_filename)
            return output_filename

        except RenderError:
            raise
        except Exception as exc:
            raise RenderError(f"Video rendering failed: {exc}") from exc
        finally:
            # Release all moviepy resources to avoid memory leaks / locked files
            for resource in [final_video, base_video, voice_audio, *clips_to_close]:
                if resource is not None:
                    try:
                        resource.close()
                    except Exception:
                        pass
