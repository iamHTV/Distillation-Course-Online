# Course Distiller — Skill Design

> Chi tiết skill sẽ hoạt động thế nào trên AI tool.

---

## 1. Skill Overview

Skill "course-distiller" chạy trên bất kỳ AI tool nào (pi, claude, codex). Skill chứa:
- Trigger rules
- Workflow steps
- Prompts templates
- Quality criteria
- Output format specs

AI tool đọc skill → biết cách "học" khoá học và tạo notes.

---

## 2. SKILL.md Structure

```markdown
---
name: course-distiller
description: >
  Distill a course folder into comprehensive study notes.
  Extracts content from videos (Whisper), documents, images, code.
  Creates deep lesson notes, course synthesis, wikilinks, HTML.
  Use when: user says "học giùm tôi", "distill course", "tóm tắt khoá học",
  or provides a course folder path.
location: skills/course-distiller/SKILL.md
---

# Course Distiller

## Khi nào dùng
- User muốn "học giùm" một khoá học
- User muốn tóm tắt folder khoá học
- User muốn tạo notes từ video/docs/images

## Workflow

### Step 1: Kiểm tra extraction
Kiểm tra folder đã có normalized/ chưa:
- Chưa có → báo user chạy: `python cli.py extract "{folder}"`
- Có rồi → tiếp tục

### Step 2: Đọc normalized content
Đọc course.json để biết:
- Tên khoá học
- Số lượng bài
- Ngôn ngữ
- Loại file

### Step 3: Phân tích từng bài
Với mỗi bài trong normalized/lessons/:
1. Đọc nội dung bài
2. Đọc template: references/lesson-note-template.md
3. Tạo ghi chú theo template
4. Kiểm tra quality: references/quality-checklist.md
5. Lưu notes/lessons/{id}.md

### Step 4: Tổng hợp khoá học
Đọc tất cả notes/lessons/*.md, tạo 6 file:
1. 00-course-overview.md (theo template)
2. 00-course-map.md (theo template)
3. 00-key-concepts.md (theo template)
4. 00-highlights.md (theo template)
5. 00-study-guide.md (theo template)
6. 00-questions.md (theo template)

### Step 5: Kiểm tra wikilinks
Kiểm tra mọi [[link]] trong notes:
- Phải trỏ đúng lesson_id
- Phải có lý do liên hệ
- Sửa link broken

### Step 6: Render HTML (nếu user yêu cầu)
Chuyển notes/ sang HTML với sidebar navigation.

## Boundaries
- Không xoá file gốc
- Không sửa file khoá học
- Không tự ý chọn khoá khác
- Không hallucinate nội dung
```

---

## 3. Prompt Templates

### 3.1 Lesson Analysis Prompt

```
SYSTEM:
Bạn là người học chăm chỉ, có phương pháp, tư duy phản biện.
Bạn đang học khoá: {course_name}

Nguyên tắc:
- Tiếng Việt là chính. Giữ nguyên thuật ngữ tiếng Anh chuyên ngành.
- Không tóm tắt sơ sài. Phải đủ sâu để đọc lại là nhớ.
- Không hallucinate. Chỉ ghi nội dung có trong bài.
- Dùng timestamp [MM:SS] để tham chiếu (nếu từ video).
- Dùng wikilink [[lesson-id]] cho liên hệ.

USER:
Phân tích bài học "{title}" từ khoá "{course_name}".

Nội dung bài học:
---
{content}
---

Tạo ghi chú theo format sau:

## Tóm tắt chính
(2-4 đoạn, tiếng Việt, giữ thuật ngữ Anh)

## Key Concepts
(mỗi concept: tên Anh + giải thích Việt + ví dụ + mức độ ⭐)

## Ghi chú chi tiết
(theo phần, có timestamp nếu video)

## Ví dụ & Code quan trọng
(nguyên văn, không dịch)

## 💡 Aha Moments
(2-5 insight bất ngờ)

## 🔧 Cần ứng dụng
(cụ thể: làm gì, áp dụng đâu)

## ❓ Câu hỏi còn mở
(điểm chưa rõ)

## 🔗 Liên hệ
(wikilink [[id]] + lý do. CHỈ link khi có liên hệ thực sự)

## ⭐ Đánh giá
(⭐ | ⭐⭐ | ⭐⭐⭐ + lý do)
```

### 3.2 Course Overview Prompt

```
SYSTEM:
Bạn là chuyên gia review khoá học. Đã đọc xong tất cả ghi chú.
Output tiếng Việt, giữ thuật ngữ Anh.

USER:
Tạo Course Overview cho khoá "{course_name}".

Danh sách bài học:
{lesson_summaries}

Tạo file theo format:

# {course_name} — Tổng quan khoá học

## Mục tiêu khoá học
## Đối tượng phù hợp
## Cấu trúc khoá học (bảng)
## Điểm mạnh (3-5 điểm, có dẫn chứng)
## Điểm yếu / Hạn chế (2-4 điểm, trung thực)
## Đánh giá tổng thể (⭐-⭐⭐⭐ + lý do)
## Nếu chỉ xem 3 bài, xem bài nào? (lý do cụ thể)
```

### 3.3 Course Map Prompt

```
SYSTEM:
Bạn là chuyên gia kiến trúc kiến thức. Đã đọc xong tất cả ghi chú.

USER:
Tạo Course Map cho khoá "{course_name}".

Bài học:
{lesson_list}

Key concepts:
{concepts_list}

Tạo file theo format:

# {course_name} — Bản đồ kiến thức

## Sơ đồ cây
(nested list thể hiện cấu trúc)

## Mối liên hệ giữa các bài
(mỗi cặp: [[a]] ↔ [[b]] — lý do chính xác)

## Knowledge Dependencies
(arrow notation: [[a]] → [[b]] → [[c]])
```

---

## 4. Quality Checklist

Sau khi tạo mỗi ghi chú, kiểm tra:

### Lesson Note Checklist

```
□ Tóm tắt có ≥ 3 đoạn?
□ Key concepts có ≥ 3 mục?
□ Mỗi concept có giải thích + ví dụ?
□ Ghi chú chi tiết có ≥ 3 sections?
□ Có timestamp (nếu từ video)?
□ Aha moments có ≥ 2?
□ Cần ứng dụng có ≥ 1?
□ Câu hỏi còn mở có ≥ 1?
□ Wikilinks có lý do liên hệ?
□ Không hallucinate nội dung?
□ Giữ nguyên thuật ngữ tiếng Anh?
□ Đủ sâu để đọc lại là nhớ?
```

### Synthesis Checklist

```
□ Overview: Đọc xong biết khoá dạy gì trong 2 phút?
□ Map: Nhìn vào thấy cấu trúc + liên hệ?
□ Concepts: Nắm được thuật ngữ cốt lõi?
□ Highlights: Biết 3 bài phải xem?
□ Study Guide: Có lộ trình rõ ràng?
□ Questions: Biết khoá thiếu gì?
```

### Wikilink Checklist

```
□ Mọi [[link]] trỏ đúng lesson_id?
□ Mỗi link có lý do liên hệ?
□ Không link chỉ vì cùng khoá?
□ Không link chỉ vì cùng chủ đề rộng?
```

---

## 5. Wikilink Rules (Chi tiết)

### Loại liên hệ được phép

| Loại | Điều kiện | Ví dụ |
|------|-----------|-------|
| **Cùng concept** | Cả 2 bài đề cập cùng khái niệm cụ thể | Bài 2 và 5 đều nói về "long-tail keywords" |
| **Tiền đề** | Bài B cần hiểu Bài A trước | Bài 3 dùng thuật ngữ Bài 1 giải thích |
| **Đối chiếu** | Cùng topic, góc nhìn khác | Bài 4 lý thuyết, Bài 7 thực hành |
| **Bổ sung** | Bài B mở rộng chi tiết ý Bài A | Bài 6 giải thích sâu hơn ý lướt qua ở Bài 2 |
| **Ví dụ minh hoạ** | Bài B có ví dụ cho concept Bài A | Bài 8 có case study cho lý thuyết Bài 3 |

### Loại liên hệ KHÔNG được phép

| Loại | Tại sao |
|------|---------|
| Cùng khoá | Không đủ. Phải có lý do cụ thể. |
| Cùng chủ đề rộng | "Cả hai nói về marketing" — quá chung. |
| Cùng section | Nếu cùng 1 bài, không cần link. |
| Không rõ lý do | Nếu không giải thích được tại sao link → không link. |

### Format wikilink

```markdown
# ĐÚNG
Liên quan đến [[02-keyword-research]] vì bài này mở rộng kỹ thuật
long-tail keywords được giới thiệu ở Bài 2.

Bổ sung cho [[05-technical-seo]] khi nói về site speed optimization.

# SAI
Xem thêm [[02-keyword-research]].
→ Không có lý do.

Liên quan [[03-content-marketing]].
→ "Liên quan" không đủ cụ thể.
```

---

## 6. Error Handling

| Tình huống | Xử lý |
|------------|-------|
| normalized/ không tồn tại | Báo user chạy extraction trước |
| Bài học quá dài (>100k chars) | Chia đôi, phân tích từng phần |
| Bài học quá ngắn (<100 chars) | Ghi chú tối thiểu, đánh dấu "nội dung ít" |
| Không hiểu ngôn ngữ | Ghi chú bằng ngôn ngữ gốc, dịch những gì có thể |
| Video không có nội dung (intro, outro) | Ghi "Bài này chỉ là intro/outro, không có nội dung học" |
| Wikilink target không tồn tại | Sửa link hoặc xoá |

---

## 7. Output Location

```
output/{course-name}/
├── normalized/          # Tạo bởi Python CLI
│   ├── course.json
│   ├── lessons/
│   └── supplementary/
├── notes/               # Tạo bởi Skill
│   ├── 00-course-overview.md
│   ├── 00-course-map.md
│   ├── 00-key-concepts.md
│   ├── 00-highlights.md
│   ├── 00-study-guide.md
│   ├── 00-questions.md
│   ├── lessons/
│   │   ├── 01-introduction.md
│   │   └── ...
│   └── html/            # Tạo bởi Skill hoặc Code
│       ├── index.html
│       └── lessons/
└── manifest.json        # Tạo bởi Python CLI
```

---

*Skill design cần user duyệt trước khi viết SKILL.md.*
