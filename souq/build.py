"""Souq edition builder: one frozen look, content only.

    python build.py --init DIR
    python build.py DIR OUT.html [--title "Page Title"]

The CSS in head.html is frozen and copied verbatim on every build.
--init drops the editable pair (body.html, app.js) into DIR; you change
their text and data, never the class names or the <style> block.
"""

import collections
import pathlib
import re
import shutil
import subprocess
import sys

PACK = pathlib.Path(__file__).resolve().parent
SLOT = "<!--APP_JS-->"
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print("FAIL " + msg)


def init(dest):
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("body.html", "app.js"):
        shutil.copy(PACK / name, dest / name)
        print("wrote", dest / name)
    print("\nNow edit %s and %s, then:\n  python %s %s out.html --title \"...\""
          % (dest / "body.html", dest / "app.js", __file__, dest))


def build(dest, out, title):
    dest, out = pathlib.Path(dest), pathlib.Path(out)
    for need in ("body.html", "app.js"):
        if not (dest / need).exists():
            sys.exit("ERROR: missing %s (run --init first)" % (dest / need))

    head = (PACK / "head.html").read_text(encoding="utf-8").replace("__TITLE__", title)
    body = (dest / "body.html").read_text(encoding="utf-8")
    js = (dest / "app.js").read_text(encoding="utf-8")

    if SLOT not in body:
        sys.exit("ERROR: body.html lost the %s slot" % SLOT)
    html = head + body.replace(SLOT, "<script>\n" + js + "\n</script>") + "\n</html>\n"
    out.write_text(html, encoding="utf-8")
    print("wrote %s (%d bytes)" % (out, len(html.encode("utf-8"))))
    check(out, js, title)


def check(out, js, title):
    html = out.read_text(encoding="utf-8")
    head, rest = html.split("</head>", 1)

    if "__TITLE__" in html or SLOT in html:
        fail("placeholder left in output")
    if title not in html:
        fail("title not applied")

    ids = re.findall(r'id="([^"]+)"', html)
    dupes = [k for k, n in collections.Counter(ids).items() if n > 1]
    if dupes:
        fail("duplicate ids: " + ", ".join(dupes))

    ext = [u for u in re.findall(r'(?:src|href)="([^"]+)"', html)
           if not u.startswith(("#", "data:", "mailto:"))]
    if ext:
        fail("external resource: " + ", ".join(ext[:5]))

    frozen = (PACK / "head.html").read_text(encoding="utf-8").replace("__TITLE__", title)
    if head.strip() != frozen.split("</head>", 1)[0].strip():
        fail("head differs from the frozen template (CSS was edited)")

    if "<style" in rest:
        fail("a <style> block was added below the frozen head")
    if rest.count("<link") > 0:
        fail("a <link> tag was added below the frozen head")
    if "<script" not in rest:
        fail("no inline script")
    if subprocess.run(["node", "--version"], capture_output=True).returncode == 0:
        tmp = PACK / "_check.js"
        tmp.write_text(js, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
        tmp.unlink()
        if r.returncode:
            tail = (r.stderr.strip().splitlines() or ["syntax error"])[-1]
            fail("node --check: " + tail)
        else:
            print("PASS node --check")
    else:
        print("SKIP node --check (node not installed)")

    if FAILS:
        sys.exit("ERROR: %d check(s) failed" % len(FAILS))
    print("PASS frozen head, no duplicate ids, no external resources, no placeholders")
    print("Now open it with the network off, click every widget, reload, and check 390px.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--init":
        if len(args) < 2:
            sys.exit("ERROR: --init needs a directory")
        init(args[1])
    else:
        title = "Study Guide"
        if "--title" in args:
            i = args.index("--title")
            title = args[i + 1]
            del args[i:i + 2]
        if len(args) != 2:
            sys.exit(__doc__)
        build(args[0], args[1], title)
