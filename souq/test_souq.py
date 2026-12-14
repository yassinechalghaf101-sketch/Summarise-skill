"""Guards the frozen look: one golden build plus the ways a page can drift.

    python test_souq.py            # check
    python test_souq.py --record   # re-record golden.sha256 after a deliberate change
"""

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

PACK = pathlib.Path(__file__).resolve().parent
GOLDEN = PACK / "golden.sha256"
TITLE = "Fixture · Guide"

CONTENT = {
    "meta": {"storeKey": "fx", "brand": "TEST · GUIDE", "course": "TEST · Course",
             "title1": "Fixed", "title2": "<em>Page</em>", "sub": "A fixture.",
             "sources": "fixture", "conflicts": "none", "figures": "none",
             "tagline": "fixture tagline"},
    "levels": [
        {"id": "l1", "num": "01", "kicker": "First", "title": "One", "stake": "stake",
         "nav": "One", "mapGlyph": "1", "mapTitle": "One", "mapBlurb": "blurb one",
         "concepts": [{"tag": "t", "h": "Card", "eli5": "a", "analogy": "b",
                        "hood": "c", "breaks": "d", "teach": "e"}],
         "widget": "euler", "wTitle": "Lab", "wDesc": "desc", "trap": "trap one"},
        {"id": "l2", "num": "02", "kicker": "Second", "title": "Two", "stake": "stake",
         "nav": "Two", "mapGlyph": "2", "mapTitle": "Two", "mapBlurb": "blurb two",
         "concepts": [{"tag": "t", "h": "Card 2", "eli5": "a", "analogy": "b",
                        "hood": "c", "breaks": "d", "teach": "e"}],
         "wTitle": "none", "wDesc": "none", "trap": "trap two"},
    ],
    "quiz": [
        {"q": "One plus one?", "a": ["1", "2", "3"], "c": 1, "lv": 1, "why": "two"},
        {"q": "Two plus two?", "a": ["3", "4", "5"], "c": 1, "lv": 2, "why": "four"},
    ],
    "widgets": {"euler": {"v": 6, "e": 11}},
}


def run(*args):
    return subprocess.run([sys.executable, str(PACK / "build.py")] + [str(a) for a in args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def make_fixture():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="souq-"))
    r = run("--init", tmp)
    assert r.returncode == 0, r.stdout + r.stderr
    (tmp / "content.json").write_text(json.dumps(CONTENT, ensure_ascii=False, indent=1),
                                      encoding="utf-8", newline="\n")
    return tmp


class Frozen(unittest.TestCase):
    def setUp(self):
        self.tmp = make_fixture()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def build(self, expect=0, pack=None):
        out = self.tmp / "out.html"
        r = run(self.tmp, out, "--title", TITLE) if pack is None else \
            subprocess.run([sys.executable, str(pack / "build.py"), str(self.tmp), str(out),
                            "--title", TITLE], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, expect, r.stdout + r.stderr)
        return out

    def edit(self, name, old, new):
        p = self.tmp / name
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_golden_look(self):
        if not GOLDEN.exists():
            self.skipTest("no golden.sha256 (run: python test_souq.py --record)")
        got = hashlib.sha256(self.build().read_bytes()).hexdigest()
        self.assertEqual(got, GOLDEN.read_text(encoding="utf-8").strip(),
                         "the frozen look moved; if deliberate run --record")

    def test_style_in_body_fails(self):
        self.edit("body.html", "</body>", "<style>.x{}</style>\n</body>")
        self.build(expect=1)

    def test_external_resource_fails(self):
        self.edit("body.html", "<!--APP_JS-->", '<script src="https://x/y.js"></script>\n<!--APP_JS-->')
        self.build(expect=1)

    def test_duplicate_id_fails(self):
        self.edit("body.html", "</body>", '<div id="levels"></div>\n</body>')
        self.build(expect=1)

    def test_unfilled_slot_fails(self):
        self.edit("body.html", "{{meta.brand}}", "{{meta.missing}}")
        self.build(expect=1)

    def test_head_drift_fails(self):
        pack = self.tmp / "pack"
        shutil.copytree(PACK, pack, ignore=shutil.ignore_patterns("__pycache__"))
        h = pack / "head.html"
        h.write_text(h.read_text(encoding="utf-8").replace("--lime:#D9FF5B", "--lime:#00FF00", 1),
                     encoding="utf-8")
        self.build(expect=1, pack=pack)

    def test_check_accepts_a_good_page(self):
        out = self.build()
        r = run("--check", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_check_rejects_a_tampered_page(self):
        out = self.build()
        out.write_text(out.read_text(encoding="utf-8").replace("</head>", "<style>.x{}</style></head>", 1),
                       encoding="utf-8")
        r = run("--check", out)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


def record():
    tmp = make_fixture()
    try:
        r = run(tmp, tmp / "out.html", "--title", TITLE)
        assert r.returncode == 0, r.stdout + r.stderr
        digest = hashlib.sha256((tmp / "out.html").read_bytes()).hexdigest()
        GOLDEN.write_text(digest + "\n", encoding="utf-8")
        print("golden", digest)
    finally:
        shutil.rmtree(tmp, True)


if __name__ == "__main__":
    if "--record" in sys.argv:
        record()
    else:
        unittest.main(verbosity=2)
