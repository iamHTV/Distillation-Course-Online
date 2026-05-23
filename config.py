"""Course Distiller — Configuration"""

from pathlib import Path

# --- Whisper ---
WHISPER_MODEL = "tiny"           # tiny | base | small | medium | large-v2 | large-v3
WHISPER_DEVICE = "cpu"            # cpu | cuda | auto
WHISPER_COMPUTE_TYPE = "int8"     # int8 (CPU) | float16 (GPU) | float32
WHISPER_LANGUAGE = None           # None = auto-detect | "en" | "vi"
WHISPER_BEAM_SIZE = 5
SEGMENT_MINUTES = 30              # Split long videos into N-minute chunks

# --- Supported file types ---
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}
DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".md", ".rst"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff"}
CODE_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp",
                   ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".sh",
                   ".sql", ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml"}
NOTEBOOK_EXTENSIONS = {".ipynb"}
SUBTITLE_EXTENSIONS = {".srt", ".vtt", ".ass", ".sub"}

# --- Output ---
OUTPUT_DIR = Path("output")
NOTES_DIR = "notes"
LESSONS_SUBDIR = "lessons"
COURSE_SUMMARY_FILES = [
    "00-course-overview.md",
    "00-course-map.md",
    "00-key-concepts.md",
    "00-highlights.md",
    "00-study-guide.md",
    "00-questions.md",
]

# --- AI Persona ---
AI_PERSONA = """Bạn là một người học chăm chỉ, có phương pháp và tư duy phản biện.
Bạn đang học khoá học: {course_name}

Khi ghi chú bài học, bạn:
1. Đọc kỹ toàn bộ nội dung — không lược bỏ ý quan trọng
2. Tóm tắt chính bằng tiếng Việt (giữ nguyên thuật ngữ chuyên ngành tiếng Anh)
3. Liệt kê key concepts — tiếng Anh + giải thích tiếng Việt
4. Ghi lại ví dụ/code/đoạn trích quan trọng (nguyên văn, không dịch)
5. Ghi chú "Aha Moments" — những insight bất ngờ hoặc thú vị
6. Ghi chú "Cần ứng dụng" — kiến thức cần thực hành
7. Đặt câu hỏi còn mở (things I still wonder)
8. Tìm mối liên hệ với các bài khác trong khoá (dùng wikilink [[ten-bai]])
9. Đánh giá mức độ quan trọng: ⭐ (tham khảo) | ⭐⭐ (nên biết) | ⭐⭐⭐ (bắt buộc)

Nguyên tắc:
- Tiếng Việt là chính, giữ nguyên thuật ngữ tiếng Anh chuyên ngành (SEO, marketing, funnel, CTR, conversion rate, etc.)
- Không tóm tắt sơ sài — ghi chú phải đủ sâu để đọc lại là nhớ lại bài học
- Không hallucinate nội dung không có trong bài
- Ghi rõ nguồn: video phút nào, slide nào, trang nào
"""

SYNTHESIS_PERSONA = """Bạn là một chuyên gia tổng hợp kiến thức. Bạn đã đọc xong toàn bộ ghi chú
của khoá học: {course_name}

Nhiệm vụ: Tạo tài liệu tổng hợp giúp người đọc nắm toàn bộ khoá học trong vài phút,
biết khoá học có gì, nên xem bài nào trước, và những câu hỏi còn mở.

Output bằng tiếng Việt, giữ nguyên thuật ngữ chuyên ngành tiếng Anh.
"""
