# Review prompt: ask 27, the OpenStreetMap credit moved below the map

**Written and committed before the review ran.** 2026-12-01, the second review of the day. The
first one ([2026-12-01-wrong-layer-and-real-pointer-review-findings.md](2026-12-01-wrong-layer-and-real-pointer-review-findings.md))
found eight defects, five of them in my prose rather than in the code, and two P1s in guards I had
written hours earlier. Assume the same rate here.

## What was asked and what was done

The owner answered ask 27 with *"render the credit in teh strip below the map"*.

MapLibre draws its attribution control inside the map pane, in a corner, and the control takes the
pointer: 0.609% of the pane at 1600x1000 and 1.883% at 700x1000, including the published
footprint's south-east corner, where a real pointer landed on the word `contributors` and the page
gave no card (`docs/experiments/s3-14-placement-rerun-headless.json`).

The repair, on three pages:

* `attributionControl: false` at construction.
* `new maplibregl.AttributionControl({ compact: false })`, mounted with `onAdd(map)` into a
  `#map-credit` strip immediately below the map pane, inside the `.mapwrap` wrapper.
* CSS for the strip, and rules undoing the few things MapLibre's own stylesheet brings for life
  inside the pane.

## The claims to attack

1. **A pointer reaches the map everywhere.** 0 of 60,976 sampled points at 1600x1000 and 0 of
   20,178 at 700x1000, by `document.elementFromPoint` on a 4-pixel lattice.
2. **The credit is still a credit**: present, MapLibre's own, legible (5.30:1 on the render spike,
   6.00:1 on the prototypes, against the nearest *painted* ancestor background), and its licence
   link is reachable by the browser's own hit test.
3. **The instrument can fail.** Two decoys per run: one takes the pointer over the visible pane
   and the lattice must report it; one with `pointer-events: none` must leave the reading
   unchanged.
4. **13 mutation rows behave as recorded**, four caught by the browser guard alone.
5. **The placement evidence is unchanged and now complete**: 12 of 12 probes comparable between a
   real pointer and a synthetic event, 0 disagreements, no findings
   (`docs/experiments/s3-15-placement-after-the-credit-moved.json`).
6. **Nothing else moved**: suite 1,913 passed / 0 failed / 24 skipped;
   `render_bundle_headless.py` and `check_prototype_card_state.py` both still pass.

## Where to look

| File | What it is |
|---|---|
| `v2/scripts/check_credit_outside_the_map.py` | NEW. The browser guard: three pages, two viewports, the lattice, the decoys, the contrast and hit-test checks |
| `v2/scripts/control_credit_strip.py` | NEW. 13 mutations and what each guard is recorded as doing |
| `v2/scripts/control_off_state_guards.py` | `run_controls` extracted out of `main` so both tables share it, plus `normalised()` for CRLF anchors |
| `v2/spikes/g3-render/{index.html,styles.css,app.js}` | the repair on the render spike |
| `v2/spikes/g5a-protos/{address-first.html,describe-it.html,shared.css,shared.js}` | the same repair on both prototypes |
| `v2/tests/test_browser_conformance.py` | the cheap tripwire, plus `_js_code_lines` and `_markup_without_comments` |
| `v2/tests/test_placement_rerun.py` | retargeted to s3-15, with s3-14 kept as the before |
| `docs/experiments/s3-15-placement-after-the-credit-moved.json` | the placement run against the repaired page |
| `docs/engineering-notes/project-phase1-s3-the-credit-was-standing-on-the-map.md` | the note |

## Specific things I am unsure about

Say if any of these is wrong, and say so even if it is only probably wrong.

1. **`onAdd` called directly.** `map.addControl` calls `onAdd` and keeps the control in
   `map._controls`; calling `onAdd` myself means the control is never registered with the map, so
   `map.removeControl` cannot reach it and `map.remove()` may not call `onRemove`. These pages
   never destroy their map. Is there a listener leak, a double-registration on a style reload, or
   a version where `onAdd` assumes it is being called by `addControl`? MapLibre 5.24.0 on the
   render spike, 3.6.2 on the prototypes -- check both if the APIs differ.
2. **The licence.** Is a credit in a strip directly below the map still compliant with the
   OpenStreetMap tile usage policy and attribution guidelines? The prototypes also carry the
   credit in a page footer. On those pages at a wide window the strip is 2,489px down the
   document, below the fold -- measured as unchanged from before the repair, because MapLibre's
   in-pane control was positioned against the pane rather than the window.
3. **What `attributionControl: false` turns off besides the position.** Does anything else depend
   on that control existing in the map's own container -- the `maplibreLogo` option, telemetry, a
   source that adds attribution later, `map.getStyle()` round-tripping?
4. **The lattice clamps to the viewport.** Points outside the window are counted separately and
   not treated as covered, which is right for a hit test but means the guard answers for the
   visible part of the pane only. On the render spike nothing is outside; on the prototypes most
   of the pane is. Is the share reported in a way that could be quoted as the whole pane?
5. **`scrollIntoView` inside the credit check.** It runs after the lattice and before the
   geometry, so a scroll between the two measurements could make the "credit is below the map"
   assertion read a different layout than the lattice did. Can that hide a cover?
6. **`_js_code_lines`.** Line-based comment stripping, because `shared.js` has regex literals
   holding both kinds of quote. It cannot see a comment trailing a line of code. Is there a
   cheaper way to fool it that matters?
7. **The prototype canvas.** Before the repair the canvas was 1189x1073 inside a 2,402px pane;
   after it, 1189x2402. Removing only the mount puts it back. My explanation is that appending the
   control grows the strip, `#map` shrinks, and MapLibre's resize tracking fires `map.resize()`.
   Check that explanation, and say whether the underlying stale-canvas defect should have been
   repaired here rather than noted.
8. **Did I change what the map shows?** The pane lost 23px of height. The mask, the polygonizer
   and the probe placement all work from the canvas rect, so I believe nothing else moves --
   including the published-cell mapping the probes check. Verify independently if you can.

## Ground rules

* **Reproduce before believing.** Figures above are mine; re-derive what you can. You have the
  parquet, the fixtures and the scripts.
* A finding that one of my *claims* is overstated is as valuable as a code defect -- five of the
  last review's eight were exactly that.
* If a guard cannot catch something, say what the mutation is, concretely enough to add as a
  control row.
* Do not write files into the repository root; this review's artifacts belong in `docs/reviews/`.
* Vendored third-party JavaScript is not committed here. Record versions instead.
