"""Stage 4: AI-powered deep analysis of each lesson."""

import json
from pathlib import Path
from typing import Optional, Protocol

from course_distiller.normalizer import NormalizedLesson, CourseLessons
from config import AI_PERSONA


class LLMProvider(Protocol):
    """Interface for LLM providers. Implement this to use any LLM."""
    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str: ...


class LessonNote:
    """Structured note output for a single lesson."""
    def __init__(
        self,
        lesson_id: str,
        title: str,
        markdown: str,
        key_concepts: list[str] = None,
        importance: str = "",  # ⭐ | ⭐⭐ | ⭐⭐⭐
        wikilinks: list[str] = None,
    ):
        self.lesson_id = lesson_id
        self.title = title
        self.markdown = markdown
        self.key_concepts = key_concepts or []
        self.importance = importance
        self.wikilinks = wikilinks or []

    def to_dict(self):
        return {
            "lesson_id": self.lesson_id,
            "title": self.title,
            "key_concepts": self.key_concepts,
            "importance": self.importance,
            "wikilinks": self.wikilinks,
        }


# --- Note template ---
LESSON_NOTE_TEMPLATE = """## Tóm tắt chính
<!-- Viết tóm tắt 2-4 đoạn, không lược bỏ ý quan trọng. Tiếng Việt là chính, giữ nguyên thuật ngữ chuyên ngành tiếng Anh. -->

## Key Concepts
<!-- Liệt kê các khái niệm chính, format:
### Concept Name (tiếng Anh)
Giải thích ngắn gọn bằng tiếng Việt, có ví dụ nếu có. -->

## Ghi chú chi tiết
<!-- Ghi chú theo từng phần của bài học. Có thể dùng timestamp nếu từ video:
### [00:00 - 05:30] Phần mở đầu
- Điểm chính 1
- Điểm chính 2 -->

## Ví dụ & Code quan trọng
<!-- Trích lại ví dụ, code snippets, hoặc đoạn text quan trọng. Giữ nguyên, không dịch code. -->

## 💡 Aha Moments
<!-- Những insight bất ngờ, thú vị, hoặc cách hiểu mới mà bài học mang lại. -->

## 🔧 Cần ứng dụng
<!-- Kiến thức cần thực hành, áp dụng vào dự án thực tế. -->

## ❓ Câu hỏi còn mở
<!-- Những điểm chưa rõ, cần đào sâu thêm, hoặc muốn tìm hiểu thêm. -->

## 🔗 Liên hệ với các bài khác
<!-- Dùng wikilink [[ten-bai]] để nối liên hệ. Ví dụ:
- Liên quan đến [[02-marketing-basics]] vì cả hai đều nói về funnel
- Bổ sung cho [[05-advanced-seo]] khi nói về technical SEO -->

## ⭐ Đánh giá quan trọng
<!-- ⭐ (tham khảo) | ⭐⭐ (nên biết) | ⭐⭐⭐ (bắt buộc phải hiểu) -->
"""

ANALYSIS_PROMPT = """Bạn đang phân tích bài học "{title}" từ khoá học "{course_name}".

{folder_context_section}
Nội dung bài học:
---
{content}
---

{supplementary_context}

Hãy tạo ghi chú chi tiết cho bài học này theo format bên dưới.
Nguyên tắc:
1. Tiếng Việt là chính. Giữ nguyên thuật ngữ chuyên ngành tiếng Anh (SEO, marketing, funnel, CTR, conversion rate, etc.)
2. Không tóm tắt sơ sài — phải đủ sâu để đọc lại là nhớ lại bài học
3. Không hallucinate nội dung không có trong bài
4. Ghi rõ nguồn: video phút nào, slide nào (nếu có)
5. Nếu nội dung từ video, dùng timestamp [MM:SS] để tham chiếu
6. Dùng wikilink [[ten-bai]] cho liên hệ với các bài khác
7. Sử dụng cấu trúc folder để hiểu ngữ cảnh: bài này thuộc chương nào, nằm ở đâu trong khoá học

Format ghi chú:
{template}
"""


def _truncate_content(content: str, max_chars: int = 80000) -> str:
    """Truncate content to fit within LLM context window."""
    if len(content) <= max_chars:
        return content
    # Keep beginning and end
    half = max_chars // 2
    return content[:half] + "\n\n[... nội dung bị cắt để vừa context window ...]\n\n" + content[-half:]


def analyze_lesson(
    lesson: NormalizedLesson,
    course_name: str,
    llm: LLMProvider,
    all_lesson_titles: list[str] = None,
    supplementary_context: str = "",
    folder_structure_summary: str = "",
) -> LessonNote:
    """Analyze a single lesson using AI and produce structured notes."""

    # Build supplementary context
    supp_text = ""
    if supplementary_context:
        supp_text = f"\nTài liệu bổ sung liên quan:\n---\n{supplementary_context}\n---"

    # Build available lesson titles for wikilink reference
    titles_ref = ""
    if all_lesson_titles:
        titles_ref = "\nCác bài học khác trong khoá (dùng để tạo wikilink):\n"
        for t in all_lesson_titles:
            titles_ref += f"- {t}\n"

    # Build folder context section
    folder_ctx_parts = []
    if lesson.chapter:
        folder_ctx_parts.append(f"Chương/Folder: {lesson.chapter}")
    if lesson.folder_context:
        folder_ctx_parts.append(f"Đường dẫn: {lesson.folder_context}")
    if folder_structure_summary:
        folder_ctx_parts.append(f"\nCấu trúc khoá học:\n{folder_structure_summary}")
    folder_context_section = "\n".join(folder_ctx_parts)
    if folder_context_section:
        folder_context_section = folder_context_section + "\n\n"

    # Prepare content
    content = _truncate_content(lesson.content)

    # Build prompt
    system_prompt = AI_PERSONA.format(course_name=course_name)
    user_prompt = ANALYSIS_PROMPT.format(
        title=lesson.title,
        course_name=course_name,
        content=content,
        supplementary_context=supp_text + titles_ref,
        template=LESSON_NOTE_TEMPLATE,
        folder_context_section=folder_context_section,
    )

    # Call LLM
    print(f"  🤖 Analyzing: {lesson.title}...")
    response = llm.generate(system_prompt, user_prompt, max_tokens=4096)

    # Extract metadata from response
    key_concepts = _extract_key_concepts(response)
    importance = _extract_importance(response)
    wikilinks = _extract_wikilinks(response)

    return LessonNote(
        lesson_id=lesson.lesson_id,
        title=lesson.title,
        markdown=response,
        key_concepts=key_concepts,
        importance=importance,
        wikilinks=wikilinks,
    )


def _extract_key_concepts(text: str) -> list[str]:
    """Extract key concept names from the note."""
    import re
    concepts = []
    # Look for ### headers under Key Concepts section
    in_concepts = False
    for line in text.splitlines():
        if "key concept" in line.lower():
            in_concepts = True
            continue
        if in_concepts and line.startswith("## "):
            break
        if in_concepts and line.startswith("### "):
            concept = line.lstrip("# ").strip()
            concepts.append(concept)
    return concepts


def _extract_importance(text: str) -> str:
    """Extract importance rating."""
    import re
    # Look for stars at the end
    stars = re.findall(r'[⭐]{1,3}', text)
    if stars:
        return max(stars, key=len)
    return ""


def _extract_wikilinks(text: str) -> list[str]:
    """Extract wikilinks from the note."""
    import re
    return re.findall(r'\[\[([^\]]+)\]\]', text)


def analyze_all_lessons(
    course: CourseLessons,
    llm: LLMProvider,
    folder_structure_summary: str = "",
) -> list[LessonNote]:
    """Analyze all lessons in a course."""
    all_titles = [l.title for l in course.lessons]
    notes = []

    for lesson in course.lessons:
        # Find related supplementary materials
        related_supp = []
        for supp in course.supplementary:
            # Match by lesson number or name similarity
            if (lesson.lesson_number and supp.lesson_number == lesson.lesson_number):
                related_supp.append(supp.content[:5000])  # Limit size

        supp_context = "\n\n".join(related_supp) if related_supp else ""

        note = analyze_lesson(
            lesson=lesson,
            course_name=course.course_name,
            llm=llm,
            all_lesson_titles=all_titles,
            supplementary_context=supp_context,
            folder_structure_summary=folder_structure_summary,
        )
        notes.append(note)

    return notes


def save_notes(notes: list[LessonNote], output_dir: Path):
    """Save lesson notes as markdown files."""
    notes_dir = output_dir / "notes" / "lessons"
    notes_dir.mkdir(parents=True, exist_ok=True)

    for note in notes:
        filepath = notes_dir / f"{note.lesson_id}.md"
        filepath.write_text(note.markdown, encoding="utf-8")

    # Save index
    index_path = output_dir / "notes" / "lessons-index.json"
    index = [n.to_dict() for n in notes]
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    return notes_dir
