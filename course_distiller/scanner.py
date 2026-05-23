"""Stage 1: Scan & classify files in a course folder."""

import json
import re
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

from config import (
    VIDEO_EXTENSIONS, AUDIO_EXTENSIONS, DOCUMENT_EXTENSIONS,
    IMAGE_EXTENSIONS, CODE_EXTENSIONS, NOTEBOOK_EXTENSIONS,
    SUBTITLE_EXTENSIONS,
)

# --- Folder structure detection ---
CHAPTER_PATTERNS = [
    (r'^\d+([\s_\-\.].*)?$', "numbered"),               # 01-xxx, 01_xxx
    (r'[Mm]odule[\s_\-\.]*\d+', "module"),
    (r'[Cc]hapter[\s_\-\.]*\d+', "chapter"),
    (r'[Pp]art[\s_\-\.]*\d+', "part"),
    (r'[Ss]ection[\s_\-\.]*\d+', "section"),
    (r'[Bb]uổi[\s_\-\.]*\d+', "buoi"),
    (r'[Cc]hương[\s_\-\.]*\d+', "chuong"),
]
EXERCISE_NAMES = {"exercise", "exercises", "practice", "lab", "labs", "bai-tap", "baitap"}
RESOURCE_NAMES = {"resource", "resources", "assets", "templates", "tai-lieu", "tailieu"}
CODE_FOLDER_NAMES = {"code", "src", "solution", "solutions", "source"}
DOC_FOLDER_NAMES = {"slides", "docs", "pdf", "documents"}


@dataclass
class FileEntry:
    path: str
    name: str
    extension: str
    size_bytes: int
    file_type: str          # video | audio | document | image | code | notebook | subtitle | unknown
    lesson_number: Optional[int] = None
    lesson_title: Optional[str] = None
    has_subtitle: bool = False   # True if a matching .srt/.vtt exists
    subtitle_path: Optional[str] = None
    chapter: Optional[str] = None        # Parent folder name (e.g., "01-Gioi-thieu")
    chapter_number: Optional[int] = None # Extracted chapter number
    folder_context: Optional[str] = None # Full relative folder path for context


@dataclass
class FolderNode:
    """A node in the folder tree."""
    name: str
    path: str                     # Relative path from course root
    node_type: str = "directory"  # directory | file
    detected_as: str = ""         # chapter | exercise | resource | code | document | unknown
    detected_number: Optional[int] = None
    file_type: str = ""           # For files: video | audio | document | ...
    children: list = field(default_factory=list)  # list[FolderNode]

    def to_dict(self):
        d = {
            "name": self.name,
            "path": self.path,
            "type": self.node_type,
        }
        if self.detected_as:
            d["detected_as"] = self.detected_as
        if self.detected_number is not None:
            d["detected_number"] = self.detected_number
        if self.file_type:
            d["file_type"] = self.file_type
        if self.children:
            d["children"] = [c.to_dict() for c in self.children]
        return d


@dataclass
class StructureInfo:
    """Detected course structure."""
    has_chapters: bool = False
    chapter_pattern: str = ""      # numbered | module | chapter | ...
    has_exercises: bool = False
    has_resources: bool = False
    max_depth: int = 0
    total_files: int = 0
    total_dirs: int = 0

    def to_dict(self):
        return asdict(self)


@dataclass
class CourseManifest:
    course_name: str
    course_path: str
    files: list[FileEntry] = field(default_factory=list)
    lessons: list[FileEntry] = field(default_factory=list)  # ordered video/audio files
    documents: list[FileEntry] = field(default_factory=list)
    images: list[FileEntry] = field(default_factory=list)
    code_files: list[FileEntry] = field(default_factory=list)
    notebooks: list[FileEntry] = field(default_factory=list)
    subtitles: list[FileEntry] = field(default_factory=list)
    other: list[FileEntry] = field(default_factory=list)
    folder_tree: Optional[FolderNode] = None
    structure: Optional[StructureInfo] = None

    def to_dict(self):
        d = {}
        d["course_name"] = self.course_name
        d["course_path"] = self.course_path
        # Convert FileEntry lists to dicts
        for key in ["files", "lessons", "documents", "images", "code_files",
                     "notebooks", "subtitles", "other"]:
            d[key] = [asdict(f) if isinstance(f, FileEntry) else f for f in getattr(self, key)]
        if self.folder_tree:
            d["folder_tree"] = self.folder_tree.to_dict()
        if self.structure:
            d["structure"] = self.structure.to_dict()
        return d

    def to_json(self, path: Path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    def get_folder_context_summary(self) -> str:
        """Return a human-readable summary of the course folder structure."""
        lines = [f"Course: {self.course_name}"]
        if self.structure:
            s = self.structure
            lines.append(f"Structure: {"chapter-based" if s.has_chapters else "flat"}")
            if s.has_chapters:
                lines.append(f"Chapter pattern: {s.chapter_pattern}")
            lines.append(f"Depth: {s.max_depth} levels")
        lines.append(f"Files: {len(self.files)} total, {len(self.lessons)} lessons")
        if self.folder_tree:
            lines.append("")
            lines.append("Folder tree:")
            _build_tree_lines(self.folder_tree, lines, indent=0)
        return "\n".join(lines)


def _classify_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext in DOCUMENT_EXTENSIONS:
        return "document"
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in CODE_EXTENSIONS:
        return "code"
    if ext in NOTEBOOK_EXTENSIONS:
        return "notebook"
    if ext in SUBTITLE_EXTENSIONS:
        return "subtitle"
    return "unknown"


def _extract_lesson_number(name: str) -> Optional[int]:
    """Extract lesson number from filename. Handles patterns like:
    01-xxx, 01_xxx, 01 xxx, 01.xxx, Lesson 01, L01, Video 01, Day 1, etc.
    """
    # Strip extension first so r'(\d+)$' doesn't match .mp4/.mkv etc.
    stem = Path(name).stem
    patterns = [
        r'^(\d+)[\s_\-\.]',           # 01-xxx, 01_xxx, 01.xxx
        r'[Ll](?:esson)?\s*(\d+)',     # L01, Lesson 01, lesson 1
        r'[Vv](?:ideo)?\s*(\d+)',      # V01, Video 01
        r'[Cc](?:h(?:apter)?)?\s*(\d+)',  # C01, Ch01, Chapter 01
        r'[Pp](?:art)?\s*(\d+)',       # Part 01
        r'[Dd]ay[\s_\-]*(\d+)',       # Day 1, Day_1, Day-1
        r'(\d+)$',                     # ends with number
    ]
    # Also handle word numbers for Day pattern
    word_numbers = {
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
        'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
        'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5,
    }
    for pattern in patterns:
        m = re.search(pattern, stem)
        if m:
            return int(m.group(1))
    # Check word numbers (Day_Two, Day One)
    m = re.search(r'[Dd]ay[\s_\-]*([A-Za-z]+)', stem)
    if m:
        word = m.group(1).lower()
        if word in word_numbers:
            return word_numbers[word]
    return None


def _extract_lesson_title(name: str) -> str:
    """Clean filename into a readable title."""
    # Remove extension
    title = Path(name).stem
    # Remove leading numbers and separators
    title = re.sub(r'^[\d]+[\s_\-\.]+', '', title)
    # Replace underscores and hyphens with spaces
    title = re.sub(r'[_\-]+', ' ', title)
    # Collapse multiple spaces
    title = re.sub(r'\s+', ' ', title).strip()
    return title if title else Path(name).stem


def _find_matching_subtitle(file_path: Path, all_subtitle_files: list[Path]) -> Optional[Path]:
    """Find a subtitle file matching the given video/audio file."""
    stem = file_path.stem.lower()
    for sub in all_subtitle_files:
        if sub.stem.lower() == stem:
            # Skip partial .srt (has matching .progress.json = incomplete whisper)
            if sub.with_suffix(".progress.json").exists():
                continue
            return sub
    return None


def _detect_folder_type(name: str) -> tuple[str, Optional[int]]:
    """Detect what a folder represents. Returns (type, number)."""
    lower = name.lower().strip()

    # Check exercise/resource/code/doc folders
    if lower in EXERCISE_NAMES:
        return "exercise", None
    if lower in RESOURCE_NAMES:
        return "resource", None
    if lower in CODE_FOLDER_NAMES:
        return "code", None
    if lower in DOC_FOLDER_NAMES:
        return "document", None

    # Check chapter patterns
    for pattern, chapter_type in CHAPTER_PATTERNS:
        m = re.search(pattern, name)
        if m:
            # Extract number
            num_m = re.search(r'\d+', name)
            num = int(num_m.group()) if num_m else None
            return chapter_type, num

    return "unknown", None


def _build_tree_node(dir_path: Path, course_dir: Path, all_files_set: set[Path]) -> FolderNode:
    """Recursively build folder tree."""
    rel = dir_path.relative_to(course_dir)
    name = dir_path.name if str(rel) != "." else course_dir.name
    detected, num = _detect_folder_type(name)

    node = FolderNode(
        name=name,
        path=str(rel) if str(rel) != "." else ".",
        node_type="directory",
        detected_as=detected,
        detected_number=num,
    )

    children = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    for child in children:
        if child.is_dir():
            node.children.append(_build_tree_node(child, course_dir, all_files_set))
        elif child.is_file() and child in all_files_set:
            file_type = _classify_file(child)
            node.children.append(FolderNode(
                name=child.name,
                path=str(child.relative_to(course_dir)),
                node_type="file",
                file_type=file_type,
            ))

    return node


def _compute_structure(tree: FolderNode) -> StructureInfo:
    """Analyze folder tree to detect structure info."""
    info = StructureInfo()
    chapter_types = set()

    def walk(node: FolderNode, depth: int):
        info.max_depth = max(info.max_depth, depth)
        if node.node_type == "file":
            info.total_files += 1
            return
        info.total_dirs += 1
        if node.detected_as in ("numbered", "module", "chapter", "part", "section", "buoi", "chuong"):
            info.has_chapters = True
            chapter_types.add(node.detected_as)
        elif node.detected_as == "exercise":
            info.has_exercises = True
        elif node.detected_as == "resource":
            info.has_resources = True
        for child in node.children:
            walk(child, depth + 1)

    walk(tree, 0)
    if chapter_types:
        info.chapter_pattern = ", ".join(sorted(chapter_types))
    return info


def _get_chapter_for_file(file_path: Path, course_dir: Path) -> tuple[Optional[str], Optional[int], Optional[str]]:
    """Get the parent chapter folder for a file. Returns (chapter_name, chapter_number, folder_context)."""
    rel = file_path.relative_to(course_dir)
    parts = rel.parts

    # Walk up from file to find first chapter-like folder
    for i in range(len(parts) - 1, 0, -1):
        folder_name = parts[i - 1] if i > 0 else None
        if folder_name:
            detected, num = _detect_folder_type(folder_name)
            if detected in ("numbered", "module", "chapter", "part", "section", "buoi", "chuong"):
                folder_context = str(Path(*parts[:i]))
                return folder_name, num, folder_context

    # No chapter found — use immediate parent folder
    if len(parts) > 1:
        parent = parts[-2]
        folder_context = str(Path(*parts[:-1]))
        return parent, None, folder_context

    return None, None, None


def _build_tree_lines(node: FolderNode, lines: list, indent: int):
    """Build indented tree representation."""
    prefix = "  " * indent
    if node.node_type == "file":
        type_hint = f" [{node.file_type}]" if node.file_type else ""
        lines.append(f"{prefix}├── {node.name}{type_hint}")
    else:
        det_hint = f" ({node.detected_as}" + (f" #{node.detected_number}" if node.detected_number else "") + ")" if node.detected_as != "unknown" else ""
        lines.append(f"{prefix}├── {node.name}/{det_hint}")
        for child in node.children:
            _build_tree_lines(child, lines, indent + 1)


def scan_course(course_path: str | Path, recursive: bool = True) -> CourseManifest:
    """Scan a course folder and produce a manifest."""
    course_dir = Path(course_path).resolve()
    if not course_dir.is_dir():
        raise FileNotFoundError(f"Course folder not found: {course_dir}")

    course_name = course_dir.name
    manifest = CourseManifest(course_name=course_name, course_path=str(course_dir))

    # Collect all files
    pattern = "**/*" if recursive else "*"
    all_files = sorted([
        f for f in course_dir.glob(pattern)
        if f.is_file() and "_distilled" not in f.parts
    ])
    all_files_set = set(all_files)

    # Build folder tree
    manifest.folder_tree = _build_tree_node(course_dir, course_dir, all_files_set)
    manifest.structure = _compute_structure(manifest.folder_tree)

    # First pass: identify subtitle files, whisper-generated txt, and progress files
    subtitle_paths = set()
    whisper_txt_stems = set()  # .txt files generated next to video/audio
    progress_stems = set()     # .progress.json partial files
    for f in all_files:
        if _classify_file(f) == "subtitle":
            subtitle_paths.add(f)
        elif f.suffix.lower() == ".txt":
            # Check if a video/audio with same stem exists in same folder
            for vid_ext in VIDEO_EXTENSIONS | AUDIO_EXTENSIONS:
                if f.with_suffix(vid_ext).exists():
                    whisper_txt_stems.add(f)
                    break
        elif f.name.endswith(".progress.json"):
            # Whisper partial progress file — not a real document
            progress_stems.add(f)

    # Filter out partial .srt files (have matching .progress.json = incomplete)
    partial_srt_stems = set()
    for f in all_files:
        if _classify_file(f) == "subtitle":
            prog_file = f.with_suffix(".progress.json")
            if prog_file.exists():
                partial_srt_stems.add(f)

    # Second pass: classify everything
    for f in all_files:
        file_type = _classify_file(f)
        if file_type == "subtitle":
            continue  # Handled separately
        if f in whisper_txt_stems:
            continue  # Whisper-generated .txt, not a separate document
        if f in progress_stems:
            continue  # Whisper progress file, not a document

        # Detect chapter context
        chapter_name, chapter_num, folder_ctx = _get_chapter_for_file(f, course_dir)

        entry = FileEntry(
            path=str(f.relative_to(course_dir)),
            name=f.name,
            extension=f.suffix.lower(),
            size_bytes=f.stat().st_size,
            file_type=file_type,
            lesson_number=_extract_lesson_number(f.name),
            lesson_title=_extract_lesson_title(f.name),
            chapter=chapter_name,
            chapter_number=chapter_num,
            folder_context=folder_ctx,
        )

        # Check for matching subtitle
        if file_type in ("video", "audio"):
            sub = _find_matching_subtitle(f, list(subtitle_paths))
            if sub:
                entry.has_subtitle = True
                entry.subtitle_path = str(sub.relative_to(course_dir))

        manifest.files.append(entry)

        # Categorize
        if file_type in ("video", "audio"):
            manifest.lessons.append(entry)
        elif file_type == "document":
            manifest.documents.append(entry)
        elif file_type == "image":
            manifest.images.append(entry)
        elif file_type == "code":
            manifest.code_files.append(entry)
        elif file_type == "notebook":
            manifest.notebooks.append(entry)
        else:
            manifest.other.append(entry)

    # Sort lessons by: chapter number first, then lesson number, then name
    manifest.lessons.sort(key=lambda x: (
        x.chapter_number is None,
        x.chapter_number or 0,
        x.lesson_number is None,
        x.lesson_number or 0,
        x.name,
    ))

    # Add subtitle entries
    for sp in subtitle_paths:
        manifest.subtitles.append(FileEntry(
            path=str(sp.relative_to(course_dir)),
            name=sp.name,
            extension=sp.suffix.lower(),
            size_bytes=sp.stat().st_size,
            file_type="subtitle",
        ))

    return manifest


def print_manifest_summary(manifest: CourseManifest):
    """Pretty-print manifest summary."""
    print(f"\n📚 Course: {manifest.course_name}")
    print(f"   Path: {manifest.course_path}")
    if manifest.structure:
        s = manifest.structure
        struct_type = "chapter-based" if s.has_chapters else "flat"
        print(f"   Structure: {struct_type} (depth={s.max_depth})")
        if s.has_chapters:
            print(f"   Chapter pattern: {s.chapter_pattern}")
    print(f"   Total files: {len(manifest.files)}")
    print(f"   Lessons (video/audio): {len(manifest.lessons)}")
    print(f"   Documents: {len(manifest.documents)}")
    print(f"   Images: {len(manifest.images)}")
    print(f"   Code files: {len(manifest.code_files)}")
    print(f"   Notebooks: {len(manifest.notebooks)}")
    print(f"   Subtitles: {len(manifest.subtitles)}")

    # Print folder tree
    if manifest.folder_tree:
        print(f"\n📂 Folder Structure:")
        tree_lines = []
        _build_tree_lines(manifest.folder_tree, tree_lines, indent=1)
        for line in tree_lines:
            print(f"   {line}")

    if manifest.lessons:
        print(f"\n🎬 Lessons:")
        for i, lesson in enumerate(manifest.lessons, 1):
            sub_marker = " [has subtitle]" if lesson.has_subtitle else ""
            ch_marker = f" [{lesson.chapter}]" if lesson.chapter else ""
            print(f"   {i:2d}. [{lesson.lesson_number or '?':>3}] {lesson.lesson_title}{ch_marker}{sub_marker}")
