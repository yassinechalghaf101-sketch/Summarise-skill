"""Static verification for a generated resume-pdf artefact.

Usage:
    python verify.py output.html [--mode A|B]

Exit code 0 = clean, 1 = at least one problem. Stdlib only, so it can run
in CI or be called by the next agent after generating a guide.
"""
import re
import sys
from html.parser import HTMLParser

VOID = {"meta", "link", "br", "hr", "img", "input", "source", "area",
        "base", "col", "embed", "param", "track", "wbr"}


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.ids = []
        self.refs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.refs.append(attrs[key])
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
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


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0

    path = argv[1]
    mode = "B"
    if "--mode" in argv:
        mode = argv[argv.index("--mode") + 1].upper()

    src = open(path, encoding="utf-8").read()
    problems = []

    p = Structure()
    p.feed(src)
    if p.stack:
        problems.append("unclosed tags: " + ", ".join(p.stack[:8]))
    problems.extend(p.errors[:8])

    dupes = sorted({i for i in p.ids if p.ids.count(i) > 1})
    if dupes:
        problems.append("duplicate ids: " + ", ".join(dupes[:8]))

    external = [r for r in p.refs if re.match(r"^(?:https?:)?//", r)]
    if external:
        problems.append("external requests: " + ", ".join(external[:5]))

    leftover = sorted(set(re.findall(r"\{(cards|levels|boss|traps|lab|mode)\}", src)))
    if leftover:
        problems.append("unreplaced placeholders: " + ", ".join(leftover))

    if mode == "A":
        if "<script" in src:
            problems.append("mode A must not contain <script>")
        if 'class="concept-card"' not in src:
            problems.append("mode A has no concept cards")
    else:
        if "<script>" not in src:
            problems.append("mode B has no inline script")
        if 'data-level="1"' not in src:
            problems.append("mode B has no levels")
        if not re.search(r'id="(quiz|lab)"', src):
            problems.append("mode B has neither quiz nor lab section")
        for i, q in enumerate(re.findall(r'<div class="q"[^>]*>.*?</div>\s*</div>', src, re.S), 1):
            marks = q.count('data-correct="1"')
            if marks > 1:
                problems.append(f"question {i} marks {marks} correct answers")

    if problems:
        print(f"FAIL {path}")
        for item in problems:
            print("  - " + item)
        return 1

    print(f"OK {path} ({mode}, {len(src)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
