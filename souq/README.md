# Souq edition — one frozen look, content only

The look of `graph-theory-souq.html` is not a style to imitate, it is a pack you build
with. Every run produces the same CSS, chrome and widget engine; only the subject text
and the data change.

| File | Role | Edit? |
|---|---|---|
| `head.html` | the whole `<head>` including both `<style>` blocks | one deliberate line, then `--new-look` |
| `head.sha256` | the recorded hash of `head.html` | only via `--new-look` |
| `body.html` | hero, ticker, map grid, quiz + cheat + lab shells, footer | yes — text, keep structure and class names |
| `content.json` | meta, levels, quiz, widget data | yes — this is the guide |
| `app.js` | the frozen engine, reads `window.SOUQ_CONTENT` | never |
| `build.py` | stitches and checks | never |
| `test_souq.py` | golden hash + drift cases | never |

`app.js` and `head.html` are read from this folder on every build, so a widget fix
reaches every guide already written. Only `body.html` and `content.json` are copied into
the work folder — that is what keeps guides from forking the engine.

## Build

```bash
python souq/build.py --init myguide                      # copies body.html + content.json
# edit myguide/body.html (prose) and myguide/content.json (levels, quiz, widgets)
python souq/build.py myguide out.html --title "Course · Bootcamp"
python souq/build.py --check out.html                    # validate a page built elsewhere
python souq/build.py --new-look                          # after deliberately editing head.html
python souq/test_souq.py                                 # the pack still builds the golden page
```

`build.py` exits `1` with `ERROR:` on: `head.html` changed since the look was frozen,
a `{{slot}}` nothing fills, a leftover placeholder, duplicate ids, any external
`src`/`href`, remote CSS (`@import`, `url(http…)`), a `<style>`/`<link>` below the
frozen head, and a JS syntax error when Node is present. `test_souq.py` proves the
byte-exact golden page still builds, and that each of those failures still fails.

## Hard rules

1. **Never retype CSS.** If the page needs a rule the template lacks, add one class to
   `head.html` and run `--new-look`, so the change is deliberate and recorded. Do not
   add a `<style>` block to `body.html`, do not build `style=""` strings in `app.js`
   beyond the spacings already there.
2. **One level per source chapter or major section.** Not one per heading, not one for
   the whole paper. A chapter that exists in the source must exist in the page — check
   the chapter list against the level list before shipping.
3. **Five fields are mandatory** per concept card: ELI5, Analogy, Under the hood,
   Where it breaks, plus the Teach-back question. Anything you cannot fill from the
   source becomes a level with fewer cards, not a card with invented mechanics.
4. **Quiz stems come from the source.** Distractors are authored, because the notes have
   no options — disclose that in the honest note under the quiz, every time.
5. **Widgets are the existing ones with new data.** `kruskal`, `euler`, `colour`, `poly`,
   `dijkstra`, `floyd`, `reorder` are proven; a new kind means one render + one bind
   function in `app.js` and, if needed, one new class in `head.html`.
6. **Say what is missing.** Figures that were images in the source, typos in the source,
   unreadable graphs: name them in the footer and to the user. Silently drawing a figure
   you never saw is the one unrecoverable failure.
7. **Run the build before reporting.** Then in a browser: zero console errors, every
   widget stepped to its final state, reload keeps progress, 390 px has no horizontal
   overflow, network off still renders, print preview does not break.

## What stays deterministic, what does not

Fixed every run: palette, type, spacing, borders, hero cube, ticker, journey map, level
and concept markup, quiz markup, progress storage, widget chrome, print rules.

Still varies by subject: which widget each level gets, card wording, quiz length, and the
cheat-sheet rows. That is the content, and it should vary.

## Two looks, two doors

`cli.py` renders `templates/mode_b.html` — a different, older page. This pack is the
Souq look only; nothing routes between them automatically. If a request says "the cs331
page", "Souq" or "same look as the graph guide", use this pack. If it only says "study
guide", either look is valid; say which one you are building.

## Provenance

`head.html` is the stylesheet of the user's own `cs331-souq-of-data.html`, copied with
permission and kept byte-frozen here.

## Progress keys

Each guide writes `localStorage` keys prefixed by `meta.storeKey` (`content.json`), so two
guides opened from the same origin do not share progress. Keep it short and unique.
