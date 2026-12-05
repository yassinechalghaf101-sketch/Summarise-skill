# resume-pdf — OpenCode Skill

Turn lecture notes, slide decks, or PDFs into **one self-contained HTML study artefact** that opens in any browser, works offline, and prints cleanly.

## Quick Start

```bash
python cli.py lectureNotes.md --mode A --output resume.html
python cli.py slides.pdf --mode B --output guide.html
python cli.py deck.docx --mode B --output bootcamp.html   # HTML printed to stdout
```

## Two Modes

| Mode | Name | What you get | JavaScript |
|------|------|--------------|-----------|
| **A** | Study Résumé | One concept card per source section (ELI5 · Analogy · Under the hood · Where it breaks · Teach back) | **none** — survives mail-client `<script>` stripping |
| **B** | Interactive Bootcamp | Ordered levels, pipeline stepper, reorder sandbox, boss quiz (only from source questions), lab checklist, teach-back, progress persisted in localStorage | inline, null-guarded, DOM-driven |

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
```

### Lab Checklist

Imperative lines starting with a doing verb:

```markdown
Run npm install express to install the framework.
Create a file called server.js with the app setup.
Write a GET route that returns a JSON payload.
```

## Guarantees

- **One file.** Inline CSS and inline JS. No CDN, no webfont fetch, no build step.
- **Offline.** Open it with the network off — everything still works.
- **Nothing invented.** Every sentence traces to your source. Widget labels derive from your content.
- **Mode A has zero JavaScript** — if a mail client strips `<script>`, it still renders perfectly.
- **Mode B is null-guarded** — a missing section can never break the whole script.
- **Progress persists** in `localStorage` (levels, quiz answers, lab ticks, teach-back notes).

## Supported Formats

| Extension | Library |
|-----------|---------|
| `.pdf` | `pypdf` |
| `.docx` | `python-docx` (text boxes/shapes included) |
| `.md`, `.txt`, `.rtf` | stdlib |

## Files

```
skill.json      — the spec (other harnesses point here)
cli.py          — the whole implementation
README.md       — install, usage, source conventions
test_pkg.py     — unit/self-checks
test_e2e.py     — end-to-end CLI checks
LICENSE         — MIT
```

## Verification Checklist (before shipping output)

1. Open output. Console: **zero errors** (a `favicon.ico` 404 is not from this file).
2. Mode B: click every widget — Run Pipeline, Reset, drag Reorder Sandbox, answer boss question, tick lab box, mark level done.
3. Reload. Progress, quiz answers, lab ticks, teach-back notes **all survive**.
4. Resize to **390 px**. `document.documentElement.scrollWidth === clientWidth`.
5. Turn network off and reload. **Must still work.**