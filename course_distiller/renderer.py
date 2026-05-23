"""Stage 6: Render notes to Markdown + HTML with wikilink resolution."""

import re
from pathlib import Path
from typing import Optional


def resolve_wikilinks(content: str, lesson_id_map: dict[str, str] = None) -> str:
    """Convert [[wikilinks]] to proper markdown links."""
    if not lesson_id_map:
        return content

    def replace_link(match):
        target = match.group(1).strip()
        # Try exact match first
        if target in lesson_id_map:
            return f"[{target}]({lesson_id_map[target]}.md)"
        # Try fuzzy match (lowercase, hyphenated)
        target_clean = target.lower().replace(" ", "-")
        for key, val in lesson_id_map.items():
            if key.lower().replace(" ", "-") == target_clean:
                return f"[{target}]({val}.md)"
        # Keep as-is if no match
        return f"[{target}]({target_clean}.md)"

    return re.sub(r'\[\[([^\]]+)\]\]', replace_link, content)


def build_lesson_id_map(notes_dir: Path) -> dict[str, str]:
    """Build a mapping from lesson title/id to filename."""
    id_map = {}
    for md_file in notes_dir.glob("*.md"):
        lesson_id = md_file.stem
        id_map[lesson_id] = lesson_id

        # Also extract title from first H1
        content = md_file.read_text(encoding="utf-8", errors="replace")
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if title_match:
            title = title_match.group(1).strip()
            id_map[title] = lesson_id

    return id_map


def render_markdown(notes_dir: Path, output_dir: Path):
    """Resolve wikilinks in all markdown notes."""
    lesson_map = build_lesson_id_map(notes_dir)

    for md_file in notes_dir.glob("*.md"):
        content = md_file.read_text(encoding="utf-8", errors="replace")
        resolved = resolve_wikilinks(content, lesson_map)
        md_file.write_text(resolved, encoding="utf-8")

    # Also resolve in synthesis files
    for md_file in output_dir.glob("00-*.md"):
        content = md_file.read_text(encoding="utf-8", errors="replace")
        resolved = resolve_wikilinks(content, lesson_map)
        md_file.write_text(resolved, encoding="utf-8")


def render_html(output_dir: Path):
    """Convert all markdown notes to HTML with navigation."""
    try:
        import markdown
    except ImportError:
        print("  ⚠️ 'markdown' package not installed, skipping HTML render")
        return

    notes_dir = output_dir / "notes"
    html_dir = output_dir / "html"
    html_dir.mkdir(parents=True, exist_ok=True)

    # Collect all markdown files
    md_files = sorted(notes_dir.glob("**/*.md"))

    # Build navigation
    nav_items = []
    for md_file in md_files:
        rel = md_file.relative_to(notes_dir)
        nav_name = md_file.stem
        if md_file.stem.startswith("00-"):
            nav_name = md_file.stem.replace("00-", "").replace("-", " ").title()
        nav_items.append((str(rel), nav_name))

    for md_file in md_files:
        content = md_file.read_text(encoding="utf-8", errors="replace")

        # Remove frontmatter
        content = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)

        # Convert to HTML
        html_content = markdown.markdown(
            content,
            extensions=["fenced_code", "tables", "toc", "codehilite"],
        )

        # Build page
        rel_path = md_file.relative_to(notes_dir)
        nav_html = _build_nav(nav_items, str(rel_path))

        page_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{md_file.stem} — Course Notes</title>
    <style>
{_get_css()}
    </style>
</head>
<body>
    <div class="container">
        <nav class="sidebar">
            <h3>📚 Course Notes</h3>
            {nav_html}
        </nav>
        <main class="content">
            {html_content}
        </main>
    </div>
</body>
</html>"""

        html_file = html_dir / rel_path.with_suffix(".html")
        html_file.parent.mkdir(parents=True, exist_ok=True)
        html_file.write_text(page_html, encoding="utf-8")

    # Generate index.html
    _generate_index_html(nav_items, html_dir, notes_dir)

    print(f"  🌐 HTML rendered to: {html_dir}")


def _build_nav(items: list[tuple[str, str]], current: str) -> str:
    """Build HTML navigation."""
    links = []
    for path, name in items:
        active = " active" if path == current else ""
        html_path = Path(path).with_suffix(".html")
        links.append(f'<a class="nav-link{active}" href="{html_path}">{name}</a>')
    return "\n".join(links)


def _generate_index_html(nav_items, html_dir: Path, notes_dir: Path):
    """Generate index.html with overview."""
    overview_html = ""
    overview_file = notes_dir / "00-course-overview.md"
    if overview_file.exists():
        import markdown
        content = overview_file.read_text(encoding="utf-8", errors="replace")
        content = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
        overview_html = markdown.markdown(content, extensions=["fenced_code", "tables"])

    nav_html = _build_nav(nav_items, "")

    index_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Course Notes</title>
    <style>
{_get_css()}
    </style>
</head>
<body>
    <div class="container">
        <nav class="sidebar">
            <h3>📚 Course Notes</h3>
            {nav_html}
        </nav>
        <main class="content">
            {overview_html if overview_html else "<h1>Course Notes</h1><p>Select a lesson from the sidebar.</p>"}
        </main>
    </div>
</body>
</html>"""

    (html_dir / "index.html").write_text(index_html, encoding="utf-8")


def _get_css() -> str:
    return """
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
           color: #1a1a2e; background: #f8f9fa; line-height: 1.7; }
    .container { display: flex; min-height: 100vh; }
    .sidebar { width: 280px; background: #16213e; color: #e0e0e0; padding: 20px;
               position: fixed; height: 100vh; overflow-y: auto; }
    .sidebar h3 { color: #00d2ff; margin-bottom: 20px; font-size: 1.1em; }
    .nav-link { display: block; color: #b0b0b0; text-decoration: none; padding: 8px 12px;
                border-radius: 6px; margin-bottom: 4px; font-size: 0.9em;
                transition: all 0.2s; }
    .nav-link:hover { background: rgba(255,255,255,0.1); color: #fff; }
    .nav-link.active { background: rgba(0,210,255,0.2); color: #00d2ff; }
    .content { margin-left: 280px; padding: 40px 60px; max-width: 900px; }
    h1 { color: #16213e; font-size: 2em; margin-bottom: 16px; border-bottom: 3px solid #00d2ff;
         padding-bottom: 8px; }
    h2 { color: #1a1a2e; font-size: 1.5em; margin: 24px 0 12px; }
    h3 { color: #333; font-size: 1.2em; margin: 20px 0 8px; }
    p { margin-bottom: 12px; }
    code { background: #e8e8e8; padding: 2px 6px; border-radius: 4px; font-size: 0.9em; }
    pre { background: #1a1a2e; color: #e0e0e0; padding: 16px; border-radius: 8px;
          overflow-x: auto; margin: 16px 0; }
    pre code { background: none; color: inherit; }
    blockquote { border-left: 4px solid #00d2ff; padding: 8px 16px; margin: 16px 0;
                 background: rgba(0,210,255,0.05); color: #555; }
    table { border-collapse: collapse; width: 100%; margin: 16px 0; }
    th, td { border: 1px solid #ddd; padding: 10px 14px; text-align: left; }
    th { background: #16213e; color: white; }
    tr:nth-child(even) { background: #f2f2f2; }
    a { color: #00d2ff; text-decoration: none; }
    a:hover { text-decoration: underline; }
    ul, ol { margin: 8px 0 8px 24px; }
    li { margin-bottom: 4px; }
    """
