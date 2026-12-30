import pymupdf

from app.services.extract import _clean, extract_pages, has_enough_text
from tests.conftest import make_pdf

BODY = "Photosynthesis converts light energy into chemical energy in plants. " * 4


def test_extract_pages_text_header_footer(tmp_path):
    path = tmp_path / "book.pdf"
    path.write_bytes(make_pdf([BODY, BODY, BODY]))

    pages = extract_pages(path)

    assert [p["pdf_page"] for p in pages] == [1, 2, 3]
    assert "Photosynthesis" in pages[0]["text"]
    assert pages[0]["header_text"] == "Chapter Header"
    assert pages[1]["footer_text"] == "2"
    assert has_enough_text(pages)


def test_blank_pdf_counts_as_scanned(tmp_path):
    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    path = tmp_path / "blank.pdf"
    path.write_bytes(doc.tobytes())

    assert not has_enough_text(extract_pages(path))


def test_clean_removes_nul_characters():
    assert _clean("  hello\x00 world  ") == "hello world"