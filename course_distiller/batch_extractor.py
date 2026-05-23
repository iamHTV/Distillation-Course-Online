"""Memory-aware batch extraction — processes files without crashing 8GB RAM machines.

Strategy:
  1. Non-media files (PDF, DOCX, code...) → process freely, low memory
  2. Media files (video/audio) → one at a time, unload whisper after each
  3. Monitor RAM before each operation, pause if too low
  4. Save progress after each file → can resume if crash
"""

import gc
import json
import time
import psutil
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional, Callable

from course_distiller.scanner import CourseManifest, FileEntry
from course_distiller.extractor import ContentExtractor, ExtractedContent
from course_distiller.whisper_engine import WhisperEngine


# --- Memory thresholds (for 8GB machine) ---
RAM_RESERVE_MB = 500           # Keep 500MB free for OS (minimum)
RAM_LOW_THRESHOLD_MB = 800     # If free RAM < 800MB → pause and wait
RAM_CRITICAL_MB = 400          # If free RAM < 400MB → abort current file
WHISPER_TINY_MB = 500          # ~500MB for tiny model
WHISPER_BASE_MB = 800
WHISPER_SMALL_MB = 1500
WHISPER_MEDIUM_MB = 3500


def get_ram_status() -> dict:
    """Get current RAM status."""
    mem = psutil.virtual_memory()
    return {
        "total_mb": round(mem.total / 1024 / 1024),
        "available_mb": round(mem.available / 1024 / 1024),
        "used_mb": round(mem.used / 1024 / 1024),
        "percent": mem.percent,
        "free_mb": round((mem.total - mem.used) / 1024 / 1024),
    }


def estimate_whisper_ram(model_size: str) -> int:
    """Estimate RAM needed for whisper model in MB."""
    lookup = {
        "tiny": WHISPER_TINY_MB,
        "base": WHISPER_BASE_MB,
        "small": WHISPER_SMALL_MB,
        "medium": WHISPER_MEDIUM_MB,
        "large-v2": 7000,
        "large-v3": 7000,
    }
    return lookup.get(model_size, WHISPER_SMALL_MB)


def can_load_whisper(model_size: str) -> tuple[bool, str]:
    """Check if there's enough RAM to load whisper model."""
    status = get_ram_status()
    needed = estimate_whisper_ram(model_size)
    # Reserve: max(500MB, 10% of total)
    reserve = max(RAM_RESERVE_MB, status["total_mb"] // 10)
    available_for_use = status["available_mb"] - reserve

    if available_for_use >= needed:
        return True, f"OK ({status['available_mb']}MB free, need ~{needed}MB)"
    else:
        # Try GC and recheck
        gc.collect()
        status2 = get_ram_status()
        available2 = status2["available_mb"] - reserve
        if available2 >= needed:
            return True, f"OK after GC ({status2['available_mb']}MB free, need ~{needed}MB)"
        return False, f"NOT ENOUGH ({status2['available_mb']}MB free, need ~{needed}MB + {reserve}MB reserve)"


def wait_for_ram(min_free_mb: int = RAM_LOW_THRESHOLD_MB, timeout_sec: int = 60):
    """Wait until enough RAM is available. Returns True if OK, False if timeout."""
    start = time.time()
    while True:
        status = get_ram_status()
        if status["available_mb"] >= min_free_mb:
            return True
        if time.time() - start > timeout_sec:
            return False
        gc.collect()
        time.sleep(2)


def format_ram_status() -> str:
    """Human-readable RAM status."""
    s = get_ram_status()
    return f"RAM: {s['available_mb']}MB free / {s['total_mb']}MB total ({s['percent']:.0f}% used)"


# --- Progress tracking ---

@dataclass
class ExtractionProgress:
    """Track extraction progress for resume capability."""
    course_name: str
    course_path: str
    total_files: int = 0
    completed_files: list[str] = field(default_factory=list)  # file paths
    failed_files: list[str] = field(default_factory=list)
    skipped_files: list[str] = field(default_factory=list)
    results: dict = field(default_factory=dict)  # path -> ExtractedContent as dict
    started_at: str = ""
    last_updated: str = ""

    def is_completed(self, file_path: str) -> bool:
        return file_path in self.completed_files

    def is_failed(self, file_path: str) -> bool:
        return file_path in self.failed_files

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(self)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: Path) -> Optional["ExtractionProgress"]:
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(**data)


# --- Batch extractor ---

class BatchExtractor:
    """Memory-aware batch extraction for low-RAM machines."""

    def __init__(
        self,
        manifest: CourseManifest,
        output_dir: Path = None,
        whisper_model: str = "tiny",
        ram_threshold_mb: int = RAM_LOW_THRESHOLD_MB,
        on_progress: Optional[Callable] = None,  # callback(event, data)
    ):
        self.manifest = manifest
        self.course_dir = Path(manifest.course_path)
        # Output = _distilled/ inside course folder
        self.output_dir = output_dir or (self.course_dir / "_distilled")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.whisper_model = whisper_model
        self.ram_threshold_mb = ram_threshold_mb
        self.on_progress = on_progress or self._default_progress

        self.progress_path = self.output_dir / "extraction_progress.json"
        self.extracted_dir = self.output_dir / "extracted"
        self.extracted_dir.mkdir(parents=True, exist_ok=True)

        self._whisper: Optional[WhisperEngine] = None
        self._extractor: Optional[ContentExtractor] = None

    def _default_progress(self, event: str, data: dict):
        """Default progress handler — just print."""
        if event == "file_done":
            print(f"  ✅ [{data['index']}/{data['total']}] {data['name']} — {data['chars']} chars ({data['method']})")
        elif event == "file_skip":
            print(f"  ⏭️ [{data['index']}/{data['total']}] {data['name']} — {data['reason']}")
        elif event == "file_fail":
            print(f"  ❌ [{data['index']}/{data['total']}] {data['name']} — {data['error']}")
        elif event == "ram_wait":
            print(f"  ⏳ Waiting for RAM... {format_ram_status()}")
        elif event == "whisper_load":
            print(f"  🎙️ Loading whisper ({self.whisper_model})... {format_ram_status()}")
        elif event == "whisper_unload":
            print(f"  🗑️ Whisper unloaded. {format_ram_status()}")
        elif event == "batch_done":
            print(f"\n  ✅ Batch complete: {data['done']} done, {data['failed']} failed, {data['skipped']} skipped")
            print(f"  {format_ram_status()}")

    def _get_whisper(self) -> WhisperEngine:
        """Lazy-load whisper, check RAM first."""
        if self._whisper is not None:
            return self._whisper

        # Check if we can load
        can_load, msg = can_load_whisper(self.whisper_model)
        if not can_load:
            self.on_progress("ram_wait", {"reason": msg})
            gc.collect()
            if not wait_for_ram(self.ram_threshold_mb):
                raise MemoryError(f"Cannot load whisper model: {msg}")

        self.on_progress("whisper_load", {})
        self._whisper = WhisperEngine(
            model_size=self.whisper_model,
            device="cpu",
            compute_type="int8",
        )
        return self._whisper

    def _unload_whisper(self):
        """Unload whisper to free RAM."""
        if self._whisper is not None:
            self._whisper.unload()
            self._whisper = None
            gc.collect()
            self.on_progress("whisper_unload", {})

    def _get_extractor(self) -> ContentExtractor:
        """Get extractor, loading whisper only if needed."""
        if self._extractor is None:
            self._extractor = ContentExtractor(whisper_engine=None)
        return self._extractor

    def _save_nonmedia_result(self, result: ExtractedContent, entry: FileEntry):
        """Save non-media extraction result to _distilled/extracted/ folder."""
        # Mirror the course folder structure
        rel_path = Path(entry.path)
        out_path = self.extracted_dir / rel_path.with_suffix(".md")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        # Build markdown content with metadata
        lines = [
            "---",
            f'source: "{entry.path}"',
            f'type: "{entry.file_type}"',
            f'method: "{result.extraction_method}"',
            "---",
            "",
            result.content,
        ]
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return str(out_path)

    def _extract_single(self, entry: FileEntry, index: int, total: int) -> ExtractedContent:
        """Extract content from a single file."""
        file_path = self.course_dir / entry.path
        file_key = str(file_path)

        # Skip if already completed (resume)
        if self.progress and self.progress.is_completed(file_key):
            cached = self.progress.results.get(file_key)
            if cached:
                self.on_progress("file_skip", {
                    "index": index, "total": total,
                    "name": entry.name, "reason": "already extracted (resume)"
                })
                return ExtractedContent(**cached)

        # Skip if .srt + .txt already exist AND no partial progress file
        if entry.file_type in ("video", "audio"):
            existing_srt = file_path.with_suffix(".srt")
            existing_txt = file_path.with_suffix(".txt")
            progress_file = file_path.with_suffix(".progress.json")
            if existing_srt.exists() and existing_txt.exists() and not progress_file.exists():
                # Read existing txt as content
                content = existing_txt.read_text(encoding="utf-8", errors="replace")
                if content.strip():
                    self.on_progress("file_skip", {
                        "index": index, "total": total,
                        "name": entry.name, "reason": "srt+txt already exist"
                    })
                    return ExtractedContent(
                        source_path=str(file_path),
                        source_type=entry.file_type,
                        file_name=entry.name,
                        content=content,
                        extraction_method="existing-srt-txt",
                        metadata={"srt_path": str(existing_srt), "txt_path": str(existing_txt)},
                    )
            # Has partial progress → will resume in transcribe_to_files

        # Check RAM before operation
        status = get_ram_status()
        if status["available_mb"] < self.ram_threshold_mb:
            self.on_progress("ram_wait", {"available_mb": status["available_mb"]})
            gc.collect()
            wait_for_ram(self.ram_threshold_mb)

        # Media files → whisper: transcribe → save .srt + .txt next to video → unload
        if entry.file_type in ("video", "audio") and not entry.has_subtitle:
            whisper = self._get_whisper()
            try:
                transcribe_result = whisper.transcribe_to_files(file_path)
                result = ExtractedContent(
                    source_path=str(file_path),
                    source_type=entry.file_type,
                    file_name=entry.name,
                    content=transcribe_result["result"]["full_text"],
                    extraction_method="whisper",
                    metadata={
                        "srt_path": transcribe_result["srt_path"],
                        "txt_path": transcribe_result["txt_path"],
                        "language": transcribe_result["result"]["language"],
                        "duration": transcribe_result["result"]["duration"],
                        "segments_count": len(transcribe_result["result"]["segments"]),
                    },
                )
            finally:
                self._unload_whisper()
                gc.collect()
            return result

        # Has subtitle → read subtitle + save txt next to video
        if entry.has_subtitle and entry.subtitle_path:
            sub_path = self.course_dir / entry.subtitle_path
            extractor = self._get_extractor()
            result = extractor.extract(file_path, entry.file_type, subtitle_path=sub_path)
            # Also save .txt next to video for consistency
            if result.content.strip():
                txt_path = file_path.with_suffix(".txt")
                txt_path.write_text(result.content, encoding="utf-8")
                result.metadata["txt_path"] = str(txt_path)
            return result

        # Non-media files → low memory, process directly, save to _distilled/extracted/
        extractor = self._get_extractor()
        result = extractor.extract(file_path, entry.file_type)
        if not result.error and result.content.strip():
            saved_path = self._save_nonmedia_result(result, entry)
            result.metadata["saved_to"] = saved_path
        return result

    def run(self, resume: bool = True) -> list[ExtractedContent]:
        """Run batch extraction with memory monitoring.

        Args:
            resume: If True, skip already-completed files from progress file.

        Returns:
            List of ExtractedContent for all files.
        """
        # Load or create progress
        if resume:
            self.progress = ExtractionProgress.load(self.progress_path)
        if not self.progress:
            self.progress = ExtractionProgress(
                course_name=self.manifest.course_name,
                course_path=self.manifest.course_path,
                total_files=len(self.manifest.files),
                started_at=time.strftime("%Y-%m-%d %H:%M:%S"),
            )

        all_entries = self.manifest.files
        total = len(all_entries)
        results = []
        done_count = 0
        fail_count = 0
        skip_count = 0

        print(f"\n{'='*50}")
        print(f"📤 Batch Extraction")
        print(f"{'='*50}")
        print(f"  Files: {total}")
        print(f"  Whisper model: {self.whisper_model}")
        print(f"  RAM threshold: {self.ram_threshold_mb}MB")
        print(f"  {format_ram_status()}")
        if resume and self.progress.completed_files:
            print(f"  Resuming: {len(self.progress.completed_files)} already done")
        print(f"{'='*50}\n")

        for i, entry in enumerate(all_entries, 1):
            file_key = str(self.course_dir / entry.path)

            try:
                result = self._extract_single(entry, i, total)

                if result.error:
                    self.on_progress("file_fail", {
                        "index": i, "total": total,
                        "name": entry.name, "error": result.error
                    })
                    self.progress.failed_files.append(file_key)
                    fail_count += 1
                else:
                    self.on_progress("file_done", {
                        "index": i, "total": total,
                        "name": entry.name,
                        "chars": len(result.content),
                        "method": result.extraction_method,
                    })
                    if file_key not in self.progress.completed_files:
                        self.progress.completed_files.append(file_key)
                    done_count += 1

                # Save result
                self.progress.results[file_key] = {
                    "source_path": result.source_path,
                    "source_type": result.source_type,
                    "file_name": result.file_name,
                    "content": result.content,
                    "metadata": result.metadata,
                    "extraction_method": result.extraction_method,
                    "error": result.error,
                }
                results.append(result)

                # Save progress after each file (crash-safe)
                self.progress.last_updated = time.strftime("%Y-%m-%d %H:%M:%S")
                self.progress.save(self.progress_path)

            except MemoryError as e:
                self.on_progress("file_fail", {
                    "index": i, "total": total,
                    "name": entry.name, "error": f"OOM: {e}"
                })
                self.progress.failed_files.append(file_key)
                fail_count += 1
                # Save progress and continue
                self.progress.save(self.progress_path)
                gc.collect()

            except Exception as e:
                self.on_progress("file_fail", {
                    "index": i, "total": total,
                    "name": entry.name, "error": str(e)
                })
                self.progress.failed_files.append(file_key)
                fail_count += 1
                self.progress.save(self.progress_path)

        # Final cleanup
        self._unload_whisper()
        gc.collect()

        self.on_progress("batch_done", {
            "done": done_count,
            "failed": fail_count,
            "skipped": skip_count,
        })

        return results

    def get_failed_entries(self) -> list[FileEntry]:
        """Get entries that failed extraction (for retry)."""
        if not self.progress:
            return []
        failed_keys = set(self.progress.failed_files)
        return [
            entry for entry in self.manifest.files
            if str(self.course_dir / entry.path) in failed_keys
        ]
