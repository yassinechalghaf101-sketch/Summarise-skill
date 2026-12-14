# Souq edition — one frozen look, content only

The look of `graph-theory-souq.html` is not a style to imitate, it is four files you copy.
Every call produces the same CSS, the same chrome and the same widget engine; only the
subject text and the data change.

| File | Role | Edit? |
|---|---|---|
| `head.html` | the whole `<head>` including both `<style>` blocks | only to add a class the template lacks, one line, once |
| `body.html` | hero, ticker, map grid, quiz + cheat + lab shells, footer | yes — replace text and links, keep structure and class names |
| `app.js` | `LEVELS`, `QUIZ`, widget data, then the frozen engine | yes — the top data block only |
| `build.py` | stitches and checks | never |

## Build

```bash
python souq/build.py --init myguide                        # copies body.html + app.js
# edit myguide/body.html and myguide/app.js
python souq/build.py myguide out.html --title "Course · Bootcamp"
```

`build.py` fails with `ERROR:` on: leftover placeholders, duplicate ids, any external
`src`/`href`, a `<head>` that differs from `head.html`, and a JS syntax error when Node
is present. It cannot check taste — see the checklist at the end.

## Hard rules

1. **Never retype CSS.** If the page needs a rule the template lacks, add one class to
   `head.html`, rebuild, and the diff is one line. Do not add a `<style>` block to
   `body.html` and do not build `style=""` strings in `app.js` beyond the few spacings
   already there.
2. **One level per source chapter or major section.** Not one per heading, not one for
   the whole paper. A chapter that exists in the source must exist in the page — check
   the chapter list against the level list before shipping.
3. **Four fields are mandatory** per concept card: ELI5, Analogy, Under the hood,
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
