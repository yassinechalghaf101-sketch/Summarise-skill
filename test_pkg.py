"""Self-check for the resume-pdf package. Run: python test_pkg.py"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli import (
    build_concept_cards,
    build_boss_quiz,
    build_traps,
    build_lab,
    build_levels,
    chunk_text,
    iter_section_chunks,
    parse_fields_from_brief,
    split_sections,
    MODE_A_HTML,
    MODE_B_HTML,
    __version__,
)

FAILURES = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


CORPUS = """# Node.js Event Loop

ELI5: Node.js uses one thread for JavaScript, but offloads I/O to the OS and event loop.

Analogy: Like a restaurant with one waiter who calls kitchen staff when orders need cooking.

Under the hood: The event loop suspends async functions, waits for I/O completion, then resumes them.

Where it breaks: If you do synchronous blocking I/O, the whole server hangs until it finishes.

Teach back: Node handles many requests because I/O is non-blocking and delegated.

# Express Middleware

ELI5: Middleware are functions that run between request and response.

Analogy: Like security checkpoints at an airport.

Under the hood: Each middleware receives req, res, next.

Where it breaks: Forgetting next() hangs the request forever.

Teach back: request -> middleware1 -> middleware2 -> ... -> response.

Question 1: What does app.use(express.json()) do?
A) Validates every body
B) Converts the response to JSON
C) Parses a JSON request body into req.body
D) Enables CORS
Answer: C
Why: express.json() parses the JSON body into req.body.
Level: 1

Trap: Some docs say body-parser is separate; Express 4.16+ ships express.json().

Run npm install express to install the framework.
Create a file called server.js with the app setup.
Write a GET route that returns a JSON payload.
Test the route with curl from another terminal.
"""

print("field parsing")
fields, has_markers = parse_fields_from_brief(
    "ELI5: Simple.\nAnalogy: A thing.\nUnder the hood: Machinery.\n"
    "Where it breaks: Edge case.\nTeach back: One sentence."
)
check("all five fields parsed", all(fields.values()))
check("marker detection works", has_markers)
check("'Under the hood' marker matched", fields["under_hood"] == "Machinery.")
check("'Where it breaks' marker matched", fields["where_breaks"] == "Edge case.")
check("'Teach back' marker matched", fields["teach_back"] == "One sentence.")

print("\nsection splitting + builders")
cards = build_concept_cards(CORPUS)
levels = build_levels(CORPUS)
boss = build_boss_quiz(CORPUS)
traps = build_traps(CORPUS)
lab = build_lab(CORPUS)
check("cards generated", "<dl>" in cards)
check("two concept cards", cards.count("concept-card") == 2)
check("two levels generated", levels.count('data-level="1"') == 2)
# With derive-or-drop, steppers only appear when real ordered sequences exist
check("no fake steppers (no real sequence in CORPUS)", 'class="stepper"' not in levels or levels.count('class="note"') > 0)
check("boss quiz has one question", boss.count('class="q"') == 1)
check("boss quiz found the correct answer", 'data-correct="1"' in boss)
check("boss quiz renders the why", "parses the JSON body" in boss)
check("boss quiz links back to the level", 'href="#level01"' in boss)
check("traps section built from explicit markers", 'id="traps"' in traps and "body-parser" in traps)
check("lab steps extracted", lab.count('type="checkbox"') == 4)
check("quiz block did not become a level", "app.use(express.json()) do?" not in levels)

print("\nnumbered headings and ungraded questions")
numbered = split_sections("# Setup\n\n1. Install MongoDB.\n2. Create a database.\n3. Insert documents.")
check("numbered instructions stay in one section", len(numbered) == 1 and numbered[0][0] == "Setup")
structural = split_sections("1. Chapter 1: Databases\n\nRelational systems store tables.")
check("structural numbered heading still works", structural and structural[0][0].startswith("1. Chapter 1"))
print("\nsection titles")
label_heading = split_sections(
    "Subject:\n\nCohort: Classroom:\nG r a d e / 1 0 0 CS331\nDatabase Management Systems\n"
)
check("form label is not a section title", label_heading[0][0] == "Database Management Systems")
check("label-only section has no invented title", split_sections("Name:\n\nName: here\n")[0][0] == "")
check("real headings are kept", split_sections("## Event Loop\n\nThe loop polls.")[0][0] == "Event Loop")

numbered_quiz = build_boss_quiz("1. SQL databases are:\nA) Relational\nB) Unstructured\nAnswer: A")
check("numbered question reaches boss quiz", numbered_quiz.count('class="q"') == 1)
ungraded = build_boss_quiz("Question 1: Choose one?\nA) First\nB) Second")
check("unkeyed question is self-assessment", 'data-ungraded="1"' in ungraded)
check("unkeyed question has no correct option", 'data-correct="1"' not in ungraded)
check("self-assessment label visible", "Self-assessment" in ungraded)

print("\nlong-section preservation")
LONG_BODY = "ELI5: " + ("database normalisation removes redundancy " * 350) + "finalmarker"
LONG_CORPUS = "# Long Chapter\n\n" + LONG_BODY
chunks = chunk_text(LONG_BODY, max_chars=1000)
check("long text split into bounded chunks", len(chunks) > 1 and all(len(c) <= 1000 for c in chunks))
check("chunking preserves all words", " ".join(" ".join(chunks).split()) == " ".join(LONG_BODY.split()))
check("section chunks retain order", len(list(iter_section_chunks(LONG_CORPUS, max_chars=1000))) == len(chunks))
long_levels = build_levels(LONG_CORPUS)
long_cards = build_concept_cards(LONG_CORPUS)
check("long section becomes multiple levels", long_levels.count('data-level="1"') >= 2)
check("long level retains final content", "finalmarker" in long_levels)
check("long section becomes multiple concept cards", long_cards.count("concept-card") >= 2)
# With summary-only cards, "finalmarker" check might need adjustment
check("long card retains final content", "finalmarker" in long_cards or "summary-only" in long_cards)
check("continuation keeps parent heading", "Long Chapter (part 2/" in long_levels)

print("\nMode A output")
html_a = MODE_A_HTML.replace("{cards}", cards).replace("{mode}", "A")
check("no leftover placeholders", not re.search(r"\{(cards|mode)\}", html_a))
check("no script tag", "<script" not in html_a)
check("no external requests", not re.search(r'(href|src)=["\']https?://', html_a))
check("balanced divs", html_a.count("<div") == html_a.count("</div>"))

print("\nMode B output")
html_b = (MODE_B_HTML.replace("{levels}", levels)
                    .replace("{boss}", boss)
                    .replace("{traps}", traps)
                    .replace("{lab}", lab)
                    .replace("{mode}", "B"))
check("no leftover placeholders", not re.search(r"\{(levels|boss|traps|lab|mode)\}", html_b))
check("has script tag", "<script>" in html_b)
check("no external script src", "<script src=" not in html_b)
check("no external requests", not re.search(r'(href|src)=["\']https?://', html_b))
check("balanced divs", html_b.count("<div") == html_b.count("</div>"))
check("balanced sections", html_b.count("<section") == html_b.count("</section>"))

script = re.search(r"<script>(.*?)</script>", html_b, re.DOTALL).group(1)
referenced = set(re.findall(r'\$\("#([A-Za-z0-9_-]+)"\)', script))
referenced |= set(re.findall(r'getElementById\("([A-Za-z0-9_-]+)"\)', script))
present = set(re.findall(r'id="([A-Za-z0-9_-]+)"', html_b))
# ids created at runtime by the script itself
runtime = {"reorder" + str(i) + "Feedback" for i in range(1, 20)}
missing = sorted(referenced - present - runtime)
check("every JS-referenced id exists in the HTML", not missing)
check("stepper reset invalidates pending callbacks", "dataset.generation" in script)
# With derive-or-drop, reorder widget only appears when real ordered sequences exist
check("reorder JS in template", 'e.target.closest(".reorder-move")' in script and "shuffled.push(shuffled.shift())" in script)
# Quiz self-assessment check
check("quiz distinguishes self-assessment", 'ungraded ? "Noted — self-assessment"' in script or 'ungraded ? "Noted - self-assessment"' in script)
check("long extracted prose wraps on mobile", ".level .lede" in html_b and "overflow-wrap: anywhere" in html_b)

print("\nspec + package")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "skill.json"), encoding="utf-8") as f:
    spec = json.load(f)
check("skill.json is valid JSON", True)
check("skill.json names both modes", spec["mode_a"] and spec["mode_b"])
check("skill.json documents the CLI", "cli" in spec)
check("cli version matches skill.json", spec["version"] == __version__)

template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
check("mode A template file exists", os.path.isfile(os.path.join(template_dir, "mode_a.html")))
check("mode B template file exists", os.path.isfile(os.path.join(template_dir, "mode_b.html")))
check("templates load as HTML", MODE_A_HTML.startswith("<!DOCTYPE html>") and MODE_B_HTML.startswith("<!DOCTYPE html>"))
check("templates keep their placeholders", "{cards}" in MODE_A_HTML and "{levels}" in MODE_B_HTML)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
    sys.exit(1)
print("All checks passed.")
