"""Souq edition builder: one frozen look, content only.

    python build.py --init DIR
    python build.py DIR OUT.html [--title "Page Title"]
    python build.py --check OUT.html
    python build.py --new-look          # re-record head.html after a deliberate edit

head.html and app.js always come from this folder, so a widget fix reaches
every guide already written. --init drops the editable pair (body.html,
content.json) into DIR; the page is then head + your body + the frozen engine
fed your data.
"""

import collections
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

PACK = pathlib.Path(__file__).resolve().parent
SLOT = "<!--APP_JS-->"
SHA_FILE = PACK / "head.sha256"
LEFT = ("__TITLE__", SLOT, "<!--NAV-->", "<!--MAP-->", "{{")
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print("FAIL " + msg)


def h(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def sha(path):
    # hash the normalized text, so a CRLF checkout and an LF checkout agree
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def head_text(title):
    return (PACK / "head.html").read_text(encoding="utf-8").replace("__TITLE__", title)


def init(dest):
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("body.html", "content.json"):
        shutil.copy(PACK / name, dest / name)
        print("wrote", dest / name)
    print("\nEdit %s and %s, then:\n  python %s %s out.html --title \"...\""
          % (dest / "body.html", dest / "content.json", __file__, dest))


def render(body, content):
    """Fill the {{slots}} and the nav/map from content.json."""
    meta = content.get("meta") or {}
    levels = content.get("levels") or []
    quiz = content.get("quiz") or []
    vals = {"meta." + k: str(v) for k, v in meta.items()}
    vals["n_levels"] = str(len(levels))
    vals["n_quiz"] = str(len(quiz))
    vals["n_labs"] = str(sum(1 for l in levels if l.get("widget")))
    vals["n_done"] = "0 / %d" % (len(levels) + 1)

    def fill(m):
        key = m.group(1)
        if key not in vals:
            fail("nothing fills {{%s}}" % key)
            return m.group(0)
        return vals[key]

    nav = "".join('<a class="pill" href="#%s">%s %s</a>'
                  % (h(l["id"]), h(l["num"]), h(l.get("nav") or l["title"])) for l in levels)
    nav += '<a class="pill" href="#quiz">Boss quiz</a><a class="pill" href="#cheat">Cheat sheet</a>'
    grid = "".join('<a class="mapcard" data-g="%s" href="#%s"><span class="n">LEVEL %s</span>'
                   '<h3>%s</h3><p>%s</p></a>'
                   % (h(l.get("mapGlyph") or "·"), h(l["id"]), h(l["num"]),
                      h(l.get("mapTitle") or l["title"]), h(l.get("mapBlurb") or ""))
                   for l in levels)
    body = re.sub(r"\{\{\s*([\w.]+)\s*\}\}", fill, body)
    return body.replace("<!--NAV-->", nav).replace("<!--MAP-->", grid)


def check_head():
    """The recorded hash is what makes 'frozen' mean frozen."""
    want = SHA_FILE.read_text(encoding="utf-8").strip() if SHA_FILE.exists() else ""
    got = sha(PACK / "head.html")
    if got != want:
        fail("head.html changed since the look was frozen (%s, recorded %s)"
             % (got[:12], (want or "nothing")[:12]))
        print("      If the edit is deliberate: python %s --new-look" % __file__)
        return False
    return True


def check_markup(html, rest):
    ids = re.findall(r'id="([^"]+)"', html)
    dupes = [k for k, n in collections.Counter(ids).items() if n > 1]
    if dupes:
        fail("duplicate ids: " + ", ".join(dupes))

    ext = [u for u in re.findall(r'(?:src|href)="([^"]+)"', html)
           if not u.startswith(("#", "data:", "mailto:"))]
    if ext:
        fail("external resource: " + ", ".join(ext[:5]))
    if re.search(r"@import|url\(\s*['\"]?https?:", html):
        fail("remote CSS in the page (@import or url(http…))")

    if "<style" in rest:
        fail("a <style> block was added below the frozen head")
    if "<link" in rest:
        fail("a <link> tag was added below the frozen head")
    if "<script" not in rest:
        fail("no inline script")


def check_node(js):
    if not shutil.which("node"):
        print("SKIP node --check (node not installed)")
        return
    tmp = PACK / "_check.js"
    tmp.write_text(js, encoding="utf-8")
    try:
        r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    finally:
        tmp.unlink()
    if r.returncode:
        fail("node --check: " + (r.stderr.strip().splitlines() or ["syntax error"])[-1])
    else:
        print("PASS node --check")


def check_page(out, js, title):
    html = out.read_text(encoding="utf-8")
    head, rest = html.split("</head>", 1)
    left = [p for p in LEFT if p in html]
    if left:
        fail("placeholder left in output: " + ", ".join(left))
    if title not in head:
        fail("title not applied")
    check_markup(html, rest)
    check_node(js)


def check_only(out):
    out = pathlib.Path(out)
    if not out.exists():
        sys.exit("ERROR: no such file: %s" % out)
    html = out.read_text(encoding="utf-8")
    head, rest = html.split("</head>", 1)

    def norm(s):
        return re.sub(r"<title>.*?</title>", "<title>__TITLE__</title>", s, flags=re.S)

    if norm(head) != norm(head_text("__TITLE__").split("</head>", 1)[0]):
        fail("head is not the frozen template")
    check_markup(html, rest)
    left = [p for p in LEFT if p not in ("__TITLE__",) and p in html]
    if left:
        fail("placeholder left in page: " + ", ".join(left))
    script = re.search(r"<script>(.*)</script>", html, re.S)
    if script:
        check_node(script.group(1))


def content_js(content):
    raw = json.dumps(content, ensure_ascii=False, separators=(",", ":"))
    return "window.SOUQ_CONTENT = " + raw.replace("</", "<\\/") + ";"


def build(dest, out, title):
    dest, out = pathlib.Path(dest), pathlib.Path(out)
    if not out.name.endswith((".html", ".htm")):
        sys.exit("ERROR: output must end in .html or .htm")
    for need in ("body.html", "content.json"):
        if not (dest / need).exists():
            sys.exit("ERROR: missing %s (run --init first)" % (dest / need))
    if not check_head():
        sys.exit("ERROR: frozen head check failed, nothing written")

    content = json.loads((dest / "content.json").read_text(encoding="utf-8"))
    js = content_js(content) + "\n" + (PACK / "app.js").read_text(encoding="utf-8")
    body = render((dest / "body.html").read_text(encoding="utf-8"), content)
    if SLOT not in body:
        sys.exit("ERROR: body.html lost the %s slot" % SLOT)

    html = head_text(title) + body.replace(SLOT, "<script>\n" + js + "\n</script>") + "\n</html>\n"
    out.write_text(html, encoding="utf-8", newline="\n")
    print("wrote %s (%d bytes)" % (out, len(html.encode("utf-8"))))
    check_page(out, js, title)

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
    elif args[0] == "--new-look":
        SHA_FILE.write_text(sha(PACK / "head.html") + "\n", encoding="utf-8")
        print("recorded new head hash in", SHA_FILE)
    elif args[0] == "--check":
        if len(args) < 2:
            sys.exit("ERROR: --check needs a page")
        check_only(args[1])
        if FAILS:
            sys.exit("ERROR: %d check(s) failed" % len(FAILS))
        print("PASS frozen head, no duplicate ids, no external resources, no placeholders")
    else:
        title = "Study Guide"
        if "--title" in args:
            i = args.index("--title")
            title = args[i + 1]
            del args[i:i + 2]
        if len(args) != 2:
            sys.exit(__doc__)
        build(args[0], args[1], title)
