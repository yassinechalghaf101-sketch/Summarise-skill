#!/usr/bin/env python3
"""
Text extraction from PDF, DOCX, MD, TXT files.
"""

import re
import zipfile
from pathlib import Path


_LEADER_RUN = re.compile(r"(?:^|\n)(?:\s*[.•·]{2,}|\s*[.]{3,})\s*")
_SOFT_HYPHEN = re.compile(r"(\w)-(\n)(\w)")
_MULTISPACE = re.compile(r"[ \t]+")
_MULTINEWLINE = re.compile(r"\n{3,}")


def _normalize_extracted_text(text: str) -> str:
    """Normalize extracted PDF/DOCX text into clean paragraphs.

    - Join lines that don't end with sentence-ending punctuation
    - Strip leader/separator runs (PDF dot leaders, bullets)
    - Remove soft hyphens at line breaks
    - Collapse multiple spaces and excessive newlines
    """
    # Strip leader runs (e.g., "..........." from PDF tables)
    text = _LEADER_RUN.sub("\n", text)
    # Rejoin soft-hyphenated words split across lines
    text = _SOFT_HYPHEN.sub(r"\1\3", text)
    # Join lines that don't end with . ! ? : or are very short
    lines = text.split("\n")
    joined = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if joined and joined[-1] != "":
                joined.append("")
            continue
        if joined and not _looks_like_sentence_end(joined[-1]) and len(joined[-1]) > 2:
            joined[-1] = joined[-1].rstrip() + " " + stripped
        else:
            joined.append(stripped)
    text = "\n".join(joined)
    # Collapse spaces and excessive newlines
    text = _MULTISPACE.sub(" ", text)
    text = _MULTINEWLINE.sub("\n\n", text)
    return text.strip()


def _looks_like_sentence_end(s: str) -> bool:
    """Check if string ends with sentence-ending punctuation."""
    s = s.rstrip()
    if not s:
        return False
    return s[-1] in ".!?:" or (len(s) >= 2 and s[-2:] in ("...", ".."))


def docx_text(path):
    """Extract text from DOCX, including text-box/shape content only."""
    import docx
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text.strip().replace("\n", " / ") for c in row.cells))
    # Critical: python-docx skips text boxes and shapes — pull ONLY those from raw XML
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    # Extract text from w:txbxContent (text boxes) and w:txbx (floating shapes)
    from xml.etree import ElementTree as ET
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    root = ET.fromstring(xml)
    tb_parts = []
    for txbx in root.iter(W + "txbxContent"):
        txt = "".join(t.text or "" for t in txbx.iter(W + "t")).strip()
        if txt and txt not in tb_parts:
            tb_parts.append(txt)
    if tb_parts:
        parts.append("[TEXT BOX CONTENT]\n" + "\n".join(tb_parts))
    return _normalize_extracted_text("\n".join(parts))


def pdf_text(path):
    """Extract text from PDF."""
    from pypdf import PdfReader
    parts = []
    reader = PdfReader(path)
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    return _normalize_extracted_text("\n".join(parts))


def txt_text(path):
    """Extract text from TXT/MD files."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def extract_text(path):
    """Extract text from a document file. Returns (text, format_name)."""
    ext = path.suffix.lower()
    if ext == ".docx":
        return docx_text(path), "DOCX"
    elif ext == ".pdf":
        return pdf_text(path), "PDF"
    elif ext in (".txt", ".md"):
        return txt_text(path), "TXT/MD"
    else:
        raise ValueError(f"Unsupported format '{ext or '(none)'}'. Supported: .pdf, .docx, .md, .txt")