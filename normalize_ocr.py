import os, sys, json, glob

COURSE_DIR = sys.argv[1]
EXTRACTED = os.path.join(COURSE_DIR, '_distilled', 'extracted')
NORMALIZED = os.path.join(COURSE_DIR, '_distilled', 'normalized')
LESSONS = os.path.join(NORMALIZED, 'lessons')
os.makedirs(LESSONS, exist_ok=True)

# Chapter mapping
chapters = {
    '1. Introduction': 'Introduction',
    '2. PART 1 - READING REALITY': 'Part 1 - Reading Reality',
    '3. PART 2 - IMPRINTING REALITY': 'Part 2 - Imprinting Reality',
    '4. PART 3 - BENDING REALITY': 'Part 3 - Bending Reality',
    '5. Conclusion': 'Conclusion',
}

# Read all extracted txt files
txts = sorted(glob.glob(os.path.join(EXTRACTED, '*.txt')))
txts = [t for t in txts if not os.path.basename(t).startswith('_')]

lessons = []
for idx, txt_path in enumerate(txts):
    fname = os.path.basename(txt_path).replace('.txt', '')
    # Parse: "1. Introduction_2. What To Expect"
    parts = fname.split('_', 1)
    if len(parts) < 2:
        continue
    chapter_key = parts[0].strip()
    lesson_name = parts[1].strip()
    
    chapter_title = chapters.get(chapter_key, chapter_key)
    
    with open(txt_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    if not content:
        continue
    
    # Create lesson md
    lesson_id = f'{idx+1:02d}'
    md_content = f'''---
id: {lesson_id}
title: "{lesson_name}"
chapter: "{chapter_title}"
source: "OCR from PDF"
---

# {lesson_name}

**Chapter:** {chapter_title}

---

{content}
'''
    
    safe_name = f'{lesson_id}-{fname.replace(os.sep, "-").replace("/", "-")}.md'
    out_path = os.path.join(LESSONS, safe_name)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    
    lessons.append({
        'id': lesson_id,
        'title': lesson_name,
        'chapter': chapter_title,
        'file': safe_name,
        'chars': len(content),
    })

# Create course.json
course = {
    'title': 'CopyPreneur: 7 Figure Builds',
    'author': 'Tej Dosa',
    'chapters': list(chapters.values()),
    'total_lessons': len(lessons),
    'lessons': lessons,
}

with open(os.path.join(NORMALIZED, 'course.json'), 'w', encoding='utf-8') as f:
    json.dump(course, f, indent=2, ensure_ascii=False)

print(f'Created {len(lessons)} lesson files in {LESSONS}')
print(f'course.json saved to {NORMALIZED}')
