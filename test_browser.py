"""Browser interaction regression tests for the generated bootcamp.

Optional dependency:
    pip install playwright
    python -m playwright install chromium

The test skips cleanly when Playwright is unavailable. No network is needed
beyond the local temporary HTTP server.
"""
import functools
import http.server
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP test_browser.py — install playwright and Chromium to run browser checks")
    sys.exit(0)

FAILURES = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


with tempfile.TemporaryDirectory() as tmp:
    output = Path(tmp) / "interactive.html"
    subprocess.run(
        [sys.executable, str(HERE / "cli.py"), str(HERE / "fixtures" / "interactive.md"),
         "--mode", "B", "--output", str(output)],
        check=True,
        capture_output=True,
    )
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=tmp)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/interactive.html")

            print("reorder sandbox")
            initially_correct = page.evaluate(
                "Array.from(document.querySelectorAll('.reorder .reorder-item'))"
                ".every((item, index) => Number(item.dataset.order) === index + 1)"
            )
            check("reorder does not start solved", not initially_correct)
            page.click("#level01 .reorder-check")
            check("wrong order gets feedback", "Try again" in page.text_content("#level01 .reorder ~ .feedback"))
            page.evaluate(
                "const c=document.querySelector('.reorder');"
                "Array.from(c.querySelectorAll('.reorder-item'))"
                ".sort((a,b)=>Number(a.dataset.order)-Number(b.dataset.order))"
                ".forEach(item=>c.appendChild(item));"
            )
            page.click("#level01 .reorder-check")
            check("correct order is accepted", "Correct order" in page.text_content("#level01 .reorder ~ .feedback"))

            print("\ntouch and keyboard reorder")
            page.click("#level01 .reorder-item:last-child .reorder-move[data-dir='-1']")
            moved = page.evaluate(
                "Array.from(document.querySelectorAll('#level01 .reorder .reorder-item'))"
                ".map((item) => item.dataset.order).join(',')"
            )
            check("move button changes order", moved != "1,2,3")
            check("move clears stale feedback", page.text_content("#level01 .reorder ~ .feedback").strip() == "")

            print("\nquiz scoring")
            check("only graded questions count", page.text_content("#quizScore").strip() == "0 / 1")
            page.click('.q[data-ungraded="1"] button[data-o="1"]')
            check("ungraded answer is noted", "Noted" in page.text_content('.q[data-ungraded="1"] .feedback'))
            check("ungraded answer does not change score", page.text_content("#quizScore").strip() == "0 / 1")
            page.click('.q:not([data-ungraded]) button[data-o="1"]')
            check("graded correct answer scores", page.text_content("#quizScore").strip() == "1 / 1")

            print("\nstepper reset and completion")
            page.evaluate("window.runStepper(1); window.resetStepper(1);")
            page.wait_for_timeout(2800)
            check("reset leaves no active steps", page.locator("#stepper1 .on, #stepper1 .done").count() == 0)
            check("reset leaves no stale feedback", page.text_content("#stepperFeedback1").strip() == "")
            page.evaluate("window.runStepper(1)")
            page.wait_for_timeout(2800)
            check("normal stepper run still completes", page.locator("#stepper1 .done").count() == 3)

            print("\nmobile and runtime")
            page.set_viewport_size({"width": 390, "height": 844})
            overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check("390px has no horizontal overflow", overflow == 0)
            check("no browser JavaScript errors", not errors)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
    sys.exit(1)
print("Browser checks passed.")
