"""Run PROCESS for Matt Gray course bypassing click CLI encoding issues."""
import sys
import os
import time
import json
import gc
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).parent))

from course_distiller.scanner import scan_course, print_manifest_summary
from course_distiller.batch_extractor import BatchExtractor, format_ram_status
from course_distiller.normalizer import normalize, save_normalized_lessons
from config import WHISPER_MODEL

# Find the correct path
base = Path(r'D:\KNOWLEDGE\Courses\MMO\Course 1')
for d in base.iterdir():
    if 'Matt Gray' in d.name and 'Content Empire' in d.name:
        for sub in d.iterdir():
            if sub.is_dir():
                course_path = sub
                break
        break

print(f"Processing: {course_path}")

start_time = time.time()
course_dir = course_path.resolve()
output_dir = course_dir / "_distilled"
output_dir.mkdir(parents=True, exist_ok=True)

print(f"\n{'='*60}")
print(f"PROCESS: {course_dir.name}")
print(f"{'='*60}")
print(f"Output: {output_dir}")
print(f"{'='*60}\n")

# --- Stage 1: Scan ---
print("[1/3] SCAN")
manifest = scan_course(course_dir)
print_manifest_summary(manifest)

# Save folder structure
with open(output_dir / "folder_structure.json", "w", encoding="utf-8") as f:
    json.dump(manifest.to_dict(), f, ensure_ascii=False, indent=2)
print(f"  Saved: folder_structure.json\n")

# --- Stage 2: Extract ---
print(f"[2/3] EXTRACT  {format_ram_status()}")
batch = BatchExtractor(
    manifest=manifest,
    output_dir=output_dir,
    whisper_model=WHISPER_MODEL,
    ram_threshold_mb=800,
)
extracted = batch.run(resume=True)
gc.collect()

# --- Stage 3: Normalize ---
print(f"\n[3/3] NORMALIZE")
course = normalize(manifest, extracted)
lessons_dir = save_normalized_lessons(course, output_dir)
print(f"  {len(course.lessons)} lessons + {len(course.supplementary)} supplementary")
print(f"  Saved to: {lessons_dir}")

# --- Done ---
elapsed = time.time() - start_time
print(f"\n{'='*60}")
print(f"DONE in {elapsed:.0f}s ({elapsed/60:.1f} min)")
print(f"Output: {output_dir}")
print(f"{'='*60}\n")
