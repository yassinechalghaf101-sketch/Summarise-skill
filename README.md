# resume-pdf

Turn lecture notes, slide decks or PDFs into **one self-contained HTML study artefact** that opens in any browser, works offline, and prints cleanly.

Two modes:

| Mode | What you get | JavaScript |
|------|--------------|-----------|
| **A** | A calm *Study Résumé* — one concept card per source section | none |
| **B** | An *Interactive Bootcamp* — hero cube, ticker, journey map, levels, widgets, boss quiz with explanations, traps, lab checklist | inline |

---

## Ask first

The skill is meant to be used by an agent that **asks before it builds**. The
six questions that change the output:

1. **Mode** — calm résumé (A) or interactive bootcamp (B)? Default B for procedural material.
2. **Look** — keep the paper/ink field-guide style, or propose 2–3 concrete alternatives?
3. **Running example** — thread one small domain through every level, or stay abstract?
4. **Extras** — cheat sheet, traps section, lab checklist, teach-back notes?
5. **Quiz** — source questions only; explanations and level links on/off; target length.
6. **Constraints** — exam date, must-include topics, language, print or screen first.

`cli.py` is non-interactive. The asking happens in the agent conversation,
then the agent runs the CLI (or hand-builds when the request is unusual).


## Install

```bash
cd resume-pdf-harness
pip install -e .
```

That installs the `resume-pdf` command plus its two readers (`python-docx`, `pypdf`); `.md` and `.txt` use the standard library. On a machine without network, add `--no-build-isolation`.

If the shell cannot find `resume-pdf` afterwards, add the folder pip prints (`…\Python\Scripts` on Windows) to PATH, or keep using `python cli.py …` from this folder.

**Note:** PowerPoint (`.pptx`) and RTF (`.rtf`) are not supported. Convert to PDF or TXT/Markdown first. Unsupported extensions and unknown CLI options fail with clear errors instead of being silently accepted.

Long sections are split into ordered chunks with continuation headings rather than discarded. Chunking prefers paragraph, line, and word boundaries, and also handles an individual oversized paragraph.

## Use

```bash
resume-pdf lectureNotes.md --mode A --output resume.html
resume-pdf slides1.pdf slides2.pdf --mode B --output guide.html
resume-pdf deck.docx --mode B --output bootcamp.html
resume-pdf --inspect lectureNotes.md
```

`--output` must end in `.html` or `.htm`; omit it to print the page to stdout.

Or import it:

```python
from cli import main
main()
```

### The frozen Souq look

`--mode B` fixes the structure, but the styling still comes from the template in the repo, so two runs can look different. When the look must not drift — "same as the graph theory guide", "the cs331 page", "Souq" — use the frozen pack in `souq/` instead of the renderer:

```bash
python souq/build.py --init myguide
# write the prose into myguide/body.html and the data into myguide/content.json
python souq/build.py myguide guide.html --title "MATH348 · Graph Theory"
python souq/build.py --check guide.html
```

`head.html` holds the palette, type, spacing, hero cube, ticker, map grid, and `app.js` holds the widget engine — both are read from `souq/` on every build, so a widget fix reaches guides already shipped and only the prose and data live in your work folder. `build.py` refuses to write a page with an edited `head.html` (`--new-look` records a deliberate one), an unfilled `{{slot}}`, duplicate ids, an external resource, remote CSS or a JS syntax error — so a passing build is the look guarantee, not a vibe. `python souq/test_souq.py` rebuilds a fixture page and compares it to `golden.sha256`, then checks each of those failures still fails. The seven content rules (one level per source chapter, five-field cards, disclosed quiz distractors) are in `souq/README.md`; read them before writing text, not after.

The pack is deliberately separate from `cli.py`: `templates/mode_b.html` is the older Mode B page and stays the renderer's default, while the frozen Souq pack exists for the one look you want repeated exactly. Nothing routes between them — pick per request.

## Debug a run

`resume-pdf --inspect source.md` parses without writing HTML and prints what
was found:

```
files: notes.md
sections: 2
  - Event Loop (352 chars)
  - Middleware (287 chars)
cards: 2   levels: 2
quiz: 2 questions (1 graded, 1 self-assessment)
traps: 0   lab: 3
```

`quiz: 0` means no `Question N:` block with lettered options was found.
`(untitled)` means the section needs a heading. Errors print `ERROR:` to
stderr and exit 1; `WARN:` lines never stop the build. Use this instead of
opening the generated HTML to check a run.

## Optional AI enrichment

By default the parser is deterministic and makes no network requests. Add
`--llm` to enrich concept cards and level explanations through an
OpenAI-compatible chat-completions API:

```bash
export RESUME_PDF_LLM_API_KEY="your-key"
export RESUME_PDF_LLM_MODEL="gpt-4o-mini"                 # optional
export RESUME_PDF_LLM_BASE_URL="https://api.openai.com/v1" # optional
python cli.py lectureNotes.md --mode B --llm --output guide.html
```

`OPENAI_API_KEY`, `OPENAI_MODEL`, and `OPENAI_BASE_URL` also work. Keys are read
from the environment, never accepted as command-line arguments. Use
`--llm-max-sections N` to cap cost (default 12), and `--llm-model` or
`--llm-base-url` to override the environment. Source sections are sent to that
endpoint; use a local or institution-approved provider for confidential course
material, and only use a base URL you trust with your API key.

The model returns structured JSON, not HTML. Every section must contain all
five concept fields, preserve its original heading, and include an exact source
excerpt. Invalid responses, timeouts, and API errors fall back to that section's
source text. Only concept cards and levels are enriched: **quiz questions,
traps, and lab steps always come from the original source.** The generated HTML
still works completely offline.

## How to write your source

The parser reads your document as it is. You get the best results when each section has these markers:

```markdown
# Express Middleware

ELI5: Middleware are functions that run between request and response.
Analogy: Like security checkpoints at an airport.
Under the hood: Each middleware receives req, res, next. Calling next() passes control on.
Where it breaks: Forgetting next() hangs the request forever.
Teach back: request -> middleware1 -> middleware2 -> ... -> response.
```

Any two markers are enough to be recognised. With **no** markers at all the bootcamp still works — it falls back to your own prose, one level per heading.

### Boss quiz

Questions are only used if they already exist in your source:

```markdown
Question 1: What does app.use(express.json()) do?
A) Validates every body against a schema
B) Converts the response to JSON
C) Parses a JSON request body and puts it on req.body
D) Enables CORS for JSON requests
Answer: C
Why: express.json() parses the JSON body into req.body.
Level: 1
```

Distractors are never invented. If your document has no questions, the boss section says so instead of making them up. `Why:` and `Level:` are optional; when present, the feedback after answering shows the reason and a link back to that level.

### Traps

Contradictions in the source are taught, not hidden. Mark them explicitly:

```markdown
Trap: The NoSQL deck calls Cassandra ACID; the same course says NoSQL gives up ACID.
Conflict: File names say "Chapter 1", the deck footer says "Chapter 7".
```

Only explicit markers become the Traps section. Nothing is inferred and the wording is never rewritten. No markers, no section.

### Lab

Lab steps are imperative lines that start with a doing verb:

```markdown
Run npm install express to install the framework.
Create a file called server.js with the app setup.
Write a GET route that returns a JSON payload.
```

---

## What the output guarantees

- **One file.** Inline CSS and inline JS. No CDN, no webfont fetch, no build step.
- **Offline output.** Open it with the network off and everything still works. Only optional `--llm` generation uses the network.
- **Source-grounded.** The default path only rearranges source text. Optional AI sections require an exact source excerpt and fall back when validation fails.
- **Mode A has zero JavaScript** — if a mail client strips `<script>`, it still renders perfectly.
- **Mode B is null-guarded** — a missing section can never break the whole script.
- **Feedback explains.** An answered quiz question can show why and the level to revisit.
- **Traps stay visible.** Source contradictions get their own section; they are never silently corrected.
- **Mobile keeps its navigation.** Chapter pills scroll on a second row under 1020 px; no horizontal overflow at 390 px.
- **Motion is optional.** The cube and ticker freeze under `prefers-reduced-motion` and disappear in print.
- **Progress persists** in `localStorage` (levels, quiz answers, lab ticks, teach-back notes).

## Widget cookbook

A widget must model a real state transition, expose a failure path, and print a
verdict. Copy these proven patterns rather than inventing new ones:

| Pattern | Shape | Failure it must show |
|---------|-------|----------------------|
| Pipeline stepper | 3–5 ordered steps, Run / Reset | a step that never completes |
| Reorder sandbox | 3 items, shuffled on load, drag or arrow buttons | wrong order is rejected |
| State machine | Run → crash → rollback / commit | crash without rollback loses data |
| Lock comparison | same workload, no locks vs 2PL | lost update changes the total |
| Cycle detector | precedence graph, real DFS | a 2-cycle is named as a cycle |
| Quorum calculator | RF / W / R sliders | `R + W <= RF` shows no guarantee |
| Shard lab | range / hash / date, kill a node | data unavailable without a replica |
| Constraint tester | try inserts against rules | invalid row is rejected |
| For-all matrix | division as a matrix of matches | empty matrix = empty result |
| Comparison toggle | two models, same data | the wrong model loses a guarantee |

Rules: every widget has a **Reset**; no widget mutates shared state; labels come
from the source, never invented; a missing root is a no-op, not a crash.

## Before you ship it

Automated checks first:

```bash
python test_pkg.py
python test_e2e.py
python test_llm.py
python test_verify.py
python test_formats.py
python cli.py source.md --mode B --output out.html
python verify.py out.html --mode B
```

`test_formats.py` runs real PDF and DOCX fixtures from `fixtures/` through extraction and generation. `test_browser.py` is optional: install Playwright and Chromium to check reorder, quiz scoring, stepper reset and 390 px layout in a real browser; it skips cleanly otherwise.

`verify.py` checks structure, duplicate IDs, placeholders, automatic external resources, CSS/JS network calls, and inline JavaScript syntax when Node.js is available. External hyperlinks are allowed. `--skip-js` disables syntax checking. It does not replace browser interaction tests.

Then in a browser:

1. Console shows zero errors.
2. Click every widget in mode B: Run Pipeline, Reset, reorder with drag or the arrow buttons, answer a boss question (why + level link appear), tick a lab box, mark a level done.
3. Reload. Progress, quiz answers, lab ticks and teach-back notes all survive.
4. Resize to 390 px. `document.documentElement.scrollWidth` equals `clientWidth`; the chapter pills still work.
5. Turn the network off and reload. It must still work.
6. Print preview: no cube, no ticker, no clipped cards.

## Files

```
skill.json        the spec — point another harness at this
cli.py            extraction, parsing, CLI and HTML assembly
templates/        mode_a.html and mode_b.html, loaded beside cli.py
souq/             frozen Souq-edition pack: head.html, head.sha256, body.html, content.json, app.js, build.py, test_souq.py
llm.py            optional validated AI enrichment (stdlib only)
verify.py         static/offline checker plus optional Node.js syntax validation
pyproject.toml    packaging: `resume-pdf` command, dependencies, version
test_pkg.py       unit/self-checks
test_e2e.py       end-to-end CLI checks
test_llm.py       mocked AI provider and validation checks
test_verify.py    verifier regression checks
test_formats.py   real PDF/DOCX fixtures, extraction and generation
test_browser.py   optional Playwright interaction checks
fixtures/         tiny real PDF/DOCX/Markdown inputs and their generator
CHANGELOG.md      version history
```

The templates are read from `templates/` next to `cli.py`, which is what the
documented `pip install -e .` keeps in place. A non-editable install does not
copy them; use the editable install or `python cli.py` from the repo.
