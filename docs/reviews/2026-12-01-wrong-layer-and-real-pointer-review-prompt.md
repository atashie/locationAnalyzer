---
title: "Adversarial review prompt, 2026-12-01: asks 25 and 26 -- the retargeted measurement, the headless browser run, and the real-pointer pass"
date: 2026-12-01
status: prompt committed before launching, per the standing rule
---

# The prompt given to Codex

Committed before the run so the findings cannot be read back onto a prompt written to suit them.

Target: commits `bc67bf5` and the one after it on `v2-rethink`, in
`C:/Users/arikt/documents/github/distanceFinder`. Run from `v2/` with
`v2/.venv/Scripts/python.exe`.

---

You are reviewing two commits in a geospatial walkability project. Be adversarial. I want
defects, not reassurance. Where you can, give me a **construction** that makes the code, the
tests or the published artifacts produce a wrong answer, and say which file and line to look at.
If you cannot reproduce a suspicion, say plainly that it is a suspicion.

Prefer findings in this order: (1) a published number that is wrong or unsupported, (2) a guard
that cannot fail or that fails on something harmless, (3) a claim in a record that outruns its
evidence, (4) code defects. A guard that cannot fail is worse than no guard, because it gets
cited.

## Commit 1, `bc67bf5` -- ask 25

`v2/spikes/g5a-protos/shared.css` struck the title of a muted criterion card through
(`.card.state-off .card-title { text-decoration: line-through; }`). One declaration was removed.
The claim is that the muted state is still carried, by the grey left border, the muted text, the
badge ("Muted - removed from the region (not just hidden)") and the Mute button's
`aria-pressed="true"`.

Guards:

* `v2/scripts/check_prototype_card_state.py` -- serves the spike on loopback, drives headless
  Chrome over the DevTools Protocol, fills the entry form, presses Compute, clicks Mute, and
  reads computed styles per element. Asserts a control node that carries both a strikethrough and
  a white colour; that the click actually put `state-off` on the card; no `text-decoration-line`
  other than `none` anywhere in any card; the muted title AND the Mute button clear 4.5:1 against
  their own backgrounds; muted differs from applied somewhere, in the badge text and in
  `aria-pressed`; and that un-muting restores it.
* `v2/tests/test_browser_conformance.py::test_a_muted_prototype_card_*` -- the cheap text
  tripwire, reusing the ask-24a CSS walker.
* `v2/scripts/control_off_state_guards.py` -- 22 mutation rows now, 8 of them for this page, each
  recording WHICH guard must object. Both columns are asserted.

Attack these specifically:

1. Give me a change to `shared.css` or `shared.js` that reintroduces a strikethrough, or
   something as bad for a household, while **both** guards pass. The browser guard is the one I
   care about. Try: a pseudo-element, `::first-line`, `::selection`, a `border-bottom`, a
   `background-image` gradient drawn as a line, `text-emphasis`, `-webkit-text-decoration`,
   `filter`, `clip-path`, a CSS variable set from JavaScript, a `<style>` injected at runtime, a
   stylesheet loaded with `@import`, a media or container query, `@supports`, a rule that only
   applies at a narrower viewport than 1600x1200, `visibility`, `content-visibility`.
2. The browser guard reads only the cards in `#cards`. What states does it therefore never see?
   The run computes with `?demo=1` plus one added amenity row. Which `cardStatus` values are
   absent from that set, and can a defect hide in one?
3. `WATCHED` is a fixed list of 16 properties. Name a property not on it that would carry the
   defect, and say whether the must-differ check would then also break.
4. The parts of a card are keyed `tag.class` with an occurrence number for duplicates. Construct
   a DOM change that makes two different elements share a key, or that silently renumbers them,
   so the muted/applied comparison compares the wrong pairs.
5. `_muted_card_class()` in the pytest tripwire reads two regexes out of `shared.js`. It says in
   its docstring that it cannot execute the file because `regions.js` is `window.REGIONS = {...}`
   with no module export. Is that true? If `shared.js` CAN be loaded under node somehow, say how,
   because then the tripwire should execute `cardStatus` instead of grepping for it.

## Commit 2 -- ask 26

`v2/scripts/measure_drawn_pixel.py` named its layer in a constant, `STEM =
"own_triangle_grocery_walk"`. The page's default moved to `own_triangle_supermarket_walk` on
2026-11-22 and nothing compared the two, so the published figures described a layer nobody opens.

What changed:

* the layer comes from `wire.opening_layer(manifest)` (mirrors `card.js::layerOpensOn`,
  `default_on !== false`), with `--layer` to recompute old figures;
* `PAGE_DEFAULT_MIN = 20` became `wire.opening_threshold_min` (mirrors
  `card.js::layerOpeningThreshold`), compared under node in
  `tests/test_browser_conformance.py`;
* a new probe, `shared_destination_node`, because no probe on the new layer landed on a
  destination node carrying more than one place, so the "2 places at this junction" sentence
  would have gone unread in a browser;
* `the_walked_cell` renamed `the_walked_cell_location`, because `band15min_pass-03` was walked
  for the grocery layer and this oracle is about the supermarket layer;
* `docs/experiments/s3-10-drawn-pixel.json` regenerated;
* `v2/scripts/run_placement_probe_headless.py` -- a new headless run over CDP, writing
  `docs/experiments/s3-14-placement-rerun-headless.json`;
* `probe_placement.js` -- the pointer placement hoisted into `g3MakePointerPlacer` and
  `g3PointerTargets`, with no change to the rule;
* `tests/test_browser_placement.py` restructured to stop comparing the two historical records to
  the current oracle; `tests/test_placement_rerun.py` added for the new one;
* `superseded_by` updated on s3-11 and added to s3-12.

### The published figures, which matter most

At the opening 20 minutes the retargeted measurement reports **6,274** structures seeing a colour
their own card contradicts and **3,014** painted out while included, against the previously
published 5,801 and 2,771 for the grocery layer. The 131,571 structures that read a moved row are
said to be unchanged because that count is a property of the grid.

6. Recompute these independently if you can. `s3-10-drawn-pixel.json` carries its own null and
   one-row controls; check they still mean what they claim after the retarget.
7. Is "131,571 is a property of the grid, not the layer" actually true? Prove or refute it.
8. `thresholds_for` deduplicates the opening minute against `(10, 15, 25, 45)`. What happens to
   the `exposure` keys, the control comparison loop and the summary print when the opening minute
   IS one of them -- say a layer publishing `default_threshold_min: 15`? Construct it.
9. `measured_layer` raises via `wire.opening_layer` when the bundle does not open on exactly one
   layer. Trace what the two browser scripts and the three test files do in that case. Is any of
   them left asserting something vacuous?

### The real-pointer claim, which is the newest

Both earlier runs moved the pointer with `new MouseEvent('mousemove', ...)` dispatched at the
canvas. The new run repeats the probe set with `Input.dispatchMouseEvent`. The claim is that the
two agree at 11 of 12 probes in card text and cell label, and that the twelfth differs because
the MapLibre attribution control covers the footprint's SE corner -- 0.609% of the map pane,
measured with `elementFromPoint` on a 4-pixel grid.

10. Is the agreement real, or an artefact of how the comparison is made? Look hard at
    `real_pointer_pass` and `compare_passes` in `run_placement_probe_headless.py`. In particular:
    the card is driven to its idle sentence between probes, and `READ_CARD_JS` waits for the text
    to differ from whatever stood there immediately before the move. Construct a case where that
    loop returns a stale card, or returns early, or times out spuriously.
11. The two passes are supposed to choose the same screen pixel via `g3MakePointerPlacer`. Verify
    the hoist changed nothing: the rule should be byte-identical to what was inline before. Also:
    `g3MakePointerPlacer` captures `canvasRect()` and `grid()` ONCE. Does anything between the
    two passes invalidate either?
12. `compare_passes` skips any probe where the real pointer did not reach the map, and counts it
    separately. Could that skip hide a genuine disagreement? What if the map were covered at
    several probes?
13. The coverage measurement: 0.609% over 62,752 sampled points at a 4-pixel step. Is the sample
    sound? Does it under- or over-count, and by how much? An earlier attempt summed bounding
    boxes and got 0.245%; I claim that was wrong because the boxes overlap and the intercepting
    element is a padded container. Check that reasoning.
14. `tests/test_placement_rerun.py::test_the_attribution_covering_the_map_stays_recorded_and_measured`
    asserts the share is between 0.2% and 2.0% and that the covered box is a strip along the
    bottom. Is that band defensible, or does it make the test unable to fail on a real
    regression? What window size or zoom would move it?

### The records

15. s3-11's `superseded_by` now has dated updates appended to two sentences that are false today,
    rather than being rewritten. Does the result read correctly, or does it now contradict
    itself in a way that would mislead?
16. `test_browser_placement.py` no longer compares either historical run to the committed oracle.
    Is anything now unguarded that was guarded before? Specifically: could a historical record be
    edited to say anything at all and still pass?
17. `test_the_first_run_is_kept_as_what_it_was` pins eleven probe ids as a literal list. Is that
    an improvement on comparing to the oracle, or just a different hostage?

### Anything I have not thought of

18. Read `v2/scripts/run_placement_probe_headless.py` end to end as a hostile reviewer. It is new
    and nobody else has read it. Ports, cleanup, the `finally`, the oracle inlined into a
    `Runtime.evaluate` expression, `Browser.getVersion`, what happens if Chrome dies mid-run,
    whether a failed run can leave a half-written artifact that looks complete.
19. Is there any claim in `docs/engineering-notes/project-phase1-s3-the-measurement-was-of-the-wrong-layer.md`
    that the evidence does not support? Be specific about which sentence.
