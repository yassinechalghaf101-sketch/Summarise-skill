"""Real PDF/DOCX extraction and generation checks using committed fixtures."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cli import extract_text
import verify

FAILURES = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


print("binary extraction")
for name, expected in (("sample.pdf", "event loop"), ("sample.docx", "Middleware")):
    text, fmt = extract_text(HERE / "fixtures" / name)
    check(f"{name} extracts text", len(text) > 300 and expected in text)
    check(f"{name} retains concept markers", "ELI5:" in text and "Under the hood:" in text)
    check(f"{name} retains question and answer", "Question 1:" in text and "Answer:" in text)

print("\nCLI generation")
with tempfile.TemporaryDirectory() as tmp:
    output = Path(tmp) / "formats.html"
    result = subprocess.run(
        [sys.executable, str(HERE / "cli.py"), str(HERE / "fixtures" / "sample.pdf"),
         str(HERE / "fixtures" / "sample.docx"), "--mode", "B", "--output", str(output)],
        capture_output=True,
    )
    check("PDF + DOCX generation succeeds", result.returncode == 0 and output.exists())
    html = output.read_text(encoding="utf-8")
    check("both source concepts rendered", "Event Loop" in html and "Middleware" in html)
    check("both source quizzes rendered", html.count('class="q"') == 2)
    check("generated binary-sourced HTML verifies", verify.main(["verify.py", str(output), "--mode", "B"]) == 0)

    malformed = Path(tmp) / "broken.pdf"
    malformed.write_bytes(b"not a pdf")
    bad = subprocess.run([sys.executable, str(HERE / "cli.py"), str(malformed)], capture_output=True)
    check("malformed PDF fails cleanly", bad.returncode == 1)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
    sys.exit(1)
print("Real-format checks passed.")
