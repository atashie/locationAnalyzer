# What the ask-27 review found, before any of it was repaired

**2026-12-01.** Codex `gpt-6.1-sol` against HEAD `52cb8c4`, prompt committed first at
[2026-12-01-credit-below-the-map-review-prompt.md](2026-12-01-credit-below-the-map-review-prompt.md),
raw output at [-codex-raw.md](2026-12-01-credit-below-the-map-codex-raw.md), evidence in
[-evidence/](2026-12-01-credit-below-the-map-evidence/). Nine findings: **two P1, four P2, three
P3**. This file is committed before the repair, so the findings cannot be quietly narrowed to what
I then fixed.

## What the review could and could not do

Its shell was refused by the Windows restricted-token sandbox, and both browser routes were
unavailable, so **it ran no pytest, no headless script and no mutation row**. What it did run: the
current `cellForLonLat` in a Node VM over all twelve oracle locations, independent Mercator
arithmetic, reads of the binary planes, JavaScript ports of my comparison and comment-stripping
helpers, and the real MapLibre 3.6.2 and 5.24.0 sources fetched from the CDN rather than recalled.

So the browser outcomes it predicts for new mutations are **source-derived predictions**. It says
so itself, repeatedly. Each becomes a control row and gets run before anything is recorded as
caught.

It independently reproduced every arithmetic figure: 143+132+77+30 = 382, 296x212 = 62,752,
0.608745538%, 296x206 = 60,976 for the shorter pane, 380/20,178 = 1.883239171%, 848-825 = 23,
#6b6b70 on white = 5.300074607, #5b6470 on white = 5.997141437. It also confirmed the
data-space claim the hard way: identical git blob ids for `worker.js`, `card.js`, `geom.js` and
`probe_placement.js`, and all ten in-footprint probes naming their expected cells under the saved
pointer pixels.

## The two P1s

### F1. The browser guard accepts invisible ink as 5.30:1 text

`contrast()` takes `re.findall(r"[\d.]+", text)[:3]` and **drops the alpha**. `color: transparent`
computes to `rgba(0, 0, 0, 0)`, so an invisible credit is scored as pure black on white: 5.30:1
for the strip's own colour value, 21:1 for literal `transparent`. The best marks the function can
give, for text nobody can see. It is shared by all three browser guards, so the panel and the
prototype-card guards read partly transparent colours the same way -- including MapLibre's own
`rgba(0, 0, 0, 0.75)`.

I had found the alpha hole myself while the review ran, which is the only part of F1 I can claim.
The review found three more ways through the same check that I had not thought of:

* `#map-credit { filter: opacity(0) }` -- the filter is read on the control, and this one is on its
  **ancestor**. `effectiveOpacity` multiplies `opacity` up the tree and knows nothing about
  `filter`.
* `-webkit-text-fill-color: transparent` -- Chrome's glyph fill, with `color` left opaque.
* `font-size: 1px; line-height: 18px` -- the box stays 18px tall and full width, and `fontSize` was
  collected and never judged. Ledger 71 again, in a guard written to answer ledger 71.

**Accepted in full.** A box with the right dimensions and the right `textContent` is not evidence
that any glyph was painted. The repair has to measure ink.

### F2. Doctored placement readings still pass, because the tests trust per-probe conclusions

The retargeted tests recompute agreement between the two pointer passes with the runner's own
function, which was review finding R1 of the previous review. They do **not** recompute agreement
with the **oracle**: they count each probe's saved `disagreements` list. That moves the trusted
verdict from the run summary to a probe summary and no further.

Six mutations that keep every other assertion true:

1. a synthetic probe's `hover.timed_out` set true -- nothing checks synthetic timeouts;
2. `boundary_north`'s `drawn_cell.row` set to 999 and its `rgba_under_the_pointer` zeroed, keeping
   the contradiction flag -- the record then says the two colours agree and the flag says they do
   not, and no test reads either field;
3. both passes' `card_text` set to "Fabricated agreement" and both `cell_label`s to
   `(row 999, col 999)` -- equality holds, and the label is never checked against the cell;
4. `placed_on_the_probe_cell` set false in **both** passes -- equality is checked, truth is not;
5. a finding appended to the current record -- only the **before** record's findings are checked;
6. `points_sampled` changed from 60,976 to 50,001 -- the test accepts any count over 50,000
   instead of recomputing 296 x 206 from the rectangle and the step.

**Accepted in full.** This is the third appearance of the same error in this project, which is why
the repair recomputes from primitives and why these six become a committed control group rather
than a paragraph.

## The four P2s

* **F3. A descendant can cover the map after the lattice has run, and a short canvas can redefine
  the pane.** Two mutations: a `transform: translateY(-100px)` on the credit's *inner* element
  under a `min-width: 900px` media query, which puts the link over the bottom of the map where the
  first lattice could not see it and the geometry check reads only the outer box; and shortening
  the canvas with `#map canvas { height: 51% !important }` while absolutely positioning the credit
  over the rest of `#map`, so "below the canvas" is satisfied and the pane is not the pane.
  Accepted: the guard must assert the canvas/pane contract, judge descendant rectangles, and
  re-sample where the credit actually is. Also accepted: the prototypes' tolerance is `"attrib" in
  the element string`, which tolerates every other cover; it should name the controls it allows.
* **F4. Hitting the anchor proves neither navigation nor a licence destination.** A `click`
  listener calling `preventDefault()` passes every existing measurement, and `MUST_LINK` is a
  substring test that `https://example.invalid/?openstreetmap.org/copyright` satisfies. Accepted:
  parse the URL properly and read `defaultPrevented` after a real click.
* **F5. The comment stripper is cheaply fooled, and compact was only measured before
  interaction.** `new maplibregl.AttributionControl({ compact: true }) /* compact: false */` keeps
  the phrase on the code line, which my "cannot see a trailing comment" caveat covers, and a
  whole-line `/* compact: false */`, which it does not. Separately: both pinned MapLibre versions
  remove `maplibregl-compact-show` **on map drag**, so my "nothing about visibility changes" was
  measured on the opening snapshot only. Accepted: assert the absence of `compact: true` as well as
  the presence of `compact: false`, and drag the map and re-check.
* **F6. The prototypes' credit is off-screen at a wide window, and scrolling the test to it does
  not make it compliant.** The Attribution Guideline allows a credit "adjacent to the map", which
  the strip is; the Tile Usage Policy, which governs the `tile.openstreetmap.org` requests both
  prototypes make, says not off-screen. "It was already below the fold" explains the absence of a
  regression and establishes nothing about compliance. Accepted, and raised as **ask 28** rather
  than decided: the repair is to stop the prototype map growing past the window, which changes how
  those pages look. **Answered 2026-12-02: leave it.** The finding stands as written; the owner's
  decision is not to act on it for two prototype pages, and the note records what that leaves
  open. Nothing about the render spike depends on it.

## The three P3s, all mine rather than the code's

* **F7. Seven pieces of wording that are wider than the evidence.** The `scrollIntoView` diagnostic
  adds a pre-scroll `rect.top` to a post-scroll `scrollY` and reports 4,534px for a credit at
  2,489px -- it cannot corroborate the figure I quoted from it. "Four browser-only rows" is five.
  The 256x24 rectangle is the envelope of covered 4px sample cells, not a measured element. "0% of
  the pane is unreachable" should be "0 of 60,976 sampled points", because a lattice cannot
  exclude a cover between its rows. `share_of_the_map_pane_percent` divides by the **visible**
  samples. "Every source's attribution" is "attribution for sources in use". The prototypes'
  corner *would* have opened osm.org; the recorded incident is on the render spike, and even there
  the pointer landed on contributor text rather than on the anchor. And `1600,1000`/`700,1000` are
  Chrome window arguments: the viewports are 1584x905 and 684x905, both desktop, neither a phone.
* **F8. Direct `onAdd` abandons automatic teardown -- and corrects me.** I assumed
  `map.removeControl` could not reach an unregistered control; both versions call
  `control.onRemove(this)` regardless, so that was wrong. What actually misses it is `map.remove()`,
  which iterates its own registry. These pages never destroy their map, so this is bounded; the
  better pattern is a registered adapter that delegates `onRemove`.
* **F9. "Everything needed is committed" needs a qualification.** `v2/spikes/g3-render/fixtures/published`
  is gitignored, and the page, the runner and the record tests all read it. The generators are
  tracked, which is not the same as the inputs being present in a fresh checkout. Pre-existing
  debt, recorded.

## What I dispute

Nothing material. Two refinements rather than disputes:

1. F5's remaining risk is specific to `compact: true`: with `compact: false` the container never
   carries `maplibregl-compact`, and the CSS that hides the inner text requires it. The drag check
   is still worth having -- that reasoning is exactly the kind this review keeps falsifying -- but
   the predicted failure mode is a mutation's, not the shipped page's.
2. F7's point that the prototypes "would" rather than "did" open osm.org is right about the
   evidence, and the code comment it criticises already says "would"; it is the note and the commit
   message that overstated it.

## Repair order

P1s first, then the mutations that expose them as committed rows, then the wording. Nothing is
recorded as caught until a browser has been watched catching it -- the review's own rule about its
own predictions.
