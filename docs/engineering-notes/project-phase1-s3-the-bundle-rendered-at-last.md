---
title: "The bundle rendered at last: what six months of planes look like, and two things the picture showed"
date: 2026-12-01
status: render unblocked permanently; ask 24a repaired, 24b decided to leave
---

# Somebody finally looked at the map

Five republishes shipped without a single human or machine looking at the result. The gap was
recorded at every handover and stayed the largest one by a distance, because it was filed as
*blocked on the Claude-in-Chrome extension* and nothing else was tried.

The extension is still unreachable. On 2026-12-01 it reported no connected browser and
`list_connected_browsers` returned an empty list for the second day running, with the extension
installed and enabled (`fcoeoabgfenejglbffodgkkbkcdhcgfn`, 1.0.109 staged over 1.0.107 six seconds
after a Chrome restart) and Claude Code authenticated as the same account. That diagnosis went no
further, and it did not need to: **the extension was never the only way to drive a browser.** Chrome
is installed locally, and it speaks the DevTools Protocol.

`v2/scripts/render_bundle_headless.py` serves the spike on loopback, drives local Chrome over CDP
and writes one PNG per state. It needs no extension, no third-party Python package and no network
beyond the pinned CDN the page already loads. The render is no longer blocked on anything.

```
.venv/Scripts/python.exe scripts/render_bundle_headless.py --out files/renders
```

The PNGs land in `files/`, which is gitignored, on the same footing as the planes themselves: a
second of compute regenerates them and the generator is what the repository carries.

## What the map shows

| state | cells shaded "in region" | what it looks like |
|---|---:|---|
| `Supermarket, walk` (the default) | 13.02% of the map pane | catchment islands over Durham, Chapel Hill, Cary, Raleigh, Apex, Wake Forest, Hillsborough |
| `Specialty grocer, walk` | 2.04% | about fifteen small discrete islands, one per shop |
| `Supermarket` **AND** `Park`, walk | 6.36% | the same islands, visibly eaten into |

**It looks right.** Twenty-minute walking catchments around town centres, separated by land nobody
can walk across in twenty minutes. The archipelago is the honest shape of the answer, not a
rendering failure, and the specialty layer's sparseness -- the thing held back for a whole day in
ask 19 -- reads immediately as *there is no specialty grocer near most households here*.

Two claims that had only ever been argued from the code are now also true on screen:

* **Criteria intersect.** Adding `Park, walk` to `Supermarket, walk` took the shaded area from
  134,311 pixels to 65,629, **48.9% of before**. `worker.js` folds every enabled layer into
  `anyFail`, so a second criterion can only ever remove cells. It did.
* **The scope group of three works.** Enabling `Specialty grocer, walk` switched
  `Supermarket, walk` off by itself. That is `enabledAfterToggle` in `card.js`, and until this
  republish every check of it was written against a group of two, where "switch the sibling off"
  and "switch every sibling off" cannot be told apart.

Both are now assertions in the render script, so they fail a run rather than needing an eye.

## Finding 1: every criterion you are not using is styled as broken

*The state as found, before the repair at the end of this section. The line numbers are the
ones that existed then: `styles.css` has since gained three comment lines above the rule.*

`app.js:581` -- `row.classList.toggle('disabled', !checkbox.checked)`. The class is applied on
**unchecked**, and `styles.css:107` renders it:

```css
.layer.disabled .name, .layer.disabled .val { color: var(--muted); text-decoration: line-through; }
```

So nine of the ten criteria are struck through and greyed at all times, while their checkboxes stay
fully clickable -- `input.disabled` is `false` on every row, confirmed in the live DOM.

For this product's stated audience -- `CLAUDE.md`, first line: *non-tech-savvy users* -- a
struck-through grey label does not read as "off". It reads as "unavailable", which is what
strikethrough means nearly everywhere else on the web. The controls that are the entire point of
the page are dressed as the ones you cannot have. Nobody has run the reading test with a
non-technical person that has been carried on the open list for weeks, and this is the first thing
that test would hit.

The class name is carrying the confusion: in `worker.js` a "disabled layer" correctly means one
contributing nothing to the fold, and the stylesheet has borrowed that word for a control that is
merely unticked.

### Repaired the same day

The owner answered **yes** on 2026-12-01. The row class is `off`, the strikethrough is gone, and
the rule dims the label and nothing else:

```css
.layer.off .name { color: var(--muted); }
```

The unticked checkbox carries the state, which matters: it is a cue that is not colour, so colour
is not the only thing distinguishing a criterion in use from one that is not. Measured in the
browser rather than read off the cascade -- `rgb(29,29,31)` at 16.83:1 for a row in use,
`rgb(107,107,112)` at 5.30:1 for one that is not, `text-decoration-line: none` on every element of
every row. Both clear WCAG AA for body text, because this label is what a household clicks to
switch the criterion **on**. The `.val` readout was already `--muted` from `.layer-head .val`, so
it is no longer named in the selector, and measuring confirmed it is unchanged at
`rgb(107,107,112)` either way.

Two guards hold it, in the two places it can break:

* `tests/test_browser_conformance.py` reads the files. It refuses a `.layer` rule that strikes
  anything out, a row class called `disabled`, a rename finished in one file only, and a label
  dimmed below 4.5:1 against either background. All four assertions were run against a deliberate
  mutation and each took the suite red; two of them had been green from the moment they were
  written, which is not evidence of anything.
* `scripts/render_bundle_headless.py` reads what Chrome computed, over every descendant of every
  row, and carries its own control: it makes a line-through on a throwaway node and reads it back,
  so a probe that cannot see one does not get to pass by staying silent. Putting the old rule back
  takes the run red with **18** struck elements -- nine unticked rows times `label.name` and
  `span.val`, which is the arithmetic that proves the walk goes into the subtree.

## Finding 2: with nothing ticked, the whole region is "in region"

Unchecking the one default layer takes the shaded area to **81.15%** -- everything the bundle
covers. This is the empty intersection behaving exactly as specified: no criteria, nothing can
fail, so every cell passes. It is self-consistent and it is what the architecture requires.

It is also the one screen state that says the opposite of what a newcomer will read into it. A map
that shades everything looks like a map that has found everywhere worth living, at the exact moment
the user has asked for nothing. The alternative -- shade nothing until a criterion is chosen -- is
equally defensible and would need a deliberate special case in the fold.

**Decided on 2026-12-01: leave it.** The owner's call, and the cheaper one: the only way to change
it is a deliberate special case in the fold, and the empty intersection is otherwise behaving as
the architecture requires.

Neither finding was a correctness bug, and both were recorded before either was touched, per the
standing rule that findings are committed before repairs.

## How the picture nearly lied twice

The first render was taken with one-shot `chrome --headless --screenshot` on a virtual-time budget.
It returned a bare basemap with the default layer checked, and that was reported as a defect in the
product. It was not: virtual time does not wait on a Web Worker, and the frame was one the page
never showed anybody. Driven through CDP in a real event loop the overlay is complete **0.5 s after
navigate with nothing touched**, and identical through twelve seconds of sampling.

Then, reading the panel in that same bad frame, the strikethrough was checked on the row element
only, came back `none`, and was reported as an image artifact -- while the rule actually sits on
`label.name` and `span.val`, children of the element asked.

Both errors, and the positive control that caught them by moving in the direction nobody predicted,
are written up as instance 68 in [[feedback-verify-the-shape-of-the-risk]]. The short version:
**a screenshot is a measurement and needs its own control**, and **a computed style belongs to an
element, not to a subtree**.

## Still not done

* The render is machine-driven. A **non-technical person has still never read this page**, and
  finding 1 is exactly the kind of thing only that test settles.
* `measure_drawn_pixel.py` still probes `own_triangle_grocery_walk` rather than the default layer.
* `spikes/g5a-protos/shared.css:234` carries the same idea that finding 1 was about --
  `.card.state-off .card-title { text-decoration: line-through; }` -- and nothing in that spike
  ever adds `state-off`, so it is a dead rule rather than a live defect. Left alone: it is a
  different spike and the decision was about the criteria panel. It is the form a later reader
  copies forward, though, which is the argument for deleting it.
* The three PNGs are the headless Chrome's rendering. No real-browser, real-GPU, real-pointer pass
  has happened, so hover cards, the `THIS SPOT` readout, Polygonize and Auto-bench are all still
  unexercised -- the timings panel in every capture is empty because nothing has moved a slider.
