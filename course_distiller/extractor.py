"""Stage 2: Extract content from various file types."""

import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from course_distiller.whisper_engine import WhisperEngine, read_subtitle_file


@dataclass
class ExtractedContent:
    """Content extracted from a single file."""
    source_path: str
    source_type: str       # video | audio | document | image | code | notebook
    file_name: str
    content: str           # Extracted text
    metadata: dict = field(default_factory=dict)  # Extra info (duration, language, etc.)
    extraction_method: str = ""  # whisper | subtitle | pymupdf | docx | pptx | ocr | raw
    error: Optional[str] = None


class ContentExtractor:
    """Extract text content from various file types."""

    def __init__(self, whisper_engine: Optional[WhisperEngine] = None):
        self.whisper = whisper_engine or WhisperEngine()

    def extract(self, file_path: str | Path, file_type: str, subtitle_path: str | Path = None) -> ExtractedContent:
        """Extract content from a file based on its type."""
        file_path = Path(file_path)

        dispatch = {
            "video": self._extract_video,
            "audio": self._extract_audio,
            "document": self._extract_document,
            "image": self._extract_image,
            "code": self._extract_code,
            "notebook": self._extract_notebook,
        }

        extractor = dispatch.get(file_type, self._extract_unknown)

        try:
            if file_type in ("video", "audio") and subtitle_path:
                # Try reading existing subtitle first
                sub_text = read_subtitle_file(subtitle_path)
                if sub_text:
                    return ExtractedContent(
                        source_path=str(file_path),
                        source_type=file_type,
                        file_name=file_path.name,
                        content=sub_text,
                        extraction_method="subtitle",
                        metadata={"subtitle_source": str(subtitle_path)},
                    )

            return extractor(file_path)
        except Exception as e:
            return ExtractedContent(
                source_path=str(file_path),
                source_type=file_type,
                file_name=file_path.name,
                content="",
                extraction_method="error",
                error=str(e),
            )

    def _extract_video(self, file_path: Path) -> ExtractedContent:
        """Extract subtitle text from video using Whisper."""
        result = self.whisper.transcribe(file_path)
        return ExtractedContent(
            source_path=str(file_path),
            source_type="video",
            file_name=file_path.name,
            content=result["full_text"],
            extraction_method="whisper",
            metadata={
                "language": result["language"],
                "duration": result["duration"],
                "segments_count": len(result["segments"]),
                "segments": result["segments"],  # Keep for timestamp reference
            },
        )

    def _extract_audio(self, file_path: Path) -> ExtractedContent:
        """Extract text from audio using Whisper."""
        result = self.whisper.transcribe(file_path)
        return ExtractedContent(
            source_path=str(file_path),
            source_type="audio",
            file_name=file_path.name,
            content=result["full_text"],
            extraction_method="whisper",
            metadata={
                "language": result["language"],
                "duration": result["duration"],
                "segments_count": len(result["segments"]),
                "segments": result["segments"],
            },
        )

    def _extract_document(self, file_path: Path) -> ExtractedContent:
        """Extract text from documents (PDF, DOCX, PPTX, TXT, MD)."""
        ext = file_path.suffix.lower()

        if ext == ".pdf":
            return self._extract_pdf(file_path)
        elif ext == ".docx":
            return self._extract_docx(file_path)
        elif ext == ".pptx":
            return self._extract_pptx(file_path)
        elif ext in (".txt", ".md", ".rst"):
            return self._extract_text(file_path)
        else:
            return ExtractedContent(
                source_path=str(file_path),
                source_type="document",
                file_name=file_path.name,
                content="",
                extraction_method="unsupported",
                error=f"Unsupported document type: {ext}",
            )

    def _extract_pdf(self, file_path: Path) -> ExtractedContent:
        """Extract text from PDF using PyMuPDF."""
        import fitz  # pymupdf
        doc = fitz.open(str(file_path))
        pages = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                pages.append(f"--- Page {page_num + 1} ---\n{text}")
        doc.close()
        return ExtractedContent(
            source_path=str(file_path),
            source_type="document",
            file_name=file_path.name,
            content="\n\n".join(pages),
            extraction_method="pymupdf",
            metadata={"pages": len(doc)},
        )

    def _extract_docx(self, file_path: Path) -> ExtractedContent:
        """Extract text from DOCX."""
        from docx import Document as DocxDocument
        doc = DocxDocument(str(file_path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

        # Also extract tables
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    paragraphs.append(" | ".join(cells))

        return ExtractedContent(
            source_path=str(file_path),
            source_type="document",
            file_name=file_path.name,
            content="\n\n".join(paragraphs),
            extraction_method="python-docx",
        )

    def _extract_pptx(self, file_path: Path) -> ExtractedContent:
        """Extract text from PPTX (slides + notes)."""
        from pptx import Presentation
        prs = Presentation(str(file_path))
        slides_text = []

        for i, slide in enumerate(prs.slides, 1):
            slide_parts = [f"--- Slide {i} ---"]

            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            slide_parts.append(text)
                if shape.has_table:
                    for row in shape.table.rows:
                        cells = [cell.text.strip() for cell in row.cells]
                        if any(cells):
                            slide_parts.append(" | ".join(cells))

            # Speaker notes
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    slide_parts.append(f"[Speaker Notes: {notes}]")

            slides_text.append("\n".join(slide_parts))

        return ExtractedContent(
            source_path=str(file_path),
            source_type="document",
            file_name=file_path.name,
            content="\n\n".join(slides_text),
            extraction_method="python-pptx",
            metadata={"slides": len(prs.slides)},
        )

    def _extract_text(self, file_path: Path) -> ExtractedContent:
        """Read plain text or markdown files."""
        import chardet
        raw = file_path.read_bytes()
        detected = chardet.detect(raw)
        encoding = detected.get("encoding", "utf-8") or "utf-8"
        content = raw.decode(encoding, errors="replace")

        return ExtractedContent(
            source_path=str(file_path),
            source_type="document",
            file_name=file_path.name,
            content=content,
            extraction_method="raw",
            metadata={"encoding": encoding},
        )

    def _extract_image(self, file_path: Path) -> ExtractedContent:
        """Extract text from image using OCR (Tesseract)."""
        try:
            from PIL import Image
            import pytesseract

            img = Image.open(file_path)
            text = pytesseract.image_to_string(img, lang="eng+vie")

            return ExtractedContent(
                source_path=str(file_path),
                source_type="image",
                file_name=file_path.name,
                content=text.strip(),
                extraction_method="tesseract-ocr",
                metadata={"size": img.size, "mode": img.mode},
            )
        except ImportError:
            return ExtractedContent(
                source_path=str(file_path),
                source_type="image",
                file_name=file_path.name,
                content=f"[Image: {file_path.name} — OCR not available, install pytesseract]",
                extraction_method="skipped",
                error="pytesseract not installed",
            )
        except Exception as e:
            return ExtractedContent(
                source_path=str(file_path),
                source_type="image",
                file_name=file_path.name,
                content="",
                extraction_method="ocr-error",
                error=str(e),
            )

    def _extract_code(self, file_path: Path) -> ExtractedContent:
        """Read code file as-is."""
        import chardet
        raw = file_path.read_bytes()
        detected = chardet.detect(raw)
        encoding = detected.get("encoding", "utf-8") or "utf-8"
        content = raw.decode(encoding, errors="replace")

        return ExtractedContent(
            source_path=str(file_path),
            source_type="code",
            file_name=file_path.name,
            content=content,
            extraction_method="raw",
            metadata={"encoding": encoding, "language": file_path.suffix.lstrip(".")},
        )

    def _extract_notebook(self, file_path: Path) -> ExtractedContent:
        """Extract cells from Jupyter notebook."""
        import nbformat
        with open(file_path, "r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)

        cells_text = []
        for i, cell in enumerate(nb.cells):
            cell_type = cell.cell_type
            source = cell.source.strip()
            if not source:
                continue
            if cell_type == "markdown":
                cells_text.append(f"[Markdown Cell]\n{source}")
            elif cell_type == "code":
                cells_text.append(f"[Code Cell]\n{source}")

        return ExtractedContent(
            source_path=str(file_path),
            source_type="notebook",
            file_name=file_path.name,
            content="\n\n".join(cells_text),
            extraction_method="nbformat",
            metadata={"cells": len(nb.cells)},
        )

    def _extract_unknown(self, file_path: Path) -> ExtractedContent:
        """Attempt to read unknown file as text."""
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            return ExtractedContent(
                source_path=str(file_path),
                source_type="unknown",
                file_name=file_path.name,
                content=content,
                extraction_method="raw-attempt",
            )
        except Exception as e:
            return ExtractedContent(
                source_path=str(file_path),
                source_type="unknown",
                file_name=file_path.name,
                content="",
                extraction_method="failed",
                error=str(e),
            )
