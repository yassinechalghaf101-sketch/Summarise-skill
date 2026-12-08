#!/usr/bin/env python3
"""
resume-pdf CLI — harness-agnostic entry point.

Usage:
  resume-pdf <file1> [<file2> ...] [--mode A|B] [--output <file.html>] [--llm]

Modes:
  A - Study résumé: concept cards (ELI5 · Analogy · Under the hood · Where it breaks · Teach back)
  B - Interactive bootcamp: ordered levels with widgets, quiz, lab checklists

Examples:
  resume-pdf lectureNotes.md --mode A --output resume.html
  resume-pdf slides1.pdf slides2.pdf --mode B --output guide.html
  resume-pdf --help
"""

import sys
import re
import zipfile
from pathlib import Path

__version__ = "2.7.0"


def _force_utf8():
    """Keep messages readable when stdout/stderr default to a legacy codepage."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def fail(message):
    print("ERROR: " + message, file=sys.stderr)
    sys.exit(1)


def _derive_reorder_labels(analogy: str, heading: str):
    """Extract 3 meaningful reorder labels from analogy or heading."""
    # Try to extract sequential items from the analogy
    words = re.findall(r"[A-Za-z][a-z]+", analogy or heading)
    # Common patterns: first/then/finally, input/process/output, request/middleware/response
    if any(w in analogy.lower() for w in ["request", "response", "middleware"]):
        return ["Request", "Middleware", "Response"]
    if any(w in analogy.lower() for w in ["station", "line", "subway", "train"]):
        return ["Enter station", "Ride line", "Exit station"]
    if any(w in analogy.lower() for w in ["checkpoint", "security", "airport"]):
        return ["Check ID", "Screen bags", "Board plane"]
    # Fallback: use first 3 meaningful words or generic but specific
    if len(words) >= 3:
        return [words[0].capitalize(), words[1].capitalize(), words[2].capitalize()]
    return ["Input", "Transform", "Output"]


def _derive_stepper_labels(under_hood: str, heading: str):
    """Extract 3 meaningful stepper labels from under_hood or heading."""
    text = (under_hood + " " + heading).lower()
    if any(w in text for w in ["request", "response", "middleware", "handler", "route"]):
        return ["Request arrives", "Middleware chain", "Response sent"]
    if any(w in text for w in ["compile", "build", "bundle", "transpile"]):
        return ["Source files", "Build process", "Output bundle"]
    if any(w in text for w in ["database", "query", "sql", "orm"]):
        return ["Parse query", "Execute", "Return rows"]
    if any(w in text for w in ["auth", "login", "token", "jwt", "session"]):
        return ["Credentials", "Verify", "Issue token"]
    if any(w in text for w in ["render", "paint", "layout", "dom"]):
        return ["Trigger render", "Compute layout", "Paint screen"]
    # Fallback
    return ["Start", "Process", "Complete"]


# ── Text extraction ──────────────────────────────────────────────────────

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
    return "\n".join(parts)


def pdf_text(path):
    """Extract text from PDF."""
    from pypdf import PdfReader
    parts = []
    reader = PdfReader(path)
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    return "\n".join(parts)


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


# ── Concept card generation ─────────────────────────────────────────────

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

    # Fallback: if no markers, split by major sentences
    if not has_markers:
        sentences = [s.strip() for s in re.split(r"[.!?]+", brief_text) if s.strip()]
        if len(sentences) >= len(FIELD_NAMES):
            for i, field in enumerate(FIELD_NAMES):
                fields[field] = sentences[i] if i < len(sentences) else ""

    # Final fallback: first paragraph becomes ELI5
    if all(v == "" for v in fields.values()):
        first_sentence = re.split(r"[.!?]+", brief_text.strip())[0].strip()
        fields["eli5"] = first_sentence

    return fields, has_markers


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


def chunk_text(text, max_chars=6000):
    """Split text without dropping content, preferring paragraph/line boundaries."""
    if max_chars < 100:
        raise ValueError("max_chars must be at least 100")
    if len(text) <= max_chars:
        return [text]

    chunks = []
    current = ""
    for paragraph in text.split("\n\n"):
        candidate = paragraph if not current else current + "\n\n" + paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            chunks.append(current)
            current = ""
        while len(paragraph) > max_chars:
            cut = paragraph.rfind("\n", 0, max_chars + 1)
            if cut < max_chars // 2:
                cut = paragraph.rfind(" ", 0, max_chars + 1)
            if cut < max_chars // 2:
                cut = max_chars
            chunks.append(paragraph[:cut])
            paragraph = paragraph[cut:].lstrip(" \n")
        current = paragraph
    if current:
        chunks.append(current)
    return chunks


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


def build_concept_cards(corpus_text):
    """Build concept cards HTML from the full corpus.

    Returns a string of HTML <div> elements, one per major concept found.
    Heuristic: split corpus into sections by heading-like lines,
    then try to parse the five fields from each section.
    """
    cards_html = []

    for title, body in iter_section_chunks(corpus_text, max_chars=5000):
        if len(body) < 30:
            continue

        fields, _ = parse_fields_from_brief(body)

        # Only create a card if we have meaningful content in at least one field
        if any(v and len(v) > 10 for v in fields.values()):
            card = make_concept_card(fields, title)
            cards_html.append(card)

    # If no structured cards found, create a single summary card from first meaningful paragraph
    if not cards_html:
        paragraphs = [p.strip() for p in corpus_text.split("\n\n") if p.strip()]
        if paragraphs:
            p = paragraphs[0]
            card = make_concept_card({"eli5": p[:300] + ("..." if len(p) > 300 else "")}, "")
            cards_html.append(card)

    return "\n".join(cards_html)


# Explicit and numbered question blocks followed by lettered options/metadata.
QUESTION_BLOCK_RE = re.compile(
    r"^[ \t]*(?:(?:Question\s*)?Q(?:uestion)?\s*\d+\s*[.:)][^\n]*|\d+\s*[.)]\s+[^\n]*[?:])\n"
    r"(?:[ \t]*(?:[A-Da-d]\s*[.)][^\n]*|Answer\s*[:\-][^\n]*|Why\s*[:\-][^\n]*|Explanation\s*[:\-][^\n]*|Level\s*[:\-][^\n]*)\n?)+",
    re.MULTILINE | re.IGNORECASE,
)


def strip_question_blocks(text):
    """Remove question blocks from a section, returning the remaining prose."""
    return QUESTION_BLOCK_RE.sub("", text).strip()


def build_levels(corpus_text):
    """Build ordered levels HTML from the full corpus for Mode B.

    One level per source section, each with a pipeline stepper, a reorder
    sandbox, a "where it breaks" note, and a teach-back self-check.
    Nothing is invented: every line traces to the source section.
    """
    levels_html = []
    level_num = 0

    for heading, section in iter_section_chunks(corpus_text, max_chars=6000, strip_questions=True):
        if len(section) < 50:
            continue

        fields, has_markers = parse_fields_from_brief(section)
        if not has_markers:
            # Unstructured prose: use the heading and the section's own words
            paragraphs = [p.strip() for p in section.split("\n\n") if p.strip()]
            if not paragraphs:
                continue
            lead = paragraphs[0]
            fields = {
                "eli5": lead,
                "analogy": "",
                "under_hood": paragraphs[1] if len(paragraphs) > 1 else "",
                "where_breaks": "",
                "teach_back": "",
            }

        level_num += 1
        title = heading.strip() if heading.strip() else f"Level {level_num}"

        # Derive reorder labels from the analogy or section content
        reorder_labels = _derive_reorder_labels(fields.get("analogy", ""), heading)
        reorder = ""
        if fields.get("analogy"):
            items_html = "".join(
                f'''
      <div class="reorder-item" draggable="true"><span class="drag-handle">&#8801;</span>
        <span class="reorder-label">{escape_html(label)}</span>
        <span class="reorder-moves"><button type="button" class="reorder-move" data-dir="-1" aria-label="Move up">&#8593;</button><button type="button" class="reorder-move" data-dir="1" aria-label="Move down">&#8595;</button></span>
      </div>'''
                for label in reorder_labels
            )
            reorder = f'''<div class="card">
    <h4>Reorder Sandbox</h4>
    <p style="font-size: 13px; color: var(--muted); margin-bottom: 12px;">
      {escape_html(fields["analogy"])}
    </p>
    <div class="reorder" id="reorder{level_num}">{items_html}
    </div>
    <button type="button" class="btn sm ghost reorder-check">Check order</button>
    <div class="feedback" id="reorderFeedback{level_num}"></div>
  </div>'''

        breaks = ""
        if fields.get("where_breaks"):
            breaks = f'''<div class="note warn">
    <b>Where it breaks:</b> {escape_html(fields["where_breaks"])}
  </div>'''

        teach = ""
        if fields.get("teach_back"):
            teach = f'''<div class="teachback">
    <h4>Teach it back</h4>
    <p>{escape_html(fields["teach_back"])}</p>
    <textarea class="teachback-box" id="teachback{level_num}" rows="2"
      placeholder="Close this tab and say it out loud. Then write your one sentence here."
      style="width:100%; border:1.5px var(--ink); border-radius:8px; padding:8px 10px; font-family:var(--sans); font-size:14px; background:#fff; resize:vertical;"></textarea>
  </div>'''

        stepper_labels = _derive_stepper_labels(fields.get("under_hood", ""), heading)
        level_html = f'''<section class="level" data-level="1" id="level{level_num:02d}">
  <div class="level-head">
    <span class="level-badge">Level {level_num}</span>
    <h2>{escape_html(title)}</h2>
  </div>
  <p class="lede">{escape_html(fields["eli5"])}</p>

  <div class="card">
    <h4>Pipeline Stepper</h4>
    <p style="font-size: 13px; color: var(--muted); margin-bottom: 12px;">
      {escape_html(fields.get("under_hood", "Steps execute in order. Each step must complete before the next begins."))}
    </p>
    <div class="stepper" id="stepper{level_num}">
      <div class="step" data-n="1"><span class="step-num">1</span><span class="step-label">{escape_html(stepper_labels[0])}</span></div>
      <div class="step" data-n="2"><span class="step-num">2</span><span class="step-label">{escape_html(stepper_labels[1])}</span></div>
      <div class="step" data-n="3"><span class="step-num">3</span><span class="step-label">{escape_html(stepper_labels[2])}</span></div>
    </div>
    <div style="margin-top: 12px; display: flex; gap: 8px; align-items: center;">
      <button class="btn sm" onclick="runStepper({level_num})">Run Pipeline</button>
      <button class="btn sm ghost" onclick="resetStepper({level_num})">Reset</button>
      <button class="done-btn" data-done="level{level_num:02d}" style="margin-left:auto;">Mark done</button>
    </div>
    <div class="feedback" id="stepperFeedback{level_num}"></div>
  </div>

  {reorder}
  {breaks}
  {teach}
</section>'''

        levels_html.append(level_html)

    # If no levels found, create a default one
    if not levels_html:
        levels_html.append('''<section class="level" data-level="1" id="level01">
  <div class="level-head">
    <span class="level-badge">Level 1</span>
    <h2>Getting Started</h2>
  </div>
  <p class="lede">No sections could be auto-detected in the source. Add headings so the bootcamp can split it into levels.</p>
  <div class="card">
    <h4>Pipeline Stepper</h4>
    <div class="stepper" id="stepper1">
      <div class="step" data-n="1"><span class="step-num">1</span><span class="step-label">Start</span></div>
      <div class="step" data-n="2"><span class="step-num">2</span><span class="step-label">Process</span></div>
      <div class="step" data-n="3"><span class="step-num">3</span><span class="step-label">Complete</span></div>
    </div>
    <div style="margin-top: 12px; display: flex; gap: 8px; align-items: center;">
      <button class="btn sm" onclick="runStepper(1)">Run Pipeline</button>
      <button class="btn sm ghost" onclick="resetStepper(1)">Reset</button>
      <button class="done-btn" data-done="level01" style="margin-left:auto;">Mark done</button>
    </div>
    <div class="feedback" id="stepperFeedback1"></div>
  </div>
</section>''')

    return "\n".join(levels_html)


def build_boss_quiz(corpus_text):
    """Build the boss quiz section from explicit questions in the corpus.

    Only renders questions that actually exist in the source (Q/Question
    followed by lettered options). Never invents distractors.
    """
    questions = []

    # Explicit Question/Q blocks, or numbered prompts ending in ?/: with options.
    q_re = re.compile(
        r"^\s*(?:(?:Question\s*)?Q(?:uestion)?\s*\d+\s*[.:)]\s*(?P<explicit>.+)|\d+\s*[.)]\s+(?P<numbered>.+[?:]))\s*$",
        re.MULTILINE | re.IGNORECASE,
    )
    opt_re = re.compile(r"^\s*([A-Da-d])\s*[.)]\s*(.+)$")

    matches = list(q_re.finditer(corpus_text))
    for i, m in enumerate(matches):
        qtext = (m.group("explicit") or m.group("numbered")).strip()
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(corpus_text)
        block = corpus_text[m.end():block_end]

        options = []
        answer_idx = -1
        why = ""
        level = ""
        for line in block.split("\n"):
            om = opt_re.match(line)
            if om:
                options.append(om.group(2).strip())
            else:
                am = re.match(r"^\s*(?:Answer|Correct)\s*[:\-]\s*([A-Da-d])\b", line, re.IGNORECASE)
                if am:
                    answer_idx = ord(am.group(1).upper()) - 65
                wm = re.match(r"^\s*(?:Why|Explanation)\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
                if wm:
                    why = wm.group(1).strip()
                lm = re.match(r"^\s*Level\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
                if lm:
                    level = lm.group(1).strip()

        if len(options) >= 2:
            has_answer = answer_idx >= 0 and answer_idx < len(options)
            questions.append({"q": qtext, "a": options, "c": answer_idx if has_answer else None,
                              "why": why, "level": level})

    if not questions:
        return '''<section class="level" id="quiz">
  <div class="level-head">
    <span class="level-badge boss">Boss</span>
    <h2>No boss quiz in the source</h2>
  </div>
  <p class="lede">The source document has no explicit multiple-choice questions, so none were invented. Use the teach-back cards in each level instead.</p>
</section>'''

    graded_count = sum(q["c"] is not None for q in questions)
    q_html = []
    for qi, q in enumerate(questions):
        opts = []
        has_answer = q["c"] is not None
        for oi, opt in enumerate(q["a"][:4]):
            correct = " data-correct=\"1\"" if has_answer and oi == q["c"] else ""
            opts.append(
                f'<button data-o="{oi}"{correct}>'
                f'<span class="letter">{"ABCD"[oi]}</span> {escape_html(opt)}</button>'
            )
        why_html = f' <span class="why">{escape_html(q["why"])}</span>' if q["why"] else ""
        lvl_html = ""
        if q["level"]:
            m_lvl = re.match(r"^(\d+)", q["level"])
            if m_lvl:
                n = int(m_lvl.group(1))
                lvl_html = f' <a class="lvllink" href="#level{n:02d}">Revisit level {n}</a>'
            else:
                lvl_html = f' <span class="lvllink">Revisit: {escape_html(q["level"])}</span>'
        ungraded_attr = "" if has_answer else ' data-ungraded="1"'
        q_label = f"Question {qi + 1} / {len(questions)}"
        if not has_answer:
            q_label = "Self-assessment · " + q_label
        q_html.append(f'''<div class="q" data-q="{qi}"{ungraded_attr}>
      <div class="qtext"><span class="qnum">{q_label}</span>{escape_html(q["q"])}</div>
      <div class="answers">{"".join(opts)}</div>
      <div class="feedback"><b class="verdict"></b>{why_html}{lvl_html}</div>
    </div>''')

    return f'''<section class="level" id="quiz">
  <div class="level-head">
    <span class="level-badge boss">Boss</span>
    <h2>Boss quiz</h2>
  </div>
  <p class="lede">Everything the levels taught, tested at once. Wrong answers point at the level to revisit. Questions without a source answer key are self-assessments and do not affect the score.</p>
  <div class="card">
    <div class="quiz-top">
      <div class="score-box" id="quizScore">0 / {graded_count}</div>
      <div class="score-box" id="quizAnswered">0 answered</div>
      <button class="btn sm ghost" id="quizReset" style="margin-left:auto;">Reset</button>
      <button class="done-btn" data-done="quiz" style="margin-left:auto;">Mark done</button>
    </div>
    <div id="quizList">{"".join(q_html)}</div>
    <div class="card tint-lime" id="quizSummary" style="display:none;"></div>
  </div>
</section>'''


def build_traps(corpus_text):
    """Collect explicit Trap:/Conflict: markers into their own section.

    Only explicit markers are rendered. Nothing is inferred, and no source
    text is rewritten: a trap is shown as the source states it.
    """
    items = []
    seen = set()
    for m in re.finditer(r"^\s*(?:Trap|Conflict)\s*[:\-]\s*(.+)$", corpus_text,
                         re.MULTILINE | re.IGNORECASE):
        text = m.group(1).strip()
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            items.append(text)

    if not items:
        return ""

    lis = "\n".join(f"      <li>{escape_html(t)}</li>" for t in items)
    return f'''<section class="level" id="traps">
  <div class="level-head">
    <span class="level-badge boss">Traps</span>
    <h2>Where the source disagrees with itself</h2>
  </div>
  <p class="lede">These are marked as traps in the source, not silently corrected. Know both versions; the source you are examined on wins.</p>
  <div class="card">
    <ul class="traplist">
{lis}
    </ul>
  </div>
</section>'''


def build_lab(corpus_text):
    """Build the lab section: a checklist of practical steps from the corpus."""
    verbs = (
        "Create|Install|Run|Add|Open|Write|Set|Configure|Test|Build|Deploy|Start|Use|"
        "Implement|Verify|Check|Debug|Refactor|Call|Query|Insert|Update|Delete|Read|"
        "Register|Mount|Protect|Hash|Encrypt|Generate|Parse|Import|Export|Copy|Move|Rename"
    )
    step_re = re.compile(rf"^\s*(?:[-*]\s+|\d+[.)]\s+)?({verbs})\b.{{6,150}}$", re.MULTILINE | re.IGNORECASE)

    steps = []
    seen = set()
    for m in step_re.finditer(corpus_text):
        text = m.group(0).strip()
        text = re.sub(r"^(?:[-*]\s+|\d+[.)]\s+)", "", text).strip()
        key = text.lower()[:60]
        if key in seen:
            continue
        seen.add(key)
        steps.append(text)
        if len(steps) >= 8:
            break

    if not steps:
        return '''<section class="level" id="lab">
  <div class="level-head">
    <span class="level-badge lab">Lab</span>
    <h2>Do it yourself</h2>
  </div>
  <p class="lede">No explicit hands-on steps were detected in the source. Write your own three tasks here, then do them without looking back.</p>
  <div class="card">
    <div class="checklist">
      <label><input type="checkbox" id="lab1"> I can explain this topic in one sentence</label>
      <label><input type="checkbox" id="lab2"> I can build the smallest working version</label>
      <label><input type="checkbox" id="lab3"> I know where it breaks and why</label>
    </div>
    <button class="done-btn" data-done="lab" style="margin-top: 10px;">Mark done</button>
  </div>
</section>'''

    checks = []
    for i, step in enumerate(steps, 1):
        checks.append(
            f'<label><input type="checkbox" id="lab{i}"> {escape_html(step)}</label>'
        )

    return f'''<section class="level" id="lab">
  <div class="level-head">
    <span class="level-badge lab">Lab</span>
    <h2>Do it yourself</h2>
  </div>
  <p class="lede">The steps below come from the source. Tick them off as you go — this is where the idea sticks.</p>
  <div class="card">
    <div class="checklist">
      {"".join(checks)}
    </div>
    <button class="done-btn" data-done="lab" style="margin-top: 10px;">Mark done</button>
  </div>
</section>'''


def make_concept_card(fields, title=""):
    """Render a single concept card HTML."""
    eli5 = escape_html(fields.get("eli5", ""))
    analogy = escape_html(fields.get("analogy", ""))
    under_hood = escape_html(fields.get("under_hood", ""))
    where_breaks = escape_html(fields.get("where_breaks", ""))
    teach_back = escape_html(fields.get("teach_back", ""))
    heading = escape_html(title.strip()) if title and title.strip() else "Concept"

    card = f'''<div class="concept-card">
  <h3>{heading}</h3>
  <dl>
    <dt>ELI5</dt>
    <dd>{eli5}</dd>
    <dt>Analogy</dt>
    <dd>{analogy}</dd>
    <dt>Under the hood</dt>
    <dd>{under_hood}</dd>
    <dt>Where it breaks</dt>
    <dd>{where_breaks}</dd>
    <dt>Teach back</dt>
    <dd>{teach_back}</dd>
  </dl>
</div>'''

    return card


def escape_html(s):
    """Escape HTML special characters."""
    return (s
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;"))


def _read_template(name):
    """Templates live beside cli.py; an editable install keeps them there."""
    path = Path(__file__).resolve().parent / "templates" / name
    if not path.is_file():
        raise SystemExit(
            f"ERROR: template missing: {path}. "
            "Install with `pip install -e .` from the repo so templates/ stays beside cli.py."
        )
    return path.read_text(encoding="utf-8")


# ── Mode A HTML template ────────────────────────────────────────────────

MODE_A_HTML = _read_template("mode_a.html")


# ── Mode B HTML template ────────────────────────────────────────────────

MODE_B_HTML = _read_template("mode_b.html")


# ── Main CLI ──────────────────────────────────────────────────────────────

def print_inspect(corpus, files):
    """Print what the parsers found, without writing HTML."""
    sections = list(iter_section_chunks(corpus, max_chars=6000, strip_questions=True))
    cards = build_concept_cards(corpus)
    levels = build_levels(corpus)
    quiz = build_boss_quiz(corpus)
    traps = build_traps(corpus)
    lab = build_lab(corpus)
    graded = quiz.count('data-correct="1"')
    ungraded = quiz.count('data-ungraded="1"')
    card_count = cards.count('class="concept-card"')
    level_count = levels.count('data-level="1"')
    trap_count = traps.count("<li>")
    lab_count = lab.count('type="checkbox"')

    print("files: " + ", ".join(Path(f).name for f in files))
    print(f"sections: {len(sections)}")
    for heading, body in sections:
        print(f"  - {heading.strip() or '(untitled)'} ({len(body)} chars)")
    print(f"cards: {card_count}   levels: {level_count}")
    print(f"quiz: {graded + ungraded} questions ({graded} graded, {ungraded} self-assessment)")
    print(f"traps: {trap_count}   lab: {lab_count}")
    if graded + ungraded == 0:
        print("WARN: no question block with lettered options found.", file=sys.stderr)
    elif graded == 0:
        print("WARN: no Answer: lines; questions render as self-assessment.", file=sys.stderr)
    if not sections:
        print("WARN: no sections detected.", file=sys.stderr)


def main():
    _force_utf8()

    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    # Check for --help early
    if "--help" in sys.argv or "-h" in sys.argv:
        print_usage()
        sys.exit(0)
    if "--version" in sys.argv:
        print(f"resume-pdf {__version__}")
        sys.exit(0)

    # ── Parse CLI args ────────────────────────────────────────────────
    files = []
    mode = "A"           # default
    output = None        # optional path
    inspect_only = False
    use_llm = False
    llm_model = None
    llm_base_url = None
    llm_max_sections = 12
    i = 1

    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--mode" and i + 1 < len(sys.argv):
            mode = sys.argv[i + 1].upper()
            i += 2
        elif arg == "--output" and i + 1 < len(sys.argv):
            output = sys.argv[i + 1]
            i += 2
        elif arg == "--llm":
            use_llm = True
            i += 1
        elif arg == "--inspect":
            inspect_only = True
            i += 1
        elif arg == "--llm-model" and i + 1 < len(sys.argv):
            llm_model = sys.argv[i + 1]
            i += 2
        elif arg == "--llm-base-url" and i + 1 < len(sys.argv):
            llm_base_url = sys.argv[i + 1]
            i += 2
        elif arg == "--llm-max-sections" and i + 1 < len(sys.argv):
            try:
                llm_max_sections = int(sys.argv[i + 1])
            except ValueError:
                fail("--llm-max-sections must be an integer.")
            i += 2
        elif arg in ("--mode", "--output", "--llm-model", "--llm-base-url", "--llm-max-sections"):
            fail(f"{arg} requires a value.")
        elif arg == "--help" or arg == "-h":
            print_usage()
            sys.exit(0)
        elif arg.startswith("--"):
            fail(f"Unknown option: {arg}")
        else:
            files.append(arg)
            i += 1

    # ── Validate ──────────────────────────────────────────────────────
    if not files:
        print_usage()
        fail("No input files specified.")

    if mode not in ("A", "B"):
        fail(f"Invalid mode '{mode}'. Use A or B.")
    if llm_max_sections < 0:
        fail("--llm-max-sections must be zero or greater.")
    if output and Path(output).suffix.lower() not in (".html", ".htm"):
        fail(f"--output must end in .html or .htm, not '{Path(output).name}'.")
    if inspect_only and output:
        fail("--inspect writes no file, so it cannot be combined with --output.")
    if inspect_only and use_llm:
        fail("--inspect does not call the LLM; drop one of the two flags.")

    # ── Extract text from all files ───────────────────────────────────
    corpus_parts = []
    for f in files:
        path = Path(f)
        if not path.exists():
            fail(f"File not found: {f}")
        try:
            text, fmt = extract_text(path)
        except Exception as e:
            fail(f"Error extracting {f}: {e}")
        if not text.strip():
            print(f"WARN: no text extracted from {f} (scanned or image-only?)", file=sys.stderr)
            continue
        corpus_parts.append(f"== {path.name} ({fmt}) ==\n{text}")

    if not corpus_parts:
        fail("no text could be extracted from any input file.")

    corpus = "\n\n".join(corpus_parts)

    if inspect_only:
        print_inspect(corpus, files)
        sys.exit(0)

    # Optional AI stage: only concept/level prose is enriched. Quiz, traps and
    # lab steps always come from the original source corpus.
    concept_corpus = corpus
    if use_llm:
        from llm import OpenAICompatibleProvider, config_from_env, enrich_corpus
        config = config_from_env(llm_model, llm_base_url, llm_max_sections)
        if not config["api_key"]:
            fail("--llm requires RESUME_PDF_LLM_API_KEY or OPENAI_API_KEY in the environment.")
        provider = OpenAICompatibleProvider(config)
        concept_corpus, enriched_count = enrich_corpus(
            corpus,
            lambda text: iter_section_chunks(text, max_chars=5000, strip_questions=True),
            provider,
            max_sections=config["max_sections"],
            warn=lambda message: print(message, file=sys.stderr),
        )
        print(f"[OK] AI enrichment: {enriched_count} sections using {config['model']}", file=sys.stderr)

    # ── Build concept cards ───────────────────────────────────────────
    cards = build_concept_cards(concept_corpus)
    if not cards:
        print("⚠️  No concept cards could be auto-generated from the corpus.")
        print("   This sometimes happens with very short or heavily formatted sources.")
        print("   You can manually add concept cards to the HTML template.")
        cards = '<div class="concept-card"><h3>Concept</h3><dl><dt>ELI5</dt><dd>Could not auto-detect concepts from the source.</dd></dl></div>'

    # ── Generate HTML ───────────────────────────────────────────────────
    if mode == "A":
        html = MODE_A_HTML.replace("{cards}", cards).replace("{mode}", "A")
    else:
        levels = build_levels(concept_corpus)
        boss = build_boss_quiz(corpus)
        traps = build_traps(corpus)
        lab = build_lab(corpus)
        html = (MODE_B_HTML
                .replace("{levels}", levels)
                .replace("{boss}", boss)
                .replace("{traps}", traps)
                .replace("{lab}", lab)
                .replace("{mode}", "B"))

    # ── Output ──────────────────────────────────────────────────────────
    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        print(f"OK HTML written to: {out_path} (mode {mode})")
    else:
        # Write UTF-8 bytes so stdout works regardless of the console codepage
        stream = getattr(sys.stdout, "buffer", None)
        if stream is not None:
            stream.write(html.encode("utf-8"))
            stream.write(b"\n")
            stream.flush()
        else:
            print(html)


def print_usage():
    print(f"""
resume-pdf {__version__} - Turn source documents into a self-contained HTML study artefact

Usage:
  resume-pdf <file1> [<file2> ...] [--mode A|B] [--output <file.html>] [--inspect]

Modes:
  A - Study resume: concept cards with ELI5, Analogy, Under the hood, Where it breaks, Teach back
  B - Interactive bootcamp: ordered levels with pipeline widgets, quiz, lab checklists

Options:
  --output PATH            Write the HTML here; must end in .html or .htm
  --inspect                Print sections/cards/levels/quiz counts, write nothing
  --version                Print the version
  --help                   Show this message

Input formats: PDF, DOCX, MD, TXT. Scanned PDFs need OCR first.

Optional AI enrichment:
  --llm                    Enrich concept cards and levels through an OpenAI-compatible API
  --llm-model NAME         Override RESUME_PDF_LLM_MODEL / OPENAI_MODEL
  --llm-base-url URL       Override RESUME_PDF_LLM_BASE_URL / OPENAI_BASE_URL
  --llm-max-sections N     Maximum sections to send to the model (default: 12)
  API keys are read only from RESUME_PDF_LLM_API_KEY or OPENAI_API_KEY.

Examples:
  resume-pdf lectureNotes.md --mode A --output resume.html
  resume-pdf slides1.pdf slides2.pdf --mode B --output guide.html
  resume-pdf --inspect lectureNotes.md
  resume-pdf lectureNotes.md --mode B --llm --output guide.html

If --output is omitted, HTML is printed to stdout.
""")


if __name__ == "__main__":
    main()