---
title: "Adversarial review prompt, 2026-12-01: the criterion off state, and the guards I wrote for it"
date: 2026-12-01
status: prompt committed before launching, per the standing rule
---

# The prompt given to Codex

Committed before the run so the findings cannot be read back onto a prompt written to suit them.

Target: commit `8147e77` on `v2-rethink`, in `C:/Users/arikt/documents/github/distanceFinder`.

---

You are reviewing one small commit in a geospatial walkability project. Be adversarial. I want
defects, not reassurance. Where you can, give me a construction that makes the code or the tests
produce a wrong answer, and say what file and line to look at. If you cannot reproduce a
suspicion, say it is a suspicion.

This commit is mostly a four-line presentation change plus a hundred and twenty lines of
machinery asserting it. **The machinery is the more interesting target.** A guard that cannot
fail is worse than no guard, because it is cited as evidence.

## What the commit claims

A browser render of the published bundle showed that every criterion the user was NOT using was
struck through and greyed, via `row.classList.toggle('disabled', !checkbox.checked)` in
`v2/spikes/g3-render/app.js` and `.layer.disabled .name, .layer.disabled .val { color:
var(--muted); text-decoration: line-through; }` in `styles.css`. The checkboxes were never
disabled; `input.disabled` is false on every row. The audience for this product is stated in
`CLAUDE.md`'s first line as non-tech-savvy, and strikethrough conventionally means unavailable.

The change: the class is now `off` at both call sites (`app.js` lines ~581 and ~924), and the
rule is `.layer.off .name { color: var(--muted); }`. `.val` was dropped from the selector on the
grounds that `.layer-head .val` already paints it `--muted`.

Two guards were added:

1. `v2/tests/test_browser_conformance.py`, two tests plus four helpers, reading `app.js` and
   `styles.css` as text. They assert: exactly one class is toggled on a row; it is not called
   `disabled`; the stylesheet styles `.layer.<that class>`; no rule whose selector mentions
   `.layer` contains `line-through`; and every colour set on `.layer.<class> .name` clears 4.5:1
   against both `--panel` and `--bg`.
2. `v2/scripts/render_bundle_headless.py` gains `DECO_JS`, which walks every descendant of every
   `.layer` row reading `getComputedStyle(node).textDecorationLine`, and a block in `main()` that
   fails the run if anything is struck, if fewer than two rows exist, if any checkbox is really
   disabled, or if its own control node does not read back `line-through`.

Measured in headless Chrome over CDP: a row in use is `rgb(29,29,31)` at 16.83:1 against the
white panel, a row not in use is `rgb(107,107,112)` at 5.30:1, every element reports
`text-decoration-line: none`, and `.val` is `rgb(107,107,112)` whether the row is on or off. The
three map figures are unchanged at 134,311 / 21,071 / 65,629 blue pixels. Suite is 1,882 passed,
0 failed, 26 skipped.

## What I most want you to attack

1. **Ways to reintroduce the defect that both guards miss.** This is the main question. I can
   think of one already: a `::before`/`::after` pseudo-element drawing a line, which
   `querySelectorAll('*')` does not enumerate and which the text check would only catch if it
   literally spelled `line-through`. Enumerate the others. Consider `opacity`, `filter`,
   `background-image` gradients, `border-bottom` on an inline element, `text-decoration` set in
   a shorthand the text check misses, a rule in a stylesheet that is not `styles.css`, a rule
   injected by `app.js` at runtime, and `::selection`. For each, say whether the file check, the
   on-screen check, both, or neither would catch it.

2. **Can `_off_class` be made to pass while the page is broken?** It takes
   `set(re.findall(r"classList\.toggle\(\s*'([A-Za-z-]+)'", app))` and requires exactly one
   match. Attack it: double-quoted class names, a template literal, `classList.add`/`remove`
   instead of `toggle`, two classes in one call, a class name built from a variable, the same
   toggle moved into `card.js` (which the test does not read). Also tell me the opposite: it
   currently breaks if anyone adds ANY unrelated `classList.toggle` to `app.js`, which is a
   false positive that would block unrelated work. Should the regex be scoped to layer rows, and
   if so how, without reintroducing the fragility it was meant to remove?

3. **The CSS walker, `_css_rules`.** It is a character loop over braces that pushes a selector on
   `{` and pops on `}`, skipping blocks whose selector starts with `@`. Break it. Specifically:
   a comment containing a brace; a comment containing the string `line-through`, placed so it
   lands in the declaration body rather than the selector; a quoted string containing a brace
   (`content: "}"`); nested `@media`; `@supports`; a minified stylesheet; a selector containing
   `{` inside an attribute selector. For each break, say whether the result is a false pass or a
   false failure. A false pass is the one I care about.

4. **The contrast arithmetic.** `_contrast` and the `probe_offstate` version both linearise sRGB
   with the 0.04045 / 12.92 / 1.055 constants and take `(L1+0.05)/(L2+0.05)`. Check it against
   WCAG 2.x exactly. Is 4.5:1 the right floor for this text, given the panel's font is 14px
   system-ui at normal weight? Does my measured 5.30:1 for `#6b6b70` on `#ffffff` agree with your
   own computation, and what do you get for `#6b6b70` on `#f7f7f5`? The test asserts against both
   backgrounds; is either the wrong background for this element, given the rows sit inside
   `.panel`?

5. **Whether the change is an accessibility regression rather than a fix.** I removed a cue that
   was not colour (the line) and left label colour as the row-level difference. WCAG 1.4.1 says
   colour must not be the only visual means of conveying information. My defence is that the
   unticked checkbox is a non-colour cue and is the actual control. Attack that defence. Consider
   a user with low vision at 200% zoom, a greyscale display, and Windows High Contrast mode, and
   say whether `.layer.off .name { color: var(--muted) }` survives forced-colors at all. If you
   think the honest fix needs a second non-colour cue, say what it is and keep it inside this
   stylesheet's existing vocabulary.

6. **The rename's completeness.** `app.js` had two call sites and `styles.css` one rule. Search
   for anything else that names the class or depends on it: `card.js`, `worker.js`,
   `make_review_page.py`, `selftest.mjs`, `card_selftest.mjs`, the published bundle under
   `spikes/g3-render/fixtures/published/`, and anything in `scripts/`. Note that `ROWS_JS`
   returns a field called `disabled` which is `input.disabled`, the DOM property, NOT the class;
   confirm nothing in Python reads that field expecting the class, and tell me if the name
   collision is a trap worth renaming.

7. **Anything I have claimed as measured that the code does not actually measure.** This project
   keeps a standing error ledger for exactly that, and instance 68, written yesterday, is me
   reading a computed style on a row and letting it answer for the row's children. Three claims
   to check: that every one of the four file assertions was watched to fail (the mutation script
   is `control_24a.py`, outside the repo in a session scratchpad, so judge it from the commit
   message's description and tell me if that is itself the problem); that 18 struck elements is
   nine rows times two elements; and that the three pixel figures being unchanged shows the
   stylesheet edit disturbed nothing the map does.

8. **`spikes/g5a-protos/shared.css:234`**, which I found and deliberately did not touch:
   `.card.state-off .card-title { text-decoration: line-through; }`. I claim nothing in that
   spike ever adds `state-off`, so it is dead CSS rather than a live defect. Verify or refute
   that, and say whether leaving it is defensible.

## Ground rules

- Trust order is experimental results, then research, then priors. If you want me to run
  something to settle a question, say which command.
- Do not propose edits to `~/.codex/config.toml` or to CI.
- `pyproject.toml` sets `addopts = "-q"`, so use `--junitxml` if you want suite totals. The
  interpreter is `v2/.venv/Scripts/python.exe`; `uv run` does not work here.
- Line endings vary by file: `app.js`, `styles.css` and `test_browser_conformance.py` are CRLF,
  `render_bundle_headless.py` is LF. Any patch must preserve the file's own endings.
- The render script needs local Chrome and ports 8099 and 9222. If you run it, it writes PNGs to
  `v2/files/renders`, which is gitignored.
