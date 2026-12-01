---
name: project-phase1-s3-the-measurement-was-of-the-wrong-layer
description: "Asks 25 and 26, 2026-12-01: the muted-card strikethrough removed from the G5a prototypes, the drawn-pixel measurement retargeted from a string constant onto the layer the page opens with, and the first headless browser run of the current bundle -- which found the attribution control covering part of the map"
metadata:
  type: project
---

# The measurement was of the wrong layer, and a real pointer found something a synthetic one could not

2026-12-01. Two owner answers, `25) fix. 26) rerun both headlessly`, and the second turned out to
be larger than the ask that raised it.

## Ask 25: a muted card is off, not unavailable

`spikes/g5a-protos/shared.css` struck the title of a muted criterion card through. That is
[[project-phase1-s3-the-bundle-rendered-at-last]]'s ask-24a defect on another page: the badge
beside it already reads *Muted — removed from the region (not just hidden)*, so the words carry
the meaning and the line only misstated it. One declaration removed. The state is carried by four
things now, measured in a browser rather than read off the cascade:

| | applied | muted |
|---|---|---|
| left border | `--ok` green | `--off` grey |
| title | `rgb(27,31,36)`, 16.56:1 | `rgb(91,100,112)`, 6.00:1 |
| badge | "Applied" | "Muted — removed from the region (not just hidden)" |
| Mute button | `aria-pressed="false"` | `aria-pressed="true"`, 5.30:1 on the pressed grey |

**I had reported that rule as dead code and it was live.** The class is never written down:
`shared.js:703` builds `'card state-' + st` from a status function, so a search for `state-off`
found the stylesheet and nothing else. That is ledger instance 69, and it is why the guard was
built where the answer is computed. `scripts/check_prototype_card_state.py` serves the spike on
loopback, drives Chrome over the DevTools Protocol, fills the entry form, presses Compute, clicks
Mute and asks the browser what it drew — and the first run of it settled the question that a grep
had got wrong:

```
clicked 'Mute (removes from region)': 'card state-ok' -> 'card state-off'
[muted] text-decoration-line 'line-through' on 1 elements across 1 cards
```

**The eight control rows for it say something the criteria panel's fourteen did not.** There, the
rendered check was nearly a superset of the text one. Here the two catch disjoint sets:

* `white on the title, one level down` — the text guard reads declarations on the card itself and
  cannot follow a descendant override; the browser sees white on white.
* `the muted text colour dropped`, `the left border left as applied` — the browser does **not**
  object, because the badge and the pressed button still differ; the text guard is what insists
  the state stay visible in more than one way.

So neither guard is redundant on this page, which is a better argument for keeping both than the
one I had when I wrote them.

A keying bug found while writing it: parts were keyed by tag plus class, and a card carries
**three** `button.small` elements — Edit, Mute, Delete — so two thirds of a card's controls went
unexamined. Occurrence numbering raised the measured difference between muted and applied from 36
element/property pairs to 78, and brought the Unmute button's contrast into the check. That button
is the way back, so its readability is the same concern as the title's.

## Ask 26: the subject of the measurement was wrong

`scripts/measure_drawn_pixel.py` named its layer in a string constant:

```python
STEM = "own_triangle_grocery_walk"
```

The ask-7 republish of 2026-11-22 moved the page's default to `own_triangle_supermarket_walk`.
Nothing compared the two. So for nine days a measurement whose entire subject is *the picture a
household gets* reported household exposure for a layer nobody sees unless they tick it, and
`tests/test_drawn_pixel.py` held a second copy of the same constant that agreed with it.

The layer comes from `wire.opening_layer` now — the page's own `default_on` rule, compared against
the real `card.js` under node — and `--layer` keeps the earlier figures recomputable, because a
published number should not become unrecoverable when a default moves.

**The headline moved with it.** At the opening 20 minutes:

| | structures seeing a colour their own card contradicts | painted out while included |
|---|---|---|
| `own_triangle_grocery_walk` (what was published) | 5,801 | 2,771 |
| `own_triangle_supermarket_walk` (what households open) | **6,274** | **3,014** |

The published figure was both about the wrong layer and lower than the right one. The 131,571
structures that read a moved row are unchanged, that count being a property of the grid rather
than of any layer.

### A second constant of the same kind, one property over

`PAGE_DEFAULT_MIN = 20` sat beside the stem with a comment naming `app.js` as the source of truth.
Same construction, same failure mode available to it. It is `wire.opening_threshold_min` now,
mirroring `card.js::layerOpeningThreshold`, and the two are compared under node over a table whose
edges do not line up with the ON/OFF rule's:

* **`0` is honoured** — it is a finite number, so the page opens the slider at zero minutes.
* **`false` is not** — `typeof false === 'boolean'`, so the page falls back to the mode's default.
  And `isinstance(False, int)` is True in Python, so a mirror that asks only "is it a number?"
  reads it as the minute 0. The opposite direction to `opens_on`'s `is not False`.

Three mutations of the mirror — the bool exclusion dropped, an unknown mode falling back to
nothing, walking changed to 25 minutes — are all caught.

### The probe set had stopped exercising a disclosure

On the grocery layer, `boundary_north` happened to be a PASS at exactly the opening threshold, on
a restricted route, to a junction carrying two places: one hover exercised all three owed
disclosures, and a selftest asserted the shop's name to pin it. On the supermarket layer **no
probe lands on a shared destination node at all** — 15 of the 208 destination records carry more
than one place and the probe set missed every one, so `destinationText`'s "2 places at this
junction" sentence would have gone unread in a browser on the layer households open.

A probe is cheaper than an excuse. `shared_node_probe` finds a cell whose destination is one node
carrying several places, prefers a PASS, and sits at a cell centre so it doubles as a second inert
control. The selftest now asserts the **property** — each of the three disclosures read in some
card, and every card naming the destination the oracle says is there — instead of a shop's name. A
control confirms it bites: remove the probe, regenerate, and the selftest objects.

The walked-cell probe is renamed and its justification rewritten. `band15min_pass-03` was computed
and walked for the **grocery** layer, so on the supermarket layer the card at that coordinate is
about a different journey to a different kind of shop and nothing about it has been checked on
foot. It was called `the_walked_cell`, a name that claimed a provenance on every layer while the
walk belongs to one; it is `the_walked_cell_location` now, a located cell centre.

## The headless run, and what it found

`scripts/run_placement_probe_headless.py` serves the spike on loopback and drives Chrome over the
DevTools Protocol. No extension, nothing clicked: the oracle follows the page's own `default_on`,
so the opening state **is** the state under test, and the run asserts that before probing — one
criterion enabled, the right one, at the right minute, Reset live because the mask has painted.

`docs/experiments/s3-14-placement-rerun-headless.json`, 12 probes:

* **0 disagreements with the oracle.** The current bundle has been drawn by a browser; all three
  sensitive probes show the picture contradicting the card, both cell-centre controls agree.
* s3-11's `what_would_restore_it` said the page's believed need for a panel scrollbar drag was
  "in the way of doing it unattended". It is not. That belief was already retracted as ledger 68;
  this is the second measurement to contradict it.

### A real pointer, and the attribution over the map

Both earlier runs moved the pointer with `new MouseEvent('mousemove', …)` dispatched at the
canvas. This run repeats the whole probe set with `Input.dispatchMouseEvent` over the same screen
pixels — both passes choose the pixel with the same `g3MakePointerPlacer`, hoisted out of the
probe so they cannot drift apart.

**Eleven of twelve agree exactly, in card text and cell label.** That retires a question nobody
had asked: every hover card this project has recorded came from a synthesised event, and it had
never been checked that the page treats one like a real pointer. It does.

**The twelfth reads nothing.** At the footprint's south-east corner a real pointer lands on
`MapLibre | © OpenStreetMap contributors`. Measured with `elementFromPoint` on a four-pixel grid,
**0.609% of the map pane cannot be reached** — a 256 × 24 strip along the bottom edge, all of it
the attribution control. A household moving a pointer there gets no card for the cell underneath.

`dispatchEvent` on an element skips hit testing by construction, so an instrument built that way
cannot see anything drawn over the map. Ledger instance 70, and the third instance of the same
error in three places: asking something cheaper than the question.

**Not repaired.** The attribution has to stay visible and clickable, so making it ignore the
pointer is a decision rather than a refactor. Raised as an ask. `tests/test_placement_rerun.py`
pins the finding with its measurement, so it cannot quietly change size or move off the edge.

## What the historical records now are

s3-11 and s3-12 were read against oracles for the grocery layer. The committed oracle describes
the supermarket layer, with one probe renamed and one added, so **they are not runs against it**
and `tests/test_browser_placement.py` stops asking them about it. What it still asserts of each is
everything that needs no oracle: a complete run, no disagreements inside its own probe list, the
summary recomputed from the probes, the hover landed on the cell it claims to describe, both harm
directions seen, the instrument defects recorded, the claim inside its evidence.

Both now declare what superseded them and **where the current evidence is**, which the test
requires by name. Two of s3-11's sentences are false today and stay in the record with dated
updates beside them rather than being rewritten: "Nothing has rendered the 2026-11-22 bundle" was
true when written. [[feedback-fix-the-claim-not-the-defect]].

Suite 1,904 passed / 0 failed / 0 errors / 24 skipped — two fewer skips than before, because two
of these tests had been skipping on a supersession and are live again against a run that is
current.
