**Adversarial review: ask 27, credit below the map — 2026-12-01**

Reviewed branch v2-rethink, HEAD 52cb8c4774cb5c579f80a0059fd8410b89102a47, including repair af4f5ca, evidence f9e13a6, and note c04517d. I read the review prompt first. No application, test, fixture, or Git files were changed. Review artifacts are confined to this review and its evidence directory.

The G3 repair is plausible and the saved screenshots show the intended visible strip. I would not accept the guards as proving that the credit is readable, followable, or outside the entire pane, or the saved-evidence tests as independently validating the recorded verdicts. The first two findings are P1 guard defects; the following findings include additional bypasses, a pre-existing attribution-policy problem, and narrower reporting/lifecycle issues.

**Verification limits — do not mistake source proofs for browser reruns.** The command tool refused to start because its Windows restricted-token sandbox cannot enforce the configured split writable roots. A Node subprocess attempt returned spawn EPERM. Browser discovery reported that the browser host was unavailable; native Chrome access returned “Computer Use was not approved to use Google Chrome.” Consequently I did NOT run pytest, the headless scripts, or the thirteen-row mutation harness. I executed independent arithmetic, the actual current card.js cell function in a Node VM, binary-plane reads, JavaScript ports of the small comparison/comment helpers, and explicitly stubbed unit checks of extracted JavaScript bodies. Browser outcomes for new mutations below are source-derived predictions, not observed Chrome exits. This distinction also applies to the candidate control rows.

Evidence: [recomputed-evidence.json](2026-12-01-credit-below-the-map-evidence/recomputed-evidence.json), [source-function-unit-checks.json](2026-12-01-credit-below-the-map-evidence/source-function-unit-checks.json), [upstream versions and hashes](2026-12-01-credit-below-the-map-evidence/maplibre-source-provenance.json), [concrete control rows](2026-12-01-credit-below-the-map-evidence/candidate_control_rows.py), [read-only Python reproducer](2026-12-01-credit-below-the-map-evidence/reproduce_assertions.py), and [unchanged-source verification](2026-12-01-credit-below-the-map-evidence/read-only-verification.json). The reproducer was prepared, not executed here; it calls the original test functions against in-memory mutations without editing their fixtures or creating bytecode/cache files.

**F1 — P1: the browser guard accepts invisible ink as 5.30:1 text.**

Locations: check_credit_outside_the_map.py:120–165, 404–447; render_bundle_headless.py:397–411; test_browser_conformance.py:910–952.

The proposed fourteenth row is M01 in the evidence catalog. In G3 styles.css, replace the color declaration INSIDE STRIP_RULE with:

    color: rgba(107, 107, 112, 0);

Both the control and its links inherit fully transparent ink. Their boxes, textContent, pointer hit targets, CSS opacity, filter, and visibility remain acceptable. The imported contrast() extracts only the first three numeric channels, dropping alpha, and therefore calculates 5.300074607275808 for invisible text on white. The rendered contrast after compositing is 1:1. The text tripwire checks that a credit rule has a background; it does not reject this declaration. Expected current control result: file missed, browser missed, at both widths.

There are independent ways through the same paint check, with complete rows M02–M04:

* Add “#map-credit { filter: opacity(0); }”. Filter is checked on the details element, while this filter belongs to its strip ancestor. Multiplying CSS opacity does not account for filters.
* Add “#map-credit { -webkit-text-fill-color: transparent; }”. Chrome's glyph fill changes without changing the measured color.
* Add “#map-credit { font-size: 1px; line-height: 18px; }”. The control still has a full-width, eighteen-pixel line box; the collected fontSize is never asserted, and link font size is not collected. A tiny link can still have its center hit-tested.

Verification: traced every browser assertion and both selected text tests; independently evaluated the exact contrast arithmetic and the resulting 1:1 composite. The browser effects are standard CSS consequences, but these rows still need actual Chrome execution. Fix alpha compositing, inspect relevant ancestor/descendant paint effects and actual glyph size, and add an independent rendered visibility check. A container rectangle and DOM text are not evidence that glyphs were painted.

**F2 — P1: doctored placement readings still pass because the tests trust per-probe conclusions.**

Locations: test_placement_rerun.py:78–100, 161–177, 179–251, 324–350, 383–430; run_placement_probe_headless.py:compare_passes.

The repair correctly recomputes synthetic-versus-real differences and checks ID completeness. It does NOT independently recompute agreement WITH THE ORACLE from raw readings. Counting each probe's saved disagreements list merely moves the trusted verdict from the run summary to a probe summary.

Each mutation below preserves the summaries and all inputs consumed by the other assertions, or changes paired values equally so compare_passes still reports twelve comparisons and no differences:

1. Set the first synthetic probe's hover.timed_out to true. No test checks synthetic timeouts.
2. At boundary_north, set drawn_cell.row to 999 and rgba_under_the_pointer to [0,0,0,0], retaining disagreements=[], drawn_minus_published_row=1, and the_picture_contradicts_the_card_here=true. The two saved RGBA arrays now agree while the saved contradiction flag claims otherwise. None of the tests reads drawn_cell or either RGBA array.
3. Change the first synthetic and real card_text to “Fabricated agreement” and both cell_label values to “(row 999, col 999)”. Their equality passes; the separately saved card_cell remains the expected cell. A matching pair of false labels is not checked against the pointer's cell.
4. Set placed_on_the_probe_cell=false in BOTH passes for the first probe. Equality is checked; truth is not.
5. Add a current finding to doc.findings while retaining the clean verdict. Current findings are never checked. The before's findings are checked, which is a different object.
6. Change the after lattice's points_sampled from 60,976 to 50,001, retaining the same rectangle and step. The test accepts any count over 50,000 rather than recomputing the expected lattice population.

Verification: inspected every test function; executed a separate comparison implementation on these in-memory mutations, obtaining twelve comparisons/no differences in each case; verified that raw row/RGBA field names are not read by the test module. The supplied Python reproducer invokes every original placement test function for the baseline and these copies; its execution is outstanding here. These are source proofs of unconsumed or mutually corroborating fields, not a claimed pytest run.

Recompute row differences, color differences with the runner's declared tolerance, expected RGBA/cells, placement success, and timeouts from the saved primitive readings. Compare labels against independently derived expected cells. Validate the current findings and verdict against that recomputation. No record-only test can establish that an entirely fabricated, internally consistent browser session actually happened; the requirement here is at least to reject internally contradictory records.

**F3 — P2: a lower-map credit cover escapes the split scroll/geometry check; a short canvas can redefine “the pane.”**

Locations: check_credit_outside_the_map.py:197–249, 357–393, 456–506, 531–559.

M07 is a single-file prototype mutation. Append to shared.css:

    @media (min-width: 900px) {
      #map-credit .maplibregl-ctrl-attrib-inner {
        transform: translateY(-100px);
      }
    }

At the documented wide layout, that inner text lies over the bottom of the map, initially below the viewport. The initial lattice cannot inspect it. The guard then scrolls to the OUTER details element and tests only that element's untransformed box against the canvas. Its translated link is visible and hit-testable a hundred pixels above that box, inside the map. The lattice is never rerun there. At the narrow pass the media query is inactive. Expected: both guards miss. This is an ordinary descendant transform, not an injection that detects the checker.

M08 exposes a separate boundary error on G3. Append these rules to styles.css:

    .mapwrap { position: relative; }
    #map canvas { height: 51% !important; }
    #map-credit { position: absolute; right: 0; bottom: 0; }

The credit is now over the actual #map element, in the bottom of its wrapper. The canvas is shortened, so the credit is “below the canvas,” which is all the geometry assertion requires. The sampled canvas still supplies roughly half the normal sites, above the 10,000-site floor even at the recorded narrow configuration. The guard collects the #map rectangle but never requires it to match the canvas or checks credit overlap against it. Expected: both guards miss. This also visibly damages the map, which makes it a useful negative control rather than a harmless layout alternative.

Verification: traced browser ordering, outside-viewport handling, geometry operands, CSS transforms, and both media-query widths; checked the sample-count floor arithmetically. These are unexecuted browser candidates and should be run before recording observed control outcomes. Fix by checking the pane/canvas contract, credit text/link rectangles as well as the outer box, and resampling after scrolling. Scan the prototype's bottom region rather than treating its initial visible segment as the whole map. Also whitelist deliberate controls by element identity/containment: the current prototype rule merely looks for “attrib” in the hit element's class/id string and tolerates every other cover.

**F4 — P2: hitting a licence anchor proves neither navigation nor a licence destination.**

Locations: check_credit_outside_the_map.py:146–165, 427–447.

M05 appends this after the G3 mount:

    document.getElementById('map-credit').addEventListener('click', e => e.preventDefault());

The pointer still lands on the anchor and every existing measurement is unchanged; actual navigation is canceled. M06 changes the prototype source's copyright href to:

    https://example.invalid/?openstreetmap.org/copyright

MUST_LINK is a substring test, so this nonexistent destination qualifies as the licence link. Neither change affects the text tripwire. Expected: both guards miss both mutations.

Verification: direct source dependency analysis; there is no input click or navigation observation anywhere in this guard. Parse and validate the URL's scheme, host, and path, then exercise a real click in an isolated browser context, intercepting the expected destination so the test does not depend on the external site's availability. Keep the hit test; it answers a useful but narrower question.

**F5 — P2: the compact control is only harmless before interaction, and a comment defeats its remaining tripwire.**

Locations: test_browser_conformance.py:854–884, 937; control_credit_strip.py's compact row; both pinned AttributionControl implementations' _updateCompactMinimize.

M09 changes the G3 constructor expression to:

    new maplibregl.AttributionControl({ compact: true }) /* compact: false */

_js_code_lines keeps that entire code line, so compact:false is still found in its trailing comment. It also keeps a whole single-line “/* compact: false */” comment. The browser sees the same initially open compact control already recorded as missed by row eight. Both pinned implementations remove compact-show on a map drag; their styles then hide the inner credit text. The guard never drags the map or rechecks afterward. Thus the author's statement that nothing changes about visibility is valid for the measured initial snapshot, not for the control's behavior.

Verification: ran a JavaScript port of the line stripper; executed the exact extracted drag-handler bodies for 3.6.2 and 5.24.0 with a class-list stub; read both matching CSS rules. Both handlers remove compact-show. No real drag was executed here. Keep the text check modest or parse the constructor/options structurally with a real JS parser; test the attribution again after map interaction. Do not describe line-based removal as removing all block comments.

**F6 — P2: the prototypes' existing off-screen attribution is not made compliant by scrolling the test to it.**

Locations: shared.css layout/.mapwrap rules; check_credit_outside_the_map.py:276–295, 357–363; note:58–72. This is a pre-existing layout problem retained by the repair, not a new licensing regression.

OSMF's guidelines explicitly allow attribution adjacent to an interactive map. A visible, legible, linked strip is therefore a reasonable implementation of ask 27. They also require presenting attribution to exposed users without requiring interaction to see it. [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines#Interactive_maps).

The prototypes request tile.openstreetmap.org tiles, whose current service policy specifically disallows off-screen attribution. A strip reportedly 2,489px down a page while the upper map is visible, and an even lower footer, do not resolve that requirement. “It was already below the fold” explains lack of regression; it does not establish compliance. [OSMF tile usage policy, attribution and licensing](https://operations.osmfoundation.org/policies/tiles/#2-attribution-and-licensing).

Verification: read the current primary policies and the actual tile URL/layout code. I could not independently remeasure 2,489px in this environment, and no raw prototype before/after geometry record was located. The policy concern follows the documented off-screen condition, not an assertion about statutory liability. I would bound the prototype map to the viewport with the rail scrolling independently, preserving an adjacent visible strip, and assert visibility BEFORE any test-induced scroll.

**F7 — P3: measurement output and several claims need narrower wording.**

* SCROLL_TO_CREDIT_JS:293–294 adds a PRE-scroll getBoundingClientRect().top to POST-scroll window.scrollY. A document coordinate must use values from the same instant. Executing the original function against explicit geometry stubs gives 4,534px for a credit actually at document y=2,489 when scrolling advances by 2,045px. Save documentY before scrolling or re-read the rect afterward. This does not prove the author's separately reported 2,489px is wrong; it proves this diagnostic cannot corroborate it.
* The note:92 and repair commit say four browser-only rows. The table contains FIVE: four G3 rows plus the prototype unclickable-link row. “Four distinct G3 mutation types” would be accurate. I counted all thirteen declared outcomes; I did not rerun the harness or dispute the reported thirteen matched outcomes.
* Note:8 and commit prose call the original cover a 256x24 strip at (916,869). The fixture explicitly calls that rectangle the envelope of covered 4px SAMPLE CELLS, not a measured element rectangle. Preserve that qualification.
* f9e13a6 says “0% of the pane is unreachable.” Evidence supports zero of 60,976 sampled points in that G3 configuration. A lattice cannot exclude a cover between sample rows. The note's table of sampled counts and STEP's warning are better scoped.
* The prototype JSON field share_of_the_map_pane_percent divides by VISIBLE sampled points. Outside counts and console notes make this recoverable, but the field name and later “of the pane” sentence invite whole-pane quotation. Rename/label the denominator in the machine-readable result.
* “Every source's attribution” is wider than both MapLibre implementations: they aggregate used sources and sources used for terrain, deduplicate them, and remove redundant substrings. Say “attribution for sources in use.”
* The G5a code says the corner WOULD open osm.org; the note and repair commit change this to an observed “opened.” The committed real-pointer incident is on G3, and even there the hit was non-anchor contributor text. An attribution control's background is not all one hyperlink. Keep the prototype statement conditional unless an actual click record is supplied.

Verification: original-function unit check, full mutation-table count, fixture wording, actual percentage formula, exact upstream loops, and comparison of prose to the saved G3 event. These are reporting issues rather than reasons to put attribution back inside the map.

**F8 — P3: direct onAdd works today but abandons automatic teardown.**

Locations: app.js:507–508; shared.js:790–793. Both upstream map.remove implementations call onRemove only for registered controls. The external strip persists outside the map's own control container; its attribution object keeps its map listeners and map reference because no onRemove is registered here. This matters if map replacement/destruction is introduced. It is not evidence of an accumulating leak on the current single-map pages, and unreachable reference cycles can be garbage-collected.

Verification: exact source for both versions, not API-memory reasoning. A small registered IControl adapter can mount the real attribution in the external strip, return an empty placeholder to MapLibre, and delegate onRemove. Keep the real control reference. The premise that removeControl cannot clean up an unregistered control is actually FALSE for both versions: it calls control.onRemove(this) even when indexOf(control) is -1. Automatic map.remove is what misses it.

**F9 — P3: “everything needed is committed” needs a local-generated-input qualification.**

The HEAD Git tree for v2/spikes/g3-render/fixtures has no published directory. v2/.gitignore explicitly ignores fixtures/published and data/. The current browser page, runner, and record tests directly read that generated manifest/planes; they do not regenerate them automatically. They exist in this checkout, which enabled my independent checks, but that is different from being committed. The interpreter is also an ignored environment dependency.

Verification: read Git loose objects/tree entries and ignore rules, and hashed the local manifest/value/status/flag/destination inputs in recomputed-evidence.json. The generation scripts being tracked is useful; a fresh checkout still needs documented input acquisition/build steps and pinned input identities. This is pre-existing reproducibility debt, not a request to commit third-party JS or large data blindly.

**Explicit answers to the eight author questions**

**1. Direct onAdd: correct now, lifecycle-incomplete, no style-reload double registration.** I fetched the exact [5.24.0 attribution source](https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/src/ui/control/attribution_control.ts), [3.6.2 attribution source](https://cdn.jsdelivr.net/npm/maplibre-gl@3.6.2/src/ui/control/attribution_control.ts), and each version's src/ui/map.ts, rather than inferring behavior from the latest docs. onAdd stores _map and compact state, creates details/summary/inner nodes, attaches a summary click listener, updates attribution/compact layout, then registers styledata, sourcedata, terrain, resize, and drag listeners. onRemove removes the control node, unregisters those five map listeners, and clears its map/state references. It does not explicitly detach the summary click listener; that node/listener can be collected once no references retain it.

Both addControl implementations call onAdd BEFORE pushing to _controls. Neither attribution implementation assumes prior registry membership. A style reload reuses the map listeners and recomputes source attribution; it does not call onAdd again. Registering the control again yourself would be a separate error. 3.6.2 reads sourceCaches; 5.24.0 reads tileManagers and sanitizes attribution HTML. That change is handled inside the library, not by this application. Future control DOM/class/CSS or sanitizer changes need integration checks; do not promise version durability merely because the current function is public. Prefer the lifecycle adapter described in F8.

**2. Licence: an adjacent visible strip is allowed; the documented wide prototype layout is the exception that needs repair.** See F6. G3's committed wide/narrow screenshots visibly place its OSM credit beside the map component on screen. A duplicate footer does not make the prototype credit initially visible. I would preserve the strip design and repair the prototype's viewport sizing, rather than restore an in-pane control that takes the pointer.

**3. What attributionControl:false disables: automatic attribution construction/registration, not source metadata or the logo option.** In [3.6.2 map source](https://cdn.jsdelivr.net/npm/maplibre-gl@3.6.2/src/ui/map.ts), the constructor conditionally adds attribution with map-level customAttribution, then independently handles maplibreLogo. [5.24.0 map source](https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/src/ui/map.ts) independently handles the same options, with attribution options passed as the attributionControl object or defaults. No telemetry action is coupled to that branch. getStyle serializes style/source data, not control registration. It never round-tripped the external UI lifecycle.

There IS one visible G3 difference besides position: 5.24.0's default attribution options include the MapLibre text/link; passing only {compact:false} replaces that default options object and drops the default MapLibre custom attribution. The after screenshots indeed show only OSM. This is separate from maplibreLogo and does not remove the OSM source attribution. If later map-level custom attribution is intended, pass it to the manually constructed control; it will not be forwarded automatically. Later source metadata/visibility/style/terrain events still refresh used-source attribution in both versions.

**4. Lattice scope: visible samples only; the current machine-readable share can be misquoted.** G3 additionally fails when samples run outside the viewport; prototypes merely report them. Their zoom/marker covers are tolerated, but so is every non-attrib-named cover. The whole-pane wording and percentage key need narrowing (F7). “1600x1000” and “700x1000” are Chrome window arguments: the saved screenshots are 1584x905 and 684x905. The guard separately collects inner viewport size, which should accompany any reused number. These are two desktop configurations, not a phone test.

**5. Scrolling between measurements: yes, it can hide a cover.** The lattice and geometry are different snapshots. M07 demonstrates the spatial gap without needing scroll-reactive JavaScript: the bottom-of-pane cover is off-screen first, then becomes visible after scrolling, while only its parent's geometry is judged. Re-run coverage at the credit position and inspect descendant rectangles. The incorrect diagnostic coordinate is a separate issue (F7). Initial on-screen attribution should be asserted separately from whether it becomes reachable after a scroll.

**6. Comment stripping: cheaply fooled, including by a one-line block comment.** M09 survives _js_code_lines with both compact:true in executable code and compact:false in its comment. The same-line block case is not even covered by the documented “trailing a code line” limitation. An unused string or dead code can also supply the required substrings; this is not a JavaScript parser. The sharper consequence is the untested post-drag collapse, not merely a source-format discrepancy. See F5.

**7. Prototype canvas: plausible resize explanation, not a demonstrated event sequence or a source-level repair.** I read 3.6.2 map.ts: its ResizeObserver deliberately discards the FIRST notification; subsequent notifications call a throttled resize when trackResize is enabled. shared.js:init calls initMap before renderAll, and the demo subsequently populates the rail. That supports an initial layout change being missed, followed by attribution population/strip growth triggering a later resize. The attribution may initially be empty until sources are marked used, so the later credit update is a relevant event as well as the append itself.

Removing the mount is an A/B observation of a dependency; it does not establish the timing of strip growth, the exact eighteen-pixel shrink, or which ResizeObserver notification did the repair. I could not rerun the reported 1189x1073 → 1189x2402 or 2,489px measurements. No timestamped resize/geometry record was located. Keep those as author-reported observations and label the mechanism a hypothesis until instrumented. I would repair the stale canvas/layout contract as part of finishing this map-component change: initialize after layout settles or explicitly resize after the known rail/demo update, assert canvas/pane agreement, and correct the excessive viewport height. Depending on attribution text arriving to repair sizing is fragile. A broader layout redesign can be a separate change, but it remains open work.

**8. What the map shows: screen geometry changes; the checked geographic identities remain consistent.** “Nothing else moves” is false literally. corner_nw moves from map-local (78.858,16.796) to (82.002,7.791); corner_se moves from (1105.142,831.209) to (1101.998,817.213). The viewport pointer pixels change too. They are recomputed, not fixed before/after pixels.

The data-space claim is better supported. Git blob IDs for worker.js, card.js, geom.js, and probe_placement.js are identical before and after the repair. The mask is a fixed grid canvas with fixed geographic corner coordinates, and polygonization transforms grid coordinates to geographic bounds; neither is defined solely by the screen canvas rectangle. The probe uses projection and the canvas rectangle to place input. I ran the actual current cellForLonLat on all twelve oracle locations, independently calculated the Mercator rows, and checked local value/status/flag/destination bytes. All ten in-footprint probes name the expected cells, and the two outside probes remain outside. The sensitive pairs are rows 100/101, 257/258, and 420/421 as expected. The published-cell identities under the saved placed pointer pixels agree between before/after. That does not establish all possible pixels, an unchanged camera, or the affine rendered-placement correctness that the record itself excludes.

**Figures and claims independently checked**

| Claim | Check and scope |
|---|---|
| Before: 382 of 62,752, 0.609% | 143+132+77+30=382; 100×382/62,752=0.608745538%; 296×212=62,752 from 1184x848 and the 4px lattice. |
| After: 0 of 60,976 | 296×206=60,976 for 1184x825; saved covered list is empty. This verifies record arithmetic, not a new hit test. |
| Narrow: 380 of 20,178, 1.883% | 100×380/20,178=1.883239171%; no independent before-narrow browser measurement was made here. |
| Height cost: 23px | 848−825=23 in the two saved records. This is the G3 wide configuration, not a universal cost on every page/width. |
| Contrast: 5.30:1 / 6.00:1 | Computed #6b6b70/white=5.300074607; #5b6470/white=5.997141437. Valid for opaque text on those flat backgrounds; F1 shows the guard's broader claim fails. |
| Twelve comparable, zero differences | Independently compared all twelve ordered IDs and the saved text/label/placement fields; all twelve real probes claim reachability, none times out, and the saved per-probe disagreement lists are empty. Raw geographic cells/rows were checked separately. |
| No findings | The actual s3-15 findings array is empty; the tests do not enforce that invariant. |
| 1,913 passed / 24 skipped; rendering/card scripts pass; all thirteen controls matched | Author-reported runs, not independently rerun here. I found no execution log sufficient to turn those into my own verification claim. The table has thirteen rows and five declared browser-only outcomes. |

The note's measured tables are mostly narrower than the commit summaries. Retain the valid G3 before/after result, correct the reporting issues, add adversarial controls M01 and M07 first, and close the saved-record recomputation defect before treating a green suite as evidence that the repair cannot regress.
