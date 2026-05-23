"""Auto-run batch extraction with resume. Run until all files done."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from pathlib import Path
from course_distiller.batch_extractor import BatchExtractor, format_ram_status
from course_distiller.scanner import scan_course

COURSE_PATH = r'D:/KNOWLEDGE/Courses/MMO/Phân loại/ENGAGEMENT_Engine_Challenge_Training_SLENDERMAN_BBHF'

def main():
    path = Path(COURSE_PATH)
    manifest = scan_course(path)

    # Filter out already-completed files
    # A video is complete if .srt + .txt exist AND no .progress.json
    pending = []
    for entry in manifest.files:
        if entry.file_type in ('video', 'audio'):
            fpath = path / entry.path
            srt = fpath.with_suffix('.srt')
            txt = fpath.with_suffix('.txt')
            prog = fpath.with_suffix('.progress.json')
            if srt.exists() and txt.exists() and not prog.exists():
                print(f'  ⏭️ Already done: {entry.name}')
                continue
        pending.append(entry)

    if not pending:
        print('✅ All files already extracted!')
        return

    print(f'\n📋 Pending: {len(pending)} files')
    for p in pending:
        print(f'  - {p.name}')

    # Process each video one at a time (for memory safety)
    for entry in pending:
        print(f'\n{"="*50}')
        print(f'🎬 Processing: {entry.name}')
        print(f'{"="*50}')

        # Create a manifest with just this one file
        single_manifest = scan_course(path)
        single_manifest.files = [entry]

        batch = BatchExtractor(
            manifest=single_manifest,
            whisper_model='tiny',
            ram_threshold_mb=800,
        )

        # Run in a loop — if it fails due to timeout/OOM, resume
        max_retries = 10
        for attempt in range(max_retries):
            try:
                results = batch.run(resume=True)
                if results and not results[0].error:
                    print(f'  ✅ Done: {entry.name}')
                    break
                elif results and results[0].error:
                    print(f'  ⚠️ Error: {results[0].error}, will retry...')
                    continue
            except MemoryError:
                print(f'  ⚠️ OOM, waiting 30s then retry...')
                import time, gc
                time.sleep(30)
                gc.collect()
            except Exception as e:
                print(f'  ⚠️ Error: {e}, will retry...')
                import time
                time.sleep(5)

    # Final summary
    print(f'\n{"="*50}')
    print(f'📊 Final Summary')
    print(f'{"="*50}')
    for entry in manifest.files:
        if entry.file_type in ('video', 'audio'):
            fpath = path / entry.path
            srt = fpath.with_suffix('.srt')
            txt = fpath.with_suffix('.txt')
            prog = fpath.with_suffix('.progress.json')
            if srt.exists() and txt.exists() and not prog.exists():
                srt_size = srt.stat().st_size
                txt_size = txt.stat().st_size
                print(f'  ✅ {entry.name}: srt={srt_size//1024}KB, txt={txt_size//1024}KB')
            elif prog.exists():
                import json
                with open(prog) as f:
                    data = json.load(f)
                segs = data.get('segments', [])
                mins = segs[-1]['end']/60 if segs else 0
                print(f'  ⏳ {entry.name}: {len(segs)} segments, {mins:.0f} min (partial)')
            else:
                print(f'  ❌ {entry.name}: not started')

if __name__ == '__main__':
    main()
