"""Stage 3: Normalize extracted content into structured lesson files."""

import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from course_distiller.scanner import CourseManifest, FileEntry
from course_distiller.extractor import ExtractedContent


@dataclass
class NormalizedLesson:
    """A normalized lesson ready for AI analysis."""
    lesson_id: str               # e.g., "01-introduction"
    lesson_number: Optional[int]
    title: str
    source_type: str             # video | audio | document | image | code | notebook
    source_file: str
    content: str
    metadata: dict = field(default_factory=dict)
    duration_seconds: Optional[float] = None
    language: Optional[str] = None
    related_files: list[str] = field(default_factory=list)  # Other files in same lesson
    chapter: Optional[str] = None        # Parent folder name
    chapter_number: Optional[int] = None
    folder_context: Optional[str] = None


@dataclass
class CourseLessons:
    """All normalized lessons for a course."""
    course_name: str
    course_path: str
    lessons: list[NormalizedLesson] = field(default_factory=list)
    supplementary: list[NormalizedLesson] = field(default_factory=list)  # docs, code, images
    all_content: str = ""  # Combined text for synthesis


def _make_lesson_id(entry: FileEntry) -> str:
    """Generate a clean lesson ID from file entry."""
    num = entry.lesson_number
    title = entry.lesson_title.lower()
    # Clean title for ID
    title = title.replace(" ", "-")
    title = "".join(c for c in title if c.isalnum() or c == "-")
    title = title[:50]  # Limit length

    if num is not None:
        return f"{num:02d}-{title}"
    return title or "unknown"


def normalize(
    manifest: CourseManifest,
    extracted: list[ExtractedContent],
) -> CourseLessons:
    """Normalize extracted content into structured lessons."""
    course = CourseLessons(
        course_name=manifest.course_name,
        course_path=manifest.course_path,
    )

    # Build lookup: file path -> extracted content
    content_map = {ec.source_path: ec for ec in extracted}

    # Process lessons (video/audio) in order
    for entry in manifest.lessons:
        ec = content_map.get(str(Path(manifest.course_path) / entry.path))
        if not ec or not ec.content.strip():
            continue

        lesson = NormalizedLesson(
            lesson_id=_make_lesson_id(entry),
            lesson_number=entry.lesson_number,
            title=entry.lesson_title,
            source_type=entry.file_type,
            source_file=entry.path,
            content=ec.content,
            metadata=ec.metadata,
            duration_seconds=ec.metadata.get("duration"),
            language=ec.metadata.get("language"),
            chapter=entry.chapter,
            chapter_number=entry.chapter_number,
            folder_context=entry.folder_context,
        )
        course.lessons.append(lesson)

    # Process supplementary materials (documents, code, images, notebooks)
    supplementary_files = manifest.documents + manifest.images + manifest.code_files + manifest.notebooks
    for entry in supplementary_files:
        ec = content_map.get(str(Path(manifest.course_path) / entry.path))
        if not ec or not ec.content.strip():
            continue

        supp = NormalizedLesson(
            lesson_id=_make_lesson_id(entry),
            lesson_number=entry.lesson_number,
            title=entry.lesson_title,
            source_type=entry.file_type,
            source_file=entry.path,
            content=ec.content,
            metadata=ec.metadata,
            chapter=entry.chapter,
            chapter_number=entry.chapter_number,
            folder_context=entry.folder_context,
        )
        course.supplementary.append(supp)

    # Build combined text for cross-reference
    all_parts = []
    for lesson in course.lessons:
        all_parts.append(f"=== {lesson.title} ===\n{lesson.content}")
    for supp in course.supplementary:
        all_parts.append(f"=== [Supplementary] {supp.title} ===\n{supp.content}")
    course.all_content = "\n\n".join(all_parts)

    return course


def save_normalized_lessons(course: CourseLessons, output_dir: Path):
    """Save normalized lessons as markdown files with frontmatter."""
    lessons_dir = output_dir / "normalized" / "lessons"
    lessons_dir.mkdir(parents=True, exist_ok=True)

    # Save folder structure if available
    # (manifest carries folder_tree — caller should pass it or save separately)

    # Save each lesson
    for lesson in course.lessons:
        _save_lesson_file(lesson, lessons_dir)

    # Save supplementary
    supp_dir = output_dir / "normalized" / "supplementary"
    supp_dir.mkdir(parents=True, exist_ok=True)
    for supp in course.supplementary:
        _save_lesson_file(supp, supp_dir)

    # Save manifest
    manifest_path = output_dir / "normalized" / "course.json"
    manifest_data = {
        "course_name": course.course_name,
        "course_path": course.course_path,
        "lessons_count": len(course.lessons),
        "supplementary_count": len(course.supplementary),
        "lessons": [
            {
                "id": l.lesson_id,
                "number": l.lesson_number,
                "title": l.title,
                "source_type": l.source_type,
                "source_file": l.source_file,
                "duration": l.duration_seconds,
                "language": l.language,
                "chapter": l.chapter,
                "chapter_number": l.chapter_number,
                "folder_context": l.folder_context,
            }
            for l in course.lessons
        ],
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, ensure_ascii=False, indent=2)

    return lessons_dir


def _save_lesson_file(lesson: NormalizedLesson, output_dir: Path):
    """Save a single normalized lesson as markdown."""
    filename = f"{lesson.lesson_id}.md"
    filepath = output_dir / filename

    # Frontmatter
    lines = [
        "---",
        f'id: "{lesson.lesson_id}"',
        f'title: "{lesson.title}"',
        f'lesson_number: {lesson.lesson_number or "null"}',
        f'source_type: "{lesson.source_type}"',
        f'source_file: "{lesson.source_file}"',
        f'duration: {lesson.duration_seconds or "null"}',
        f'language: "{lesson.language or "unknown"}"',
        f'chapter: "{lesson.chapter or ""}"',
        f'chapter_number: {lesson.chapter_number or "null"}',
        f'folder_context: "{lesson.folder_context or ""}"',
        "---",
        "",
        f"# {lesson.title}",
        "",
        f"> Source: `{lesson.source_file}`",
        "",
        lesson.content,
    ]

    filepath.write_text("\n".join(lines), encoding="utf-8")
