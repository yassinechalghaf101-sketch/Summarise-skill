# resume-pdf

Turn lecture notes, slide decks or PDFs into **one self-contained HTML study artefact** that opens in any browser, works offline, and prints cleanly.

Two modes:

| Mode | What you get | JavaScript |
|------|--------------|-----------|
| **A** | A calm *Study Résumé* — one concept card per source section | none |
| **B** | An *Interactive Bootcamp* — levels, widgets, boss quiz, lab checklist | inline |

---

## Install

```bash
pip install python-docx pypdf
```

Nothing else. `python-docx` reads `.docx`, `pypdf` reads `.pdf`, `.md` and `.txt` use the standard library.

**Note:** PowerPoint (`.pptx`) is not supported — the examples showing `.pptx` were illustrative. Convert to PDF first.

## Use

```bash
python cli.py lectureNotes.md --mode A --output resume.html
python cli.py slides1.pptx slides2.pdf --mode B --output guide.html
python cli.py deck.docx --mode B --output bootcamp.html   # HTML printed to stdout
```

Or import it:

```python
from cli import main
main()
```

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
```

Distractors are never invented. If your document has no questions, the boss section says so instead of making them up.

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
- **Offline.** Open it with the network off and everything still works.
- **Nothing invented.** Every sentence traces to your source.
- **Mode A has zero JavaScript** — if a mail client strips `<script>`, it still renders perfectly.
- **Mode B is null-guarded** — a missing section can never break the whole script.
- **Progress persists** in `localStorage` (levels, quiz answers, lab ticks, teach-back notes).

## Before you ship it

1. Open the output. The console must show zero errors (a `favicon.ico` 404 is not from this file).
2. Click every widget in mode B: Run Pipeline, Reset, drag in the Reorder Sandbox, answer a boss question, tick a lab box, mark a level done.
3. Reload. Progress, quiz answers, lab ticks and teach-back notes must all survive.
4. Resize to 390 px. `document.documentElement.scrollWidth` must equal `clientWidth`.
5. Turn the network off and reload. It must still work.

## Files

```
skill.json      the spec — point another harness at this
cli.py          the whole implementation
__init__.py     package marker
```
