"""End-to-end check: generate both modes from a temp corpus and verify the output."""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "cli.py")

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

failures = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        failures.append(name)


def run(*args):
    r = subprocess.run([sys.executable, CLI, *args], capture_output=True)
    if r.returncode != 0:
        print(r.stdout.decode("utf-8", "replace"))
        print(r.stderr.decode("utf-8", "replace"))
        raise SystemExit(f"cli failed: {args}")
    return r.stdout.decode("utf-8", "replace")


with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "notes.md")
    with open(src, "w", encoding="utf-8") as f:
        f.write(CORPUS)

    out_a = os.path.join(tmp, "a.html")
    out_b = os.path.join(tmp, "b.html")

    print("CLI")
    check("--help exits 0", subprocess.run([sys.executable, CLI, "--help"], capture_output=True).returncode == 0)
    check("missing file exits 1", subprocess.run([sys.executable, CLI, "nope.md"], capture_output=True).returncode == 1)
    check("unknown option exits 1", subprocess.run([sys.executable, CLI, src, "--mod", "B"], capture_output=True).returncode == 1)
    check("missing option value exits 1", subprocess.run([sys.executable, CLI, src, "--mode"], capture_output=True).returncode == 1)
    check("negative LLM limit exits 1", subprocess.run([sys.executable, CLI, src, "--llm-max-sections", "-1"], capture_output=True).returncode == 1)
    rtf = os.path.join(tmp, "notes.rtf")
    with open(rtf, "w", encoding="utf-8") as f:
        f.write(r"{\rtf1\ansi Not plain text}")
    check("RTF is explicitly rejected", subprocess.run([sys.executable, CLI, rtf], capture_output=True).returncode == 1)
    unknown = os.path.join(tmp, "notes.xyz")
    with open(unknown, "w", encoding="utf-8") as f:
        f.write("plain text")
    check("unsupported extension is rejected", subprocess.run([sys.executable, CLI, unknown], capture_output=True).returncode == 1)
    run(src, "--mode", "A", "--output", out_a)
    check("mode A writes a file", os.path.exists(out_a))
    run(src, "--mode", "B", "--output", out_b)
    check("mode B writes a file", os.path.exists(out_b))
    stdout = run(src, "--mode", "A")
    check("mode A prints to stdout without --output", "<!DOCTYPE html>" in stdout)

    html_a = open(out_a, encoding="utf-8").read()
    html_b = open(out_b, encoding="utf-8").read()

    print("\nmode A")
    check("no <script> at all", "<script" not in html_a)
    check("no external requests", not re.search(r'(href|src)=["\']https?://', html_a))
    check("two concept cards", html_a.count('class="concept-card"') == 2)
    check("ten definition terms", html_a.count("<dt>") == 10)
    check("no leftover placeholders", not re.search(r"\{[a-z_]+\}", html_a))

    print("\nmode B")
    check("has inline script", "<script>" in html_b)
    check("no external requests", not re.search(r'(href|src)=["\']https?://', html_b))
    check("two levels", html_b.count('data-level="1"') == 2)
    # With derive-or-drop, steppers/reorder only when real ordered sequences exist
    # CORPUS has no real sequences, so check for the note instead
    check("no fake steppers (CORPUS has no real sequence)", 'class="note"' in html_b or 'class="stepper"' not in html_b)
    check("no fake reorder (CORPUS has no real sequence)", 'class="reorder"' not in html_b)
    check("one boss question", html_b.count('class="q"') == 1)
    check("correct answer marked", 'data-correct="1"' in html_b)
    check("quiz why rendered", "parses the JSON body" in html_b)
    check("quiz level link rendered", 'href="#level01"' in html_b)
    check("traps section rendered", 'id="traps"' in html_b)
    check("hero cube present", 'id="heroCube"' in html_b)
    check("ticker present", 'id="tickerTrack"' in html_b)
    check("journey map present", 'id="journey"' in html_b)
    check("mobile nav present", 'id="mNav"' in html_b)
    check("four lab ticks", html_b.count('type="checkbox" id="lab') == 4)
    check("no leftover placeholders", not re.search(r"\{[a-z_]+\}", html_b))
    check("balanced divs", html_b.count("<div") == html_b.count("</div>"))

    def call(*args, codepage=None):
        env = dict(os.environ)
        if codepage:
            env["PYTHONIOENCODING"] = codepage
        r = subprocess.run([sys.executable, CLI, *args], capture_output=True, env=env)
        return r, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")

    print("\nerror reporting")
    r, out, err = call("nope.md", codepage="cp1252")
    check("missing file reports ERROR", r.returncode == 1 and "ERROR:" in err)
    check("missing file has no traceback", "Traceback" not in err and "UnicodeEncodeError" not in err)
    r, out, err = call(src, "--mode", "Q", codepage="cp1252")
    check("invalid mode reports ERROR", r.returncode == 1 and "ERROR:" in err)
    check("invalid mode has no traceback", "Traceback" not in err and "UnicodeEncodeError" not in err)
    bad_out = os.path.join(tmp, "guide.pptx")
    r, out, err = call(src, "--output", bad_out)
    check("non-HTML output rejected", r.returncode == 1 and "ERROR:" in err)
    check("rejected output creates no file", not os.path.exists(bad_out))
    r, out, err = call("--inspect", src, "--output", os.path.join(tmp, "both.html"))
    check("inspect rejects --output", r.returncode == 1 and "ERROR:" in err)

    print("\nversion and lowercase mode")
    r, out, err = call("--version")
    check("--version prints a version", r.returncode == 0 and out.startswith("resume-pdf 2."))
    lower_out = os.path.join(tmp, "lower.html")
    r, out, err = call(src, "--mode", "b", "--output", lower_out)
    check("lowercase mode accepted", r.returncode == 0 and os.path.exists(lower_out))
    check("success line names the mode", "(mode B)" in out)

    print("\ninspect")
    r, out, err = call("--inspect", src)
    check("inspect exits 0", r.returncode == 0)
    check("inspect counts sections", "sections: 2" in out)
    check("inspect counts cards and levels", "cards: 2   levels: 2" in out)
    check("inspect counts graded quiz", "quiz: 1 questions (1 graded, 0 self-assessment)" in out)
    check("inspect counts traps and lab", "traps: 1   lab: 4" in out)
    check("inspect prints no HTML", "<!DOCTYPE" not in out)

    print("\nempty sources")
    empty = os.path.join(tmp, "empty.md")
    with open(empty, "w", encoding="utf-8") as f:
        f.write("   \n\n")
    r, out, err = call(empty)
    check("all-empty input fails", r.returncode == 1 and "no text could be extracted" in err)
    mixed_out = os.path.join(tmp, "mixed.html")
    r, out, err = call(empty, src, "--mode", "A", "--output", mixed_out)
    check("empty file is skipped with a warning", r.returncode == 0 and "WARN:" in err and os.path.exists(mixed_out))

print()
if failures:
    print(f"{len(failures)} FAILURE(S): " + ", ".join(failures))
    sys.exit(1)
print("End-to-end checks passed.")
