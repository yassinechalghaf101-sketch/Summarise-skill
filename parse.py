#!/usr/bin/env python3
"""
Document parsing: section splitting, chunking, field parsing, ordered sequence detection.
"""

import re


# ── Field parsing ────────────────────────────────────────────────────────

FIELD_NAMES = ["eli5", "analogy", "under_hood", "where_breaks", "teach_back"]

# Marker text that actually appears in source documents, mapped to field name
FIELD_MARKERS = {
    "eli5": "ELI5",
    "analogy": "Analogy",
    "under_hood": "Under the hood",
    "where_breaks": "Where it breaks",
    "teach_back": "Teach back",
}


def parse_fields_from_brief(brief_text):
    """Parse a brief text into the five concept-card fields.

    Expected markers: ELI5:, Analogy:, Under the hood:, Where it breaks:, Teach back:
    If markers aren't found, falls back to simple sentence splitting.
    Returns (fields, has_markers).
    """
    fields = {name: "" for name in FIELD_NAMES}

    # Marker-based parsing: find each marker, capture until the next marker
    marker_pattern = "|".join(re.escape(m) for m in FIELD_MARKERS.values())
    found = 0
    for name in FIELD_NAMES:
        marker = FIELD_MARKERS[name]
        pattern = rf"{re.escape(marker)}\s*:\s*(.+?)(?=\n\s*(?:{marker_pattern})\s*:|\Z)"
        match = re.search(pattern, brief_text, re.DOTALL | re.IGNORECASE)
        if match:
            fields[name] = match.group(1).strip()
            found += 1
    has_markers = found >= 2

    # Fallback: if no markers, extract one honest summary instead of inventing 5 fields
    if not has_markers:
        # Take the first substantial paragraph or first ~400 chars as summary
        paragraphs = [p.strip() for p in brief_text.split("\n\n") if p.strip()]
        if paragraphs:
            fields["summary"] = paragraphs[0][:400]
        else:
            # Fall back to first 400 chars of text
            fields["summary"] = brief_text.strip()[:400]

    return fields, has_markers


# ── Section splitting ────────────────────────────────────────────────────

_LABEL_ONLY = re.compile(
    r"^(?:subject|name|date|score|marks?|time|page|cohort|classroom|grade|"
    r"student(?:\s*id)?|id)\s*:$",
    re.IGNORECASE,
)


def _clean_heading(heading, body):
    """A form label is not a section title; fall back to the first real line."""
    heading = heading.strip()
    if heading and not _LABEL_ONLY.match(heading):
        return heading
    for line in body.splitlines():
        line = line.strip()
        words = line.split()
        if ":" in line or not 3 <= len(line) <= 60 or len(words) < 2:
            continue
        if re.search(r"(?:\b\w\s){4,}", line):  # letter-spaced PDF text
            continue
        return line
    return ""


def split_sections(corpus_text):
    """Split corpus into sections by heading-like boundaries.

    Handles markdown headings (##), structural numbered headings (1. Chapter ...),
    Title Case: lines, and em-dash separators. Ordinary numbered list items and
    numbered questions are deliberately not treated as headings.
    """
    # Match heading boundaries: capture the heading text
    # Title Case: only match if it looks like a real heading (short, all words capitalized)
    heading_re = re.compile(
        r"^(?:#{1,4}\s+(?P<md>.+)"
        r"|(?P<num>\d+\.\s+(?i:chapter|section|part|unit|lesson)\b.+)"
        r"|(?P<tc>[A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+){0,5}:)"
        r"|(?P<emdash>—)\s*(?P<emtext>.+)?)"
        r"\s*$",
        re.MULTILINE,
    )

    sections = []
    current_title = ""
    current_body = []

    def add(title, body):
        sections.append((_clean_heading(title, body), body))

    for line in corpus_text.split("\n"):
        stripped = line.strip()
        # Skip the "== filename (FMT) ==" provenance header
        if stripped.startswith("==") and stripped.endswith("=="):
            continue
        m = heading_re.match(stripped)
        if m:
            if current_body and "".join(current_body).strip():
                add(current_title, "\n".join(current_body).strip())
            current_title = (
                m.group("md") or m.group("num") or m.group("tc")
                or (m.group("emtext") or "").strip()
            )
            current_body = []
        else:
            current_body.append(line)

    if current_body and "".join(current_body).strip():
        add(current_title, "\n".join(current_body).strip())

    return sections


# ── Chunking ─────────────────────────────────────────────────────────────

_SENTENCE_END = re.compile(r"[.!?][" + re.escape('"\'') + r"]?\s+(?=[A-Z])")
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


def chunk_text(text, max_chars=6000):
    """Split text without dropping content, preferring paragraph then sentence boundaries.

    Never splits inside a question block (if strip_questions is handled upstream).
    Returns list of chunks, each <= max_chars.
    """
    if max_chars < 100:
        raise ValueError("max_chars must be at least 100")
    if len(text) <= max_chars:
        return [text]

    chunks = []
    current = ""

    # First pass: split by paragraph breaks
    paragraphs = _PARAGRAPH_BREAK.split(text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    for paragraph in paragraphs:
        candidate = paragraph if not current else current + "\n\n" + paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        # Paragraph too large: split by sentence boundaries
        while len(paragraph) > max_chars:
            # Find last sentence end within limit
            cut = _find_sentence_cut(paragraph, max_chars)
            if cut < max_chars // 2:
                # Fallback to word boundary
                cut = paragraph.rfind(" ", 0, max_chars + 1)
            if cut < max_chars // 2:
                # Hard cut
                cut = max_chars
            chunks.append(paragraph[:cut].rstrip())
            paragraph = paragraph[cut:].lstrip(" \n")
        current = paragraph

    if current:
        chunks.append(current)
    return chunks


def _find_sentence_cut(text, max_chars):
    """Find the last sentence boundary within max_chars."""
    # Search backwards from max_chars for sentence end
    for match in _SENTENCE_END.finditer(text[:max_chars]):
        pass
    if match:
        return match.end()
    # Fallback to newline
    cut = text.rfind("\n", 0, max_chars + 1)
    if cut > max_chars // 2:
        return cut
    return -1


def iter_section_chunks(corpus_text, max_chars=6000, strip_questions=False):
    """Yield ordered section chunks, retaining the parent heading when split."""
    for heading, body in split_sections(corpus_text):
        if strip_questions:
            body = strip_question_blocks(body)
        chunks = chunk_text(body, max_chars)
        for index, chunk in enumerate(chunks, 1):
            title = heading
            if len(chunks) > 1:
                title = f"{heading or 'Section'} (part {index}/{len(chunks)})"
            yield title, chunk


# ── Question block stripping ─────────────────────────────────────────────

# Explicit and numbered question blocks followed by lettered options/metadata.
QUESTION_BLOCK_RE = re.compile(
    r"^[ \t]*(?:(?:Question\s*)?Q(?:uestion)?\s*\d+\s*[.:)][^\n]*|\d+\s*[.)]\s+[^\n]*[?:])\n"
    r"(?:[ \t]*(?:[A-Da-d]\s*[.)][^\n]*|Answer\s*[:\-][^\n]*|Why\s*[:\-][^\n]*|Explanation\s*[:\-][^\n]*|Level\s*[:\-][^\n]*)\n?)+",
    re.MULTILINE | re.IGNORECASE,
)


def strip_question_blocks(text):
    """Remove question blocks from a section, returning the remaining prose."""
    return QUESTION_BLOCK_RE.sub("", text).strip()


# ── Ordered sequence detection ───────────────────────────────────────────

_SEQ_PATTERNS = [
    # Numbered: "1. Foo\n2. Bar\n3. Baz"
    (re.compile(r"^\s*(\d+)[.)]\s*(.+)$", re.MULTILINE), 1),
    # Lettered: "a) Foo\nb) Bar\nc) Baz"
    (re.compile(r"^\s*([a-z])[.)]\s*(.+)$", re.MULTILINE), 1),
    # Arrow chain: "Foo -> Bar -> Baz" or "Foo → Bar → Baz"
    (re.compile(r"(.+?)\s*(?:->|→)\s*(.+?)\s*(?:->|→)\s*(.+)", re.IGNORECASE), 2),
    # First/then/finally chain
    (re.compile(r"\b(first|step 1|begin)\b.+?\b(then|next|step 2|after)\b.+?\b(finally|last|step 3|end)\b", re.IGNORECASE), 3),
    # Input/process/output pattern
    (re.compile(r"\b(input|start)\b.+?\b(process|transform|compute)\b.+?\b(output|result|end)\b", re.IGNORECASE), 3),
]


def _extract_ordered_sequence(text: str, max_items=3):
    """Find a real ordered sequence in the text.

    Returns list of labels if found, else empty list.
    Labels are actual substrings from the source text.
    """
    if not text:
        return []

    for pattern, kind in _SEQ_PATTERNS:
        match = pattern.search(text)
        if match:
            if kind == 1:
                # Numbered/lettered list - find all matches
                items = pattern.findall(text)
                if len(items) >= 3:
                    return [m[1].strip() for m in items[:max_items]]
            elif kind == 2:
                # Arrow chain - three groups
                return [g.strip() for g in match.groups()[:max_items]]
            elif kind == 3:
                # First/then/finally - extract the three segments
                full = match.group(0)
                parts = re.split(r"\b(?:then|next|step 2|after)\b", full, flags=re.IGNORECASE)
                if len(parts) >= 2:
                    second_split = re.split(r"\b(finally|last|step 3|end)\b", parts[-1], flags=re.IGNORECASE)
                    if len(second_split) >= 2:
                        first = re.sub(r"\b(first|step 1|begin)\b", "", parts[0], flags=re.IGNORECASE).strip()
                        second = second_split[0].strip()
                        third = second_split[1].strip()
                        if all(len(p) > 3 for p in [first, second, third]):
                            return [first[:50], second[:50], third[:50]]
    return []


def _derive_reorder_labels(analogy: str, heading: str):
    """Extract ordered labels from analogy or heading text.

    Only returns labels that are actual substrings of the source.
    """
    labels = _extract_ordered_sequence(analogy + " " + heading)
    if labels:
        return labels
    # If analogy has explicit ordered items, use those
    if "analogy" in analogy.lower() or "like " in analogy.lower():
        seq = _extract_ordered_sequence(analogy)
        if seq:
            return seq
    return []


def _derive_stepper_labels(under_hood: str, heading: str):
    """Extract stepper labels from under_hood or heading text.

    Only returns labels that are actual substrings of the source.
    """
    labels = _extract_ordered_sequence(under_hood + " " + heading)
    if labels:
        return labels
    return []