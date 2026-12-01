---
title: "Review findings, 2026-12-01: asks 25 and 26. Recorded before any repair."
date: 2026-12-01
status: findings recorded before repair, per the standing rule
prompt: 2026-12-01-wrong-layer-and-real-pointer-review-prompt.md
raw: 2026-12-01-wrong-layer-and-real-pointer-codex-raw.md
evidence: 2026-12-01-wrong-layer-and-real-pointer-evidence/
---

# What the review found, before anything was changed

Codex `gpt-6.1-sol`, reasoning effort high, against `bc67bf5` and `ee23be7`. Nineteen attack items
answered; eight findings prioritised. **No project source was edited by the review** — verified by
`git status` afterwards, which showed only its own untracked working directory.

**What it could and could not do.** Its sandbox refused to start the Windows command runner, so it
ran **no** Python and **no** Chrome. Every finding is either an independent JavaScript
recomputation, a VM execution of the real source, or a source construction it labels as such.
Its own labels are kept below. That matters in both directions: the figures it recomputed are
strong evidence, and its CSS bypasses are unproven until I mutate them in a browser.

## The central measurement holds

**Independently recomputed, from the parquet, with none of this project's Python.** `recompute.mjs`
uses hyparquet 1.25.1 and proj4 2.15.0 — downloaded as self-contained modules, not committed here;
the versions are enough to rebuild — with its own WKB reader, centroid, UTM filter, inverse
projection, row lookup and counting loops. 522,160 accepted rows, 512,633 centroids inside the UTM
grid, 500,451 inside the published bounds.

| minutes | contradictions | painted out / included | painted in / excluded | one-row control |
|---:|---:|---:|---:|---:|
| 10 | 4,288 | 1,982 | 2,059 | 15,840 |
| 15 | 5,891 | 2,706 | 2,953 | 22,323 |
| **20** | **6,274** | **3,014** | 3,028 | 23,709 |
| 25 | 5,536 | 2,718 | 2,586 | 21,443 |
| 45 | 2,349 | 983 | 1,134 | 8,766 |

Every figure matches the committed artifact. All five null controls zero, all five one-row controls
matching, moved-row count 131,571. So the retargeted numbers are right.

It also refined the 131,571 claim correctly: it is a property of the grid **and the building
cohort**, not the grid alone. Duplicate a building inside a disagreement strip and the count rises
by one. The intended claim — that it does not depend on which layer — holds for this manifest.

## Confirmed by my own measurement

### C1. The published baseline conflates two changes. My figure comparison is wrong.
**`project-phase1-s3-the-measurement-was-of-the-wrong-layer.md:76-85`, the commit message, and the
report I had drafted.** I put 5,801 / 2,771 beside 6,274 / 3,014 as "what was published" against
"what households open", which reads as the difference the layer makes. It is not. The current
grocery layer recomputes to **5,923 / 2,850** — Codex got that independently and the parent
commit's own oracle already said it. **The layer-attributable difference is 351 / 164, not
473 / 243.** The rest is the three republishes rebuilding the planes.

I observed 5,923 myself earlier in the same session, running `--layer own_triangle_grocery_walk`,
and noted at the time that 5,801 was historical. Then I wrote the table as though it were not.

Also wrong, same place: "`--layer` keeps the earlier figures recomputable". It keeps the earlier
**layer** measurable on today's planes. Reproducing 5,801 needs the pre-republish bundle.

### C2. `shared.js` does load under node, so the tripwire's excuse is false.
**`test_browser_conformance.py`, `_muted_card_class`'s docstring.** I wrote that `shared.js` cannot
be executed because `regions.js` is `window.REGIONS = {...}` with no module export. Measured:

```
$ node -e "global.window = {}; const g = require('./spikes/g5a-protos/shared.js'); ..."
cardStatus({off:true}) = off   ambiguous = ambiguous   unknown = unknown   ok = ok
```

A three-word shim. The tripwire should execute `cardStatus` instead of grepping for it — which is
exactly what the same docstring cites ledger 69 for. **Second instance of that shape in two days,
written into the paragraph that discusses the first.**

### C3. The page's slider does not open on what my mirror returns, and the divergence is wider than the review said.
**`app.js:570` creates the range input as `min="1" max="60" step="1"`, and `getState()` reads
`parseInt(slider.value)`.** So the browser sanitises. Measured in Chrome over eight published
values:

| published | slider holds | `wire.opening_threshold_min` | |
|---|---|---|---|
| 20 | 20 | 20 | agree |
| 0 | **1** | 0 | disagree |
| −5 | **1** | −5 | disagree |
| 12.5 | **13** | 12.5 | disagree |
| 61 | **60** | 61 | disagree |
| 90 | **60** | 90 | disagree |

**5 of 8 disagree**; Codex named the zero case and suspected the others. The mirror is faithful to
`layerOpeningThreshold`, so the node comparison is right about the *function*. What is wrong is the
claim built on it: the note's "the page opens the slider at zero minutes" is false, and
`measure_drawn_pixel.py` measures at the function's answer rather than at the minute the page can
actually hold. **That is the same defect as the layer drift, one property over again.**

### C4. The contrast check can be bypassed by a background on an intermediate ancestor.
`check_prototype_card_state.py:249-251` falls back to the **card's** background when an element's
own is transparent, not to the nearest painted ancestor. So
`.card.state-off .card-head { background-color: var(--muted); }` puts the muted title on an
identical grey and the guard still computes ~6:1. Confirmed by reading my own code; the bypass
itself is Codex's source construction and I have not yet mutated it in a browser.

### C5. `OPENING_STATE_JS` reads the wrong slider.
`run_placement_probe_headless.py` uses `document.querySelector('#layers input[type=range]')` — the
**first** row's slider. It is correct today only because the opening layer happens to be layer 0.
Move the default to a later layer and the runner compares a disabled row's minute to the opening
layer's. Confirmed by reading.

### C6. "for five weeks after" is nine days.
`measure_drawn_pixel.py:48`. 2026-11-22 to 2026-12-01.

## Reported, plausible, not yet reproduced by me

Each of these I have read and believe; none has been run as a mutation in a browser yet, so they
are recorded as Codex labelled them.

### R1. P1 — the real/synthetic agreement test trusts a cached summary.
`test_placement_rerun.py:153-168` asserts `agreement["differences"] == []`, which is a value the
runner wrote, then checks only reset/timeout/text-changed flags on the real list. **Rewrite the
first real probe's `card_text` to "Fabricated disagreement" and every assertion still passes.** Keep
only that one probe and `probes_compared = 11` is still accepted. This is pass 55's F7 exactly: a
summary trusted instead of recomputed, in a test I wrote four hours after re-reading that finding.
Codex executed the predicates' JavaScript translation; it also independently compared the saved
lists and found eleven genuinely equal reachable pairs, so the recorded result is sound.

### R2. P1 — the prototype guard accepts an invisible title and an unclickable button.
`check_prototype_card_state.py:213-255` rejects a missing box, opacity on the card or its
ancestors, any decoration, and contrast. `visibility` and `filter` are **collected and then
accepted as differences** at :267-272. So:

```css
.card.state-off .card-title { visibility: hidden; }
.card.state-off .card-title { filter: opacity(0); }
.card.state-off .card-title { opacity: 0; }        /* effectiveOpacity walks from the CARD up */
.card.state-off .card-title { clip-path: inset(50%); }
.card.state-off [data-action=toggle] { pointer-events: none; }
```

and a visible line with no `text-decoration` at all:

```css
.card.state-off .card-title {
  background-image: linear-gradient(transparent 45%, currentColor 45%,
                                    currentColor 55%, transparent 55%);
}
```

`backgroundImage` and `filter` **are** in `WATCHED`; no assertion rejects their values. Adding
names to `WATCHED` does not fix an assertion that never looks at them. `pointer-events: none` is
the sharpest, because `MUTE_JS` clicks with `btn.click()`, which ignores pointer-events — so both
scripted transitions keep working while a household cannot press the button.

Also: a strikethrough inside `@media (max-width: 800px)` with the keyword behind a variable evades
both guards, since the browser run is at 1600px and the text walker only looks for the literal.
And `::after`, `::first-line` and `::selection` are not queried at all.

Two false-failure risks in the same code: the white-colour instrument control assumes a near-white
card background, so a dark theme would make a correct probe report itself blind; and the decoration
scan reads hidden `.card-editor` descendants, so a decoration that never appears on screen fails
the guard.

### R3. P2 — "un-muting puts it back" is not tested.
`check_prototype_card_state.py:393-397` requires only two cards and no `state-off`. Replace the
toggle's un-mute branch with a delete and the check still passes, because nothing compares ids,
count, content, `aria-pressed="false"` or styles against the pre-mute snapshot.

### R4. P2 — the runner can exit 0 having compared nothing.
Covered targets are skipped at :304-313 and their timeouts exempted at :550-559, with no minimum
comparison count. An overlay over the whole canvas yields `compared: true`,
`probes_compared: 0`, `differences: []`, a recorded finding, and exit 0. The committed-artifact
test's `>= 11` would reject such a record, but the CLI would have already called it a success.

### R5. P2 — a failure-shaped artifact is written as if it succeeded, and one sentence in it is false.
The artifact is written at :539, before failures are evaluated at :545-559. Worse, its
`what_this_establishes` says the two pointers put the same words on screen **"at every probe"** —
already false for `corner_se` in the committed file, `s3-14-...json:1092`. Not a race: a live
overclaim in a published record.

### R6. P2 — part keys can collide and can silently renumber.
`class="note#2"` collides with the second `span.note`; more realistically, omitting Edit on muted
cards only shifts every later `button.small#n`, so the comparison pairs Unmute against Edit. My
prototype check also **silently skips** any part present on one card and absent on the other —
the criteria-panel version reports that as a failure and this one does not.

### R7. P2 — the coverage test's band is too loose, and the note overstates it.
0.2%–2.0% admits a threefold expansion; nothing requires the strip to touch an edge, only that it
starts in the lower half. Below the 880px layout breakpoint the pane becomes 52vh with a 260px
floor, so the same control is a much larger share. The test reads saved JSON, so a change to the
live page cannot fail it until someone regenerates the record. The note's "cannot quietly change
size or move off the edge" is not supported.

### R8. P2 — my explanation of the old 0.245% was wrong.
`FURNITURE_JS`'s comment says bounding boxes were wrong because they overlap. Overlap would make
the sum **larger**, so it cannot explain a figure below the hit-test estimate. The mechanism is the
padded parent container excluded by the leaf-only filter — the pinned MapLibre stylesheet gives the
compact attribution `padding: 2px 28px 2px 8px`. Also a genuine coordinate bug: the reported
`left`/`top` are sample **centres** while the span adds a whole step, so the envelope should shift
by −2px.

### R9. P2 — the live opening selection is not independently guarded.
`test_drawn_pixel.py` calls `opening_layer` at import, so an ambiguous manifest is a loud collection
error. But `test_placement_rerun.py` only reads the live manifest's layer **count**: toggling
`default_on` without changing the count leaves every saved-evidence test passing.

### R10. P2 — s3-12's rerun list is not pinned for completeness.
Keep only four probes in it and every check in `test_browser_placement.py` still passes; the run
need not even carry `ran: true` under the shared helper. Codex is explicit that much of this
predates these commits, and that the supersession declaration is **a different property**, not a
stricter replacement for a content check. It recommends pinning each historical record against its
own committed oracle digest.

### R11. Smaller, in the runner.
`attach()` falls back to **any** page when no URL matches the port, so a stale listener on 9226
could be attached to. The server and Chrome are started before `try`, so a `Popen` failure leaks
the profile. `devicePixelRatio 1` is written into the prose rather than read. `--png` outside the
repository crashes at `relative_to`. `--oracle` from elsewhere is recorded as
`docs/experiments/<basename>` with no digest.

## Where the review is right that I was wrong to claim something

`test_browser_placement.py:96` asserts today's oracle is the supermarket layer, inside a test about
history. Codex is right that this makes a legitimate future default change edit a history test. It
is a fixed dependency pointing the wrong way.

## Not accepted as findings

* **"Review this as a race in the settling loop."** Codex executed `READ_CARD_JS` against a
  controlled DOM and clock and showed three bad sequences — but all three need the reset to have
  failed first, and all twelve recorded reset flags are true. It says so itself. The contract is
  weak and worth tightening; the recorded run did not suffer it.
* **Fractional and out-of-range thresholds as a `thresholds_for` bug.** It checked and found no
  deduplication defect for an integer 15, and `15.0` keys consistently. The real issue is C3.
* **`Browser.getVersion`, JSON injection into `Runtime.evaluate`, truncated-artifact acceptance.**
  Checked and cleared explicitly.
* **Dated updates on s3-11 misleading.** It read them in full and declined to call them a defect,
  while noting they are fragile for excerpting. Fair; no change beyond what is already there.

## Count

Eight prioritised findings, of which **two P1**. Six things I have now confirmed by my own
measurement or reading, five of them errors in what I wrote rather than in what the code does. One
figure comparison in a document I was about to send to the owner was wrong.
