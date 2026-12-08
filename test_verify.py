"""Regression checks for verify.py. Uses no network."""
import contextlib
import io
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify

FAILURES = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


BASE = """<!DOCTYPE html><html><head><style>{style}</style></head><body>
<section data-level="1" id="level01"><h2>One</h2></section>
<section id="quiz"><p>Quiz</p></section>
{body}
<script>{script}</script>
</body></html>"""


def render(style="", body="", script="const value = 1;"):
    return BASE.format(style=style, body=body, script=script)


with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "check.html")

    def result(html, *args):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(html)
        return verify.main(["verify.py", path, "--mode", "B", *args])

    check("valid document passes", result(render(), "--skip-js") == 0)
    check("ordinary external hyperlink allowed", result(render(body='<a href="https://example.com">reference</a>'), "--skip-js") == 0)
    check("external image rejected", result(render(body='<img src="https://example.com/a.png">'), "--skip-js") == 1)
    check("external stylesheet rejected", result(render(body='<link rel="stylesheet" href="https://example.com/a.css">'), "--skip-js") == 1)
    check("external CSS url rejected", result(render(style='.x{background:url("https://example.com/a.png")}'), "--skip-js") == 1)
    check("data CSS url allowed", result(render(style='.x{background:url("data:image/svg+xml,abc")}'), "--skip-js") == 0)
    check("JavaScript fetch rejected", result(render(script='fetch("https://example.com")'), "--skip-js") == 1)
    check("WebSocket rejected", result(render(script='new WebSocket("wss://example.com")'), "--skip-js") == 1)
    check("duplicate id rejected", result(render(body='<p id="level01">duplicate</p>'), "--skip-js") == 1)
    check("unclosed tag rejected", result(render(body='<div><span>broken</div>'), "--skip-js") == 1)
    check("invalid JS accepted only with --skip-js", result(render(script="const = ;"), "--skip-js") == 0)
    if shutil.which("node"):
        check("invalid JS rejected by node", result(render(script="const = ;")) == 1)
        check("valid JS passes node", result(render()) == 0)

    quiet = io.StringIO()
    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        missing_code = verify.main(["verify.py", os.path.join(tmp, "missing.html")])
        no_mode_code = verify.main(["verify.py", path, "--mode"])
    check("missing file returns 1 with ERROR", missing_code == 1 and "ERROR:" in quiet.getvalue())
    check("--mode without value returns 1", no_mode_code == 1)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
    sys.exit(1)
print("Verifier checks passed.")
