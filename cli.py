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

__version__ = "2.6.0"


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

    for line in corpus_text.split("\n"):
        stripped = line.strip()
        # Skip the "== filename (FMT) ==" provenance header
        if stripped.startswith("==") and stripped.endswith("=="):
            continue
        m = heading_re.match(stripped)
        if m:
            if current_body and "".join(current_body).strip():
                sections.append((current_title, "\n".join(current_body).strip()))
            current_title = (
                m.group("md") or m.group("num") or m.group("tc")
                or (m.group("emtext") or "").strip()
            )
            current_body = []
        else:
            current_body.append(line)

    if current_body and "".join(current_body).strip():
        sections.append((current_title, "\n".join(current_body).strip()))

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


# ── Mode A HTML template ────────────────────────────────────────────────

MODE_A_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Study Résumé</title>
  <style>
    :root {
      --paper: #F4EFE4;
      --ink: #1A1713;
      --soft: #3F3A31;
      --muted: #6E6759;
      --line: #1A1713;
      --muted-bg: #F8F6F2;
      --shadow: 3px 3px 0 rgba(26, 23, 19, 0.92);
      --shadow-sm: 2px 2px 0 rgba(26, 23, 19, 0.92);
      --font-serif: "Georgia", "Baskerville", "Times New Roman", serif;
      --font-mono: "IBM Plex Mono", "Courier New", monospace;
      --font-sans: system-ui, "Segoe UI", -apple-system, sans-serif;
    }

    * { box-sizing: border-box; }

    html { scroll-behavior: smooth; }

    body {
      margin: 0; background: var(--paper); color: var(--ink);
      font-family: var(--font-sans); font-size: 17px; line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }

    ::selection { background: #D9FF5B; color: #1A1713; }

    a { color: inherit; }

    p { margin: 0 0 14px; }

    h2, h3, h4 {
      margin: 0; line-height: 1.15; letter-spacing: -.02em;
    }

    h2 { font-size: clamp(32px, 4vw, 44px); font-weight: 800; margin: 32px 0 12px; }

    h3 { font-size: clamp(24px, 3.5vw, 32px); font-weight: 700; margin: 24px 0 8px; }

    h4 { font-size: 17.5px; font-weight: 600; margin: 16px 0 4px; }

    .led { font-size: 18px; color: var(--soft); max-width: 640px; margin: 12px 0 20px; line-height: 1.55; }

    .concept-section {
      margin: 32px 0;
      padding: 24px;
      background: var(--muted-bg);
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .concept-section h3 {
      margin: 8px 0 4px;
      font-family: var(--font-serif);
    }

    .concept-section p {
      margin: 4px 0;
    }

    .concept-card {
      margin: 20px 0;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: white;
      box-shadow: var(--shadow-sm);
    }

    .concept-card h3 {
      margin: 0 0 12px;
      font-size: 15px;
      font-family: var(--font-serif);
      font-weight: 600;
      letter-spacing: -.01em;
    }

    .concept-card dl {
      margin: 0;
      display: grid;
      grid-template-columns: 116px 1fr;
      gap: 2px 14px;
      align-items: baseline;
    }

    .concept-card dt {
      font-family: var(--font-mono);
      font-size: 10px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: .08em;
      color: var(--muted);
      padding-top: 3px;
    }

    .concept-card dd {
      margin: 0 0 9px;
      line-height: 1.5;
      font-size: 15.5px;
    }

    .concept-card dd:last-child { margin-bottom: 0; }

    .metadata {
      font-size: 12px;
      color: var(--muted);
      margin: 20px 0 0;
      padding-top: 12px;
      border-top: 1px var(--line);
    }

    .shell { min-height: 100vh; }

    main { padding: 0 24px 80px; }

    article {
      max-width: 760px;
      margin: 0 auto;
      padding-top: 40px;
    }

    .doc-head {
      margin-bottom: 28px;
      padding-bottom: 18px;
      border-bottom: 2px var(--ink);
    }

    .doc-head h1 {
      font-size: clamp(30px, 5vw, 44px);
      font-family: var(--font-serif);
      font-weight: 400;
      letter-spacing: -.02em;
      margin: 0 0 6px;
    }

    .doc-head .sub {
      font-size: 15px;
      color: var(--soft);
      margin: 0;
      max-width: 560px;
      line-height: 1.5;
    }

    @media (max-width: 640px) {
      body { font-size: 15px; }
      main { padding: 0 16px 60px; }
      article { padding-top: 24px; }
      .concept-section { margin: 16px 0; padding: 12px; }
      .concept-card { margin: 12px 0; padding: 12px; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <main>
      <article>
        <header class="doc-head">
          <h1>Study R&eacute;sum&eacute;</h1>
          <p class="sub">Each concept below is taught twice: once in one plain sentence, then once with the machinery underneath it.</p>
        </header>
        {cards}
        <div class="metadata">
          Generated by resume-pdf skill &middot; Standalone HTML &middot; No build step &middot; Opens offline
        </div>
      </article>
    </main>
  </div>
</body>
</html>'''


# ── Mode B HTML template ────────────────────────────────────────────────

MODE_B_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Interactive Bootcamp</title>
  <style>
    :root {
      --paper: #F4EFE4;
      --ink: #1A1713;
      --soft: #3F3A31;
      --muted: #6E6759;
      --line: #1A1713;
      --muted-bg: #F8F6F2;
      --lime: #D9FF5B;
      --coral: #FF6B4A;
      --blue: #4B63FF;
      --violet: #B79CFF;
      --sky: #BEE7FF;
      --yellow: #FFD84D;
      --mint: #B8F2D8;
      --card: #FFFDF6;
      --sans: system-ui, "Segoe UI", -apple-system, sans-serif;
      --shadow: 6px 6px 0 rgba(26, 23, 19, 0.92);
      --shadow-sm: 3px 3px 0 rgba(26, 23, 19, 0.92);
      --font-mono: "IBM Plex Mono", "Courier New", monospace;
      --font-sans: system-ui, "Segoe UI", -apple-system, sans-serif;
    }

    * { box-sizing: border-box; }

    html { scroll-behavior: smooth; }

    body {
      margin: 0; background: var(--paper); color: var(--ink);
      font-family: var(--font-sans); font-size: 17px; line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }

    ::selection { background: var(--lime); color: var(--ink); }

    a { color: inherit; }

    p { margin: 0 0 14px; }

    h2, h3, h4 {
      margin: 0; line-height: 1.15; letter-spacing: -.02em;
    }

    h2 { font-size: clamp(30px, 4vw, 44px); font-weight: 800; margin: 24px 0 8px; }

    h3 { font-size: clamp(21px, 3.5vw, 28px); font-weight: 600; margin: 16px 0 4px; }

    h4 { font-size: 15px; font-weight: 600; margin: 8px 0 2px; }

    .led { font-size: 16px; color: var(--soft); max-width: 600px; margin: 8px 0 16px; line-height: 1.5; }

    .level {
      padding-top: 48px;
      scroll-margin-top: 20px;
      border-top: 2px var(--ink);
      margin-top: 48px;
    }

    .level + .level {
      border-top: 2px var(--ink);
      margin-top: 32px;
    }

    .level-head {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
      flex-wrap: wrap;
    }

    .level-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      letter-spacing: .1em;
      text-transform: uppercase;
      background: var(--ink);
      color: var(--lime);
      border-radius: 6px;
      padding: 4px 9px;
      transform: rotate(-2deg);
      flex: 0 0 auto;
      margin-top: 8px;
    }

    .level-badge.boss { background: var(--coral); color: var(--ink); }

    .level-badge.lab { background: var(--blue); color: #fff; }

    .level h2 { font-size: clamp(28px, 4vw, 38px); font-weight: 600; word-break: break-word; overflow-wrap: anywhere; }

    .level .lede { font-size: 16px; color: var(--soft); max-width: 560px; margin: 12px 0 20px; line-height: 1.55; overflow-wrap: anywhere; }

    .card {
      background: var(--card);
      border: 2px solid var(--ink);
      border-radius: 16px;
      padding: 20px 22px;
      margin: 16px 0;
      box-shadow: var(--shadow);
    }

    .card.flat { box-shadow: none; }

    .card.tint-lime { background: #FFFDF6; }

    .card.tint-sky { background: #E8F7FF; }

    .card.tint-coral { background: #FFEDE7; }

    .card.tint-violet { background: #F1EBFF; }

    .card.tint-yellow { background: #FFF7D6; }

    .card h4 { font-size: 17px; margin-bottom: 8px; font-weight: 600; }

    .card p:last-child,
    .card ul:last-child,
    .card ol:last-child { margin-bottom: 0; }

    .grid2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
    }

    .grid3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
    }

    .grid2 > *,
    .grid3 > * { min-width: 0; }

    @media (max-width: 900px) {
      .grid2,
      .grid3 { grid-template-columns: 1fr; }
    }

    @media (max-width: 640px) {
      body { font-size: 15px; }
      .level { padding-top: 32px; margin-top: 32px; }
      .level + .level { margin-top: 24px; }
    }

    .note {
      border-left: 5px var(--line);
      padding: 2px 0 2px 12px;
      margin: 16px 0;
      font-size: 14px;
      color: var(--soft);
    }

    .note.warn { border-color: var(--coral); }

    .note.ok { border-color: #2C7A4B; }

    .note b { color: var(--ink); }

    code.inline {
      font-family: var(--font-mono);
      font-size: .86em;
      background: #EDE6D6;
      border: 1px solid #D8CFBB;
      border-radius: 6px;
      padding: 1px 5px;
      white-space: nowrap;
      overflow-wrap: anywhere;
    }

    @media (max-width: 640px) {
      code.inline { white-space: normal; overflow-wrap: anywhere; }
    }

    .kbd {
      font-family: var(--font-mono);
      font-size: 11px;
      border: 1.5px solid var(--ink);
      border-bottom-width: 3px;
      border-radius: 5px;
      padding: 1px 5px;
      background: #fff;
      white-space: nowrap;
    }

    .progress {
      margin: 16px 0;
    }

    .progress .row {
      display: flex;
      justify-content: space-between;
      font-family: var(--font-mono);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: .07em;
      margin-bottom: 4px;
    }

    .bar {
      height: 8px;
      background: #E7DFCC;
      border: 1.5px solid var(--ink);
      border-radius: 99px;
      overflow: hidden;
    }

    .bar > i {
      display: block;
      height: 100%;
      width: 0;
      background: var(--lime);
      transition: width .35s ease;
    }

    .quiz-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 4px;
    }

    .score-box {
      font-family: var(--font-mono);
      font-size: 12px;
      background: var(--ink);
      color: var(--lime);
      padding: 6px 11px;
      border-radius: 7px;
    }

    .q {
      border: 2px solid var(--ink);
      border-radius: 14px;
      background: var(--card);
      padding: 14px 16px;
      margin: 12px 0;
      box-shadow: 3px 3px 0 var(--shadow);
    }

    .q .qtext {
      font-weight: 600;
      font-size: 14px;
      margin-bottom: 8px;
    }

    .q .qtext .qnum {
      font-family: var(--font-mono);
      font-size: 10px;
      color: var(--muted);
      display: block;
      margin-bottom: 2px;
      letter-spacing: .08em;
    }

    .answers {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .answers button {
      text-align: left;
      font-family: var(--sans);
      font-size: 13px;
      line-height: 1.4;
      padding: 7px 10px;
      border: 1.5px solid #CFC5B0;
      background: #fff;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      gap: 6px;
      align-items: flex-start;
    }

    .answers button .letter {
      font-family: var(--font-mono);
      font-size: 9px;
      border: 1px solid #BDB29B;
      border-radius: 4px;
      padding: 0 3px;
      flex: 0 0 auto;
      margin-top: 1px;
    }

    .answers button:hover:not(:disabled) {
      border-color: var(--ink);
      background: #F7F1E2;
    }

    .answers button.correct {
      border-color: #2C7A4B;
      background: #E4F7E9;
      font-weight: 600;
    }

    .answers button.wrong {
      border-color: #B3261E;
      background: #FFE7E3;
    }

    .answers button:disabled {
      cursor: default;
      opacity: .45;
    }

    .answers button.dim {
      opacity: .55;
    }

    .answers button.chosen:disabled {
      opacity: 1;
      border-color: var(--blue);
      background: var(--sky);
      font-weight: 600;
    }

    .feedback {
      margin-top: 6px;
      font-size: 12px;
      line-height: 1.5;
      padding: 6px 10px;
      border-radius: 6px;
      display: none;
    }

    .feedback.show { display: block; }

    .feedback b {
      font-family: var(--font-mono);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: .05em;
    }

    .feedback.ok { background: #E4F7E9; }

    .feedback.no { background: #FFE7E3; }

    .feedback.self { background: var(--sky); }

    .feedback .why { margin-left: 4px; }

    .feedback .lvllink {
      margin-left: 6px;
      font-family: var(--font-mono);
      font-size: 10px;
      color: var(--blue);
      text-decoration: underline;
      white-space: nowrap;
    }

    .btn {
      font-family: var(--sans);
      font-weight: 600;
      font-size: 14px;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 2px solid var(--ink);
      border-radius: 11px;
      padding: 10px 18px;
      background: var(--card);
      color: var(--ink);
      box-shadow: var(--shadow-sm);
      transition: transform .1s ease, box-shadow .1s ease;
    }

    .btn:hover {
      transform: translate(-1px, -1px);
      box-shadow: 4px 4px 0 var(--ink);
    }

    .btn:active {
      transform: translate(2px, 2px);
      box-shadow: 1px 1px 0 var(--ink);
    }

    .btn.primary { background: var(--lime); }

    .btn.coral { background: var(--coral); }

    .btn.sm { font-size: 12px; padding: 5px 9px; border-radius: 8px; box-shadow: var(--shadow-sm); }

    .btn.ghost { box-shadow: none; background: transparent; }

    .btn:disabled {
      opacity: .45;
      cursor: not-allowed;
      transform: none;
      box-shadow: var(--shadow-sm);
    }

    .done-btn {
      margin-left: auto;
      background: none;
      border: none;
      color: var(--ink);
      cursor: pointer;
      padding: 0;
    }

    .done-btn.primary { color: var(--lime); }

    .done-btn.Done ✓ { color: var(--lime); }

    .sidebar {
      position: sticky;
      top: 0;
      height: 100vh;
      overflow-y: auto;
      border-right: 2px var(--ink);
      padding: 20px 16px 24px;
      background: #FBF7EC;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 8px;
      text-decoration: none;
    }

    .brand-mark {
      width: 34px;
      height: 34px;
      border: 2px solid var(--ink);
      border-radius: 10px;
      display: grid;
      place-items: center;
      font-family: var(--font-mono);
      font-size: 12px;
      font-weight: 600;
      box-shadow: var(--shadow-sm);
      flex: 0 0 auto;
    }

    .brand-text {
      font-weight: 700;
      font-size: 13px;
      line-height: 1.15;
      letter-spacing: -.01em;
    }

    .brand-text span {
      display: block;
      font-family: var(--font-mono);
      font-weight: 400;
      font-size: 10px;
      color: var(--muted);
      letter-spacing: .06em;
      text-transform: uppercase;
      margin-top: 2px;
    }

    .side-progress {
      background: var(--card);
      border: 2px solid var(--ink);
      border-radius: 10px;
      padding: 8px 12px;
      box-shadow: var(--shadow-sm);
    }

    .side-progress .row {
      display: flex;
      justify-content: space-between;
      font-family: var(--font-mono);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: .07em;
      margin-bottom: 4px;
    }

    .side-foot {
      margin-top: auto;
      font-family: var(--font-mono);
      font-size: 9px;
      line-height: 1.6;
      color: var(--muted);
      border-top: 1.5px dashed #CFC5B0;
      padding-top: 8px;
    }

    .side-foot b { color: var(--ink); }

    .shell {
      display: grid;
      grid-template-columns: 260px minmax(0, 1fr);
      min-height: 100vh;
    }

    .wrap { max-width: 900px; margin: 0 auto; }

    .side-nav {
      display: flex;
      flex-direction: column;
      gap: 1px;
    }

    .side-nav a {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 6px 9px;
      border-radius: 7px;
      font-size: 13px;
      text-decoration: none;
      color: var(--soft);
      border-left: 2px solid transparent;
    }

    .side-nav a:hover { background: #F1EBDC; }

    .side-nav a.active {
      background: var(--ink);
      color: var(--lime);
      font-weight: 600;
    }

    .side-nav a.done::after {
      content: "✓";
      margin-left: auto;
      font-family: var(--font-mono);
      font-size: 11px;
      color: #2C7A4B;
    }

    .side-nav a.active.done::after { color: var(--lime); }

    .mobile-bar {
      display: none;
      align-items: center;
      gap: 8px;
      padding: 8px 12px;
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(244, 239, 228, .94);
      backdrop-filter: blur(8px);
      border-bottom: 2px var(--ink);
    }

    .mobile-bar .brand-mark {
      width: 30px;
      height: 30px;
      font-size: 11px;
      border-radius: 9px;
    }

    .mobile-bar .m-prog {
      margin-left: auto;
      font-family: var(--font-mono);
      font-size: 10px;
      background: var(--card);
      border: 1.5px solid var(--ink);
      padding: 3px 6px;
      border-radius: 90px;
    }

    .m-nav {
      display: none;
      flex-basis: 100%;
      min-width: 0;
      gap: 4px;
      overflow-x: auto;
      scrollbar-width: none;
      padding-bottom: 2px;
    }

    .m-nav::-webkit-scrollbar { display: none; }

    .m-nav a {
      flex: 0 0 auto;
      font-family: var(--font-mono);
      font-size: 10px;
      letter-spacing: .03em;
      text-decoration: none;
      color: var(--ink);
      background: var(--card);
      border: 1.5px solid var(--ink);
      border-radius: 90px;
      padding: 3px 8px;
      white-space: nowrap;
    }

    .m-nav a:hover { background: var(--lime); }

    .footer {
      border-top: 2px var(--ink);
      margin-top: 60px;
      padding: 20px 0 0;
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--muted);
      line-height: 1.6;
    }

    .traplist {
      margin: 4px 0 0;
      padding-left: 20px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-size: 14px;
      line-height: 1.5;
    }

    .checklist {
      display: flex;
      flex-direction: column;
      gap: 2px;
      margin: 12px 0;
    }

    .checklist label {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 8px;
      cursor: pointer;
      font-size: 14px;
      line-height: 1.45;
    }

    .checklist label:hover { background: #F1EBDC; }

    .checklist input[type="checkbox"] {
      margin: 3px 0 0;
      width: 17px;
      height: 17px;
      flex: 0 0 auto;
      accent-color: var(--ink);
      cursor: pointer;
    }

    .checklist label:has(input:checked) {
      color: var(--muted);
      text-decoration: line-through;
      text-decoration-color: #BDB29B;
    }

    .teachback {
      border: 2px dashed var(--ink);
      border-radius: 12px;
      padding: 14px 16px;
      background: #FFF7D6;
      margin: 16px 0;
    }

    .teachback h4 {
      font-family: var(--font-mono);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .1em;
      color: var(--muted);
      margin: 0 0 6px;
    }

    .teachback p { margin: 0 0 10px; font-size: 15px; }

    .hero {
      padding: 48px 0 16px;
      position: relative;
    }

    .eyebrow {
      font-family: var(--font-mono);
      font-size: 10px;
      letter-spacing: .14em;
      text-transform: uppercase;
      display: flex;
      align-items: center;
      gap: 6px;
      color: var(--muted);
      margin-bottom: 12px;
    }

    .eyebrow::before {
      content: "";
      width: 7px;
      height: 7px;
      background: var(--coral);
      border: 1px solid var(--ink);
      border-radius: 50%;
    }

    .hero h1 {
      font-size: clamp(32px, 5vw, 48px);
      font-weight: 700;
      letter-spacing: -.04em;
      line-height: .95;
      margin: 0 0 20px;
    }

    .hero h1 em {
      font-style: normal;
      position: relative;
      white-space: nowrap;
    }

    .hero h1 em::after {
      content: "";
      position: absolute;
      left: -2px;
      right: -2px;
      bottom: 4px;
      height: 28%;
      background: var(--lime);
      z-index: -1;
      transform: rotate(-1deg);
    }

    .hero .sub {
      font-size: 17px;
      max-width: 560px;
      color: var(--soft);
      line-height: 1.55;
    }

    .hero-grid {
      display: grid;
      grid-template-columns: 1.2fr .7fr;
      gap: 20px;
      align-items: start;
      margin-top: 24px;
    }

    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin: 20px 0 0;
    }

    .chip {
      font-family: var(--font-mono);
      font-size: 10px;
      letter-spacing: .03em;
      background: var(--card);
      border: 1.5px solid var(--ink);
      border-radius: 90px;
      padding: 3px 8px;
    }

    .chip.lime { background: var(--lime); }

    .chip.sky { background: var(--sky); }

    .chip.violet { background: var(--violet); }

    .chip.coral { background: var(--coral); }

    .cta-row {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 20px;
    }

    /* ---------------- hero cube (decorative) ---------------- */
    .cubestage {
      perspective: 700px;
      width: 150px;
      height: 150px;
      margin: 8px auto 0;
    }

    .cube {
      position: relative;
      width: 150px;
      height: 150px;
      transform-style: preserve-3d;
      animation: cubespin 20s linear infinite;
    }

    .cube span {
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      border: 2px solid var(--ink);
      background: var(--lime);
      box-shadow: inset 0 0 0 6px var(--paper);
      font-family: var(--font-mono);
      font-weight: 700;
      font-size: 34px;
      color: var(--ink);
    }

    .cube span:nth-child(1) { transform: rotateY(0deg) translateZ(75px); }
    .cube span:nth-child(2) { transform: rotateY(90deg) translateZ(75px); background: var(--sky); }
    .cube span:nth-child(3) { transform: rotateY(180deg) translateZ(75px); background: var(--coral); }
    .cube span:nth-child(4) { transform: rotateY(-90deg) translateZ(75px); background: var(--violet); }
    .cube span:nth-child(5) { transform: rotateX(90deg) translateZ(75px); background: var(--yellow); }
    .cube span:nth-child(6) { transform: rotateX(-90deg) translateZ(75px); background: var(--mint); }

    @keyframes cubespin {
      from { transform: rotateX(-20deg) rotateY(0deg); }
      to { transform: rotateX(-20deg) rotateY(360deg); }
    }

    /* ---------------- ticker (decorative) ---------------- */
    .ticker {
      overflow: hidden;
      margin: 28px 0 20px;
      border-top: 2px solid var(--ink);
      border-bottom: 2px solid var(--ink);
      background: var(--card);
    }

    .ticker-track {
      display: flex;
      gap: 0;
      width: max-content;
      padding: 7px 0;
      white-space: nowrap;
      font-family: var(--font-mono);
      font-size: 11px;
      letter-spacing: .08em;
      text-transform: uppercase;
      animation: tickerslide 40s linear infinite;
    }

    @keyframes tickerslide {
      from { transform: translateX(0); }
      to { transform: translateX(-50%); }
    }

    /* ---------------- journey map ---------------- */
    .journey {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 8px;
      margin: 0 0 8px;
    }

    .journey a {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 9px 11px;
      background: var(--card);
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      box-shadow: var(--shadow-sm);
      text-decoration: none;
      color: var(--ink);
      font-size: 13px;
      font-weight: 600;
      line-height: 1.25;
    }

    .journey a:hover { background: var(--lime); }

    .journey a b {
      font-family: var(--font-mono);
      font-size: 9px;
      letter-spacing: .08em;
      text-transform: uppercase;
      color: var(--muted);
    }

    .journey .jmore {
      display: flex;
      align-items: center;
      padding: 9px 11px;
      border: 1.5px dashed var(--muted);
      border-radius: 8px;
      font-family: var(--font-mono);
      font-size: 10px;
      color: var(--muted);
      line-height: 1.4;
    }

    @media (max-width: 1020px) {
      .shell { grid-template-columns: minmax(0, 1fr); }
      .sidebar { display: none; }
      .mobile-bar { display: flex; flex-wrap: wrap; position: sticky; top: 0; z-index: 40; background: rgba(244,239,228,.94); backdrop-filter: blur(8px); border-bottom: 2px var(--ink); padding: 8px 12px; align-items: center; gap: 8px; }
      .mobile-bar .brand-mark { width: 30px; height: 30px; font-size: 11px; }
      .mobile-bar .m-title { font-weight: 700; font-size: 13px; line-height: 1.1; }
      .mobile-bar .m-prog { margin-left: auto; font-family: var(--font-mono); font-size: 10px; background: var(--card); border: 1.5px solid var(--ink); padding: 3px 6px; border-radius: 90px; }
      .m-nav { display: flex; }
      html { scroll-padding-top: 96px; }
      main { padding: 0 16px 80px; }
      .hero { padding-top: 28px; }
      .hero-grid { grid-template-columns: 1fr; }
      .cubestage { margin: 0 auto; }
    }

    /* ---------------- pipeline stepper ---------------- */
    .stepper {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 16px 0;
      padding: 12px;
      background: #fff;
      border: 1.5px solid var(--line);
      border-radius: 10px;
    }
    .step {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      flex: 1;
      position: relative;
    }
    .step:not(:last-child)::after {
      content: "";
      position: absolute;
      top: 12px;
      left: 50%;
      right: -50%;
      height: 2px;
      background: #E7DFCC;
      z-index: 0;
    }
    .step-num {
      width: 24px;
      height: 24px;
      border: 2px solid var(--ink);
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: var(--font-mono);
      font-size: 10px;
      font-weight: 700;
      background: #fff;
      z-index: 1;
      transition: all .2s ease;
    }
    .step-label {
      font-family: var(--font-mono);
      font-size: 9px;
      color: var(--muted);
      text-align: center;
      white-space: nowrap;
    }
    .step.on .step-num {
      background: var(--lime);
      border-color: var(--ink);
      box-shadow: 0 0 0 3px rgba(217, 255, 91, 0.4);
    }
    .step.done .step-num {
      background: var(--ink);
      color: var(--lime);
    }
    .step.done .step-label {
      color: var(--ink);
      font-weight: 600;
    }

    /* ---------------- reorder sandbox ---------------- */
    .reorder {
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin: 12px 0;
    }
    .reorder-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 12px;
      background: #fff;
      border: 1.5px solid var(--line);
      border-radius: 8px;
      cursor: grab;
      user-select: none;
      transition: box-shadow .15s ease, border-color .15s ease;
    }
    .reorder-item:hover {
      box-shadow: var(--shadow-sm);
    }
    .reorder-item.dragging {
      opacity: 0.5;
      cursor: grabbing;
      box-shadow: var(--shadow);
    }
    .reorder-item[draggable="true"] {
      cursor: grab;
    }
    .reorder-label {
      flex: 1 1 auto;
      overflow-wrap: anywhere;
    }
    .reorder-moves {
      display: flex;
      gap: 4px;
      flex: 0 0 auto;
    }
    .reorder-move {
      width: 30px;
      height: 30px;
      padding: 0;
      border: 1px solid #D8CFBB;
      border-radius: 6px;
      background: #F8F6F2;
      color: var(--ink);
      font-size: 14px;
      line-height: 1;
      cursor: pointer;
    }
    .reorder-move:hover {
      border-color: var(--ink);
      background: #F7F1E2;
    }
    .drag-handle {
      font-family: var(--font-mono);
      font-size: 12px;
      color: var(--muted);
      flex: 0 0 auto;
      padding: 2px 6px;
      border: 1px solid #D8CFBB;
      border-radius: 4px;
      background: #F8F6F2;
      cursor: grab;
    }
    .reorder-item.dragging .drag-handle {
      cursor: grabbing;
    }

    @media (prefers-reduced-motion: reduce) {
      *,
      *::before,
      *::after {
        animation-duration: .001ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: .001ms !important;
      }
      .cube { transform: rotateX(-20deg) rotateY(-24deg); }
      .ticker-track { animation: none; transform: none; }
    }

    @media print {
      .ticker, .cubestage, .mobile-bar { display: none !important; }
      .journey a { box-shadow: none; break-inside: avoid; }
      .level { break-before: page; }
      .q, .card { break-inside: avoid; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">SR</div>
        <div class="brand-text">Study Bootcamp<span>resume-pdf</span></div>
      </div>

      <div class="side-progress">
        <div class="row"><span>Progress</span><span id="progLabel">0 / 0</span></div>
        <div class="bar"><i id="progBar"></i></div>
      </div>

      <nav class="side-nav" id="sideNav"></nav>

      <div class="side-foot">
        <b>Offline.</b> Everything runs in this file. Nothing is sent anywhere.
      </div>
    </aside>

    <header class="mobile-bar">
      <div class="brand-mark">SR</div>
      <div class="brand-text" style="font-weight: 700; font-size: 13px;">Bootcamp</div>
      <div class="m-prog" id="mProg">0/0</div>
      <nav class="m-nav" id="mNav" aria-label="Levels"></nav>
    </header>

    <main style="margin: 0 24px 120px;">
      <div class="wrap" id="top">
        <!-- Hero -->
        <header class="hero">
          <div class="eyebrow">Interactive study bootcamp</div>
          <h1>Learn it by doing it.</h1>
          <p class="sub">Each level builds on the last. The widgets can fail — that is the point. Read one level, play with its widget, then say the idea back out loud in one sentence.</p>
          <div class="hero-grid">
            <div>
              <div class="chips">
                <span class="chip lime" id="levelChip">0 levels</span>
                <span class="chip sky" id="bossChip">0 boss questions</span>
                <span class="chip coral" id="labChip">0 lab steps</span>
              </div>
              <div class="cta-row">
                <a class="btn primary" href="#level01">Start level 1 &rarr;</a>
                <a class="btn" href="#lab">Skip to the lab</a>
              </div>
            </div>
            <div class="cubestage" aria-hidden="true">
              <div class="cube" id="heroCube"></div>
            </div>
          </div>
        </header>

        <div class="ticker" aria-hidden="true"><div class="ticker-track" id="tickerTrack"></div></div>

        <nav class="journey" id="journey" aria-label="Level map"></nav>

        <!-- Levels -->
        {levels}

        <!-- Boss quiz -->
        {boss}

        <!-- Traps (explicit markers only; empty when the source has none) -->
        {traps}

        <!-- Lab -->
        {lab}

        <!-- Footer -->
        <footer class="footer">
          <b>Interactive Bootcamp</b> &middot; generated by resume-pdf skill
          <div style="margin: 8px 0 0;">Everything runs locally in this file; nothing is sent anywhere.</div>
          <div style="margin: 4px 0 0;">Inconsistencies in the source are taught as traps, never silently corrected.</div>
        </footer>
      </div>
    </main>
  </div>

  <script>
  (function () {
    "use strict";

    /* ---------------- helpers ---------------- */
    const $ = (sel, root) => (root || document).querySelector(sel);
    const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const store = {
      get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
      set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
    };

    /* ---------------- discover structure from the DOM ----------------
       Everything below is derived from what the generator actually emitted,
       so a missing section can never break the whole script. */
    const allSections = $$(".level");
    const levelSections = $$(".level[data-level]");
    const levelIds = levelSections.map((s) => s.id).filter(Boolean);
    const bossQuestions = $$("#quizList .q");
    const labChecks = $$(".checklist input[type=checkbox]");
    const TOTAL = levelIds.length + (bossQuestions.length ? 1 : 0) + (labChecks.length ? 1 : 0);

    /* ---------------- sidebar + mobile nav ---------------- */
    const sideNav = $("#sideNav");
    const mNav = $("#mNav");
    allSections.forEach((s) => {
      if (!s.id) return;
      const badge = s.querySelector(".level-badge");
      const heading = s.querySelector("h2");
      const label = (badge ? badge.textContent + " " : "") + (heading ? heading.textContent : s.id);
      if (sideNav) {
        const a = document.createElement("a");
        a.href = "#" + s.id;
        a.textContent = label;
        sideNav.appendChild(a);
      }
      if (mNav) {
        const a = document.createElement("a");
        a.href = "#" + s.id;
        a.textContent = label;
        mNav.appendChild(a);
      }
    });

    /* ---------------- hero cube (decorative, derived from level numbers) ---------------- */
    const heroCube = $("#heroCube");
    if (heroCube) {
      for (let i = 0; i < 6; i++) {
        const face = document.createElement("span");
        if (levelIds.length) {
          const sec = document.getElementById(levelIds[i % levelIds.length]);
          const badge = sec ? sec.querySelector(".level-badge") : null;
          const num = badge ? badge.textContent.replace(/[^0-9]+/g, "") : "";
          face.textContent = num || String((i % levelIds.length) + 1);
        } else {
          face.textContent = String(i + 1);
        }
        heroCube.appendChild(face);
      }
    }

    /* ---------------- ticker + journey (derived from headings) ---------------- */
    const tickerTrack = $("#tickerTrack");
    if (tickerTrack && levelSections.length) {
      const words = levelSections.map((s) => {
        const h = s.querySelector("h2");
        return h ? h.textContent.trim() : s.id;
      });
      const line = words.join("  \u25C6  ") + "  \u25C6  ";
      tickerTrack.textContent = line;
      const lineW = tickerTrack.scrollWidth || 1;
      const boxW = tickerTrack.parentElement ? tickerTrack.parentElement.clientWidth : 900;
      const copies = Math.max(1, Math.ceil(boxW / lineW));
      const half = line.repeat(copies);
      tickerTrack.textContent = half + half;
    }

    const journey = $("#journey");
    if (journey) {
      levelSections.slice(0, 12).forEach((s) => {
        const badge = s.querySelector(".level-badge");
        const h = s.querySelector("h2");
        const a = document.createElement("a");
        a.href = "#" + s.id;
        const b = document.createElement("b");
        b.textContent = badge ? badge.textContent : "Level";
        const t = document.createElement("span");
        t.textContent = h ? h.textContent : s.id;
        a.appendChild(b);
        a.appendChild(t);
        journey.appendChild(a);
      });
      if (levelSections.length > 12) {
        const more = document.createElement("span");
        more.className = "jmore";
        more.textContent = "+" + (levelSections.length - 12) + " more levels — use the sidebar or chapter bar";
        journey.appendChild(more);
      }
    }

    /* ---------------- hero chips ---------------- */
    const levelChip = $("#levelChip");
    if (levelChip) levelChip.textContent = levelIds.length + (levelIds.length === 1 ? " level" : " levels");
    const bossChip = $("#bossChip");
    if (bossChip) bossChip.textContent = bossQuestions.length + " boss questions";
    const labChip = $("#labChip");
    if (labChip) labChip.textContent = labChecks.length + " lab steps";

    /* ---------------- progress ---------------- */
    let progress = store.get("resume_pdf_progress_v1", {});
    function paintProgress() {
      const done = levelIds.filter((k) => progress[k]).length
        + (progress.quiz ? 1 : 0)
        + (progress.lab ? 1 : 0);
      const pct = TOTAL ? Math.round((done / TOTAL) * 100) : 0;
      const bar = $("#progBar");
      if (bar) bar.style.width = pct + "%";
      const label = $("#progLabel");
      if (label) label.textContent = done + " / " + TOTAL;
      const mp = $("#mProg");
      if (mp) mp.textContent = done + "/" + TOTAL;
      $$(".done-btn").forEach((b) => {
        const k = b.dataset.done;
        b.textContent = progress[k] ? "Done ✓" : "Mark done";
        b.classList.toggle("primary", !!progress[k]);
      });
      $$("#sideNav a").forEach((a) => {
        const id = a.getAttribute("href").slice(1);
        a.classList.toggle("done", !!progress[id]);
      });
    }
    $$(".done-btn").forEach((b) => {
      b.addEventListener("click", () => {
        progress[b.dataset.done] = !progress[b.dataset.done];
        store.set("resume_pdf_progress_v1", progress);
        paintProgress();
      });
    });
    paintProgress();

    /* ---------------- active nav ---------------- */
    const navLinks = $$("#sideNav a");
    if (navLinks.length && "IntersectionObserver" in window) {
      const spy = new IntersectionObserver((entries) => {
        entries.forEach((en) => {
          if (en.isIntersecting) {
            navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
          }
        });
      }, { rootMargin: "-15% 0px -70% 0px" });
      levelSections.forEach((s) => { if (s.id) spy.observe(s); });
    }

    /* ---------------- boss quiz ---------------- */
    let quizAnswers = store.get("resume_pdf_quiz_v1", {});
    const quizList = $("#quizList");
    function paintQuiz() {
      if (!quizList) return;
      const total = bossQuestions.filter((qEl) => qEl.querySelector('button[data-correct="1"]')).length;
      let answered = 0;
      let correct = 0;
      bossQuestions.forEach((qEl, qi) => {
        const picked = quizAnswers[qi];
        const has = typeof picked === "number";
        if (has) answered++;
        const correctBtn = qEl.querySelector('button[data-correct="1"]');
        const correctIdx = correctBtn ? Number(correctBtn.dataset.o) : -1;
        const ungraded = correctIdx < 0;
        if (has && !ungraded && picked === correctIdx) correct++;
        $$("button[data-o]", qEl).forEach((btn) => {
          const oi = Number(btn.dataset.o);
          let cls = "";
          if (has) {
            if (ungraded) cls = oi === picked ? "chosen" : "dim";
            else if (oi === correctIdx) cls = "correct";
            else if (oi === picked) cls = "wrong";
            else cls = "dim";
          }
          btn.className = cls;
          btn.disabled = has;
        });
        const fb = qEl.querySelector(".feedback");
        if (fb) {
          const verdict = fb.querySelector(".verdict");
          if (has) {
            fb.className = "feedback show " + (ungraded ? "self" : (picked === correctIdx ? "ok" : "no"));
            if (verdict) verdict.textContent = ungraded ? "Noted — self-assessment" : (picked === correctIdx ? "Correct" : "Not quite");
          } else {
            fb.className = "feedback";
            if (verdict) verdict.textContent = "";
            else fb.innerHTML = "";
          }
        }
      });
      const ans = $("#quizAnswered");
      if (ans) ans.textContent = answered + " answered";
      const sc = $("#quizScore");
      if (sc) sc.textContent = total ? correct + " / " + total : "Self-assessment";
      const summary = $("#quizSummary");
      if (summary) {
        if (bossQuestions.length && answered === bossQuestions.length) {
          summary.style.display = "";
          const msg = !total
            ? "Self-assessment complete. Revisit any explanations that were unclear."
            : correct >= total / 2
              ? "Solid. Re-read the ones you missed, then start the lab."
              : "Not yet. Work through the levels again with the widgets, then retake this.";
          summary.innerHTML = "<h4>" + (total ? "Score: " + correct + " / " + total : "Self-assessment complete") + "</h4><p style='margin:0'>" + msg + "</p>";
        } else {
          summary.style.display = "none";
        }
      }
    }
    if (quizList) {
      quizList.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-o]");
        if (!btn || btn.disabled) return;
        const qEl = btn.closest(".q");
        if (!qEl) return;
        const qi = bossQuestions.indexOf(qEl);
        if (qi < 0) return;
        quizAnswers[qi] = Number(btn.dataset.o);
        store.set("resume_pdf_quiz_v1", quizAnswers);
        paintQuiz();
      });
    }
    const quizReset = $("#quizReset");
    if (quizReset) {
      quizReset.addEventListener("click", () => {
        quizAnswers = {};
        store.set("resume_pdf_quiz_v1", quizAnswers);
        paintQuiz();
      });
    }
    paintQuiz();

    /* ---------------- lab checklists ---------------- */
    const labState = store.get("resume_pdf_lab_v1", {});
    $$(".checklist input[type=checkbox]").forEach((cb) => {
      if (labState[cb.id]) cb.checked = true;
      cb.addEventListener("change", () => {
        labState[cb.id] = cb.checked;
        store.set("resume_pdf_lab_v1", labState);
      });
    });

    /* ---------------- teach-back notes ---------------- */
    const notes = store.get("resume_pdf_notes_v1", {});
    $$(".teachback-box").forEach((box) => {
      if (notes[box.id]) box.value = notes[box.id];
      box.addEventListener("input", () => {
        notes[box.id] = box.value;
        store.set("resume_pdf_notes_v1", notes);
      });
    });

    /* ---------------- pipeline stepper ---------------- */
    window.runStepper = function (level) {
      const stepper = document.getElementById("stepper" + level);
      const feedback = document.getElementById("stepperFeedback" + level);
      if (!stepper || stepper.dataset.running === "1") return;
      stepper.dataset.running = "1";
      const generation = String(Number(stepper.dataset.generation || "0") + 1);
      stepper.dataset.generation = generation;
      const steps = stepper.querySelectorAll(".step");
      let i = 0;
      function runNext() {
        if (stepper.dataset.generation !== generation) return;
        if (i >= steps.length) {
          if (feedback) {
            feedback.className = "feedback show ok";
            feedback.innerHTML = "<b>Complete</b> — All steps finished successfully.";
          }
          stepper.dataset.running = "0";
          return;
        }
        steps.forEach((s, idx) => s.classList.toggle("on", idx === i));
        steps[i].classList.add("on");
        sleep(800).then(() => {
          if (stepper.dataset.generation !== generation) return;
          steps[i].classList.add("done");
          i++;
          runNext();
        });
      }
      runNext();
    };
    window.resetStepper = function (level) {
      const stepper = document.getElementById("stepper" + level);
      const feedback = document.getElementById("stepperFeedback" + level);
      if (!stepper) return;
      stepper.dataset.running = "0";
      stepper.dataset.generation = String(Number(stepper.dataset.generation || "0") + 1);
      stepper.querySelectorAll(".step").forEach((s) => s.classList.remove("on", "done"));
      if (feedback) {
        feedback.className = "feedback";
        feedback.innerHTML = "";
      }
    };

    /* ---------------- reorder sandbox ---------------- */
    (function setupReorder() {
      $$(".reorder").forEach((container) => {
        let dragged = null;
        const card = container.parentElement;
        const items = Array.from(container.querySelectorAll(".reorder-item"));
        items.forEach((item, idx) => { item.dataset.order = idx + 1; });
        const shuffled = items.slice();
        for (let i = shuffled.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          const tmp = shuffled[i];
          shuffled[i] = shuffled[j];
          shuffled[j] = tmp;
        }
        if (shuffled.every((item, idx) => item.dataset.order == idx + 1)) {
          shuffled.push(shuffled.shift());
        }
        shuffled.forEach((item) => container.appendChild(item));
        function getDragAfterElement(y) {
          const others = items.filter((el) => el !== dragged);
          return others.reduce((closest, child) => {
            const box = child.getBoundingClientRect();
            const offset = y - box.top - box.height / 2;
            if (offset < 0 && offset > closest.offset) return { offset, element: child };
            return closest;
          }, { offset: Number.NEGATIVE_INFINITY }).element;
        }
        function checkOrder() {
          const current = Array.from(container.querySelectorAll(".reorder-item"));
          const correct = current.every((item, idx) => item.dataset.order == idx + 1);
          const fb = card ? card.querySelector(".feedback") : null;
          if (fb) {
            fb.className = "feedback show " + (correct ? "ok" : "no");
            fb.innerHTML = "<b>" + (correct ? "Correct order!" : "Try again — order matters.") + "</b>";
          }
        }
        const checkButton = card ? card.querySelector(".reorder-check") : null;
        if (checkButton) checkButton.addEventListener("click", checkOrder);
        // Pointer-free path: move buttons work with touch and keyboard.
        container.addEventListener("click", (e) => {
          const btn = e.target.closest(".reorder-move");
          if (!btn || !container.contains(btn)) return;
          const item = btn.closest(".reorder-item");
          const dir = Number(btn.dataset.dir);
          const target = dir < 0 ? item.previousElementSibling : item.nextElementSibling;
          if (!target) return;
          if (dir < 0) container.insertBefore(item, target);
          else container.insertBefore(target, item);
          const fb = card ? card.querySelector(".feedback") : null;
          if (fb) { fb.className = "feedback"; fb.innerHTML = ""; }
        });
        items.forEach((item) => {
          item.addEventListener("dragstart", (e) => {
            dragged = item;
            item.classList.add("dragging");
            if (e.dataTransfer) e.dataTransfer.effectAllowed = "move";
          });
          item.addEventListener("dragend", () => {
            item.classList.remove("dragging");
            dragged = null;
            checkOrder();
          });
          item.addEventListener("dragover", (e) => {
            e.preventDefault();
            if (e.dataTransfer) e.dataTransfer.dropEffect = "move";
            if (!dragged) return;
            const after = getDragAfterElement(e.clientY);
            if (after == null) container.appendChild(dragged);
            else container.insertBefore(dragged, after);
          });
          item.addEventListener("drop", (e) => {
            e.preventDefault();
            checkOrder();
          });
        });
      });
    })();

  })();
</script>
</body>
</html>'''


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