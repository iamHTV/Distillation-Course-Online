import os, sys, json, glob, fitz, easyocr, numpy as np, traceback
from PIL import Image
os.environ['PYTHONIOENCODING'] = 'utf-8'

COURSE_DIR = sys.argv[1]
OUTPUT_DIR = os.path.join(COURSE_DIR, '_distilled', 'extracted')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Check existing extracted files
existing = set()
for f in os.listdir(OUTPUT_DIR):
    if f.endswith('.txt') and not f.startswith('_'):
        existing.add(f)
print(f'{len(existing)} files already extracted', flush=True)

print('Loading OCR model...', flush=True)
reader = easyocr.Reader(['en'], gpu=False, verbose=False)
print('Model loaded.', flush=True)

pdfs = sorted(glob.glob(os.path.join(COURSE_DIR, '**', '*.pdf'), recursive=True))
print(f'Found {len(pdfs)} PDFs\n', flush=True)

results = {}
skipped = 0
for idx, pdf_path in enumerate(pdfs):
    rel = os.path.relpath(pdf_path, COURSE_DIR)
    safe = rel.replace(os.sep, '_').replace('/', '_').replace('.pdf', '.txt')
    if safe in existing:
        skipped += 1
        continue
    print(f'[{idx+1}/{len(pdfs)}] {rel} ... ', end='', flush=True)
    try:
        doc = fitz.open(str(pdf_path))
        pc = doc.page_count
        texts = []
        for pn in range(pc):
            page = doc.load_page(pn)
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
            arr = np.array(img)
            res = reader.readtext(arr, detail=0)
            t = ' '.join(res)
            if t.strip():
                texts.append(t)
        doc.close()
        full = '\n\n'.join(texts)
        with open(os.path.join(OUTPUT_DIR, safe), 'w', encoding='utf-8') as f:
            f.write(full)
        results[rel] = {'status': 'ok', 'chars': len(full), 'pages': pc}
        print(f'OK ({len(full)} chars)', flush=True)
    except Exception as e:
        traceback.print_exc()
        results[rel] = {'status': 'error', 'error': str(e)}
        print(f'ERROR: {e}', flush=True)

print(f'\nSkipped: {skipped}, New: {len(results)}', flush=True)
