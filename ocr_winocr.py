import os, sys, glob, fitz, asyncio, winocr
from PIL import Image
os.environ['PYTHONIOENCODING'] = 'utf-8'

COURSE_DIR = sys.argv[1]
OUTPUT_DIR = os.path.join(COURSE_DIR, '_distilled', 'extracted')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Check existing
existing = set()
for f in os.listdir(OUTPUT_DIR):
    if f.endswith('.txt') and not f.startswith('_'):
        existing.add(f)
print(f'{len(existing)} files already extracted', flush=True)

async def ocr_page(img):
    result = await winocr.recognize_pil(img, 'en')
    return result.text

async def process_pdf(pdf_path, rel, safe):
    doc = fitz.open(str(pdf_path))
    pc = doc.page_count
    texts = []
    for pn in range(pc):
        page = doc.load_page(pn)
        pix = page.get_pixmap(dpi=150)
        img = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
        t = await ocr_page(img)
        if t.strip():
            texts.append(t)
    doc.close()
    full = '\n\n'.join(texts)
    with open(os.path.join(OUTPUT_DIR, safe), 'w', encoding='utf-8') as f:
        f.write(full)
    return len(full), pc

async def main():
    pdfs = sorted(glob.glob(os.path.join(COURSE_DIR, '**', '*.pdf'), recursive=True))
    print(f'Found {len(pdfs)} PDFs\n', flush=True)
    
    done = 0
    for idx, pdf_path in enumerate(pdfs):
        rel = os.path.relpath(pdf_path, COURSE_DIR)
        safe = rel.replace(os.sep, '_').replace('/', '_').replace('.pdf', '.txt')
        if safe in existing:
            continue
        print(f'[{idx+1}/{len(pdfs)}] {rel} ... ', end='', flush=True)
        try:
            chars, pages = await process_pdf(pdf_path, rel, safe)
            print(f'OK ({chars} chars, {pages}p)', flush=True)
            done += 1
        except Exception as e:
            print(f'ERROR: {e}', flush=True)
    
    print(f'\nNew: {done}, Total: {len(existing) + done}', flush=True)

asyncio.run(main())
