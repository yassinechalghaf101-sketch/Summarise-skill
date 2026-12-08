# resume-pdf — OpenCode Skill

Turn lecture notes, slide decks, or PDFs into **one self-contained HTML study artefact** that opens in any browser, works offline, and prints cleanly.

## Quick Start

```bash
# once, from the folder containing cli.py
pip install -e .

resume-pdf lectureNotes.md --mode A --output resume.html
resume-pdf slides.pdf --mode B --output guide.html
resume-pdf deck.docx --mode B --output bootcamp.html
resume-pdf --inspect lectureNotes.md          # what the parser found, no file
resume-pdf lectureNotes.md --mode B --llm --output guide.html  # optional AI
```

Without the install, `python cli.py …` works from that same folder. `--output`
must end in `.html`/`.htm`; omit it to print to stdout. Debug with
`--inspect` (sections, cards, levels, quiz, traps, lab) instead of reading the
generated page.

## Step 0 — Intake: ask, don't assume

Before generating, ask the user these six questions. `cli.py` stays
non-interactive; the agent asks, then either runs the CLI or hand-builds.

1. **Mode** — calm résumé (A) or interactive bootcamp (B)? Default B for procedural material.
2. **Look** — keep the paper/ink field-guide system, or propose 2–3 concrete alternatives (palette, type, density, motion) before building?
3. **Running example** — thread one small domain through all levels, or stay abstract?
4. **Extras** — cheat sheet? traps section? lab checklist? teach-back notes?
5. **Quiz** — source questions only (never weaken this); explanations and level links on/off; target length.
6. **Constraints** — exam date, must-include/must-exclude topics, language, print or screen first.

Ask only what changes the output. If the user says "just do it", take the
defaults: Mode B, paper/ink, one running example, all extras, source quiz.

## Two Modes

| Mode | Name | What you get | JavaScript |
|------|------|--------------|-----------|
| **A** | Study Résumé | One concept card per source section (ELI5 · Analogy · Under the hood · Where it breaks · Teach back) | **none** — survives mail-client `<script>` stripping |
| **B** | Interactive Bootcamp | Hero cube, ticker, journey map, ordered levels, pipeline stepper, reorder sandbox, boss quiz with why + level link, traps section, lab checklist, teach-back, progress persisted in localStorage | inline, null-guarded, DOM-driven |

## Field-guide layout (Mode B)

The page reads as one continuous field guide, in this order:

1. **Hero** — one line of promise, progress chips, two CTAs, and a rotating CSS 3D cube whose faces carry level numbers.
2. **Ticker** — one scrolling line of level headings, derived from the source. Seamless (two identical halves).
3. **Journey map** — clickable cards for the first 12 levels, then a "+N more" card. Derived from headings.
4. **Levels** — one per source section, each with a stepper, reorder sandbox, "where it breaks" note and teach-back box.
5. **Boss quiz** — only source questions, with feedback and a link back to the level.
6. **Traps** — explicit `Trap:` / `Conflict:` markers, shown as stated.
7. **Lab** — imperative steps from the source as a checklist.
8. **Footer** — offline statement and the "traps are never silently corrected" rule.

Decorative pieces (`cube`, `ticker`) are `aria-hidden`, freeze under
`prefers-reduced-motion`, and are hidden in print.


## Optional AI enrichment

The default parser is deterministic and offline. `--llm` adds an
OpenAI-compatible provider between extraction and rendering. It returns
structured JSON with all five fields, the original heading, and an exact source
excerpt. Python validates that JSON before rendering; failed sections fall back
to source text.

Only concept cards and level prose may be AI-enriched. Quiz questions, traps,
and lab steps always come from the original source. Configure with
`RESUME_PDF_LLM_API_KEY` (or `OPENAI_API_KEY`), optional model/base-url
variables, and `--llm-max-sections` (default 12). Never put API keys on the
command line. Source sections leave the machine when a remote provider is used;
confidential material requires a local or institution-approved endpoint, and the
base URL must be trusted with the API key. Generated HTML remains fully offline.

## Source Conventions

Best results when each section has these markers:

```markdown
# Express Middleware

ELI5: Middleware are functions that run between request and response.
Analogy: Like security checkpoints at an airport.
Under the hood: Each middleware receives req, res, next. Calling next() passes control on.
Where it breaks: Forgetting next() hangs the request forever.
Teach back: request -> middleware1 -> middleware2 -> ... -> response.
```

Any two markers are enough to be recognised. With **no** markers at all, Mode B still works — one level per heading, prose fallback.

### Boss Quiz

Only uses questions that **already exist** in your source. Never invents distractors.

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

`Why:` (or `Explanation:`) and `Level:` are optional. When present, the
feedback after answering shows the reason and a link back to that level.

### Traps

A source that contradicts itself is a teaching moment, not an error to hide.
Mark it explicitly:

```markdown
Trap: The NoSQL deck calls Cassandra ACID; the same course says NoSQL gives up ACID.
Conflict: File names say "Chapter 1", the deck's own footer says "Chapter 7".
```

Each marker becomes one item in a dedicated **Traps** section. Only explicit
markers are used — nothing is inferred, and the wording is never rewritten.
No markers means no section.

### Lab Checklist

Imperative lines starting with a doing verb:

```markdown
Run npm install express to install the framework.
Create a file called server.js with the app setup.
Write a GET route that returns a JSON payload.
```

## Widget cookbook

A widget must model a real state transition, expose a failure path, and
print a verdict. Copy these proven patterns rather than inventing new ones:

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

Rules: every widget has a **Reset**; no widget mutates shared state; labels
come from the source, never invented; a missing root is a no-op, not a crash.

## Guarantees

- **One file.** Inline CSS and inline JS. No CDN, no webfont fetch, no build step.
- **Offline output.** Open it with the network off — everything still works. Only optional `--llm` generation uses the network.
- **Source-grounded.** The default path only rearranges source text. Optional AI sections require an exact source excerpt and fall back when validation fails. Widget labels derive from your content.
- **Mode A has zero JavaScript** — if a mail client strips `<script>`, it still renders perfectly.
- **Mode B is null-guarded** — a missing section can never break the whole script.
- **Quiz feedback explains, never punishes** — every answered question can show why and the level to revisit.
- **Traps stay visible** — source contradictions are a section, never silently fixed.
- **Mobile keeps its navigation** — chapter pills scroll on a second row under 1020 px; no horizontal overflow at 390 px.
- **Motion is optional** — cube and ticker freeze under `prefers-reduced-motion` and disappear in print.
- **Progress persists** in `localStorage` (levels, quiz answers, lab ticks, teach-back notes).

## Supported Formats

| Extension | Library |
|-----------|---------|
| `.pdf` | `pypdf` |
| `.docx` | `python-docx` (text boxes/shapes included) |
| `.md`, `.txt` | stdlib |

RTF and PowerPoint are not supported and are rejected with a clear error.
Convert them to TXT/Markdown or PDF first. Long sections are split into ordered
chunks with continuation headings instead of being silently discarded.

## Files

```
skill.json      — the spec (other harnesses point here)
cli.py          — extraction, parsing and HTML generation
llm.py          — optional validated AI enrichment (stdlib only)
verify.py       — static/offline checker plus optional Node.js syntax validation
README.md       — install, usage, source conventions
CHANGELOG.md    — what changed between versions
test_pkg.py     — unit/self-checks
test_e2e.py     — end-to-end CLI checks
test_llm.py     — mocked AI provider and validation checks
test_verify.py  — verifier regression checks
test_formats.py — real PDF/DOCX fixtures, extraction and generation
test_browser.py — optional Playwright interaction checks
fixtures/       — tiny real PDF/DOCX/Markdown inputs and their generator
LICENSE         — MIT
```

## Verification Checklist (before shipping output)

Run the automated checks first:

```bash
python test_pkg.py
python test_e2e.py
python test_llm.py
python test_verify.py
python test_formats.py
python cli.py source.md --mode B --output out.html
python verify.py out.html --mode B
```

`verify.py` fails on unclosed tags, duplicate ids, unreplaced placeholders,
missing script/levels, automatic external resources, CSS/JS network calls, and
questions with multiple correct answers. Ordinary external hyperlinks are
allowed. When Node.js is installed it also runs `node --check` on inline
JavaScript; `--skip-js` disables that check. It does not execute the page, so
browser interaction testing remains a separate step.

Then in a browser:

1. Console: **zero errors**.
2. Mode B: click every widget — Run Pipeline, Reset, drag Reorder Sandbox, answer a boss question (feedback shows why + level link), tick a lab box, mark a level done.
3. Reload. Progress, quiz answers, lab ticks, teach-back notes **all survive**.
4. Resize to **390 px**. `document.documentElement.scrollWidth === clientWidth`; chapter pills still reachable.
5. Turn network off and reload. **Must still work.**
6. Print preview: no cube, no ticker, no clipped cards.