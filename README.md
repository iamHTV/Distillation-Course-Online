<div align="center">

# 📚 Distillation Course Online

### Transform Raw Courses into Structured Knowledge

[![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/iamHTV/Distillation-Course-Online?style=for-the-badge&logo=github)](https://github.com/iamHTV/Distillation-Course-Online)

**Distillation Course Online** là công cụ chưng cất kiến thức từ khoá học đa phương thức — đưa folder khoá học vào, nhận bộ ghi chú HTML đầy đủ, có sơ đồ quy trình, tương tác, và sẵn sàng để học.

[🎯 Tính năng](#-tính-năng) • [🚀 Cài đặt](#-cài-đặt) • [📖 Sử dụng](#-sử-dụng) • [🏗️ Kiến trúc](#️-kiến-trúc) • [🤝 Đóng góp](#-đóng-góp)

</div>

---

## 🎯 Tính năng

### Core Capabilities

| Tính năng | Mô tả |
|-----------|-------|
| 🎬 **Video → Text** | Transcribe video/audio sang text bằng Whisper (local, không cần cloud) |
| 📄 **Document Extraction** | Đọc PDF, DOCX, PPTX, TXT, Markdown, XLSX |
| 🖼️ **Image OCR** | Trích xuất text từ ảnh bằng Tesseract/WinOCR |
| 🤖 **AI Analysis** | Phân tích sâu từng bài học với LLM (Ollama/OpenAI) |
| 🔗 **Wikilinks** | Tự động nối liên hệ giữa các bài học |
| 🌐 **HTML Output** | Render notes ra HTML đẹp, mở browser là đọc được |
| 📊 **Course Map** | Bản đồ kiến thức, key concepts, highlights |

### HTML Output Features

- 🎨 **Dark theme** hiện đại, chuyên nghiệp
- 📱 **Responsive** - hoạt động trên mọi thiết bị
- 🗂️ **Sidebar navigation** - dễ dàng di chuyển giữa các section
- 📈 **Flowcharts & Diagrams** - sơ đồ quy trình trực quan (Mermaid.js)
- ✅ **Interactive Checklist** - theo dõi tiến độ học tập
- 🔄 **Tabs & Accordions** - tổ chức nội dung gọn gàng
- 📊 **Progress Bar** - biết mình đã học được bao nhiêu

### Supported Content Types

```
📁 Input                          📄 Output
├── 🎬 Video (.mp4, .mkv, .avi)   ├── 📝 Transcript (.srt, .txt)
├── 🔊 Audio (.mp3, .wav, .m4a)   ├── 📚 Lesson Notes (.md)
├── 📄 PDF (.pdf)                  ├── 🗺️ Course Map (.md)
├── 📝 DOCX (.docx)               ├── 💡 Key Concepts (.md)
├── 📊 PPTX (.pptx)               ├── ⭐ Highlights (.md)
├── 📊 XLSX (.xlsx)               ├── 📖 Study Guide (.md)
├── 🖼️ Images (.png, .jpg)        ├── ❓ Open Questions (.md)
└── 💻 Code (.py, .js, .ipynb)    └── 🌐 HTML Dashboard
```

---

## 🚀 Cài đặt

### Yêu cầu hệ thống

| Requirement | Version | Ghi chú |
|-------------|---------|---------|
| Python | 3.10+ | Cần cho async features |
| FFmpeg | Latest | Đã cài trong PATH |
| Ollama | Latest | Optional, cho AI analysis |
| Tesseract | 5.0+ | Optional, cho image OCR |

### Bước 1: Clone repository

```bash
git clone https://github.com/iamHTV/Distillation-Course-Online.git
cd Distillation-Course-Online
```

### Bước 2: Tạo virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Bước 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Bước 4: Cài FFmpeg

**Windows (winget):**
```bash
winget install ffmpeg
```

**macOS (brew):**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install ffmpeg
```

### Bước 5: (Optional) Cài Ollama cho AI Analysis

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull model
ollama pull qwen2.5:14b

# Start server
ollama serve
```

---

## 📖 Sử dụng

### Scan - Xem cấu trúc khoá học

```bash
python cli.py scan "D:/Courses/Your-Course"
```

Output:
```
📚 Course: Your-Course
   Structure: flat (depth=1)
   Total files: 21
   Lessons (video/audio): 17
   Documents: 4
```

### Process - Trích xuất nội dung (không cần AI)

```bash
python cli.py process "D:/Courses/Your-Course"
```

Stage 1+2+3: Scan → Extract (video transcribe) → Normalize

⏱️ **Thời gian:** ~20-30 phút/video trên CPU

### Analyze - AI phân tích (cần LLM)

```bash
# Với Ollama (local, free)
python cli.py analyze "D:/Courses/Your-Course"

# Với OpenAI (paid, better quality)
python cli.py analyze "D:/Courses/Your-Course" \
  --llm openai \
  --llm-model gpt-4o \
  --llm-key sk-your-key

# Với OpenAI-compatible API (LM Studio, vLLM)
python cli.py analyze "D:/Courses/Your-Course" \
  --llm openai \
  --llm-model local-model \
  --llm-url http://localhost:1234/v1
```

Stage 4+5+6: Analyze → Synthesize → Render HTML

⏱️ **Thời gian:** ~1-2 phút/bài với LLM

### Full Pipeline

```bash
python cli.py distill "D:/Courses/Your-Course"
```

Chạy tất cả 6 stages liên tục.

### Tùy chọn nâng cao

```bash
python cli.py distill "D:/Courses/Your-Course" \
  --output ./my-notes \
  --whisper-model large-v3 \
  --llm ollama \
  --llm-model qwen2.5:14b \
  --llm-url http://localhost:11434
```

---

## 🏗️ Kiến trúc

### 6-Stage Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    DISTILLATION PIPELINE                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  📁 Input Folder                                                │
│       │                                                         │
│       ▼                                                         │
│  ┌─────────┐    ┌───────────┐    ┌───────────┐                  │
│  │  SCAN   │───▶│  EXTRACT  │───▶│ NORMALIZE │                  │
│  │ Stage 1 │    │  Stage 2  │    │  Stage 3  │                  │
│  └─────────┘    └───────────┘    └───────────┘                  │
│       │              │                │                         │
│       │         Whisper OCR       Structure                     │
│       │         PyMuPDF           Manifest                      │
│       │         python-docx                                   │
│       ▼              ▼                ▼                         │
│  ┌─────────┐    ┌───────────┐    ┌───────────┐                  │
│  │ ANALYZE │◀───│ SYNTHESIZE│◀───│  RENDER   │                  │
│  │ Stage 4 │    │  Stage 5  │    │  Stage 6  │                  │
│  └─────────┘    └───────────┘    └───────────┘                  │
│       │              │                │                         │
│       │         Course Map        HTML/MD                       │
│       │         Concepts          Dashboard                     │
│       ▼              ▼                ▼                         │
│  📄 Notes      📊 Synthesis      🌐 HTML Output                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Project Structure

```
Distillation-Course-Online/
├── cli.py                      # CLI entry point (Click)
├── config.py                   # Configuration
├── requirements.txt            # Dependencies
│
├── course_distiller/           # Core package
│   ├── __init__.py
│   ├── scanner.py              # Stage 1: Scan folder structure
│   ├── extractor.py            # Stage 2a: Single file extraction
│   ├── batch_extractor.py      # Stage 2b: Batch extraction with RAM management
│   ├── whisper_engine.py       # Whisper integration for audio/video
│   ├── normalizer.py           # Stage 3: Normalize to lesson format
│   ├── analyzer.py             # Stage 4: AI analysis of lessons
│   ├── synthesizer.py          # Stage 5: Course-level synthesis
│   ├── renderer.py             # Stage 6: Render to HTML/MD
│   └── llm_provider.py         # LLM abstraction (Ollama/OpenAI)
│
├── docs/                       # Documentation
├── output/                     # Default output directory
└── README.md                   # This file
```

### Module Responsibilities

| Module | Stage | Responsibility |
|--------|-------|----------------|
| `scanner.py` | 1 | Scan folder, detect files, classify types |
| `batch_extractor.py` | 2 | Extract content: video→text, PDF→text, etc. |
| `whisper_engine.py` | 2 | Whisper integration for audio/video transcription |
| `normalizer.py` | 3 | Create structured lessons with frontmatter |
| `analyzer.py` | 4 | AI analysis: summaries, key concepts, timestamps |
| `synthesizer.py` | 5 | Course-level docs: overview, map, concepts |
| `renderer.py` | 6 | Render to HTML with Mermaid diagrams |
| `llm_provider.py` | - | Abstract LLM interface (Ollama/OpenAI) |

---

## 📁 Output Structure

```
_distilled/
├── folder_structure.json       # Scan results
├── extraction_progress.json    # Resume state
│
├── normalized/
│   ├── course.json             # Course manifest
│   ├── lessons/                # Structured lesson files
│   │   ├── 01-introduction.md
│   │   ├── 02-marketing.md
│   │   └── ...
│   └── supplementary/          # Documents, notes
│
├── notes/
│   ├── 00-course-overview.md   # 🎯 Tổng quan khoá học
│   ├── 00-course-map.md        # 🗺️ Bản đồ kiến thức
│   ├── 00-key-concepts.md      # 💡 Khái niệm chính
│   ├── 00-highlights.md        # ⭐ Điểm nổi bật
│   ├── 00-study-guide.md       # 📖 Lộ trình học
│   ├── 00-questions.md         # ❓ Câu hỏi còn mở
│   └── lessons/
│       ├── 01-introduction.md
│       └── ...
│
└── html/
    └── index.html              # 🌐 Mở trong browser!
```

---

## 🤖 LLM Providers

| Provider | Model mặc định | Cài đặt | Chi phí |
|----------|---------------|---------|---------|
| **Ollama** | qwen2.5:14b | `ollama serve` + `ollama pull qwen2.5:14b` | Miễn phí |
| **OpenAI** | gpt-4o | Cần API key | ~$0.01/1K tokens |
| **LM Studio** | local model | Run local server | Miễn phí |
| **vLLM** | custom | Self-hosted | Miễn phí |

### Dùng với OpenAI-compatible APIs

```bash
# LM Studio (localhost:1234)
python cli.py analyze ./course --llm openai --llm-model local-model --llm-url http://localhost:1234/v1

# vLLM (localhost:8000)
python cli.py analyze ./course --llm openai --llm-model llama-3 --llm-url http://localhost:8000/v1
```

---

## 📊 Thời gian xử lý ước tính

| Content Type | Số lượng | CPU | GPU |
|--------------|----------|-----|-----|
| Video 10 phút | 1 | ~3-5 phút | ~1-2 phút |
| Video 1 giờ | 1 | ~15-20 phút | ~5-8 phút |
| PDF 50 trang | 1 | ~10 giây | ~10 giây |
| Full course (20 video) | - | ~2-3 giờ | ~45 phút |

> 💡 **Tip:** Dùng `--whisper-model tiny` cho nhanh, `large-v3` cho chính xác.

---

## 🎨 Customization

### Đổi theme màu

Sửa trong `course_distiller/renderer.py`:

```python
THEME = {
    "primary": "#6366f1",      # Indigo
    "accent": "#f59e0b",       # Amber
    "bg": "#0f172a",           # Dark blue
    "bg-card": "#1e293b",      # Card background
}
```

### Thêm LLM provider

Implement interface trong `course_distiller/llm_provider.py`:

```python
class MyProvider(LLMProvider):
    async def generate(self, prompt: str, **kwargs) -> str:
        # Your implementation
        pass
```

---

## 🐛 Troubleshooting

### Lỗi: "FFmpeg not found"

```bash
# Kiểm tra FFmpeg
ffmpeg -version

# Nếu chưa cài, download từ: https://ffmpeg.org/download.html
# Hoặc dùng winget:
winget install ffmpeg
```

### Lỗi: "CUDA out of memory"

```bash
# Dùng model nhỏ hơn
python cli.py process ./course --whisper-model tiny

# Hoặc dùng CPU
set CUDA_VISIBLE_DEVICES=-1
```

### Lỗi: "Ollama connection refused"

```bash
# Start Ollama server
ollama serve

# Kiểm tra connection
curl http://localhost:11434/api/tags
```

### Video transcribe bị lỗi language

Đây là lỗi thường gặp với Whisper. Video đã được transcribe thành công, chỉ có metadata bị thiếu. Không ảnh hưởng đến kết quả.

---

## 🛣️ Roadmap

- [ ] 🌐 Multi-language support (Vietnamese, Japanese, Korean)
- [ ] 🎯 Smart chunking cho video dài (>2 giờ)
- [ ] 📊 Interactive charts trong HTML output
- [ ] 🔄 Auto-update khi course folder thay đổi
- [ ] 📱 PWA support cho mobile learning
- [ ] 🤖 More LLM providers (Gemini, Claude, etc.)
- [ ] 🎨 Theme customization UI
- [ ] 📤 Export to Anki flashcards
- [ ] 🔗 Notion/Obsidian integration

---

## 🤝 Đóng góp

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [OpenAI Whisper](https://github.com/openai/whisper) - Speech recognition
- [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) - Optimized Whisper
- [Mermaid.js](https://mermaid.js.org/) - Diagram generation
- [Ollama](https://ollama.ai/) - Local LLM inference
- [Click](https://click.palletsprojects.com/) - CLI framework
- [Rich](https://rich.readthedocs.io/) - Terminal formatting

---

## 📞 Contact

- **GitHub:** [@iamHTV](https://github.com/iamHTV)
- **Repository:** [Distillation-Course-Online](https://github.com/iamHTV/Distillation-Course-Online)

---

<div align="center">

**Made with ❤️ by [iamHTV](https://github.com/iamHTV)**

⭐ Star this repo if you find it useful!

</div>
