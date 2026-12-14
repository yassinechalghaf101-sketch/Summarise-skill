# Changelog

## Unreleased

### Added

- `souq/` — a frozen visual pack that rebuilds the reference study guide byte for byte: `head.html` (whole `<head>`, hash-pinned in `head.sha256`), `body.html` (chrome), `content.json` (meta, levels, quiz, widget data), `app.js` (frozen engine), `build.py` (stitch + gate), `test_souq.py` (golden hash + drift cases).
- `build.py --check PAGE` validates a page built elsewhere; `--new-look` records a deliberate `head.html` edit.

### Changed

- `--init` now copies `body.html` + `content.json` only. `head.html` and `app.js` are read from the pack on every build, so widget fixes reach guides already shipped instead of forking the engine per guide.
- Nav, journey map and slot text are rendered at build time from `content.json`; progress keys are prefixed by `meta.storeKey` so two guides on one origin do not share progress.
- The gate now fails an edited `head.html` (previously it compared the output to the same file and always passed), catches unfilled `{{slots}}` and remote CSS, and skips `node --check` cleanly when Node is absent.

### Fixed

- `_find_sentence_cut` raised `UnboundLocalError` when a paragraph had no sentence terminator inside the first `max_chars` (hit by `test_pkg.py`); it now takes the last match or falls through to the newline/word fallback.

## 2.9.0 — honest summarization, derive-or-drop exercises, module split, better segmentation

### Changed

- **Honest offline mode:** Unmarked sections now render a single "Summary" card/level instead of inventing five fabricated fields (ELI5, Analogy, etc.). The default path truly extracts and organizes source text only.
- **Derive-or-drop exercises:** Pipeline steppers and reorder sandboxes appear only when the source contains real ordered sequences (numbered lists, arrow chains, first/then/finally). Missing sequences show an explanatory note instead of fake widgets.
- **Same-line quiz options:** Questions with options on a single line (A) Foo B) Bar Answer: A) now parse correctly.
- **Module split:** `cli.py` (955 lines) split into `extract.py`, `parse.py`, `render.py` + thin `cli.py` wrapper. All tests pass with byte-identical output on fixtures and the exam PDF.
- **Text normalization:** PDF/DOCX extraction now joins wrapped lines, strips dot leaders, fixes soft hyphens, and collapses whitespace before parsing.
- **Sentence-aware chunking:** `chunk_text` prefers paragraph then sentence boundaries, never splits inside a question.
- **Quiz regex hardened:** `build_boss_quiz` handles both line-separated and same-line options.

### Fixed

- Exam PDF no longer produces 4 identical "Subject:" levels — form labels fall back to real headings (`Database Management Systems`).
- Sidebar labels truncated to 62 chars with full title in tooltip.
- Verifier accepts "summary-only" concept cards.
- Empty extraction now fails with clear ERROR instead of writing hollow page.

## 2.7.0 — smaller context, same output

### Changed

- **HTML templates extracted** to `templates/mode_a.html` and
  `templates/mode_b.html`, loaded beside `cli.py`. `cli.py` drops from 86 KB
  to 38 KB, so reading the parser or the CLI costs half the tokens it did;
  widget work reads one 43 KB template instead of the whole program. The
  rendered bytes are identical (verified against the pre-extraction
  constants). The editable install keeps `templates/` beside `cli.py`; a
  missing folder now fails with a pointed `ERROR` instead of a `NameError`.
- **`SKILL.md` trimmed from 10.6 KB to 5.7 KB.** It keeps the intake, run
  commands, source conventions, guarantees and ship checks; the field-guide
  layout description and the file inventory moved out, and the widget cookbook
  now lives in `README.md`. The skill points at `--inspect` instead of reading
  generated HTML.
- **`skill.json` condensed**: duplicate bullets merged, UI-only detail removed,
  examples cut to three.
- Removed unused `__init__.py`; the installed skill's unreferenced `assets/`
  (50 KB of old design files) was dropped.

## 2.6.1 — real level titles

### Fixed

- **Form labels were used as section titles.** On a PDF that opens with
  `Subject:`/`Name:`/`Date:` fields, every chunk was titled `Subject:` and the
  sidebar showed four identical entries. A label-only heading now falls back
  to the first real line of the section (`Database Management Systems`), and
  to `Level N` when there is none. Headings from Markdown and structural
  numbering are untouched.
- **Very long headings wrapped four lines in the sidebar.** Nav labels are
  trimmed to 62 characters with the full text in the tooltip.

## 2.6.0 — usable errors, a named command, visible parsing

### Fixed

- **Error paths crashed on Windows.** Messages used characters a cp1252
  console cannot encode, so every validation error (`File not found`,
  `Invalid mode`, unknown option, bad limit, extraction failure) ended in a
  `UnicodeEncodeError` traceback. `stdout`/`stderr` are now UTF-8 with
  replacement, and status lines use `ERROR:` / `WARN:` / `OK`.
- **`--output` accepted any extension**, silently writing HTML into files such
  as `guide.pptx`. Only `.html` and `.htm` are accepted now.
- **Empty extraction produced a plausible page.** A scanned or image-only PDF
  is reported with a `WARN:` and skipped; if every source is empty the run
  fails with exit 1 instead of writing a hollow page.
- **`verify.py` raised `FileNotFoundError`** for a missing file; it now prints
  `ERROR: cannot read …` and exits 1. A `--mode` with no value is also caught.

### Added

- **`--inspect`** parses without writing HTML and reports files, sections
  (with sizes), cards, levels, graded/self-assessment question counts, traps
  and lab steps. This is the supported way to debug a run without reading the
  generated page.
- **`resume-pdf` command** via `pyproject.toml` and `pip install -e .`;
  `python cli.py` remains the fallback. The version comes from
  `cli.__version__`, and a test keeps it in sync with `skill.json`.
- **`--version`**, and `--mode` now accepts lowercase.
- Success output names the mode.

### Changed

- `README.md`, `SKILL.md` and `skill.json` document the install, `--inspect`,
  the output-extension rule and the empty-source behaviour.
- Version `2.5.0` → `2.6.0`.

## 2.5.0 — parsing accuracy and real interactions

### Fixed

- **Numbered instructions became levels.** `split_sections` treated any
  `1. ...` line as a heading. Only structural numbered headings
  (`1. Chapter`, `1. Section`, `1. Part`, `1. Unit`, `1. Lesson`) split now;
  numbered steps stay inside their section.
- **Numbered questions were invisible.** The boss quiz now recognises
  `1. ...?` / `1. ...:` prompts with lettered options, so question-style
  sources (for example exam papers) yield questions instead of headings.
- **Answerless questions were marked wrong.** A question with no
  `Answer:` line is now an ungraded self-assessment: it is labelled, gives
  neutral feedback, and is excluded from the score.
- **Reorder sandbox started solved.** Items are shuffled on load, with an
  explicit Check order action. Drag-only interaction is gone: each item has
  move up/down buttons that work with touch and keyboard.
- **AI enrichment skipped long sections.** Enrichment now uses the same
  bounded chunker as the renderer instead of excluding sections above 8,000
  characters and truncating to 6,000, so long sections are fully enriched
  with continuation headings.

### Added

- `fixtures/` with a real PDF, DOCX and Markdown source plus their generator;
  `test_formats.py` checks extraction and generation from them.
- `test_browser.py`, an optional Playwright suite for reorder, self-assessment
  scoring, stepper reset and 390 px layout. It skips cleanly without Playwright.

### Changed

- Documentation and `skill.json` describe numbered questions, ungraded
  self-assessment, the reorder controls and the new test files.
- Version `2.4.0` → `2.5.0`.

## 2.4.0 — parsing and verification hardening

### Fixed

- **Long-section data loss.** Sections are split into ordered, bounded chunks
  with continuation headings instead of discarded. Oversized paragraphs are
  handled, and fallback level prose is no longer truncated to 400 characters.
- **Pipeline reset race.** A generation token invalidates pending stepper
  callbacks on Reset, preventing stale animation and completion feedback.
- **Misleading RTF support.** `.rtf` is now explicitly rejected and removed from
  the supported-format documentation.
- **Silent CLI input errors.** Unknown options, missing option values,
  unsupported extensions, and negative LLM limits now fail with clear errors.
- **Documentation.** Removed the remaining `.pptx` usage example.
- **Mobile extraction overflow.** Long unbroken PDF/DOCX text now wraps inside level introductions instead of widening the page.

### Changed

- **`verify.py`** now separates HTML structure, duplicate-id/placeholder,
  offline-resource, CSS/JS network, and JavaScript syntax checks. External
  hyperlinks are allowed; automatic resources are not. Node.js is used when
  available, with `--skip-js` as an override.
- Added `test_verify.py` and regression coverage for every fix above.
- Version `2.3.0` → `2.4.0`.

## 2.3.0 — optional validated AI enrichment

### Added

- **OpenAI-compatible LLM provider** in `llm.py`, using only the Python
  standard library. Enable with `--llm`; configure model, base URL and section
  limit through the environment or CLI overrides.
- **Structured, source-grounded responses.** Every enriched section must
  preserve its heading, contain all five concept fields, and quote an exact
  source excerpt. Python validates the JSON before rendering.
- **Per-section fallback** on invalid output, timeouts or API errors.
- **Source-only assessment content.** AI enrichment affects concept cards and
  level prose only; quiz questions, traps and lab steps still use the original
  corpus.
- **`test_llm.py`** with mocked transport, validation and fallback checks. No
  API key or network is needed.

### Changed

- Version `2.2.0` → `2.3.0`.
- Documentation now distinguishes offline generated output from optional
  network use during `--llm` generation.

## 2.2.0 — field-guide patterns

Brings the patterns proven in a real 7-chapter course guide back into the skill.

### Added

- **Intake step.** `SKILL.md`, `README.md` and `skill.json` now tell the agent
  to ask six questions before building: mode, look, running example, extras,
  quiz depth, constraints. `cli.py` stays non-interactive.
- **Hero cube, ticker and journey map** in Mode B. All three derive their text
  from level headings, are decorative, freeze under `prefers-reduced-motion`,
  and disappear in print.
- **Quiz feedback.** `Why:` / `Explanation:` and `Level:` are parsed per
  question; after answering, the feedback shows the reason and links back to
  that level. Answers still lock and persist.
- **Traps section.** Explicit `Trap:` / `Conflict:` lines become a dedicated
  section. No markers, no section. Wording is never rewritten.
- **Mobile chapter bar.** Chapter pills scroll on a second row under 1020 px,
  with `scroll-padding-top` so anchors are not hidden under the sticky bar.
- **`verify.py`.** Stdlib checker for unclosed tags, duplicate ids, external
  requests, unreplaced placeholders, missing script/levels, and questions with
  more than one correct answer.
- **Widget cookbook** in `SKILL.md`: ten proven widget patterns and the failure
  path each must expose.

### Fixed

- Grid columns now use `minmax(0, 1fr)`, removing horizontal overflow at 390 px.
- Short tickers repeat enough copies to fill the viewport, so the loop has no gap.
- `.pptx` examples removed from the spec — PowerPoint was never supported.

### Changed

- Version `2.1.0` → `2.2.0`.
- `test_pkg.py` and `test_e2e.py` fixtures cover why/level, traps, hero, ticker,
  journey and mobile nav.
