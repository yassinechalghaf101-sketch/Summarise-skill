"""Static and syntax verification for a generated resume-pdf artefact.

Usage:
    python verify.py output.html [--mode A|B] [--skip-js]

Checks HTML structure, duplicate ids, placeholders, offline resource
references, CSS/JS network calls, and (when Node.js is installed) inline
JavaScript syntax. It does not execute the page or replace browser tests.
Exit code 0 = clean, 1 = at least one problem.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

VOID = {"meta", "link", "br", "hr", "img", "input", "source", "area",
        "base", "col", "embed", "param", "track", "wbr"}
RESOURCE_ATTRS = {"src", "srcset", "poster", "data"}
EXTERNAL_RE = re.compile(r"^(?:https?:)?//", re.IGNORECASE)


def is_external(value):
    return bool(EXTERNAL_RE.match(value.strip()))


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.ids = []
        self.resources = []
        self.inline_styles = []
        self.scripts = []
        self.styles = []
        self.capture = None
        self.captured = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key, value in attrs.items():
            if not value:
                continue
            if key in RESOURCE_ATTRS or (key == "href" and tag == "link"):
                self.resources.append((tag, key, value))
            if key == "style":
                self.inline_styles.append(value)
        if tag in ("script", "style") and "src" not in attrs:
            self.capture = tag
            self.captured = []
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.capture == tag:
            self.capture = None
            self.captured = []

    def handle_data(self, data):
        if self.capture:
            self.captured.append(data)

    def handle_endtag(self, tag):
        if self.capture == tag:
            target = self.scripts if tag == "script" else self.styles
            target.append("".join(self.captured))
            self.capture = None
            self.captured = []
        if tag in VOID:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
            self.errors.append(f"misnested </{tag}>")
        else:
            self.errors.append(f"stray </{tag}>")


def check_offline_references(parser):
    problems = []
    for tag, attr, value in parser.resources:
        if is_external(value):
            problems.append(f"external resource: <{tag} {attr}={value!r}>")
    for css in parser.styles + parser.inline_styles:
        for value in re.findall(r"url\(\s*['\"]?([^)'\"]+)", css, re.IGNORECASE):
            if is_external(value):
                problems.append(f"external CSS url(): {value}")
        if re.search(r"@import\s+(?:url\()?\s*['\"]?(?:https?:)?//", css, re.IGNORECASE):
            problems.append("external CSS @import")
    network_patterns = (
        (r"\bfetch\s*\(", "fetch()"),
        (r"\bnew\s+XMLHttpRequest\b", "XMLHttpRequest"),
        (r"\bnew\s+WebSocket\s*\(", "WebSocket"),
        (r"\bnew\s+EventSource\s*\(", "EventSource"),
        (r"\bnavigator\.sendBeacon\s*\(", "sendBeacon"),
    )
    for script in parser.scripts:
        for pattern, label in network_patterns:
            if re.search(pattern, script):
                problems.append(f"possible JavaScript network call: {label}")
    return problems


def check_javascript(parser):
    """Return (problems, warning) using node --check when available."""
    if not parser.scripts:
        return [], None
    node = shutil.which("node")
    if not node:
        return [], "Node.js unavailable; inline JavaScript syntax was not checked"
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
        handle.write("\n;\n".join(parser.scripts))
        temp_path = Path(handle.name)
    try:
        result = subprocess.run([node, "--check", str(temp_path)], capture_output=True, text=True)
        if result.returncode:
            detail = (result.stderr or result.stdout).strip().splitlines()
            return ["JavaScript syntax: " + (detail[0] if detail else "node --check failed")], None
        return [], None
    finally:
        temp_path.unlink(missing_ok=True)


def _force_utf8():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv):
    _force_utf8()
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0

    path = argv[1]
    mode = "B"
    skip_js = "--skip-js" in argv
    if "--mode" in argv:
        index = argv.index("--mode")
        if index + 1 >= len(argv):
            print("ERROR: --mode requires a value.")
            return 1
        mode = argv[index + 1].upper()
    if mode not in ("A", "B"):
        print("FAIL mode must be A or B")
        return 1

    try:
        src = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: cannot read {path}: {exc.strerror or exc}")
        return 1
    problems = []

    parser = Structure()
    parser.feed(src)
    if parser.stack:
        problems.append("unclosed tags: " + ", ".join(parser.stack[:8]))
    problems.extend(parser.errors[:8])

    dupes = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
    if dupes:
        problems.append("duplicate ids: " + ", ".join(dupes[:8]))

    problems.extend(check_offline_references(parser))

    leftover = sorted(set(re.findall(r"\{(cards|levels|boss|traps|lab|mode)\}", src)))
    if leftover:
        problems.append("unreplaced placeholders: " + ", ".join(leftover))

    if mode == "A":
        if "<script" in src:
            problems.append("mode A must not contain <script>")
        if 'class="concept-card"' not in src and 'concept-card summary-only' not in src:
            problems.append("mode A has no concept cards")
    else:
        if not parser.scripts:
            problems.append("mode B has no inline script")
        if 'data-level="1"' not in src:
            problems.append("mode B has no levels")
        if not re.search(r'id="(quiz|lab)"', src):
            problems.append("mode B has neither quiz nor lab section")
        for index, question in enumerate(re.findall(r'<div class="q"[^>]*>.*?</div>\s*</div>', src, re.S), 1):
            marks = question.count('data-correct="1"')
            if marks > 1:
                problems.append(f"question {index} marks {marks} correct answers")

    warning = None
    if not skip_js:
        js_problems, warning = check_javascript(parser)
        problems.extend(js_problems)

    if warning:
        print("WARN " + warning)
    if problems:
        print(f"FAIL {path}")
        for item in problems:
            print("  - " + item)
        return 1

    print(f"OK {path} ({mode}, {len(src)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
