# Course Distiller — Project Plan

> Tài liệu tổng thể. Đọc và duyệt trước khi implement.

---

## 1. Vấn đề & Mục tiêu

**Vấn đề**: Tải nhiều khoá học, không xem hết. Kiến thức nằm im trong ổ cứng.

**Mục tiêu**: Đưa folder khoá học vào → nhận bộ ghi chú đầy đủ, đủ sâu để không cần xem lại khoá học. Như có người ngồi học giùm rồi viết notes.

**Outcome**: Đọc notes xong là biết khoá học dạy gì, điểm hay, điểm yếu, kiến thức nào quan trọng, liên hệ với khoá khác thế nào.

---

## 2. Kiến trúc tổng thể

```
┌─────────────────────────────────────────────────────────────┐
│                    COURSE FOLDER                             │
│  video.mp4, slides.pdf, code.py, image.png, subtitle.srt    │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              PYTHON CLI — Extraction Tool                    │
│                                                             │
│  Stage 1: Scan        → Phân loại file, detect lesson order │
│  Stage 2: Extract     → Whisper, PDF reader, OCR, ...       │
│  Stage 3: Normalize   → Gắn metadata, output markdown       │
│                                                             │
│  Output: normalized/                                        │
│    ├── course.json        (manifest + metadata)             │
│    ├── lessons/           (mỗi bài 1 file .md)             │
│    └── supplementary/     (docs, code, images)              │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              SKILL — AI Analysis & Synthesis                 │
│                                                             │
│  Stage 4: Analyze     → AI đọc normalized, tạo notes bài   │
│  Stage 5: Synthesize  → AI tổng hợp khoá học               │
│  Stage 6: Render      → Tạo HTML, resolve wikilinks         │
│                                                             │
│  AI Tool: pi / claude / codex / bất kỳ                     │
│  Skill chứa: prompts, format spec, quality criteria         │
│                                                             │
│  Output: notes/                                             │
│    ├── 00-course-overview.md                                │
│    ├── 00-course-map.md                                     │
│    ├── 00-key-concepts.md                                   │
│    ├── 00-highlights.md                                     │
│    ├── 00-study-guide.md                                    │
│    ├── 00-questions.md                                      │
│    ├── lessons/*.md                                         │
│    └── html/index.html + html/lessons/*.html                │
└─────────────────────────────────────────────────────────────┘
```

**Tại sao tách 2 phần?**

| Phần | Làm gì | Tại sao tách |
|------|--------|--------------|
| Python CLI | Scan, Whisper, đọc file, normalize | Code xử lý file I/O nhanh hơn AI, không tốn token |
| Skill | Phân tích, tổng hợp, ghi chú, wikilinks | AI hiểu ngữ nghĩa, tạo insights, kết nối ý tưởng |

---

## 3. Workflow chi tiết

### Stage 1: SCAN

```
Input:  Folder path
Output: manifest.json + folder_structure.json

Process:
1. Duyệt đệ quy folder
2. GHI LẠI toàn bộ cấu trúc thư mục (tree)
3. Phân loại file: video | audio | document | image | code | notebook | subtitle
4. Detect lesson number từ tên file (01-xxx, L01, Lesson 01, ...)
5. Detect folder-based organization (Module 1/, Chapter 2/, ...)
6. Match video với subtitle (.srt/.vtt cùng tên)
7. Sắp xếp lessons theo thứ tự
```

**Tại sao cần lưu cấu trúc folder?**

Khoá học thường tổ chức theo folder:
```
SEO-Masterclass/
├── 01-Gioi-thieu/
│   ├── video.mp4
│   └── slides.pdf
├── 02-Keyword-Research/
│   ├── 01-basics.mp4
│   ├── 02-advanced.mp4
│   └── exercise/
│       └── worksheet.pdf
├── 03-On-Page-SEO/
│   └── ...
└── resources/
    └── templates/
```

Folder structure là HINT quan trọng:
- Tên folder cho biết chủ đề/chương
- Subfolder cho biết phân nhóm bài học
- Folder "exercise/" → bài tập thực hành
- Folder "resources/" → tài liệu bổ sung

**Output: folder_structure.json**
```json
{
  "tree": {
    "name": "SEO-Masterclass",
    "type": "directory",
    "children": [
      {
        "name": "01-Gioi-thieu",
        "type": "directory",
        "detected_as": "chapter",
        "detected_number": 1,
        "children": [
          {"name": "video.mp4", "type": "file", "file_type": "video"},
          {"name": "slides.pdf", "type": "file", "file_type": "document"}
        ]
      },
      {
        "name": "02-Keyword-Research",
        "type": "directory",
        "detected_as": "chapter",
        "detected_number": 2,
        "children": [
          {"name": "01-basics.mp4", "type": "file", "file_type": "video"},
          {"name": "exercise", "type": "directory", "detected_as": "exercise"}
        ]
      }
    ]
  },
  "detected_structure": {
    "has_chapters": true,
    "chapter_pattern": "NN-Name",
    "has_exercises": true,
    "has_resources": true,
    "depth": 3
  }
}
```

**Folder detection rules:**

| Pattern | Detect as |
|---------|-----------|
| `01-xxx`, `Module 1`, `Chapter 1`, `Part 1` | chapter/section |
| `exercise`, `exercises`, `practice`, `lab` | exercise folder |
| `resource`, `resources`, `assets`, `templates` | resource folder |
| `code`, `src`, `solution` | code folder |
| `slides`, `docs`, `pdf` | document folder |

**Output: manifest.json**
```json
{
  "course_name": "SEO-Masterclass",
  "course_path": "D:/Courses/SEO-Masterclass",
  "folder_structure": { ... },
  "lessons": [
    {
      "path": "01-Gioi-thieu/video.mp4",
      "number": 1,
      "title": "video",
      "type": "video",
      "has_subtitle": true,
      "chapter": "01-Gioi-thieu",
      "chapter_number": 1
    }
  ],
  "documents": [...],
  "images": [...],
  "code_files": [...]
}
```

### Stage 2: EXTRACT

```
Input:  manifest.json
Output: extracted/ (mỗi file → 1 file .md chứa nội dung trích xuất)

Process theo file type:

┌──────────────┬─────────────────────────────────────────────┐
│ Video        │ Có .srt → đọc .srt                          │
│              │ Không có → faster-whisper → subtitle text    │
│              │ Output: text + timestamps + metadata         │
├──────────────┼─────────────────────────────────────────────┤
│ PDF          │ PyMuPDF extract text + tables                │
│              │ Nếu scan (không text layer) → OCR fallback   │
├──────────────┼─────────────────────────────────────────────┤
│ DOCX         │ python-docx: paragraphs + tables             │
├──────────────┼─────────────────────────────────────────────┤
│ PPTX         │ python-pptx: slide text + speaker notes      │
├──────────────┼─────────────────────────────────────────────┤
│ Images       │ Tesseract OCR (eng+vie)                      │
│              │ Nếu OCR fail → ghi "[Image: filename]"       │
├──────────────┼─────────────────────────────────────────────┤
│ Code         │ Đọc raw, giữ nguyên format                   │
├──────────────┼─────────────────────────────────────────────┤
│ Notebook     │ nbformat: extract code + markdown cells      │
├──────────────┼─────────────────────────────────────────────┤
│ TXT/MD       │ Đọc raw, detect encoding (chardet)           │
└──────────────┴─────────────────────────────────────────────┘
```

### Stage 3: NORMALIZE

```
Input:  extracted/
Output: normalized/

Process:
1. Gắn frontmatter metadata cho mỗi file
2. Tạo lesson_id từ tên file (01-introduction, 02-marketing-basics, ...)
3. Chia video dài thành segments (mỗi segment ~30 phút)
4. Tạo course.json manifest

Output structure:
normalized/
├── course.json              # Metadata khoá học + danh sách bài
├── lessons/
│   ├── 01-introduction.md   # Mỗi bài 1 file, có frontmatter
│   ├── 02-marketing-basics.md
│   └── ...
└── supplementary/
    ├── slides-01.md         # Tài liệu bổ sung
    ├── code-examples.py
    └── ...
```

**Frontmatter format:**
```yaml
---
id: "01-introduction"
title: "Introduction to SEO"
lesson_number: 1
source_type: "video"
source_file: "01-intro.mp4"
duration: 1800          # seconds
language: "en"
has_timestamps: true
---
```

### Stage 4: ANALYZE (Skill — AI)

```
Input:  normalized/lessons/*.md
Output: notes/lessons/*.md

Process:
1. Skill đọc normalized content
2. Với mỗi bài, AI tạo ghi chú theo format chuẩn (xem Section 4)
3. Mỗi ghi chú phải đạt quality bar (xem Section 5)

AI Persona:
- Đóng vai "người học thực thụ, có phương pháp"
- Đọc kỹ, không lược bỏ
- Ghi chú đủ sâu để đọc lại là nhớ
- Giữ nguyên thuật ngữ tiếng Anh chuyên ngành
```

### Stage 5: SYNTHESIZE (Skill — AI)

```
Input:  notes/lessons/*.md (tất cả ghi chú bài học)
Output: notes/00-*.md (6 file tổng hợp)

Process:
1. AI đọc tất cả ghi chú bài học
2. Tạo 6 file tổng hợp theo format chuẩn (xem Section 4)
3. Mỗi file có mục đích riêng, không trùng lặp
```

### Stage 6: RENDER (Skill — AI hoặc Code)

```
Input:  notes/*.md
Output: notes/html/

Process:
1. Resolve wikilinks [[ten-bai]] → [ten-bai](ten-bai.md)
2. Convert markdown → HTML
3. Tạo sidebar navigation
4. Tạo index.html
```

---

## 4. Output Format Spec

### 4.1 Lesson Note Format

Mỗi bài học → 1 file `notes/lessons/{lesson_id}.md`

```markdown
# {Title}

## Tóm tắt chính
<!-- 2-4 đoạn. Tiếng Việt là chính, giữ thuật ngữ tiếng Anh chuyên ngành.
     Tóm tắt đủ ý, không lược bỏ điểm quan trọng. -->

## Key Concepts
<!-- Liệt kê 3-8 concepts chính. Format: -->

### {Concept Name} (tiếng Anh)
**Giải thích**: Mô tả ngắn gọn bằng tiếng Việt
**Ví dụ**: Ví dụ cụ thể từ bài học (nếu có)
**Mức độ**: ⭐ | ⭐⭐ | ⭐⭐⭐

### {Concept Name 2}
...

## Ghi chú chi tiết
<!-- Chia theo từng phần của bài học. Nếu từ video, dùng timestamp: -->

### [00:00 - 05:30] Phần mở đầu
- Điểm chính 1
- Điểm chính 2

### [05:30 - 15:00] Phần nội dung chính
- ...

## Ví dụ & Code quan trọng
<!-- Trích lại ví dụ, code snippets nguyên văn. Không dịch code. -->

## 💡 Aha Moments
<!-- 2-5 insight bất ngờ, thú vị, hoặc cách hiểu mới mà bài học mang lại.
     Viết dạng bullet, mỗi bullet 1-2 câu. -->

## 🔧 Cần ứng dụng
<!-- Kiến thức cần thực hành. Viết cụ thể: làm gì, áp dụng vào đâu. -->

## ❓ Câu hỏi còn mở
<!-- Điểm chưa rõ, cần đào sâu thêm, hoặc muốn tìm hiểu thêm.
     Mỗi câu hỏi 1 bullet. -->

## 🔗 Liên hệ
<!-- CHỈ tạo wikilink khi có liên hệ THỰC SỰ (xem Section 5.3).
     Format: [[lesson-id]] — lý do liên hệ -->

## ⭐ Đánh giá
<!-- ⭐ (tham khảo) | ⭐⭐ (nên biết) | ⭐⭐⭐ (bắt buộc)
     Kèm lý do ngắn gọn. -->
```

**Số lượng tối thiểu cho mỗi bài:**
- Tóm tắt: ≥ 3 đoạn
- Key concepts: ≥ 3 (tối đa 8)
- Ghi chú chi tiết: ≥ 3 sections
- Aha moments: ≥ 2
- Cần ứng dụng: ≥ 1
- Câu hỏi còn mở: ≥ 1
- Liên hệ: ≥ 1 wikilink (nếu khoá có > 1 bài)

---

### 4.2 Course Overview Format

```markdown
# {Course Name} — Tổng quan khoá học

## Mục tiêu khoá học
<!-- Khoá học này dạy gì? Kết thúc khoá, học viên biết gì? -->

## Đối tượng phù hợp
<!-- Ai nên học? Trình độ cần có trước? -->

## Cấu trúc khoá học
<!-- Liệt kê các phần chính, mỗi phần bao gồm bài nào.
     Dùng bảng hoặc list lồng nhau. -->

| Phần | Bài học | Chủ đề |
|------|---------|--------|
| Cơ bản | [[01-intro]], [[02-basics]] | ... |
| Nâng cao | [[03-advanced]] | ... |

## Điểm mạnh
<!-- 3-5 điểm cụ thể. Mỗi điểm có ví dụ hoặc dẫn chứng từ bài học. -->

## Điểm yếu / Hạn chế
<!-- 2-4 điểm. Trung thực, không tâng bốc. -->

## Đánh giá tổng thể
<!-- ⭐-⭐⭐⭐ + lý do. Viết như review thực sự. -->

## Nếu chỉ xem 3 bài, xem bài nào?
<!-- Liệt kê 3 bài + lý do cụ thể tại sao bài đó quan trọng. -->
```

---

### 4.3 Course Map Format

```markdown
# {Course Name} — Bản đồ kiến thức

## Sơ đồ cây
<!-- Dùng nested list để thể hiện cấu trúc kiến thức. -->

- **Phần 1: Cơ bản**
  - [[01-intro]] — Giới thiệu tổng quan
  - [[02-basics]] — Các khái niệm cơ bản
- **Phần 2: Nâng cao**
  - [[03-advanced]] — Kỹ thuật nâng cao
  - [[04-optimization]] — Tối ưu hoá

## Mối liên hệ giữa các bài
<!-- Liệt kê các cặp bài có liên hệ CHÍNH XÁC. Format: -->

- [[01-intro]] ↔ [[03-advanced]]: Bài 1 giới thiệu concept X, Bài 3 mở rộng thành Y
- [[02-basics]] ↔ [[04-optimization]]: Bài 2 dạy lý thuyết, Bài 4 dạy tối ưu

## Knowledge Dependencies
<!-- Bài nào cần hiểu TRƯỚC để học bài nào SAU. Dùng arrow notation. -->

[[01-intro]] → [[02-basics]] → [[03-advanced]]
[[02-basics]] → [[04-optimization]]
```

---

### 4.4 Key Concepts Format

```markdown
# {Course Name} — Key Concepts

<!-- Sắp xếp theo mức độ quan trọng (⭐⭐⭐ trước). -->
<!-- Mỗi concept có: giải thích, ví dụ, xuất hiện ở bài nào, mức độ. -->

## ⭐⭐⭐ Concept Name (tiếng Anh)
**Giải thích**: Bằng tiếng Việt, 2-3 câu
**Ví dụ**: Cụ thể từ khoá học
**Xuất hiện trong**: [[01-intro]], [[03-advanced]]
**Tại sao quan trọng**: Lý do ngắn gọn

## ⭐⭐ Concept Name 2
...

<!-- Tối thiểu 5 concepts, tối đa 15. -->
```

---

### 4.5 Highlights Format

```markdown
# {Course Name} — Điểm nổi bật

## Top 5 Insight giá trị nhất
<!-- Mỗi insight: 1-2 câu + lý do tại sao giá trị + link bài gốc. -->

1. **{Insight}** — từ [[01-intro]]
   Giải thích ngắn gọn tại sao insight này valuable.

## Bài học must-watch
<!-- 3-5 bài. Mỗi bài: tên + lý do CỤ THỂ (không phải "bài này hay"). -->

- [[03-advanced]]: Đây là bài duy nhất giải thích X. Nếu không xem, bỏ lỡ Y.

## Bài học có thể skip
<!-- Chỉ liệt kê nếu thực sự có bài ít giá trị. Giải thích lý do. -->

## Câu hỏi khoá học trả lời được
<!-- 5-10 câu hỏi thực tế. Format: "Làm thế nào để...?" -->

## Câu hỏi khoá học CHƯA trả lời
<!-- Trung thực. Điểm còn thiếu, cần khoá khác bổ sung. -->
```

---

### 4.6 Study Guide Format

```markdown
# {Course Name} — Lộ trình học đề xuất

## Lộ trình nhanh (1-2 giờ)
<!-- Chỉ những bài quan trọng nhất. -->
<!-- Format: Thứ tự + thời gian dự kiến + lý do chọn. -->

1. [[01-intro]] (15 min) — Cần context tổng quan
2. [[03-advanced]] (45 min) — Core value của khoá
3. [[05-practice]] (30 min) — Ứng dụng thực tế

## Lộ trình đầy đủ
<!-- Thứ tự đề xuất cho người muốn xem hết. -->
<!-- Ghi chú bài nào xem trước, bài nào có thể xem sau. -->

## Lộ trình thực hành
<!-- Sau khi xem xong, nên làm gì? -->
<!-- Bước cụ thể: xây project gì, practice gì, đọc thêm gì. -->

## Tips học hiệu quả
<!-- Ghi chú từ khoá học: nên note gì, pause ở đâu, cần replay bài nào. -->
```

---

### 4.7 Open Questions Format

```markdown
# {Course Name} — Câu hỏi còn mở

## Câu hỏi từ khoá học
<!-- Câu hỏi được đặt ra nhưng chưa trả lời đầy đủ. -->

## Câu hỏi cần khoá học khác
<!-- Điểm khoá này không cover. -->

## Gợi ý khoá học bổ sung
<!-- Dựa trên lỗ hổng, đề xuất chủ đề nên học tiếp. -->
<!-- Không cần tên khoá cụ thể, chỉ cần chủ đề. -->

## Điểm cần đào sâu thêm
<!-- Concept được giới thiệu nhưng cần hiểu sâu hơn. -->
```

---

## 5. Quality Spec

### 5.1 Chất lượng ghi chú bài học

| Tiêu chí | Đạt | Không đạt |
|----------|-----|-----------|
| **Độ đầy đủ** | Bao gồm tất cả ý chính từ bài học | Bỏ sót concept quan trọng |
| **Độ sâu** | Giải thích WHY, không chỉ WHAT | Chỉ liệt kê, không giải thích |
| **Ví dụ** | Có ví dụ cụ thể từ bài học | Không có ví dụ hoặc ví dụ chung chung |
| **Timestamps** | Dùng timestamp tham chiếu (nếu từ video) | Không biết ý nào ở phút nào |
| **Insights** | Aha moments thực sự bất ngờ | Không có insight hoặc insight obvious |
| **Ứng dụng** | Ghi cụ thể làm gì với kiến thức | Chỉ nói "nên học thêm" |
| **Liên hệ** | Wikilinks có lý do chính xác | Link bừa, không có logic |

**Test chất lượng**: Đọc ghi chú xong, nếu phải xem lại video để hiểu → fail.

---

### 5.2 Chất lượng file tổng hợp

| File | Test chất lượng |
|------|----------------|
| **Overview** | Đọc xong biết khoá dạy gì, cho ai, hay ở đâu, dở ở đâu trong 2 phút |
| **Course Map** | Nhìn vào thấy cấu trúc kiến thức, biết bài nào liên quan bài nào |
| **Key Concepts** | Đọc xong nắm được thuật ngữ cốt lõi, biết xuất hiện ở đâu |
| **Highlights** | Biết ngay 3 bài phải xem, 5 insight giá trị nhất |
| **Study Guide** | Có lộ trình rõ ràng, biết bắt đầu từ đâu |
| **Questions** | Biết khoá học thiếu gì, cần bổ sung gì |

---

### 5.3 Wikilink Rules

**Nguyên tắc: CHỈ tạo wikilink khi có liên hệ THỰC SỰ.**

| Loại liên hệ | Được link | Ví dụ |
|--------------|-----------|-------|
| **Cùng concept** | ✅ | Bài 2 và Bài 5 đều nói về "keyword research" |
| **Tiền đề** | ✅ | Bài 3 cần hiểu Bài 1 trước |
| **Đối chiếu** | ✅ | Bài 4 dạy lý thuyết, Bài 7 dạy ứng dụng |
| **Bổ sung** | ✅ | Bài 6 mở rộng chi tiết ý lướt qua ở Bài 2 |
| **Cùng khoá** | ❌ | Không link chỉ vì 2 bài cùng khoá |
| **Cùng chủ đề rộng** | ❌ | Không link chỉ vì đều nói về "marketing" |

**Format wikilink:**
```markdown
Liên quan đến [[02-keyword-research]] vì cả hai đều đề cập long-tail keywords.
```
→ Phải có LÝ DO, không chỉ link trần.

---

### 5.4 HTML Render Spec

**Components:**

```
┌──────────────────────────────────────────────────────┐
│ Sidebar (280px)              │ Main Content           │
│                              │                        │
│ 📚 Course Notes             │ # Lesson Title         │
│                              │                        │
│ ─── Overview ───             │ ## Summary             │
│ ▸ Tổng quan                 │ ...                    │
│ ▸ Bản đồ kiến thức          │                        │
│ ▸ Key Concepts              │ ## Key Concepts        │
│ ▸ Highlights                │ ...                    │
│ ▸ Lộ trình học              │                        │
│ ▸ Câu hỏi còn mở           │ ## Notes               │
│                              │ ...                    │
│ ─── Lessons ───             │                        │
│ ▸ 01. Introduction          │ ## 💡 Aha Moments      │
│ ▸ 02. Marketing Basics      │ ...                    │
│ ▸ 03. Advanced SEO          │                        │
│ ▸ ...                       │                        │
│                              │                        │
│ Active item: highlighted     │                        │
└──────────────────────────────────────────────────────┘
```

**Style:**
- Font: System font stack (clean, readable)
- Colors: Dark sidebar (#16213e), light content (#f8f9fa), accent (#00d2ff)
- Code blocks: Dark background, syntax highlight
- Tables: Clean borders, alternating rows
- Responsive: Sidebar collapses on mobile

**Navigation:**
- Click lesson → load that lesson's HTML
- Wikilinks → navigate to linked lesson's HTML
- Index page → show course overview

---

## 6. Skill Design

### 6.1 Skill Structure

```
skills/course-distiller/
├── SKILL.md                    # Trigger + workflow + prompts
├── references/
│   ├── lesson-note-template.md # Template cho ghi chú bài học
│   ├── synthesis-templates.md  # Templates cho 6 file tổng hợp
│   ├── quality-checklist.md    # Checklist đánh giá chất lượng
│   └── wikilink-rules.md      # Quy tắc tạo wikilinks
└── assets/
    └── html-template.html      # HTML template
```

### 6.2 Skill Workflow

```
Trigger: User nói "học giùm tôi khoá này", "distill course", "tóm tắt khoá học"
         HOẶC đã có normalized/ folder sẵn

1. Kiểm tra normalized/ đã có chưa
   - Chưa có → chạy Python CLI extraction
   - Có rồi → skip

2. Đọc normalized/course.json → biết khoá có bao nhiêu bài

3. Với MỖI bài (theo thứ tự):
   a. Đọc normalized/lessons/{id}.md
   b. Đọc template lesson-note-template.md
   c. Tạo ghi chú theo template
   d. Kiểm tra quality checklist
   e. Lưu notes/lessons/{id}.md

4. Đọc TẤT CẢ notes/lessons/*.md

5. Tạo 6 file tổng hợp (theo thứ tự):
   a. 00-course-overview.md
   b. 00-course-map.md
   c. 00-key-concepts.md
   d. 00-highlights.md
   e. 00-study-guide.md
   f. 00-questions.md

6. Kiểm tra wikilinks (mọi [[link]] phải trỏ đúng bài)

7. Render HTML (nếu user yêu cầu)

8. Báo cáo hoàn thành + tóm tắt những gì đã tạo
```

### 6.3 Skill Triggers

| Trigger | Hành động |
|---------|-----------|
| "học giùm tôi [folder]" | Chạy full pipeline |
| "distill [folder]" | Chạy full pipeline |
| "tóm tắt khoá học [folder]" | Chạy full pipeline |
| "phân tích bài [file]" | Chạy analysis cho 1 bài |
| "tổng hợp khoá học" | Chạy synthesis (đã có notes) |
| "render html" | Chạy HTML render (đã có notes) |
| "kiểm tra chất lượng" | Chạy quality check trên notes hiện có |

### 6.4 Skill Boundaries

| Được phép | Không được phép |
|-----------|-----------------|
| Đọc file khoá học | Xoá file gốc |
| Tạo notes mới | Sửa file khoá học gốc |
| Chạy extraction | Tự ý chọn khoá khác |
| Render HTML | Publish notes ra nơi khác |
| Gợi ý khoá bổ sung | Tự động tải khoá khác |

---

## 7. Python CLI Spec

### 7.1 Commands

```bash
# Full pipeline (extraction only — không gọi AI)
python cli.py extract ./khoá-học

# Scan only (xem cấu trúc)
python cli.py scan ./khoá-học

# Chỉ whisper (video → text)
python cli.py transcribe ./video.mp4

# Chỉ normalize (đã extract rồi)
python cli.py normalize ./khoá-học
```

### 7.2 Output

```
output/{course-name}/
├── manifest.json           # Stage 1 output
├── extracted/              # Stage 2 output (raw extracted text)
│   ├── 01-intro.md
│   └── ...
└── normalized/             # Stage 3 output (ready for AI)
    ├── course.json
    ├── lessons/
    │   ├── 01-introduction.md
    │   └── ...
    └── supplementary/
        └── ...
```

### 7.3 Dependencies

```
faster-whisper    # Video/audio transcription
pymupdf           # PDF extraction
python-docx       # DOCX extraction
python-pptx       # PPTX extraction
pytesseract       # Image OCR
Pillow            # Image processing
nbformat          # Jupyter notebooks
chardet           # Encoding detection
click             # CLI framework
markdown          # MD → HTML (cho render)
```

---

## 8. Execution Plan

### Phase 1: Docs & Review (NOW)
- [x] Project plan document
- [ ] User review & approve

### Phase 2: Python CLI — Extraction
- [ ] Scanner (Stage 1)
- [ ] Whisper engine
- [ ] Extractors (Stage 2)
- [ ] Normalizer (Stage 3)
- [ ] CLI entry point
- [ ] Test với khoá học mẫu

### Phase 3: Skill — Analysis & Synthesis
- [ ] SKILL.md (trigger, workflow)
- [ ] lesson-note-template.md
- [ ] synthesis-templates.md
- [ ] quality-checklist.md
- [ ] wikilink-rules.md
- [ ] Test với 1 bài học

### Phase 4: Skill — Full Pipeline
- [ ] Test full pipeline với khoá học thật
- [ ] Iterate prompts dựa trên output thực tế
- [ ] Adjust quality bar

### Phase 5: HTML Render
- [ ] HTML template
- [ ] Wikilink resolver
- [ ] Navigation generator
- [ ] Test trong browser

### Phase 6: Polish
- [ ] Error handling
- [ ] Cache system (không chạy lại Whisper)
- [ ] Progress tracking
- [ ] Cross-course comparison (optional)

---

## 9. Risks & Edge Cases

| Risk | Xử lý |
|------|-------|
| Video quá dài (>2h) | Chia segment 30 phút, xử lý tuần tự |
| PDF scan (không text layer) | OCR fallback |
| Tên file không rõ thứ tự | Fallback: alphabetical, user sửa sau |
| AI hallucinate nội dung | Prompt yêu cầu trích dẫn nguyên văn |
| Khoá quá lớn (>50 video) | Xử lý batch, progress tracking |
| Ảnh không có text | Mô tả ảnh thay vì OCR |
| Encoding lạ | chardet detect |
| Whisper fail | Báo lỗi, gợi ý dùng subtitle thủ công |
| Wikilinks broken | Validation pass trước khi render |

---

## 10. Decisions cần user duyệt

1. **Output language**: Song ngữ (Việt chính, giữ thuật ngữ Anh) — ✅ Đã đồng ý

2. **Whisper model**: faster-whisper, model `large-v3` — ✅ Đã đồng ý

3. **LLM approach**: Skill-based (AI tool xử lý) thay vì CLI gọi Ollama — ⏳ Đang đề xuất

4. **HTML style**: Dark sidebar, light content, accent cyan — ⏳ Đang đề xuất

5. **Wikilink rules**: Chỉ link khi có liên hệ thực sự, phải ghi lý do — ⏳ Đang đề xuất

6. **Quality bar**: Ghi chú phải đủ sâu để đọc lại là nhớ (không cần xem video) — ⏳ Đang đề xuất

---

*Document này cần user duyệt trước khi chuyển sang Phase 2.*
