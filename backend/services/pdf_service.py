"""
PDF Service — extract text from uploaded PDF files.
Uses PyPDF2 for text extraction.
"""
from __future__ import annotations
from pathlib import Path

from PyPDF2 import PdfReader


def extract_pdf_text(pdf_path: str, max_pages: int = 200) -> str:
    """Extract all text content from a PDF file.
    
    Returns concatenated text from all pages, separated by page markers.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    reader = PdfReader(str(path))
    pages_text = []

    for i, page in enumerate(reader.pages[:max_pages]):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            pages_text.append(text)

    return "\n\n".join(pages_text)


def get_pdf_metadata(pdf_path: str) -> dict:
    """Extract PDF metadata (title, author, page count)."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    reader = PdfReader(str(path))
    info = reader.metadata or {}
    return {
        "page_count": len(reader.pages),
        "title": str(info.get("/Title", "")) if info.get("/Title") else "",
        "author": str(info.get("/Author", "")) if info.get("/Author") else "",
    }
