# The OpenStreetMap credit was standing on the map

**2026-12-01.** Ask 27, answered *"render the credit in teh strip below the map"*.

## What was wrong

MapLibre draws its attribution control inside the map pane, in a corner, and the control takes the
pointer. On the G3 render spike at a 1600x1000 Chrome window -- a 1584x905 viewport -- that was
**382 of 62,752 sampled points, 0.609% of the pane**, inside a 256x24 rectangle at (916, 869).
That rectangle is the envelope of the covered 4-pixel sample cells rather than a measured element
box, and the published footprint's south-east corner fell inside it. A household hovering there landed on the word `contributors` and got no
card for the cell underneath.

Two recorded sessions had probed that same corner and read a card, because both moved the pointer
with `new MouseEvent('mousemove', …)` dispatched at the canvas, which skips hit testing entirely.
The defect only appeared when a run dispatched a real browser input event
(`docs/experiments/s3-14-placement-rerun-headless.json`, ledger 70).

**And it was worse on a narrow page, which nothing had measured.** The control's size barely
changes with the window, so the same strip took **1.883% of the pane at a 700x1000 window** --
three times the share. The record predicted that in prose; the ask-27 guard measured it. Both are
desktop Chrome configurations, 1584x905 and 684x905 of actual viewport; neither is a phone.

## What changed

Three files per page, and the credit is still MapLibre's own:

```js
attributionControl: false,                                  // not in the pane
const credit = new maplibregl.AttributionControl({ compact: false });
document.getElementById('map-credit').appendChild(credit.onAdd(map));
```

`onAdd` is the interface `map.addControl` itself calls, so the control keeps aggregating every
source's `attribution` and keeps updating on `styledata`. A string copied into the HTML would
have frozen the credit at whatever the sources said the day it was written. What changed is where
the element goes: a `#map-credit` strip inside the `.mapwrap` wrapper, directly below the pane,
with `background: var(--panel)` and a top border so it reads as part of the map component.

`compact: false` keeps it open. In the pane it rendered compact at every window size this project
measured -- `maplibregl-compact maplibregl-compact-show` in both records.

The same change went into both G5a prototypes, which is where later work copies from. On those
pages a click on the map is what explains a spot, so a click in the covered corner would have
followed the credit's link instead of answering -- the recorded incident is on the render spike,
and even there the pointer landed on contributor text rather than on the anchor.

## What it cost, and what it bought

| | before | after |
|---|---|---|
| sampled points that cannot reach the map, 1600x1000 | 382 of 62,752 (0.609%) | **0 of 60,976** |
| sampled points that cannot reach the map, 700x1000 | 380 of 20,178 (1.883%) | **0 of 20,178** |
| what that does not say | | a 4px lattice cannot exclude a cover thinner than its own step |
| map pane, 1600x1000 | 1184x848 | 1184x825 |
| `corner_se` with a real pointer | lands on `div.maplibregl-ctrl-attrib-inner` | `(row 513, col 642)` |
| probes comparable between a real and a synthetic pointer | 11 of 12 | **12 of 12** |

The cost is 23px of map height, which is the strip. `docs/experiments/s3-15-placement-after-the-credit-moved.json`
is the placement run against the repaired page: twelve probes, zero disagreements, no findings.

## What the prototypes turned up on the way

The prototype credit did **not** move up the page: measured against a copy of the pre-change files,
it was 2,489px down the document before and 2,489px after. At a wide window those pages lay out
the map beside a long rail and the grid row stretches to match it, so the pane is 2,402px tall and
its bottom edge is below the fold wherever the credit sits. MapLibre's in-pane control was
positioned against the pane, not the window, so it was equally below it.

**What did change was the canvas.** Before: `1189x1073` inside a 2,402px pane -- the map painted
the top 44% of its own pane and the rest showed background. After: `1189x2402`. Removing the mount
while keeping the markup and CSS puts it back to 1,073, so **the mount is what repairs it**, and
that much is measured: three runs of the before, one of the after, one with the markup and CSS in
place and the mount removed.

The mechanism is an explanation rather than a measurement, and it is labelled as one here. The
likely sequence: appending the control grows the strip from empty to 18px, `#map` shrinks by that
much, and MapLibre's resize tracking calls `map.resize()`, which makes the canvas catch up with a
container it had never measured correctly. The ask-27 review read 3.6.2's source and found its
`ResizeObserver` deliberately discards the FIRST notification, which fits: `initMap` runs before
the demo fills the rail, so the layout change that stretched the pane was the one thrown away.
Nothing here recorded the resize events themselves.

**Repaired at the source on 2026-12-02**, because depending on a credit strip appearing in order
to size a map is an accident to rely on. `init` fills the rail with `renderAll` and only then can
the pane be its real height, so it now asks the map to measure itself again on the next frame.
Measured against a copy with the credit mount removed and the resize in place: `1189x2420`, the
whole pane. Before the resize, that same copy read `1189x1073`. The assertion that keeps it honest
is in the credit guard rather than in a comment -- the canvas must fill its own pane, on every
page, every run, which is also what catches review finding F3's shrunken canvas.

## What the licence actually requires, read rather than assumed

Both documents were read on 2026-12-01, after the repair and before the report, because "the
credit has to stay visible and clickable" had been asserted all day without a source.

**The adopted Attribution Guideline permits this.** Under *Interactive maps* it says the credit
"should typically appear in a corner of the map", and then that the attribution "may be placed
adjacent to the map" -- which is what a strip directly below it is. Under *Requirements to fit
within OSMF's safe harbour* it also says attribution must not "require individuals to interact
with the map" to be seen, and must be legible.

**The Tile Usage Policy is worded more strictly**, and it governs `tile.openstreetmap.org`, which
both prototypes fetch from directly. It asks for attribution "clearly on the map (typically
bottom-right)" and says: *"Do not hide attribution beneath UI, behind toggles, or off-screen."*

Three consequences, one of them awkward:

1. **`compact: false` is a requirement rather than a preference.** The Guideline allows the credit
   to collapse behind an `(i)` under listed triggers; the Tile Policy says not behind toggles. The
   conservative reading is the one implemented, and the text guard now rules out `compact: true`
   rather than merely looking for `compact: false`.
2. **The render spike is fine.** The strip is 3.2px below the pane and inside the viewport at both
   window sizes measured, legible at a *painted* 5.30:1, and linked to
   `openstreetmap.org/copyright` with a click that is not cancelled.
3. **The prototypes are not, and were not before this change either.** At a wide window their map
   pane is 2,402px tall and the credit is 2,489px down the document, so it is off-screen until a
   household scrolls -- which is the words the Tile Policy uses. MapLibre's in-pane control was in
   the same place for the same reason.

   **Ask 28, answered 2026-12-02: leave it.** The recommendation was to cap the prototype map at
   the window height; the owner decided against changing those pages. So this stays open and known
   rather than fixed, on two pages that are a usability comparison from gate G5a and not the
   product. What it does NOT affect: the render spike, where the credit is in the viewport at both
   window sizes measured, and which is the page the published region work is built on. The
   prototypes also carry the credit a second time in their page footer, which is further down
   still. `scripts/check_credit_outside_the_map.py` prints how far down the page the credit sits
   on every run, so the figure stays in front of whoever reads the output rather than living only
   here.

## The guards

`scripts/check_credit_outside_the_map.py` drives headless Chrome over all three pages with a map,
at a wide and a narrow viewport, and asserts: the credit exists and is MapLibre's own, found by
MapLibre's class rather than by our container; it is not a descendant of `#map`; its box does not
overlap the pane and sits below it; the licence link is present, legible against the nearest
*painted* ancestor background, and **reachable by the browser's own hit test**, because `a.click()`
fires through `pointer-events: none` exactly as `btn.click()` does.

Two decoys run before any of that is believed. One takes the pointer over the middle of the
visible pane and the lattice must report it; one with `pointer-events: none` must leave the
reading unchanged. Without the first, a lattice that had lost its selector would report a clean
pane for ever.

`tests/test_browser_conformance.py -k "credit or strip"` is the cheap half: it walks a table of
every page with a map and checks the markup, the mount and the stylesheet.

`scripts/control_credit_strip.py` breaks all of it on purpose -- **23 rows, all behaving as
recorded**. Thirteen are caught by the browser alone, and they are the argument for it: the strip
can be positioned straight back over the map, hidden, made unclickable, dimmed to 1.17:1, painted
in transparent ink, filtered away by its parent, set in a one-pixel font, or pushed 400px down the
page **with the markup and the script left exactly as the repair left them**.

Ten of those rows came from the ask-27 review
([findings](../reviews/2026-12-01-credit-below-the-map-review-findings.md)) and **every one of
them passed both guards when it was written**. The review's own sandbox could not start a browser,
so it published them as predictions; the columns in the table are what a browser then did, which
is how one of them -- `compact: true` -- turned out to be a text-guard matter only.

## Two things that are known and not repaired

**The control is mounted outside the map's own registry.** `onAdd` is the interface
`map.addControl` calls, and calling it directly means MapLibre never lists the control, so
`map.remove()` -- which iterates its own registry -- would not call `onRemove` and the five map
listeners it registers would outlive the map. These pages never destroy their map, so nothing
accumulates. The review corrected me on the neighbouring claim: `map.removeControl` DOES call
`onRemove` on an unregistered control in both pinned versions. The cleaner pattern is a registered
adapter that delegates `onRemove`, and it is not implemented here.

**`fixtures/published` is gitignored.** The page, the probe runner and the record tests all read
that generated manifest and its planes, and a fresh checkout does not have them. The generators
are tracked, which is not the same thing. Pre-existing, recorded by the review as F9.

## What this does not establish

* Anything about a phone. One desktop Chrome, headless, devicePixelRatio 1, two window sizes.
* Anything about the rest of the page. THIS SPOT, Polygonize and Auto-bench are still unprobed by
  a real pointer; this run covers hover cards, as s3-14 did.
* That nothing covers the prototypes' maps. Their zoom buttons take 0.263% of the visible pane and
  their markers up to 4.9% more at a narrow window. Those are deliberate controls, reported by the
  guard with their share and not judged by it. The rule that holds on every page is that the
  credit is not among them.

## Related

[[project-phase1-s3-the-measurement-was-of-the-wrong-layer]] is the run that found this.
[[feedback-verify-the-shape-of-the-risk]] instances 70 (a synthetic event is not a pointer), 71 (a
watched property with no rule) and 72 (the better a line is documented, the easier a text guard is
to fool -- found by the control row for `compact: false`).
