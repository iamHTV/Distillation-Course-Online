"""Stage 5: AI-powered course synthesis — overview, map, highlights."""

import json
from pathlib import Path
from typing import Optional

from course_distiller.analyzer import LessonNote, LLMProvider
from course_distiller.normalizer import CourseLessons
from config import SYNTHESIS_PERSONA


def _build_notes_summary(notes: list[LessonNote]) -> str:
    """Build a condensed summary of all lesson notes for synthesis."""
    parts = []
    for note in notes:
        parts.append(f"## {note.title}\n{note.markdown[:3000]}\n")
    return "\n".join(parts)


def _build_concepts_index(notes: list[LessonNote]) -> str:
    """Build a flat list of all key concepts across lessons."""
    lines = []
    for note in notes:
        for concept in note.key_concepts:
            lines.append(f"- {concept} (from: {note.title})")
    return "\n".join(lines)


# --- Course Overview ---
OVERVIEW_PROMPT = """Tạo "Course Overview" cho khoá học "{course_name}".

Dựa trên ghi chú của {lesson_count} bài học:

{notes_summary}

Hãy tạo file tổng quan bao gồm:

# {course_name} — Tổng quan khoá học

## Mục tiêu khoá học
<!-- Khoá học này dạy gì? Ai nên học? -->

## Đối tượng phù hợp
<!-- Trình độ cần có trước khi học -->

## Cấu trúc khoá học
<!-- Liệt kê các phần chính, mỗi phần bao gồm bài nào -->

## Điểm mạnh
<!-- Khoá học này hay ở đâu? -->

## Điểm yếu / Hạn chế
<!-- Khoá học thiếu gì? Có gì cần bổ sung thêm? -->

## Đánh giá tổng thể
<!-- ⭐-⭐⭐⭐ và lý do -->

## Nếu chỉ xem 3 bài, xem bài nào?
<!-- Liệt kê 3 bài quan trọng nhất + lý do -->

Nguyên tắc: Tiếng Việt là chính, giữ thuật ngữ tiếng Anh chuyên ngành.
"""


# --- Course Map ---
COURSE_MAP_PROMPT = """Tạo "Course Map" — bản đồ kiến thức cho khoá học "{course_name}".

Danh sách bài học:
{lesson_list}

Key concepts từ khoá học:
{concepts_index}

Hãy tạo bản đồ kiến thức dạng text tree:

# {course_name} — Bản đồ kiến thức

## Sơ đồ cây
<!-- Dùng ASCII tree hoặc markdown list lồng nhau để thể hiện cấu trúc kiến thức:
Khoá học
├── Phần 1: Cơ bản
│   ├── Bài 1: ...
│   └── Bài 2: ...
├── Phần 2: Nâng cao
│   └── ...
└── Liên kết chéo
    ├── Bài X ↔ Bài Y (cùng nói về ...)
    └── Bài A ↔ Bài B (bổ sung cho nhau)
-->

## Mối liên hệ giữa các bài
<!-- Liệt kê các cặp bài có liên hệ, giải thích ngắn gọn -->

## Knowledge Dependencies
<!-- Bài nào cần hiểu trước để học bài nào sau -->

Nguyên tắc: Dùng wikilink [[ten-bai]] cho mọi tham chiếu.
"""


# --- Key Concepts ---
KEY_CONCEPTS_PROMPT = """Tạo bảng tổng hợp "Key Concepts" cho khoá học "{course_name}".

Danh sách key concepts từ mọi bài học:
{concepts_index}

Ghi chú chi tiết từ các bài:
{notes_summary}

Hãy tạo bảng tổng hợp:

# {course_name} — Key Concepts

Với mỗi concept, ghi:
## Concept Name (tiếng Anh)
**Giải thích**: Bằng tiếng Việt, ngắn gọn
**Ví dụ**: Nếu có
**Xuất hiện trong**: [[bai-hoc-1]], [[bai-hoc-2]]
**Mức độ quan trọng**: ⭐ | ⭐⭐ | ⭐⭐⭐

Sắp xếp theo thứ tự quan trọng (⭐⭐⭐ trước).
"""


# --- Highlights ---
HIGHLIGHTS_PROMPT = """Tạo "Highlights" — những điểm nổi bật nhất của khoá học "{course_name}".

Dựa trên ghi chú:
{notes_summary}

# {course_name} — Điểm nổi bật

## Top 5 Insight giá trị nhất
<!-- Những điều hay nhất mà khoá học dạy, có thể áp dụng ngay -->

## Bài học "must-watch"
<!-- 3-5 bài bắt buộc phải xem, với lý do cụ thể -->

## Bài học có thể skip
<!-- Bài nào ít giá trị, đã được cover ở bài khác, hoặc quá cơ bản -->

## Câu hỏi khoá học trả lời được
<!-- Liệt kê 5-10 câu hỏi thực tế mà khoá học giải quyết -->

## Câu hỏi khoá học CHƯA trả lời
<!-- Những điểm còn thiếu, cần tìm khoá khác bổ sung -->

Nguyên tắc: Dùng wikilink [[ten-bai]]. Tiếng Việt là chính.
"""


# --- Study Guide ---
STUDY_GUIDE_PROMPT = """Tạo "Study Guide" — lộ trình học cho khoá học "{course_name}".

Danh sách bài học:
{lesson_list}

Ghi chú:
{notes_summary}

# {course_name} — Lộ trình học đề xuất

## Lộ trình nhanh (1-2 giờ)
<!-- Chỉ xem những bài quan trọng nhất. Liệt kê thứ tự + thời gian -->

## Lộ trình đầy đủ (xem hết)
<!-- Thứ tự đề xuất. Bài nào xem trước, bài nào có thể xem sau -->

## Lộ trình thực hành
<!-- Sau khi xem xong, nên làm gì? Ứng dụng thế nào? -->

## Tips học hiệu quả
<!-- Ghi chú từ khoá học: nên note gì, nên pause ở đâu, etc. -->

Nguyên tắc: Dùng wikilink [[ten-bai]].
"""


# --- Open Questions ---
QUESTIONS_PROMPT = """Tạo danh sách "Open Questions" từ khoá học "{course_name}".

Từ ghi chú các bài học:
{notes_summary}

# {course_name} — Câu hỏi còn mở

## Câu hỏi từ khoá học
<!-- Những câu hỏi được đặt ra nhưng chưa được trả lời đầy đủ -->

## Câu hỏi cần khoá học khác
<!-- Điểm mà khoá này không cover, cần tìm khoá khác -->

## Gợi ý khoá học bổ sung
<!-- Dựa trên lỗ hổng kiến thức, đề xuất chủ đề khoá học tiếp theo nên học -->

## Điểm cần đào sâu thêm
<!-- Những concept được giới thiệu nhưng cần hiểu sâu hơn -->
"""


def synthesize_course(
    course: CourseLessons,
    notes: list[LessonNote],
    llm: LLMProvider,
) -> dict[str, str]:
    """Generate all course-level synthesis documents."""
    course_name = course.course_name
    system_prompt = SYNTHESIS_PERSONA.format(course_name=course_name)

    # Build inputs
    notes_summary = _build_notes_summary(notes)
    concepts_index = _build_concepts_index(notes)
    lesson_list = "\n".join([
        f"- [{n.lesson_id}] {n.title}" for n in notes
    ])

    results = {}

    # 1. Course Overview
    print("  📋 Generating course overview...")
    results["00-course-overview.md"] = llm.generate(
        system_prompt,
        OVERVIEW_PROMPT.format(
            course_name=course_name,
            lesson_count=len(notes),
            notes_summary=notes_summary[:30000],
        ),
        max_tokens=3000,
    )

    # 2. Course Map
    print("  🗺️ Generating course map...")
    results["00-course-map.md"] = llm.generate(
        system_prompt,
        COURSE_MAP_PROMPT.format(
            course_name=course_name,
            lesson_list=lesson_list,
            concepts_index=concepts_index[:10000],
        ),
        max_tokens=3000,
    )

    # 3. Key Concepts
    print("  🔑 Generating key concepts index...")
    results["00-key-concepts.md"] = llm.generate(
        system_prompt,
        KEY_CONCEPTS_PROMPT.format(
            course_name=course_name,
            concepts_index=concepts_index[:10000],
            notes_summary=notes_summary[:30000],
        ),
        max_tokens=4000,
    )

    # 4. Highlights
    print("  ⭐ Generating highlights...")
    results["00-highlights.md"] = llm.generate(
        system_prompt,
        HIGHLIGHTS_PROMPT.format(
            course_name=course_name,
            notes_summary=notes_summary[:30000],
        ),
        max_tokens=3000,
    )

    # 5. Study Guide
    print("  📖 Generating study guide...")
    results["00-study-guide.md"] = llm.generate(
        system_prompt,
        STUDY_GUIDE_PROMPT.format(
            course_name=course_name,
            lesson_list=lesson_list,
            notes_summary=notes_summary[:30000],
        ),
        max_tokens=3000,
    )

    # 6. Open Questions
    print("  ❓ Generating open questions...")
    results["00-questions.md"] = llm.generate(
        system_prompt,
        QUESTIONS_PROMPT.format(
            course_name=course_name,
            notes_summary=notes_summary[:30000],
        ),
        max_tokens=2000,
    )

    return results


def save_synthesis(synthesis: dict[str, str], output_dir: Path):
    """Save synthesis documents."""
    notes_dir = output_dir / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)

    for filename, content in synthesis.items():
        filepath = notes_dir / filename
        filepath.write_text(content, encoding="utf-8")

    return notes_dir
