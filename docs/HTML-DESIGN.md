# Course Distiller — HTML Render Design

> Spec cho HTML output.

---

## 1. Layout

```
┌──────────────────────────────────────────────────────────────────┐
│                                                                   │
│  ┌─────────────┐  ┌────────────────────────────────────────────┐ │
│  │  SIDEBAR    │  │  MAIN CONTENT                              │ │
│  │  280px      │  │                                            │ │
│  │             │  │  # Lesson Title                            │ │
│  │  📚 Course  │  │  ─────────────────                          │ │
│  │             │  │                                            │ │
│  │  ── Core ── │  │  ## Tóm tắt chính                         │ │
│  │  ▸ Overview │  │  Lorem ipsum dolor sit amet...            │ │
│  │  ▸ Map      │  │                                            │ │
│  │  ▸ Concepts │  │  ## Key Concepts                          │ │
│  │  ▸ Highlights│ │  ### SEO (Search Engine Optimization)     │ │
│  │  ▸ Guide    │  │  Giải thích...                            │ │
│  │  ▸ Questions│  │                                            │ │
│  │             │  │  ## Ghi chú chi tiết                      │ │
│  │  ── Lessons──│ │  ### [00:00 - 05:30] Intro                │ │
│  │  ▸ 01. Intro│  │  - Point 1                                │ │
│  │  ▸ 02. SEO  │  │  - Point 2                                │ │
│  │  ▸ 03. Adv  │  │                                            │ │
│  │  ▸ 04. ...  │  │  ## 💡 Aha Moments                       │ │
│  │  ▸ 05. ...  │  │  - Insight 1                              │ │
│  │             │  │  - Insight 2                              │ │
│  │             │  │                                            │ │
│  │             │  │  ## 🔗 Liên hệ                           │ │
│  │             │  │  → [[02-marketing-basics]]                │ │
│  │             │  │                                            │ │
│  └─────────────┘  └────────────────────────────────────────────┘ │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

---

## 2. Components

### 2.1 Sidebar

```html
<nav class="sidebar">
  <div class="sidebar-header">
    <h3>📚 {Course Name}</h3>
  </div>

  <div class="nav-section">
    <div class="nav-section-title">── Overview ──</div>
    <a class="nav-link" href="00-course-overview.html">Tổng quan</a>
    <a class="nav-link" href="00-course-map.html">Bản đồ kiến thức</a>
    <a class="nav-link" href="00-key-concepts.html">Key Concepts</a>
    <a class="nav-link" href="00-highlights.html">Highlights</a>
    <a class="nav-link" href="00-study-guide.html">Lộ trình học</a>
    <a class="nav-link" href="00-questions.html">Câu hỏi còn mở</a>
  </div>

  <div class="nav-section">
    <div class="nav-section-title">── Lessons ──</div>
    <a class="nav-link" href="lessons/01-introduction.html">
      <span class="lesson-num">01</span> Introduction
    </a>
    <a class="nav-link active" href="lessons/02-marketing-basics.html">
      <span class="lesson-num">02</span> Marketing Basics
    </a>
    <!-- ... -->
  </div>
</nav>
```

**Behavior:**
- Active page: highlighted with accent color
- Hover: subtle background change
- Click: navigate to that page
- Scroll: sidebar fixed, content scrolls independently

### 2.2 Main Content

```html
<main class="content">
  <article class="lesson">
    <header class="lesson-header">
      <h1>{Lesson Title}</h1>
      <div class="lesson-meta">
        <span class="source">📄 Source: 02-marketing-basics.mp4</span>
        <span class="duration">⏱️ 25:30</span>
        <span class="importance">⭐⭐⭐</span>
      </div>
    </header>

    <section class="summary">
      <h2>Tóm tắt chính</h2>
      <p>...</p>
    </section>

    <section class="key-concepts">
      <h2>Key Concepts</h2>
      <div class="concept-card">
        <h3>SEO (Search Engine Optimization)</h3>
        <p><strong>Giải thích:</strong> Tối ưu hoá công cụ tìm kiếm...</p>
        <p><strong>Ví dụ:</strong> Khi search "best shoes"...</p>
        <div class="importance">⭐⭐⭐</div>
      </div>
    </section>

    <section class="notes">
      <h2>Ghi chú chi tiết</h2>
      <!-- Timestamps rendered as clickable links -->
      <h3 id="t-0000"><a href="#t-0000">[00:00 - 05:30] Phần mở đầu</a></h3>
      <ul>
        <li>Điểm chính 1</li>
        <li>Điểm chính 2</li>
      </ul>
    </section>

    <section class="insights">
      <h2>💡 Aha Moments</h2>
      <div class="insight-card">
        <p>...</p>
      </div>
    </section>

    <section class="application">
      <h2>🔧 Cần ứng dụng</h2>
      <ul>
        <li>...</li>
      </ul>
    </section>

    <section class="questions">
      <h2>❓ Câu hỏi còn mở</h2>
      <ul>
        <li>...</li>
      </ul>
    </section>

    <section class="links">
      <h2>🔗 Liên hệ</h2>
      <div class="link-card">
        <a href="01-introduction.html">01-introduction</a>
        <span class="link-reason">— vì cả hai đều nói về funnel</span>
      </div>
    </section>

    <section class="rating">
      <h2>⭐ Đánh giá</h2>
      <div class="rating-stars">⭐⭐⭐</div>
      <p>Lý do: Bài này cung cấp foundation cho toàn bộ khoá học.</p>
    </section>
  </article>
</main>
```

### 2.3 Wikilinks trong HTML

```html
<!-- Markdown: Liên quan đến [[02-marketing-basics]] vì... -->
<!-- HTML: -->
<p>Liên quan đến <a href="02-marketing-basics.html" class="wikilink">02-marketing-basics</a> vì...</p>
```

**Wikilink style:**
```css
a.wikilink {
  color: #00d2ff;
  border-bottom: 1px dashed #00d2ff;
  text-decoration: none;
}
a.wikilink:hover {
  background: rgba(0, 210, 255, 0.1);
}
```

---

## 3. Color Scheme

```css
:root {
  /* Sidebar */
  --sidebar-bg: #16213e;
  --sidebar-text: #b0b0b0;
  --sidebar-active: #00d2ff;
  --sidebar-hover: rgba(255, 255, 255, 0.08);

  /* Content */
  --content-bg: #f8f9fa;
  --text-primary: #1a1a2e;
  --text-secondary: #555;
  --text-muted: #888;

  /* Accent */
  --accent: #00d2ff;
  --accent-light: rgba(0, 210, 255, 0.1);

  /* Code */
  --code-bg: #1a1a2e;
  --code-text: #e0e0e0;

  /* Cards */
  --card-bg: #fff;
  --card-border: #e0e0e0;
  --card-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);

  /* Importance */
  --star-color: #ffc107;
}
```

---

## 4. Typography

```css
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
               'Helvetica Neue', Arial, sans-serif;
  line-height: 1.7;
  font-size: 15px;
}

h1 { font-size: 1.8em; font-weight: 700; }
h2 { font-size: 1.4em; font-weight: 600; margin-top: 2em; }
h3 { font-size: 1.15em; font-weight: 600; }

code {
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 0.9em;
}

blockquote {
  border-left: 4px solid var(--accent);
  padding: 0.5em 1em;
  background: var(--accent-light);
  margin: 1em 0;
}
```

---

## 5. Responsive

```css
/* Desktop: sidebar + content */
@media (min-width: 768px) {
  .container { display: flex; }
  .sidebar { width: 280px; position: fixed; height: 100vh; }
  .content { margin-left: 280px; }
}

/* Mobile: stacked, sidebar toggle */
@media (max-width: 767px) {
  .sidebar {
    position: fixed;
    left: -280px;
    transition: left 0.3s;
    z-index: 100;
  }
  .sidebar.open { left: 0; }
  .content { margin-left: 0; }
  .menu-toggle { display: block; }
}
```

---

## 6. Special Components

### 6.1 Concept Card

```css
.concept-card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 8px;
  padding: 1.2em;
  margin: 1em 0;
  box-shadow: var(--card-shadow);
}
.concept-card h3 {
  color: var(--accent);
  margin-bottom: 0.5em;
}
.concept-card .importance {
  color: var(--star-color);
  font-size: 1.2em;
}
```

### 6.2 Insight Card (Aha Moments)

```css
.insight-card {
  background: linear-gradient(135deg, #fff9c4, #fff3e0);
  border-left: 4px solid #ff9800;
  border-radius: 0 8px 8px 0;
  padding: 1em 1.2em;
  margin: 0.8em 0;
}
```

### 6.3 Link Card (Wikilinks)

```css
.link-card {
  display: flex;
  align-items: center;
  gap: 0.5em;
  padding: 0.6em 1em;
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 6px;
  margin: 0.5em 0;
}
.link-card a {
  font-weight: 600;
}
.link-card .link-reason {
  color: var(--text-muted);
  font-size: 0.9em;
}
```

### 6.4 Code Block

```css
pre {
  background: var(--code-bg);
  color: var(--code-text);
  padding: 1.2em;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 0.9em;
  line-height: 1.5;
}
pre code {
  background: none;
  padding: 0;
}
```

### 6.5 Table

```css
table {
  width: 100%;
  border-collapse: collapse;
  margin: 1.5em 0;
}
th {
  background: var(--sidebar-bg);
  color: white;
  padding: 0.8em 1em;
  text-align: left;
  font-weight: 600;
}
td {
  padding: 0.7em 1em;
  border-bottom: 1px solid var(--card-border);
}
tr:nth-child(even) { background: #f5f5f5; }
tr:hover { background: var(--accent-light); }
```

---

## 7. Index Page

```html
<!-- index.html — Entry point -->
<body>
  <div class="container">
    <nav class="sidebar">
      <!-- Same sidebar as other pages -->
    </nav>
    <main class="content">
      <!-- Render 00-course-overview.md content here -->
      <article class="overview">
        <h1>{Course Name} — Tổng quan khoá học</h1>
        <!-- ... overview content ... -->

        <!-- Quick stats -->
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-number">12</div>
            <div class="stat-label">Bài học</div>
          </div>
          <div class="stat-card">
            <div class="stat-number">8.5h</div>
            <div class="stat-label">Tổng thời lượng</div>
          </div>
          <div class="stat-card">
            <div class="stat-number">⭐⭐⭐</div>
            <div class="stat-label">Đánh giá</div>
          </div>
        </div>
      </article>
    </main>
  </div>
</body>
```

```css
.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1em;
  margin: 2em 0;
}
.stat-card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 8px;
  padding: 1.5em;
  text-align: center;
}
.stat-number {
  font-size: 2em;
  font-weight: 700;
  color: var(--accent);
}
.stat-label {
  color: var(--text-muted);
  font-size: 0.9em;
  margin-top: 0.3em;
}
```

---

## 8. File Structure

```
html/
├── index.html                    # Course overview (entry point)
├── 00-course-map.html            # Knowledge map
├── 00-key-concepts.html          # Key concepts index
├── 00-highlights.html            # Highlights
├── 00-study-guide.html           # Study guide
├── 00-questions.html             # Open questions
└── lessons/
    ├── 01-introduction.html
    ├── 02-marketing-basics.html
    ├── 03-advanced-seo.html
    └── ...
```

---

## 9. Generation Method

HTML được tạo bởi AI (trong skill flow):
1. AI đọc markdown notes
2. Convert sang HTML theo template ở trên
3. Inject sidebar navigation
4. Resolve wikilinks → HTML links
5. Save files

Hoặc dùng code:
1. Python script đọc markdown
2. Dùng `markdown` library convert
3. Wrap trong HTML template
4. Inject sidebar
5. Save files

**Khuyến nghị**: AI generate (trong skill) để control tốt hơn. Code render chỉ làm phần boilerplate.

---

*HTML design cần user duyệt trước khi implement.*
