#!/usr/bin/env python3
"""
HTML rendering: concept cards, levels, quiz, traps, lab.
"""

import re

from parse import (
    FIELD_NAMES,
    QUESTION_BLOCK_RE,
    strip_question_blocks,
    parse_fields_from_brief,
    iter_section_chunks,
)


def escape_html(s):
    """Escape HTML special characters."""
    return (s
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;"))


def make_concept_card(fields, title=""):
    """Render a single concept card HTML."""
    # If only summary field present (no markers), render a simple prose card
    if "summary" in fields and not any(fields.get(k) for k in FIELD_NAMES):
        summary = escape_html(fields.get("summary", ""))
        heading = escape_html(title.strip()) if title and title.strip() else "Concept"
        return f'''<div class="concept-card summary-only">
  <h3>{heading}</h3>
  <p>{summary}</p>
</div>'''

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


def build_levels(corpus_text):
    """Build ordered levels HTML from the full corpus for Mode B.

    One level per source section, each with a pipeline stepper, a reorder
    sandbox, a "where it breaks" note, and a teach-back self-check.
    Nothing is invented: every line traces to the source section.
    """
    from parse import _derive_reorder_labels, _derive_stepper_labels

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

        # Derive reorder labels - only if a real ordered sequence exists in the source
        reorder_labels = _derive_reorder_labels(fields.get("analogy", ""), heading)
        reorder = ""
        if reorder_labels and fields.get("analogy"):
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

        # Build stepper widget only if real sequence found
        stepper_html = ""
        if stepper_labels:
            stepper_html = f'''<div class="card">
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
  </div>'''
        else:
            # No real sequence found - show a simple note
            stepper_html = f'''<div class="card">
    <h4>Pipeline Stepper</h4>
    <p style="font-size: 13px; color: var(--muted); margin-bottom: 12px;">
      {escape_html(fields.get("under_hood", "Steps execute in order. Each step must complete before the next begins."))}
    </p>
    <p class="note">No ordered sequence detected in the source for this level. Add numbered steps, arrow chains (A → B → C), or first/then/finally patterns to enable the interactive stepper.</p>
  </div>'''

        level_html = f'''<section class="level" data-level="1" id="level{level_num:02d}">
  <div class="level-head">
    <span class="level-badge">Level {level_num}</span>
    <h2>{escape_html(title)}</h2>
  </div>
  <p class="lede">{escape_html(fields["eli5"])}</p>

  {stepper_html}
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
    <p style="font-size: 13px; color: var(--muted); margin-bottom: 12px;">
      No source sections found to build a pipeline from.
    </p>
    <p class="note">Add headings to your source document to create levels with interactive steppers.</p>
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
    # Option regex: matches A) Option text, B) Option text on same line or separate lines
    opt_re = re.compile(r"^\s*([A-Da-d])\s*[.)]\s*(.+)$")
    # Also match options on same line: A) Opt1 B) Opt2 C) Opt3 D) Opt4
    # Match option letter followed by text, stopping before next option pattern (letter + ) or .) 
    # or Answer:/Correct:/Why:/Explanation:/Level: or end of string
    opt_same_line_re = re.compile(
        r"([A-Da-d])\s*[.)]\s*(.+?)(?=\s+[A-Da-d]\s*[.)]|\s*(?:Answer|Correct|Why|Explanation|Level)\s*[:\-]|\s*$)",
        re.IGNORECASE | re.DOTALL,
    )

    matches = list(q_re.finditer(corpus_text))
    for i, m in enumerate(matches):
        qtext = (m.group("explicit") or m.group("numbered")).strip()
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(corpus_text)
        block = corpus_text[m.end():block_end]

        options = []
        answer_idx = -1
        why = ""
        level = ""

        # First try to find options on separate lines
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

        # If options look like they contain multiple options on one line (e.g., "A) Foo B) Bar Answer: A"),
        # also try same-line parsing and merge results
        def _looks_like_packed_options(opt_list):
            if len(opt_list) != 1:
                return False
            opt = opt_list[0]
            # Contains another option letter followed by ) or .
            return bool(re.search(r"\b[B-Db-d]\s*[.)]", opt))

        if _looks_like_packed_options(options):
            # Try same-line parsing on the whole block
            same_line_opts = []
            for om in opt_same_line_re.finditer(block):
                same_line_opts.append(om.group(2).strip())
            if len(same_line_opts) >= 2:
                options = same_line_opts
        elif not options:
            # If no options found on separate lines, try same-line options
            for om in opt_same_line_re.finditer(block):
                options.append(om.group(2).strip())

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
            correct = ' data-correct="1"' if has_answer and oi == q["c"] else ""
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