"""Course Distiller CLI — Main entry point.

Two main commands:
  python cli.py process ./course   — Stage 1+2+3: Scan + Extract + Normalize (no AI)
  python cli.py analyze ./course   — Stage 4+5+6: Analyze + Synthesize + Render (needs LLM)
"""

import sys
import os
import time
import json
import gc
import click
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from course_distiller.scanner import scan_course, print_manifest_summary
from course_distiller.batch_extractor import BatchExtractor, format_ram_status
from course_distiller.normalizer import normalize, save_normalized_lessons, CourseLessons, NormalizedLesson
from course_distiller.analyzer import analyze_all_lessons, save_notes
from course_distiller.synthesizer import synthesize_course, save_synthesis
from course_distiller.renderer import render_markdown, render_html
from course_distiller.llm_provider import get_provider
from config import WHISPER_MODEL


@click.group()
def cli():
    """Course Distiller — Tinh chat khoa hoc da phuong thuc"""
    pass


# ============================================================
# FLOW 1: process — Scan + Extract + Normalize (no AI)
# ============================================================

@cli.command()
@click.argument("course_path", type=click.Path(exists=True))
@click.option("--whisper-model", default=WHISPER_MODEL, help="Whisper model size")
def process(course_path, whisper_model):
    """Stage 1+2+3: Scan, Extract, Normalize. No AI needed."""
    start_time = time.time()
    course_dir = Path(course_path).resolve()
    output_dir = course_dir / "_distilled"
    output_dir.mkdir(parents=True, exist_ok=True)

    click.echo(f"\n{'='*60}")
    click.echo(f"PROCESS: {course_dir.name}")
    click.echo(f"{'='*60}")
    click.echo(f"Output: {output_dir}")
    click.echo(f"{'='*60}\n")

    # --- Stage 1: Scan ---
    click.echo("[1/3] SCAN")
    manifest = scan_course(course_dir)
    print_manifest_summary(manifest)

    # Save folder structure
    with open(output_dir / "folder_structure.json", "w", encoding="utf-8") as f:
        json.dump(manifest.to_dict(), f, ensure_ascii=False, indent=2)
    click.echo(f"  Saved: folder_structure.json\n")

    # --- Stage 2: Extract ---
    click.echo(f"[2/3] EXTRACT  {format_ram_status()}")
    batch = BatchExtractor(
        manifest=manifest,
        output_dir=output_dir,
        whisper_model=whisper_model,
        ram_threshold_mb=800,
    )
    extracted = batch.run(resume=True)
    gc.collect()

    # --- Stage 3: Normalize ---
    click.echo(f"\n[3/3] NORMALIZE")
    course = normalize(manifest, extracted)
    lessons_dir = save_normalized_lessons(course, output_dir)
    click.echo(f"  {len(course.lessons)} lessons + {len(course.supplementary)} supplementary")
    click.echo(f"  Saved to: {lessons_dir}")

    # --- Done ---
    elapsed = time.time() - start_time
    click.echo(f"\n{'='*60}")
    click.echo(f"DONE in {elapsed:.0f}s ({elapsed/60:.1f} min)")
    click.echo(f"Output: {output_dir}")
    click.echo(f"\nNext: python cli.py analyze \"{course_path}\"")
    click.echo(f"{'='*60}\n")


# ============================================================
# FLOW 2: analyze — Analyze + Synthesize + Render (needs LLM)
# ============================================================

@cli.command()
@click.argument("course_path", type=click.Path(exists=True))
@click.option("--llm", default="ollama", help="LLM provider: ollama | openai")
@click.option("--llm-model", default=None, help="LLM model name")
@click.option("--llm-url", default=None, help="LLM API base URL")
@click.option("--llm-key", default="", help="LLM API key")
def analyze(course_path, llm, llm_model, llm_url, llm_key):
    """Stage 4+5+6: AI analysis, synthesis, render. Needs LLM."""
    start_time = time.time()
    course_dir = Path(course_path).resolve()
    output_dir = course_dir / "_distilled"

    # Check normalized data exists
    normalized_dir = output_dir / "normalized"
    course_json = normalized_dir / "course.json"
    if not course_json.exists():
        click.echo(f"ERROR: Normalized data not found. Run 'process' first:")
        click.echo(f"  python cli.py process \"{course_path}\"")
        return

    click.echo(f"\n{'='*60}")
    click.echo(f"ANALYZE: {course_dir.name}")
    click.echo(f"{'='*60}\n")

    # --- Load normalized data ---
    click.echo("[0/3] Loading normalized data...")
    with open(course_json, "r", encoding="utf-8") as f:
        course_data = json.load(f)

    course = CourseLessons(
        course_name=course_data["course_name"],
        course_path=course_data["course_path"],
    )

    # Load lesson files
    lessons_dir = normalized_dir / "lessons"
    for lesson_info in course_data["lessons"]:
        lesson_file = lessons_dir / f"{lesson_info['id']}.md"
        if lesson_file.exists():
            raw = lesson_file.read_text(encoding="utf-8")
            # Strip frontmatter
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                content = parts[2].strip() if len(parts) > 2 else raw
            else:
                content = raw
            lesson = NormalizedLesson(
                lesson_id=lesson_info["id"],
                lesson_number=lesson_info["number"],
                title=lesson_info["title"],
                source_type=lesson_info["source_type"],
                source_file=lesson_info["source_file"],
                content=content,
                duration_seconds=lesson_info.get("duration"),
                language=lesson_info.get("language"),
                chapter=lesson_info.get("chapter"),
                chapter_number=lesson_info.get("chapter_number"),
                folder_context=lesson_info.get("folder_context"),
            )
            course.lessons.append(lesson)

    # Load supplementary files
    supp_dir = normalized_dir / "supplementary"
    if supp_dir.exists():
        for supp_file in sorted(supp_dir.glob("*.md")):
            raw = supp_file.read_text(encoding="utf-8")
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                content = parts[2].strip() if len(parts) > 2 else raw
            else:
                content = raw
            supp = NormalizedLesson(
                lesson_id=supp_file.stem,
                lesson_number=None,
                title=supp_file.stem.replace("-", " ").title(),
                source_type="document",
                source_file=supp_file.name,
                content=content,
            )
            course.supplementary.append(supp)

    click.echo(f"  Loaded: {len(course.lessons)} lessons, {len(course.supplementary)} supplementary\n")

    # --- Init LLM ---
    click.echo(f"[1/4] Connecting to LLM ({llm})...")
    llm_kwargs = {}
    if llm_model:
        llm_kwargs["model"] = llm_model
    if llm_url:
        llm_kwargs["base_url"] = llm_url
    if llm_key:
        llm_kwargs["api_key"] = llm_key

    try:
        llm_provider = get_provider(llm, **llm_kwargs)
    except Exception as e:
        click.echo(f"ERROR: {e}")
        click.echo(f"Make sure Ollama is running: ollama serve")
        return

    # Load folder structure for context
    folder_summary = ""
    folder_struct = output_dir / "folder_structure.json"
    if folder_struct.exists():
        with open(folder_struct, "r", encoding="utf-8") as f:
            fs = json.load(f)
        # Build simple summary
        if "structure" in fs:
            s = fs["structure"]
            folder_summary = f"Structure: {'chapter-based' if s.get('has_chapters') else 'flat'}"
            if s.get("has_chapters"):
                folder_summary += f", pattern: {s.get('chapter_pattern', '')}"

    # --- Stage 4: Analyze ---
    click.echo(f"[2/4] ANALYZING {len(course.lessons)} lessons...")
    notes = analyze_all_lessons(course, llm_provider, folder_structure_summary=folder_summary)
    notes_dir = save_notes(notes, output_dir)
    click.echo(f"  Saved: {len(notes)} lesson notes\n")

    # --- Stage 5: Synthesize ---
    click.echo(f"[3/4] SYNTHESIZING course-level docs...")
    synthesis = synthesize_course(course, notes, llm_provider)
    save_synthesis(synthesis, output_dir)
    click.echo(f"  Saved: {len(synthesis)} synthesis docs\n")

    # --- Stage 6: Render ---
    click.echo(f"[4/4] RENDERING HTML...")
    render_markdown(notes_dir, output_dir)
    render_html(output_dir)
    click.echo(f"  Saved: html/\n")

    # --- Done ---
    elapsed = time.time() - start_time
    click.echo(f"{'='*60}")
    click.echo(f"DONE in {elapsed:.0f}s ({elapsed/60:.1f} min)")
    click.echo(f"Output: {output_dir}")
    click.echo(f"{'='*60}\n")


# ============================================================
# Utility commands
# ============================================================

@cli.command()
@click.argument("course_path", type=click.Path(exists=True))
def scan(course_path):
    """Scan a course folder and show structure."""
    manifest = scan_course(course_path)
    print_manifest_summary(manifest)


@cli.command()
@click.argument("course_path", type=click.Path(exists=True))
def status(course_path):
    """Show extraction/analysis status for a course."""
    course_dir = Path(course_path).resolve()
    output_dir = course_dir / "_distilled"

    click.echo(f"\nCourse: {course_dir.name}")
    click.echo(f"Output: {output_dir}\n")

    if not output_dir.exists():
        click.echo("  Not processed yet. Run: python cli.py process <path>")
        return

    # Check Stage 1-3
    folder_struct = output_dir / "folder_structure.json"
    normalized = output_dir / "normalized" / "course.json"
    progress = output_dir / "extraction_progress.json"

    click.echo("Stage 1-3 (Process):")
    click.echo(f"  folder_structure.json: {'OK' if folder_struct.exists() else 'MISSING'}")
    click.echo(f"  extraction_progress:   {'OK' if progress.exists() else 'MISSING'}")
    click.echo(f"  normalized/course.json: {'OK' if normalized.exists() else 'MISSING'}")

    if normalized.exists():
        with open(normalized) as f:
            data = json.load(f)
        click.echo(f"  lessons: {data.get('lessons_count', 0)}")
        click.echo(f"  supplementary: {data.get('supplementary_count', 0)}")

    # Check video files
    click.echo("\nVideos:")
    for f in sorted(course_dir.glob("*.mp4")):
        srt = f.with_suffix(".srt")
        txt = f.with_suffix(".txt")
        prog = f.with_suffix(".progress.json")
        status = "DONE" if srt.exists() and txt.exists() and not prog.exists() else \
                 "PARTIAL" if prog.exists() else \
                 "NOT STARTED"
        size_mb = f.stat().st_size / 1024 / 1024
        click.echo(f"  {f.name} ({size_mb:.0f}MB): {status}")

    # Check Stage 4-6
    notes_dir = output_dir / "notes"
    html_dir = output_dir / "html"

    click.echo("\nStage 4-6 (Analyze):")
    click.echo(f"  notes/:          {'OK' if notes_dir.exists() else 'NOT RUN'}")
    click.echo(f"  html/:           {'OK' if html_dir.exists() else 'NOT RUN'}")

    if notes_dir.exists():
        lesson_notes = list((notes_dir / "lessons").glob("*.md")) if (notes_dir / "lessons").exists() else []
        synthesis_notes = list(notes_dir.glob("00-*.md"))
        click.echo(f"  lesson notes:    {len(lesson_notes)}")
        click.echo(f"  synthesis docs:  {len(synthesis_notes)}")


if __name__ == "__main__":
    cli()
