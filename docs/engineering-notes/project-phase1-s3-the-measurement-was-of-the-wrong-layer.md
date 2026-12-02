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

**The headline moved with it.** At the opening 20 minutes, structures standing where the
painted colour contradicts their own card:

| planes | layer | contradictions | painted out while included |
|---|---|---|---|
| pre-republish, what was PUBLISHED | grocery | 5,801 | 2,771 |
| current | grocery | 5,923 | 2,850 |
| current | **supermarket, what households open** | **6,274** | **3,014** |

**The first version of this table had two rows, and it was wrong.** It set 5,801 beside 6,274 as
though the difference were the layer. It is not: three republishes rebuilt the planes in between,
and **the layer accounts for 351 of the 473**. The middle row is the comparison that isolates it,
recomputed with `--layer own_triangle_grocery_walk`, and Codex re-derived the same 5,923 / 2,850
independently from the parquet. Review finding C1.

So `--layer` keeps the earlier **layer** measurable on today's planes; it does not reproduce the
earlier figures. Reproducing 5,801 needs the pre-republish bundle, kept at
`v2/data/layers/prerepublish-2026-11-22/`.

The 131,571 structures that read a moved row are unchanged across both layers. That count is a
property of **the grid and the building cohort** -- not of the grid alone, as this note first said:
duplicate a building inside a disagreement strip and it rises by one.

### A second constant of the same kind, one property over

`PAGE_DEFAULT_MIN = 20` sat beside the stem with a comment naming `app.js` as the source of truth.
Same construction, same failure mode available to it. It is `wire.opening_threshold_min` now,
mirroring `card.js::layerOpeningThreshold`, and the two are compared under node over a table whose
edges do not line up with the ON/OFF rule's:

* **`0` is honoured by the FUNCTION** -- it is a finite number, so `layerOpeningThreshold`
  returns 0. **The page does not open at zero minutes**, which this note claimed until review
  finding C3: `app.js` builds the slider as `min="1" max="60" step="1"` and the page computes from
  `parseInt(slider.value)`, so the browser sanitises before anything reads it. Measured in Chrome
  over eight published values, five diverge from the raw function -- 0 and -5 arrive as 1, 12.5 as
  13, 61 and 90 as 60. `wire.opening_slider_min` is the rule for what the page actually holds, and
  it is what the measurement now uses.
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

**Repaired on 2026-12-01, ask 27**, and not by making the credit ignore the pointer -- it has
to stay visible and clickable. It renders in a strip directly below the map now, so the pane is
reachable everywhere: 0 of 60,976 sampled points at a wide window, 0 of 20,178 at a narrow one,
where this run found 382 and the repair's own measurement found 380.
[[project-phase1-s3-the-credit-was-standing-on-the-map]].

`tests/test_placement_rerun.py` pins the finding with its measurement **for the window this run
used**, 1600x1000. That is narrower than this note first claimed. The test reads the saved record,
so a change to the live page cannot fail it until somebody regenerates the record, and the share
is a share OF THE PANE: below the 880px layout breakpoint the pane becomes 52vh with a 260px
floor, and the same control covers much more of it. Review finding R7.

And the measurement is a lattice estimate, not an area: 382 of 62,752 sample sites at a 4-pixel
step. A strip thinner than the step between sample rows would be missed entirely. The figure to
quote is the one the record carries, with its step.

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

## What the review did to all of this

[[../reviews/2026-12-01-wrong-layer-and-real-pointer-review-findings]], the same day, before any
repair. Codex ran no Python and no Chrome — its sandbox refused to start a command runner — so
every finding is an independent JavaScript recomputation, a VM execution, or a source
construction it labelled as such.

**The measurement survived, and strongly.** `recompute.mjs` re-derived the exposure counts from
the parquet with hyparquet and proj4 and none of this project's Python: its own WKB reader,
centroid, UTM filter, inverse projection, row lookup and counting loops. 6,274 contradictions at
the opening twenty minutes, 3,014 painted out while included, five null controls at zero, five
one-row controls matching, 131,571 moved rows — every figure. It also sharpened the last claim:
that count is a property of the grid **and the building cohort**, since duplicating a building in
a disagreement strip raises it by one.

**Five of the eight findings were errors in what I wrote, not in what the code does.** The figure
table above is the worst of them and is corrected there. The others:

* **The page does not open on what the mirror returns.** Review finding C3, and the subject of
  this note one property over for the third time. `wire.opening_slider_min` is the rule for what
  the slider holds, with the bounds read out of `app.js`; the measurement uses it, and the
  artifact records both numbers so a reader can see them differ.
* **`shared.js` loads under node.** `global.window = {}`. The tripwire called that impossible,
  directly beneath its own citation of ledger 69. It calls `cardStatus` now.
* **The prototype guard accepted an invisible title and an unclickable button**, because thirteen
  of its sixteen watched properties had no rule. Ledger instance 71, and the nine constructions
  are nine new rows in `control_off_state_guards.py` — all nine passed both guards before the
  repair and all nine are caught now.
* **The contrast check read the wrong background.** It fell back to the card's white rather than
  to the nearest painted ancestor, so a grey `.card-head` put the muted title on identical grey
  and the check still reported ~6:1.
* **The runner read the first row's slider**, correct only because the opening layer is layer 0.
* And "for five weeks" was nine days.

**Two P1s, both about guards rather than the page.** The agreement test asserted a summary the
runner itself had written, so fabricating one card text in the probe list left every assertion
true — pass 55's F7 a second time, in a test written hours after re-reading it. And the runner
could exit 0 having compared nothing at all, because covered probes are skipped and nothing set a
floor.

**Four things it checked and cleared:** `Browser.getVersion`, the oracle inlined into
`Runtime.evaluate`, truncated-artifact acceptance, and `thresholds_for`'s deduplication. One it
raised and withdrew itself: the settling-loop race needs the reset to have failed first, and all
twelve recorded reset flags are true.

### What the repair added beyond the fixes

* A second viewport. The prototype check now runs at 700px as well as 1600px, which is what makes
  a strikethrough inside `@media (max-width: 800px)` visible to it at all.
* `scripts/control_opening_rules.py` — four control groups, thirteen mutations, **committed**.
  They lived in a session temp directory until the review pointed out that this is exactly what
  it had faulted about the first ask-24a controls. A control that cannot be re-run is an anecdote.
* The record carries its own verdict. The artifact is written **after** validation now, with
  `the_runs_own_verdict`, because its `what_this_establishes` had claimed agreement "at every
  probe" unconditionally — already false for `corner_se` in the file that sentence was written
  into.
* `attach()` no longer falls back to any page when no URL matches the port. A stale Chrome on the
  debugging port plus a failed startup would have measured an unrelated document in silence.

31 off-state mutations and 13 opening-rule mutations all behave as recorded. Suite 1,909 passed /
0 failed / 0 errors / 24 skipped.
