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
from pathlib import Path

from extract import extract_text
from parse import (
    iter_section_chunks,
    strip_question_blocks,
    parse_fields_from_brief,
    split_sections,
    chunk_text,
    _derive_reorder_labels,
    _derive_stepper_labels,
)
from render import (
    build_concept_cards,
    build_levels,
    build_boss_quiz,
    build_traps,
    build_lab,
    escape_html,
    FIELD_NAMES,
    QUESTION_BLOCK_RE,
)

# Re-exports for backward compatibility with tests
from parse import FIELD_NAMES as _FIELD_NAMES
from parse import FIELD_MARKERS
from parse import _LABEL_ONLY
from parse import _clean_heading

__version__ = "2.9.0"


def _force_utf8():
    """Keep messages readable when stdout/stderr default to a legacy codepage."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def fail(message):
    print("ERROR: " + message, file=sys.stderr)
    sys.exit(1)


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