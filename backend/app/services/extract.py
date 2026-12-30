import logging
import uuid

import pymupdf

from app.db import SessionLocal
from app.models import Document, Page
from app.storage import resolve_path

logger = logging.getLogger(__name__)

HEADER_FRACTION = 0.10  # top 10% of the page counts as header zone
FOOTER_FRACTION = 0.10  # bottom 10% counts as footer zone
MIN_AVG_CHARS_PER_PAGE = 50  # below this we assume a scanned PDF


class ExtractionError(Exception):
    """An error whose message is safe to show to the user."""


def _clean(text: str) -> str:
    # Postgres cannot store NUL characters, and some PDFs contain them
    return text.replace("\x00", "").strip()


def extract_pages(path) -> list[dict]:
    pages: list[dict] = []
    with pymupdf.open(path) as pdf:
        if pdf.needs_pass:
            raise ExtractionError("This PDF is password protected.")
        for number, page in enumerate(pdf, start=1):
            height = page.rect.height
            header: list[str] = []
            footer: list[str] = []
            for x0, y0, x1, y1, block_text, _no, block_type in page.get_text("blocks", sort=True):
                if block_type != 0:  # 0 = text, 1 = image
                    continue
                block_text = _clean(block_text)
                if not block_text:
                    continue
                if y1 <= height * HEADER_FRACTION:
                    header.append(block_text)
                elif y0 >= height * (1 - FOOTER_FRACTION):
                    footer.append(block_text)
            pages.append(
                {
                    "pdf_page": number,
                    "text": _clean(page.get_text("text", sort=True)),
                    "header_text": "\n".join(header) or None,
                    "footer_text": "\n".join(footer) or None,
                }
            )
    return pages


def has_enough_text(pages: list[dict]) -> bool:
    if not pages:
        return False
    total = sum(len(p["text"]) for p in pages)
    return total / len(pages) >= MIN_AVG_CHARS_PER_PAGE


def process_document(document_id: uuid.UUID) -> None:
    """Background task: extract all pages. Uses its own DB session because
    the request's session is closed once the response is sent."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
        if doc is None:
            return
        try:
            pages = extract_pages(resolve_path(doc.file_path))
            if not has_enough_text(pages):
                raise ExtractionError(
                    "No readable text found. This looks like a scanned PDF; OCR is not supported yet."
                )
            db.add_all([Page(document_id=doc.id, **p) for p in pages])
            doc.page_count = len(pages)
            doc.status = "extracted"
            doc.error = None
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.exception("Extraction failed for document %s", document_id)
            doc = db.get(Document, document_id)
            doc.status = "failed"
            doc.error = str(exc) if isinstance(exc, ExtractionError) else "Could not read this PDF file."
            db.commit()