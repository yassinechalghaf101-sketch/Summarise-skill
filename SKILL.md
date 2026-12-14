# resume-pdf — OpenCode Skill

Turn lecture notes, slide decks, or PDFs into **one self-contained HTML study artefact** that opens offline and prints cleanly.

## Quick Start

```bash
# once, from the folder containing cli.py (editable install keeps templates/ beside it)
pip install -e .

resume-pdf notes.md --mode A --output resume.html
resume-pdf slides.pdf --mode B --output guide.html
resume-pdf --inspect notes.md      # parse and count; writes nothing
```

No install? `python cli.py …` from that folder. `--output` must end in `.html` or `.htm`; omit it to print to stdout. Errors print `ERROR:` to stderr and exit 1.

**Debug with `--inspect`, never by reading the generated HTML** (12–18k tokens). It reports files, sections with sizes, cards, levels, graded/self-assessment questions, traps, lab steps, and a `WARN:` line for anything the parser silently missed. If `cli.py` is not available, hand-build the page from the source and the rules below; never invent content.

## Intake — ask, don't assume

One message, six questions. The CLI stays non-interactive; you ask, then run it or hand-build.

1. **Mode** — calm résumé (A) or interactive bootcamp (B)? Default B for procedural material.
2. **Look** — paper/ink field guide, or 2–3 concrete alternatives (palette, type, density, motion)?
3. **Running example** — one small domain through all levels, or abstract?
4. **Extras** — cheat sheet, traps, lab checklist, teach-back?
5. **Quiz** — source questions only; explanations and level links; target length.
6. **Constraints** — exam date, must-include/must-exclude topics, language, print or screen first.

If the user says "just do it": Mode B, paper/ink, one running example, all extras, source quiz.

## Modes

| | A — Study Résumé | B — Interactive Bootcamp |
|---|---|---|
| Shape | one concept card per section (ELI5 · Analogy · Under the hood · Where it breaks · Teach back) | ordered levels, pipeline stepper, reorder sandbox, boss quiz, traps, lab |
| JS | none — survives mail clients that strip `<script>` | inline, null-guarded, DOM-driven |

Mode B chrome (hero cube, ticker, journey map, sidebar) is derived from level headings; level, quiz, lab and note progress persists in `localStorage`. Widget patterns live in the `README.md` beside this file — copy them, do not invent new ones.

### The Souq look — frozen pack, do not hand-build

When the user says "like the cs331 page", "Souq", "that field guide", or wants the same look as a guide you built before, the styling is already a file set in `souq/`:

```bash
python souq/build.py --init myguide      # copies body.html + content.json
# fill myguide/body.html prose and myguide/content.json (meta, levels, quiz, widgets)
python souq/build.py myguide out.html --title "Course · Bootcamp"
```

`head.html` and `app.js` stay in the pack and are read on every build, so a widget fix reaches guides you already shipped; only `body.html` and `content.json` are copied. `build.py` fails on an edited `head.html` (record it deliberately with `--new-look`), an unfilled `{{slot}}`, duplicate ids, any external resource, remote CSS and JS syntax errors, and `souq/test_souq.py` proves the golden page still builds byte for byte. Read `souq/README.md` before writing content: seven rules, including one level per source chapter and the disclosure line for authored quiz distractors.

## Source conventions

Markers — any two make a full concept card:

```markdown
# Express Middleware

ELI5: Middleware runs between request and response.
Analogy: Security checkpoints at an airport.
Under the hood: Each receives req, res, next; next() passes control on.
Where it breaks: Forgetting next() hangs the request forever.
Teach back: request -> middleware1 -> ... -> response.
```

No markers? Mode B still works: one level per heading, prose fallback. If the user asked for the Souq look, do not hand-build it — `souq/build.py` owns that styling.

**Boss quiz** — only questions already in the source; never invent distractors.

```markdown
Question 1: What does express.json() do?
A) Validates every body B) Converts responses
C) Parses a JSON body onto req.body D) Enables CORS
Answer: C
Why: It parses the JSON body.   # optional
Level: 1                       # optional
```

No `Answer:` line → ungraded self-assessment: never counted wrong, no score effect. No questions at all → the section says so.

**Traps** — explicit contradictions only, shown as written:

```markdown
Trap: The NoSQL deck calls Cassandra ACID; the course says NoSQL gives up ACID.
```

**Lab** — imperative lines that start with a doing verb (`Run npm install`, `Create server.js`, `Write a GET route`).

## Optional AI enrichment

`--llm` inserts an OpenAI-compatible call between extraction and rendering. It returns validated JSON: all five fields, the original heading, and an exact source excerpt. Only concept cards and level prose may be enriched — quiz, traps and lab stay source-only. Failed sections fall back to their source text. Keys come from `RESUME_PDF_LLM_API_KEY` or `OPENAI_API_KEY`; never put a key on the command line. Source sections leave the machine when a remote provider is used: use a local or institution-approved endpoint for confidential material. The output HTML stays offline. Limit calls with `--llm-max-sections N` (default 12).

## Guarantees

- One file, inline CSS/JS, no CDN, no webfonts; works with the network off and prints cleanly.
- Source-grounded: the default path only rearranges source text; AI text needs a validated exact excerpt.
- Long sections are chunked, never dropped; a scanned/image-only source fails instead of producing a hollow page.
- Unsupported formats, unknown options and bad values fail with `ERROR:` and exit 1.
- Mode A ships zero JavaScript; Mode B is null-guarded.
- Traps are never silently corrected.

## Supported formats

`.pdf` (pypdf) · `.docx` (python-docx, text boxes and shapes included) · `.md`/`.txt` (stdlib). RTF and PowerPoint are rejected — convert to PDF or Markdown first.

## Before you ship

```bash
python test_pkg.py && python test_e2e.py && python test_llm.py && python test_verify.py && python test_formats.py
resume-pdf source.md --mode B --output out.html
python verify.py out.html --mode B
```

`verify.py` fails on unclosed tags, duplicate ids, leftover placeholders, missing script/levels, automatic external resources, CSS/JS network calls, and quiz items with more than one correct answer; ordinary external hyperlinks are allowed. With Node.js it also runs `node --check`; `--skip-js` disables that.

Then in a browser: zero console errors; every widget works; reload keeps progress; 390 px has no horizontal overflow; network off still renders; print preview hides cube and ticker. Full checklist in `README.md`.
