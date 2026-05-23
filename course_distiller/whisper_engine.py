"""Whisper engine — Extract subtitles from video/audio using faster-whisper."""

import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel

from config import (
    WHISPER_MODEL, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE,
    WHISPER_LANGUAGE, WHISPER_BEAM_SIZE, SEGMENT_MINUTES,
)


class WhisperEngine:
    """Wrapper around faster-whisper for transcription."""

    def __init__(
        self,
        model_size: str = WHISPER_MODEL,
        device: str = WHISPER_DEVICE,
        compute_type: str = WHISPER_COMPUTE_TYPE,
    ):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self._model: Optional[WhisperModel] = None

    def _load_model(self):
        if self._model is None:
            print(f"  ⏳ Loading Whisper model: {self.model_size} ({self.device}/{self.compute_type})...")
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
            print(f"  ✅ Whisper model loaded")
        return self._model

    def transcribe(
        self,
        media_path: str | Path,
        language: Optional[str] = WHISPER_LANGUAGE,
        beam_size: int = WHISPER_BEAM_SIZE,
    ) -> dict:
        """Transcribe a video/audio file. Returns dict with segments and metadata."""
        media_path = Path(media_path)
        if not media_path.exists():
            raise FileNotFoundError(f"Media file not found: {media_path}")

        model = self._load_model()

        print(f"  🎙️ Transcribing: {media_path.name}...")

        segments_gen, info = model.transcribe(
            str(media_path),
            language=language,
            beam_size=beam_size,
            vad_filter=True,              # Filter out silence
            vad_parameters=dict(
                min_silence_duration_ms=500,
            ),
        )

        # Collect segments
        segments = []
        full_text_parts = []
        for segment in segments_gen:
            seg = {
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip(),
            }
            segments.append(seg)
            full_text_parts.append(segment.text.strip())

        result = {
            "file": str(media_path),
            "language": info.language,
            "language_probability": round(info.language_probability, 3),
            "duration": round(info.duration, 2),
            "segments": segments,
            "full_text": " ".join(full_text_parts),
        }

        print(f"  ✅ Transcribed: {len(segments)} segments, "
              f"language={info.language} ({info.language_probability:.1%}), "
              f"duration={info.duration:.0f}s")

        return result

    def transcribe_with_timestamps(self, media_path: str | Path) -> str:
        """Transcribe and return formatted text with timestamps."""
        result = self.transcribe(media_path)
        lines = []
        for seg in result["segments"]:
            start = self._format_timestamp(seg["start"])
            end = self._format_timestamp(seg["end"])
            lines.append(f"[{start} → {end}] {seg['text']}")
        return "\n".join(lines)

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"

    def unload(self):
        """Free model from memory."""
        self._model = None
        import gc
        gc.collect()

    @staticmethod
    def _format_timestamp_srt(seconds: float) -> str:
        """Format seconds to SRT timestamp: HH:MM:SS,mmm"""
        h, remainder = divmod(seconds, 3600)
        m, s = divmod(remainder, 60)
        ms = int((s % 1) * 1000)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{ms:03d}"

    def save_srt(self, segments: list[dict], output_path: str | Path):
        """Save segments as .srt subtitle file."""
        output_path = Path(output_path)
        lines = []
        for i, seg in enumerate(segments, 1):
            start = self._format_timestamp_srt(seg["start"])
            end = self._format_timestamp_srt(seg["end"])
            text = seg["text"]
            lines.append(f"{i}")
            lines.append(f"{start} --> {end}")
            lines.append(text)
            lines.append("")
        output_path.write_text("\n".join(lines), encoding="utf-8")

    def save_txt(self, full_text: str, output_path: str | Path):
        """Save full text as .txt file."""
        Path(output_path).write_text(full_text, encoding="utf-8")

    def transcribe_to_files(
        self,
        media_path: str | Path,
        language: Optional[str] = WHISPER_LANGUAGE,
        beam_size: int = WHISPER_BEAM_SIZE,
    ) -> dict:
        """Transcribe video/audio and save .srt + .txt next to the source file.

        If interrupted, partial .srt + .progress.json saved.
        On resume, uses ffmpeg to extract remaining audio and continues.

        Returns:
            dict with keys: result, srt_path, txt_path
        """
        import subprocess
        import tempfile
        import json as _json

        media_path = Path(media_path)
        stem = media_path.stem
        parent = media_path.parent
        srt_path = parent / f"{stem}.srt"
        txt_path = parent / f"{stem}.txt"
        progress_path = parent / f"{stem}.progress.json"

        # Check for existing partial progress
        existing_segments = []
        resume_from_sec = 0.0
        if progress_path.exists():
            try:
                with open(progress_path, "r") as f:
                    prog = _json.load(f)
                existing_segments = prog.get("segments", [])
                if existing_segments:
                    resume_from_sec = existing_segments[-1]["end"]
                    print(f"  ♻️ Resuming from {resume_from_sec:.0f}s ({len(existing_segments)} segments done)")
            except Exception:
                pass

        model = self._load_model()

        if resume_from_sec > 0:
            # Extract remaining audio with ffmpeg, then transcribe
            print(f"  ✂️ Extracting audio from {resume_from_sec:.0f}s onwards...")
            tmp_audio = Path(tempfile.mktemp(suffix=".wav"))
            try:
                cmd = [
                    "ffmpeg", "-y",
                    "-ss", str(resume_from_sec),
                    "-i", str(media_path),
                    "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
                    str(tmp_audio),
                ]
                subprocess.run(cmd, capture_output=True, check=True)

                print(f"  🎙️ Transcribing remaining audio...")
                segments_gen, info = model.transcribe(
                    str(tmp_audio),
                    language=language,
                    beam_size=beam_size,
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=500),
                )

                new_segments = []
                for segment in segments_gen:
                    seg = {
                        "start": round(segment.start + resume_from_sec, 2),
                        "end": round(segment.end + resume_from_sec, 2),
                        "text": segment.text.strip(),
                    }
                    new_segments.append(seg)
                    if len(new_segments) % 50 == 0:
                        all_segs = existing_segments + new_segments
                        self.save_srt(all_segs, srt_path)
                        self.save_txt(" ".join(s["text"] for s in all_segs), txt_path)
                        self._save_progress_json(progress_path, all_segs)
                        print(f"    ... {all_segs[-1]['end']/60:.0f} min, {len(all_segs)} segments")

                all_segments = existing_segments + new_segments
            finally:
                if tmp_audio.exists():
                    tmp_audio.unlink()
        else:
            # Fresh transcription
            print(f"  🎙️ Transcribing: {media_path.name}...")
            segments_gen, info = model.transcribe(
                str(media_path),
                language=language,
                beam_size=beam_size,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
            )

            all_segments = []
            for segment in segments_gen:
                seg = {
                    "start": round(segment.start, 2),
                    "end": round(segment.end, 2),
                    "text": segment.text.strip(),
                }
                all_segments.append(seg)
                if len(all_segments) % 50 == 0:
                    self.save_srt(all_segments, srt_path)
                    self.save_txt(" ".join(s["text"] for s in all_segments), txt_path)
                    self._save_progress_json(progress_path, all_segments)
                    print(f"    ... {all_segments[-1]['end']/60:.0f} min, {len(all_segments)} segments")

        # Final save
        self.save_srt(all_segments, srt_path)
        full_text = " ".join(s["text"] for s in all_segments)
        self.save_txt(full_text, txt_path)
        if progress_path.exists():
            progress_path.unlink()

        duration = all_segments[-1]["end"] if all_segments else 0
        print(f"  💾 Saved: {srt_path.name} + {txt_path.name}")
        print(f"  ✅ Done: {len(all_segments)} segments, {duration:.0f}s")

        return {
            "result": {
                "file": str(media_path),
                "duration": round(duration, 2),
                "segments": all_segments,
                "full_text": full_text,
            },
            "srt_path": str(srt_path),
            "txt_path": str(txt_path),
        }

    def _save_progress_json(self, progress_path: Path, segments: list):
        """Save transcription progress for resume."""
        import json
        with open(progress_path, "w", encoding="utf-8") as f:
            json.dump({"segments": segments}, f, ensure_ascii=False)

    def transcribe_and_unload(
        self,
        media_path: str | Path,
        language: Optional[str] = WHISPER_LANGUAGE,
        beam_size: int = WHISPER_BEAM_SIZE,
    ) -> dict:
        """Transcribe then immediately unload model to free RAM. Use for batch processing on low-memory machines."""
        try:
            result = self.transcribe(media_path, language=language, beam_size=beam_size)
            return result
        finally:
            self.unload()

    @staticmethod
    def estimate_memory(model_size: str = "large-v3", device: str = "cpu") -> dict:
        """Estimate RAM usage for a given model size (rough guide)."""
        estimates = {
            "tiny": 1.0,
            "base": 1.5,
            "small": 2.5,
            "medium": 5.0,
            "large-v2": 10.0,
            "large-v3": 10.0,
        }
        model_gb = estimates.get(model_size, 5.0)
        return {
            "model_size": model_size,
            "estimated_model_gb": model_gb,
            "estimated_total_gb": model_gb + 1.5,  # + OS overhead
            "recommendation": (
                "OK for 8GB" if model_gb + 1.5 < 6.5
                else "TIGHT for 8GB — consider 'medium' model"
                if model_gb + 1.5 < 8.0
                else "WILL NOT FIT in 8GB — use 'medium' or 'small'"
            ),
        }


def read_subtitle_file(subtitle_path: str | Path) -> str:
    """Read an existing .srt/.vtt file and return clean text."""
    subtitle_path = Path(subtitle_path)
    if not subtitle_path.exists():
        return ""

    text = subtitle_path.read_text(encoding="utf-8", errors="replace")
    ext = subtitle_path.suffix.lower()

    if ext == ".srt":
        return _parse_srt(text)
    elif ext == ".vtt":
        return _parse_vtt(text)
    else:
        return text


def _parse_srt(text: str) -> str:
    """Parse .srt subtitle format, extract text only."""
    import re
    # Remove sequence numbers (lines that are just digits)
    text = re.sub(r'^\d+\s*$', '', text, flags=re.MULTILINE)
    # Remove timestamps
    text = re.sub(r'\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}', '', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Clean up whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return " ".join(lines)


def _parse_vtt(text: str) -> str:
    """Parse .vtt subtitle format, extract text only."""
    import re
    # Remove WEBVTT header
    text = re.sub(r'^WEBVTT\s*', '', text, flags=re.MULTILINE)
    # Remove timestamps
    text = re.sub(r'\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}', '', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return " ".join(lines)
