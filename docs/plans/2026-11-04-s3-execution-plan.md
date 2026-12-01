# S3 execution plan — building the instrument

**Status:** plan, for adversarial review. **Nothing here reports a result.**
**Revision 12, 2026-11-10.** Records the **first walked audit result and the owner's decision on
it** in §0 — the restricted-walk penalty stays at 120 s, the gap is monitored and disclosed rather
than calibrated from one observation, and step 8 now owes households a flag on estimates whose route
depends on a restricted way. Also corrects T0's dependency line, which said "depends on nothing"
while its own stage 3 requires the comparator that is step 4. No estimand, allocation, threshold,
uncertainty convention or selection policy changes.

**Revision 11, 2026-11-09.** Adds **§0, the risk-ordered next steps**, after Codex pass 25
judged the effort disproportionate and aimed at the wrong axis. §0 is now the entry point to
this plan; T0 keeps its design and moves to position 3. No estimand, allocation, threshold,
uncertainty convention or selection policy changes, so no design amendment is required.

**Revision 10, 2026-11-06.** Implements **design revision 10**, which is the operative document —
where this plan and that design differ, the design wins and this plan is wrong.

Pass 19 found ten defects in design revision 5 and the first code, four of them High, and its verdict
was that **T3 is not ready to implement as a frozen reference** until §2.2's candidate domain and
§2.6's eligible population were settled. Design revision 6 settles both. Pass 19 also found two
defects in *this plan*, which revision 5 fixes: T6's persistence list was insufficient to
reconstruct E2, and T8's attempt registration had been reduced to a sentence that an
outcome-selected attempt satisfies. Both were cases of the plan failing to carry a fix the design had
already made, so both are plan corrections rather than new decisions.

Pass 20 then reviewed revision 6 together with T4 and found eleven more, four High, with the same
verdict. Four of its findings were consequences of revision 6's own replacement rules. **Pass 21
then found nine in revision 7, three of them again consequences of revision 7's replacements**, and
refused T3 a third time — but also gave the finish line: a coherent contract for four named items,
independently derived fixtures for them, and an oracle representing the complete declared journey
key. Design revision 8 settles the four.

**Pass 22 refused T3 a fourth time**, and its three High findings were in the *instrument* rather
than the design. Two were invariants that reject correct implementations, including the affine
scaling law written to replace a proportionality that pass 21 had refuted — proportional → affine →
refuted, the pattern running inside the thing built to stop it. The third was the answer to the
question the instrument was built to answer: a **uniform `<=4`-edge bound on path enumeration passed
all 423 tests** of the conformance corpus and the invariant layer together, because hop depth was not
a declared dimension of the domain.

**Pass 23 then reviewed the corrections**, and every one of the four replacement rules written for
pass 22 had a defect — five of them rejecting correct implementations. It also defeated the whole
instrument twice more, by the same mechanism and in dimensions I had not generalised to: a
`destinations[:4]` truncation passed all **1,040** tests because no oracle call anywhere received
more than three destinations, and an orientation rule wrong only outside a coordinate box passed all
**527** because every identity anchor sat near the origin. The reusable conclusion is in the build
record: **a relative invariant cannot see an absence, a positional truncation, or a defect that
appears only far from the origin.** All such repairs are absolute anchors.

**T1, T2, T4 and T9 are built, and T4 now has a second layer.** **1,091 tests pass and 24 skip**: the conformance
corpus, plus an **invariant layer** over the admissible-input domain and a **mutation guard**
asserting every historical wrong implementation is still caught by one of them. Pass 21 asked for
that instrument by name, having diagnosed the repeated adjacent breakage as "treating repair of the
motivating example as evidence that a replacement rule's domain is settled". T4's expected answers
come from hand arithmetic and from an exhaustive enumerator, neither of which calls T3 — a
construction pass 19 independently described as the right one, and which pass 20 confirmed is
adequate evidence of *independence* while being explicit that independence is not coverage. It found
a wrong comparator that passed the whole corpus as it then stood, and pass 22 found one that passed
**both** layers.

**T3 is gated on design revision 9**, which must settle the geometry arithmetic, what uniqueness
§2.4 promises, the admissible numerical domain and the final cost discriminator. The build record's
"Not yet built" section carries the five items with their worked counterexamples.

**Branch:** `v2-rethink`

**What changed in kind.** Revision 2 specified a computation in prose and pass 16 found six High
defects of the form "the prose says X and the code would do Y". But the diagnosis I drew from that —
that fixture-first implementation would have caught them all — did not survive review: *"a program
can faithfully implement each defective instruction"*, and my own bootstrap-widening and E3 fixtures
are examples of fixtures that would have **enforced** a defect. So this plan does not merely move
prose into code. It builds the **five frozen artifacts** of design §12, in which the normative
decision rules stay in the design, the procedure lives in a versioned reference implementation, and
the expected answers come from a conformance suite whose cases are derived **independently** of that
implementation.

**The prohibition that replaces revision 2's slogan.** Revision 2 said "any number this plan appears
to add is a defect", which is untenable — fixture values and implementation references are legitimate
additions. The rule is: **this plan may not change an estimand, an allocation, an acceptance
threshold, an uncertainty convention, or the adaptation and selection policy.** Those require a
design amendment with a §13 row.

---

## 0. What to do next, ordered by product risk retired

**Added 2026-11-09, revision 11, after Codex pass 25** (`docs/research/32-`). Pass 25 reviewed the
whole effort for fitness against the intended goal and judged it *disproportionate and elaborating
the wrong axis*: eleven adversarial passes and roughly 11,000 lines of apparatus had gone into the
instrument while the grid and encoding decisions S3 exists to make were unstarted, and the estimand
carrying nearly all the rigour (E1) compares our pipeline to **our own engine**. It also found that
**E1b measures the wrong conditional** and that a closed grocery passes E1 and E2.

Its instruction was to order the work by **product risk retired, not by defect severity**. This
section is that order, and it supersedes "T0 is the next task" as the entry point — T0 stays, at
position 3. Every item is time boxed; an expired box is **reported, not silently extended**.

### Running first, and only the owner can do it: audit real recommendations against walked journeys

Pass 25 ranks this first by risk retired. It is the only item that tests whether the product tells
the truth, rather than whether it agrees with itself. It runs in parallel with everything below.

**A destination that is closed, fenced off or unusable on arrival is a failed recommendation, not a
discarded row.** E1 and E2 cannot see that failure at all: both sides share the destination list.

> **The audit ran, on one journey, and it was worth more than the eleven adversarial passes
> before it.** The owner walked `band15min_pass-03` and found **~25 minutes against a published
> 13.5**. Cause established end to end: the 305 m approach is OSM way 1254722641, tagged
> `access=private`; `classify_access` labels it restricted correctly; `add_travel_times` does apply
> `cost = travel_time + 120 s`; and 360 s of penalty over three restricted hops cannot beat a 968 s
> detour, so the private track wins on cost and the household is shown its real time. **A
> calibration finding, not a missing mechanism** — E1 and E2 cannot see it, because both sides read
> the same graph.
>
> **Owner decision 2026-11-10: the penalty stays at 120 s.** Raising it to 600 s would fix that cell
> at a cost of 1.10% of 15-minute PASS buildings, and that trade was priced and declined, because
> one walked journey does not identify the right number and the penalty is a behavioural exchange
> rate this project has not measured. The gap is **carried and owed disclosure**: the statistic to
> accumulate is the signed error on journeys whose route uses a restricted edge, which
> `explain_journey.py` can now identify per journey but nothing aggregates, and step 8 owes
> households a flag on estimates that depend on one. Both are commitments, not controls. Done instead: `surface` and `vehicle` added to
> the extract, the latter a defect — `classify_access` has been reading `vehicle` for drive and bike
> all along and it was never extracted, so 332 directed edges' access class was decided without it
> (walk is unaffected; drive changes 24 usable edges, 12 each way). See
> `docs/engineering-notes/project-phase1-s3-soft-way-dependence.md` and
> `...-s3-extract-tag-gap.md`.

### Step 0 — the audit harness (half a day, mine) — **DONE** `0a4a24b`..`c081920`

Delivered: `GridSpec.cell_for_xy` / `cell_for_lonlat`, `v2/scripts/audit_recommendations.py`, the owner's
instructions in `docs/experiments/audit/README.md`, and two sheets — a metro-wide draw and the
local **Chapel Hill** sheet that is the one to walk (16 journeys, 3.01 h one-way, longest 22 min).
Codex passes 26-29 found 14 defects across it, several in the repairs for earlier ones; see
`docs/engineering-notes/project-phase1-s3-step0-audit-harness.md`.

What the owner needs in order to walk anything is a list of journeys worth walking and a sheet to
record them on. Three pieces, and the reconnaissance for all three is done:

- **`v2/locfinder/grid.py`: add `cell_for_xy` / `cell_for_lonlat`.** There is **no coordinate-to-cell
  helper anywhere in `locfinder/`** — `GridSpec` goes the other way only
  (`cell_centers_xy`, `cell_centers_lonlat`). Half-open bounds; a coordinate outside the footprint
  returns `None` rather than clamping to an edge cell, because clamping would manufacture a verdict
  for a place the layer does not cover. Tests in `v2/tests/test_grid.py`: the four corners, both
  boundary directions, outside-footprint, and a round trip against `cell_centers_lonlat`.
- **`v2/scripts/audit_recommendations.py`: select journeys and write the sheet.**
- **The layer loads without the graph.** `METRO.grid()` returns the `GridSpec` with no graph load,
  and `data/layers/own_triangle_grocery_walk.npy` (514 x 643 float32, min 1.1046500205993652, max
  `inf`) plus `..._reason.npy` (int8) are on disk. `status.Surface` also needs `min_possible_s`,
  which is **not** stored — but the real reason array contains **only 0, 1, 2**
  (`OK`, `OFF_NETWORK`, `BEYOND_HORIZON`; no `NO_PATH`, as S0 found), and `evaluate` reads
  `horizon_s` directly for `BEYOND_HORIZON` and fails `NO_PATH` unconditionally. So a **sound**
  bound is reconstructible: the seconds where `OK`, `0` where `OFF_NETWORK`.

  > **Corrected by Codex pass 26, 2026-11-09.** Two things here were wrong. The `NO_PATH`
  > assertion is a **fail-fast, not a correctness barrier**: `Surface.validate` rejects a
  > `NO_PATH` cell whose bound is not `+inf` and `evaluate` fails `NO_PATH` unconditionally, so
  > nothing would have been *silently* read as `UNKNOWN`. And the `0` bound for `OFF_NETWORK` is
  > **sound but lossy, not exact** — a cell is `OFF_NETWORK` because `access_m > max_access_m`,
  > so 200 m is the *floor* of those distances and the real bound has no upper limit. It can
  > therefore report `UNKNOWN` where the pipeline proves `FAIL`, which loses information but can
  > never manufacture an exclusion. Exactness holds only for cells **adjacent to an `OK` cell**,
  > whose access is bounded by `max_access_m + cell_m * sqrt(2)` = 341.4 m = 243.9 s; only those
  > are emitted, and the adjacency is asserted per row. See
  > `docs/engineering-notes/project-phase1-s3-step0-audit-harness.md`.

  The payoff is that the harness runs in about a second instead of loading the 670 MB
  `roads.graphml`, so the owner's loop is fast.

**Which journeys it selects.** Cells within **+/- 90 s of the 10- and 15-minute thresholds**,
split by the side of each threshold so both halves of the decision are tested; `OFF_NETWORK`
cells **adjacent to a PASS**; and deep PASS and deep FAIL controls defined by a **5-minute
margin**, so a systematic offset is visible rather than inferred.

> **Corrected by pass 26.** "Adjacent to `OK` cells" as written here was implemented literally
> and is not the same question: it selected cells whose nearest answering neighbour was an hour
> from a grocery. It must be adjacent to a **PASS** — 1,081 cells, 77 with a building, against
> 24,468 and 633. And "deep-exterior FAIL" by absolute time asked the owner for a 108-minute
> walk to confirm that somewhere an hour and three quarters from a grocery is more than fifteen
> minutes from one; the whole first sheet came to 6.22 hours of one-way walking. **The predicted
> seconds are the walking time** — time box every sheet by it.

**What each row records.** The query coordinate; its cell; the **centroid-to-door offset in metres**
— up to about 70 m on a 100 m cell, which is error the audit must *record*, because the product
answers for a cell and the owner walks from a door; the float seconds; the reason name; PASS / FAIL /
UNKNOWN at both thresholds; the **encoded whole minute**; and blank columns for walked time,
destination actually used, date, and outcome.

### Steps 1 to 8

| # | work | box | risk retired |
|---|---|---|---|
| 1 | **DONE** `ed8bb6b`, except §12 item 1, which was never in its scope — see the note below. **The cheap correctness debts.** Non-finite query coordinates rejected at every public entry — today a NaN origin manufactures an authoritative `NO_PATH`; the admissible numerical domain declared; the final cost discriminator lifted into normative §2.4; §2.4's uniqueness promise weakened, with reconstruction split out to T10 | 1/2 day | silent invalid-input absences, and four gaps §12's amendment now bounds |
| 2 | **ADOPTED 2026-11-10** — design revision 12, §3's E1c subsection and §13's row: add it, report it with no bar, Clopper-Pearson declared approximate. **The estimand that is missing.** Add `Pr(comparator FAIL \| product PASS)` with its own denominator and interval, keeping E1b. State the destination-validity blind spot explicitly | 1/2 day | the quantity a user is actually harmed by |
| 3 | **STAGES 1-2 DONE 2026-11-10, corrected after Codex pass 36 (3 High).** **T0**, the prevalence-and-impact pilot (§2 below). Budget pre-registered in history before the run (`14f9219`); results in `docs/experiments/t0-attachment-pilot.md`, rendered from the artifact beside it. **Censused** every structure centroid and every cell centre rather than sampling, because benchmarking said 0.2 ms/point — note a centre census is **not** a census of frame C's area. Eligibility is invariant on every point measured. **Stage 3 (verdict impact) needs the comparator and is explicitly unknown** — it is step 4, gated on §12 item 1 — and it cannot be restricted to the origins whose own attachments differ, because a destination's attachment change can affect any origin. The choice is **open on impact** by the pre-registered rule | 1 day | settles A/B/C/D by measurement instead of argument — *partly*: prevalence and eligibility settled, verdict impact not |
| 4 | **T3 as a versioned development comparator**, under §12's rewritten terms: pinned runtime, no cross-implementation claim. **IN PROGRESS: 4a.1 done 2026-11-12** — `measure/exact.py`, 38 fixtures written before the module, 21 mutations all caught (`d1276c2`), and **design revision 13** closing §12 amendment item 1 as §2.4 item 7 while opening items **5 and 6** rather than closing over them, so **T3's gate moves to those two**. Remaining: the T0 re-run as a labelled refactor-then-adopt, then 4a.2, 4b.0, 4b, 4c. **Planned 2026-11-11 in `docs/plans/2026-11-11-step4-comparator-plan.md`, now at revision 2 after Codex pass 37 (4 High)** — revision 1's central claim did not survive. Five phases: **4a.1** close §12 item 1 (exact rational projection and clamp, correctly-rounded lengths, and the six formulas *written*, with W1–W5 as fixtures); **4a.2** a **certified** cost comparison as a diagnostic, because exact projection plus exactly-rounded arclength does **not** give the real argmin and no binary64 convention can — pass 37 built a 994.11 s FAIL against 1 s PASS witness inside the declared domain; **4b.0** a search-semantics spike, because §2.4's whole-journey tie rule is **not implementable by a scalar-label search**; **4b** T3 itself as a development artifact; **4c** T0 stage 3, which measures cross-convention disagreement on **one fixed graph** and not routed representation sensitivity. T0 turned the candidate universe from a blocker into a design requirement — the convention must be a *parameter* | 3 + 1 + 3 + 1 days | the comparator finally exists, and T0 stage 3 becomes reachable |
| 5 | **DONE 2026-11-13: KEEP 100 m.** **S3.1 — the matched 100 m / 200 m grid comparison**, in `docs/experiments/s3-1-candidate-grids.md`, reviewed as Codex pass 43. It did **not** need T3: the comparison reads our own layers at a fixed set of coordinates. All 512,633 structure centroids evaluated three ways from one graph and one Dijkstra — at the structure's own coordinate, at its 100 m cell centre, at its 200 m cell centre — because the two grids are **not nested** and sampling each at its own centres would confound resolution with alignment. The 200 m candidate is about **1.7× worse at every threshold** (4.38% against 2.52% of structures at *T* = 15) and worse in both directions, for a saving of three quarters of the source cells and **no transfer saving at all**, since both export to the same raster | 1/2 day after T3 | the grid decision S3 exists to make |
| 6 | **FORMAT AND DECODER DONE 2026-11-13; the page is still a spike.** **S3.5 — the browser path end to end**: writer, export, decode, lookup, card combination. In `docs/experiments/s3-5-browser-path.md`, reviewed as Codex passes 43, 44 and 46. §0's description of the defect was half right and the whole of it is worse: the **mask** did collapse UNKNOWN into EXCLUDED, the **rendering** did the opposite, and the loop `break`d on the first missing value so a known failure in a later layer was never seen. **18,648 cells** the pipeline can prove are over the threshold arrived as unknown. Fixed by `published-v2`, two uint8 planes carrying minutes and a status code, whose decoder reproduces `status.evaluate` **cell for cell** on all 330,502 cells at ten thresholds, and whose JavaScript reproduces the Python across 37 conformance cases with **13 of 13 mutations caught**. Costs **18.2%** more bytes. Two exporter defects §0 lists are **retired rather than fixed** — a minute GeoTIFF cannot carry a status plane, so `export_published_layers.py` is the product path and the old exporter keeps its G1 job. **Still open:** phone decode latency needs a device, the recomputation UI is absent, there is no persistent selection, and `v2/spikes/g3-render` is **a spike, not a product**. The card was **built on 2026-11-14** and this line called it unbuilt for a day. The browser spatial result is now measured analytically rather than not at all: the drawn raster sits up to 0.37 of a row (36 m) north of the published one, and 6,274 structures at twenty minutes stand where the painted colour contradicts their own card ([s3-10](../experiments/s3-10-drawn-pixel.json); 5,801 until 2026-12-01, when the measurement was retargeted from `own_triangle_grocery_walk` onto the layer the page actually opens with). **A browser has now drawn the page**, headlessly over the DevTools Protocol, twelve probes and zero disagreements ([s3-14](../experiments/s3-14-placement-rerun-headless.json)) | 1-2 days + a phone | errors in the answer actually shown, which Python-side fidelity cannot detect |

> **Two of step 6's questions were answered early, by reading the code rather than waiting for the
> stage.** The "whole-minute edges" item turned out to be a live defect, not a risk: the render
> worker thresholds the minute byte directly (`spikes/g3-render/worker.js:139`), and under
> round-to-nearest 8.15% of the cells it showed as passing a 10-minute threshold did not pass.
> `encode_minutes` now rounds up, which makes the encoded verdict identical to `evaluate`'s over
> every threshold the UI can produce, and an `encoding` version is stamped into every raster and the
> browser manifest — see `docs/engineering-notes/project-phase1-s3-encoding-threshold-crossing.md`.
>
> The "UNKNOWN against FAIL" item is **also already failing** and is not fixed: the same loop does
> `if (v === nodata) inside = 0`, and `NODATA` is one code for `OFF_NETWORK` and `BEYOND_HORIZON`
> alike, so the export collapses UNKNOWN into EXCLUDED and the three-outcome algebra S0 built the
> `Reason` enum for does not reach the browser. That is the larger of the two and it still belongs
> to step 6.
| 7 | **DESTINATION SCREENING PASS DONE 2026-11-13, validation outstanding**; geocoding half not started. **Grocery and geocoding truth audit** — destination validity, resolution, coverage. Results in `docs/experiments/s3-7-destination-truth.md`, owner sheet in `docs/experiments/audit/s3-7-destinations-to-check.csv`, reviewed as Codex pass 45 (3 High). **One defect and one decision, both needing someone who can look**: `operating_status` and `confidence` are unread anywhere, and **9 records carry a closure flag** (8 BrightQuery, 1 Overture-signals) whose removal deletes 7 destination nodes and costs 1,473 structures their inclusion at *T* = 10 — but **4 of the 9 sit within 150 m of an open destination we already publish**, so these are flagged records rather than verified closures and must not be filtered on this evidence; and the grocery wedge admits **Walmart Neighborhood Markets while rejecting 4 `superstore` rows of the same chain**, with Target, Costco, Sam's Club and BJ's absent entirely | 1-2 days + owner checking | shared-source and wrong-place failures invisible to engine agreement |

> **OUTCOME, 2026-11-13: step 7's destination screening pass ran, and Codex pass 45
> refuted several of its interpretations. Rewritten; the surviving claims are narrower.** `v2/scripts/audit_destination_truth.py`,
> `docs/experiments/s3-7-destination-truth.md` and `.json`.
>
> **A defect that needs an amendment, not a patch.** Overture publishes `operating_status` and
> nothing in this pipeline reads it, so **9 of the 550 grocery destinations are marked
> `permanently_closed`** — one of them a Kroger at confidence 0.92, one of them "Roofing Inc.",
> which is a category error too. Over all 512,633 structures, **1,473 are included at *T* = 10 and
> 1,979 at *T* = 15 only because of a closed grocery**. Nobody chose to route households to shut
> shops, but filtering them changes which destinations are eligible, so this section's own
> prohibition makes it a **design amendment with a §13 row**, drafted and not adopted — step 2's
> precedent.
>
> **A decision that is the owner's, with its price measured.** The grocery wedge requires taxonomy
> hierarchy `grocery_store`, and so contains **no Walmart Supercenter, no Target, no Costco, no
> Sam's Club and no BJ's** — Overture has all of them, as `superstore`, `department_store`,
> `wholesale_grocer` and `warehouse_club_store`. Worse than conservative: **nine chains are split
> across the wedge** (Harris Teeter, Publix, Kroger, Aldi, Lidl, Trader Joe's, Whole Foods, Weaver
> Street, Compare Foods), because Overture tags some branches `grocery_store` and others
> `discount_store` or `specialty_foods_store`. Two households the same distance from the same chain
> get different answers. A brand-based definition adds 49 store rows and would gain **4,318
> structures at *T* = 10 and 7,128 at *T* = 15**. Not adopted: `discount_store` holds 195 places
> inside the footprint, almost all dollar stores, so admitting a taxonomy wholesale is a different
> error — and "what is a grocery" changes every published number.
>
> **Coverage against OSM, which needed no scraping**: 455 Overture grocery places against 233 OSM
> `shop=supermarket`/`greengrocer` inside the footprint, half of them within 17 m of each other.
> **28 OSM shops sit more than 300 m from any Overture grocery**, worth 4,551 structures at
> *T* = 10 if real — but OSM's own tagging includes "Tar Heels Termite Removal" at
> `opening_hours=24/7`, and the top of the list (Weaver Street, Publix, Walmart, Aldi) is **the
> same category-definition problem wearing a different hat**, so the two impact figures overlap
> rather than adding. Written as a 28-row sheet for the owner to strike or confirm.
>
> **Resolution is not the problem**: 549 of 550 places snap inside the 300 m cap, 510 distinct
> nodes, 75 places sharing a node with another and a largest share of 3.
>
>
> **Corrected after pass 45, which reproduced every number and broke several readings of them.**
> "Nine closed grocery destinations" is withdrawn: those are nine **flagged records**, 8 from
> BrightQuery and one from Overture-signals, and **four of the nine sit within 150 m of an open
> destination we already publish** — the Kroger site is an operating Harris Teeter already in the
> list, on the same destination node. Removing all nine deletes **7 nodes**, not nine. They must
> **not** be filtered on this evidence; an amendment needs corroboration per record or a measured
> error rate, and it has to say what it does with the **106 records carrying no status at all**,
> whose exclusion would cost 11,962 structures at *T* = 10 rather than 1,473.
>
> "Nine chains split across the wedge" is withdrawn as a branch-level claim: Harris Teeter's only
> excluded row was a **fuel centre**, Lidl's excluded store shares an address with an included
> Lidl-branded record, and the matcher counted **Mariachi Garib-ALDI- NC** as an Aldi branch and
> **TARGET PharmaSolutions** as a Target. What survives is sharper and smaller — **Walmart
> Neighborhood Markets are destinations while 4 `superstore` rows of the same chain are not**.
>
> And the impact function asserted a monotonicity that is **false for this project's own central
> reason**: the search minimises cost and reports time, so adding a destination can lengthen the
> reported journey. 69 structures **lose** inclusion from the brand addition at *T* = 10. Every
> figure now carries both directions, and both evaluation units — the structure's coordinate and
> the cell centre the product actually publishes for it.
>
> "Resolution is not the problem" is withdrawn too: 75 places sharing a node have equal times
> **because the representation makes them equal**, and a Publix whose Overture and OSM records sit
> 354 m apart is an unresolved coordinate question. The 28-row OSM sheet is a count of spatially
> unmatched records under a heuristic that **masks** at least four real identity disagreements, and
> `fetch_places.py` never acquires `shop=grocery`, so that stratum was never downloaded.
>
> **Still owed on step 7:** the **geocoding** half — whether a household's address resolves to the
> right cell — is not started. And nothing here measures whether an *open* store is usable on
> arrival; that remains the walked audit, the only check that consults the world.
| 8 | **REPORT AND FLAG DONE 2026-11-13; the release is the owner's.** **The one-page decision report** (`docs/s3-decision-report.md`), then a bounded household release. The **restricted-route flag is computed** — `arrival_with_route_flag` and `cell_route_flag`, 13 fixtures — and about **one in eleven of the structures** the product includes is exposed: measured at each structure's **published cell**, the route depends on a restricted way for 7,271 of 80,067 at *T* = 10 (9.1%) and 15,294 of 163,875 at *T* = 15. The flag **is published in the layer bundle** as of 2026-11-13 (`published-v3`, an optional third plane), the selected destination followed on 2026-11-14 (`published-v4`) and the card that shows both was built the same day. **The disclosures were drawn in a browser on 2026-11-15** — one card carried all three, and the screenshot is committed (`docs/experiments/s3-11-browser-placement.json`). They have now been seen once, by the model that built them, and by no household | 1/2 day + sessions | misunderstanding and overgeneralisation, and a known optimistic bias the model cannot self-detect |

> **OUTCOME, 2026-11-13: the report exists and the disclosure is computed. The release decision is
> the owner's and this does not pre-empt it.** `docs/s3-decision-report.md`,
> `v2/scripts/flag_restricted_routes.py`, `docs/experiments/s3-8-restricted-routes.json`.
>
> **The commitment discharged.** The owner's 2026-11-10 decision kept the restricted-walk penalty
> at 120 s on the condition that the gap is **disclosed rather than priced away**, and
> `project-phase1-s3-soft-way-dependence` recorded the disclosure as *specified and manual* — one
> journey at a time, "no per-cell flag recorded in the layer bundle, no aggregation defined, and
> nothing computes the statistic". The aggregation now exists.
>
> **Why an edge count was never the disclosure.** 123,756 of 1,436,992 walk edges are restricted,
> so "the graph contains restricted ways" is true everywhere and tells a household nothing. The
> flag propagates along the **cost-optimal path**, on the same predecessor forest that carries the
> reported time, and resolves per point through the same branch choice the seconds came from. Both
> flaggable parts of a journey count: the matched edge the household walks along, and the network
> path beyond it — the audited walk's own private approach was the first leg, so a flag that looked
> only past the node would have missed the case it exists for.
>
> | | included | of those, on a restricted route |
> |---|---|---|
> | *T* = 10 min | 78,627 structures | **8,033 (10.2%)** |
> | *T* = 15 min | 162,699 | 16,871 (10.4%) |
> | *T* = 25 min | 298,236 | 33,413 (11.2%) |
> | *T* = 45 min | 424,650 | 50,197 (11.8%) |
>
> 74,901 of 539,814 reachable nodes (13.9%) have a restricted cost-optimal route.
>
> **What this does not compute, and says so.** The statistic the owner's decision owes is the
> **signed error on restricted-route journeys**. That needs walked journeys: this supplies the
> denominator — which answers are in the class — and leaves the numerator empty. One walked journey
> found ≈25 minutes against a published 13.5, so the known direction is **optimistic**, and one
> journey is existence evidence rather than a rate.
>
>
> **Corrected after Codex pass 46, which said the decision report should not be handed to the owner
> as written. It was right, and the most serious finding was not a number.**
>
>
> **Corrected again after Codex pass 47, which reversed the direction of the previous correction.**
> Pass 46 said my "UNVERIFIED" bypassed the predeclared scorer and understated the evidence. Pass
> 47 says the resulting **`FAILED` overstates it: the scorer cannot be applied to this observation
> at all.** The audit record does not document what E3 compares — no start door, no confirmed
> destination, the private-approach question **unresolved**, and a duration recorded as "closer to
> 25 mins" rather than timed. The audit README says so itself, and the diagnosis note calls the two
> journeys "potentially different journeys".
>
> My own admissibility argument was refuted too: I reasoned that the owner must have walked the
> detour *because* the track is private, which establishes what the **model** routes through and
> nothing about what the owner walked.
>
> The sensitivity paragraph was wrong twice over: `E3`'s `reported_s` is **what the product said**,
> the encoded **840 s**, not the raw 810.8185424804688 — and against 840 s the binding boundary is
> **17.5 minutes**, not 16.9, with 17 minutes returning `UNVERIFIED`. 16.9 was also only the median
> limb's boundary, never both.
>
> **So the status is a third thing: "no admissible observation".** The report now says what would
> make this one scorable — a repeat walk from a recorded door inside the cell, to the selected
> destination, timed, with the approach noted. One walk.
>
> Two further claims withdrawn. "More walks can move the FAILED verdict" is **false**: a thousand
> accurate journeys leave an offending one in the set, so what changes a verdict is resolving that
> observation or changing the model. And "engine disagreement: not measured" omitted real evidence
> — **G1 measured 600 stratified walk cells on the old 401 × 550 slice**, 599 finite, signed median
> **+12.05 s**, median absolute **30.75 s**, p90 absolute **173.45 s**, which the report now cites
> with its qualifications rather than ignoring.
> **The report said real-world accuracy was "UNVERIFIED, the owner's call". This project's own
> predeclared scorer says FAILED.** `locfinder/measure/e3.py` on the one walked journey —
> 1,500 s observed against 810.8186 s reported — trips both limbs: 1.85× and 11.5 minutes over,
> past both the 1.5× and 5-minute bounds, and a median signed difference of 11.49 minutes against a
> 3.38-minute limit. One observation cannot establish a rate, but the scorer was built so that one
> *can* establish failure, which is exactly §S3.4's honesty mechanism. The first draft bypassed the
> instrument the project built for this decision, in the direction that understates a failure. The
> report now leads with the scorer's own words. "Engine disagreement is reported" is corrected to
> **not measured**, since no magnitude is given and the comparator does not exist.
>
> **The disclosure figure measured the wrong unit, for the third pass running.** Passes 44, 45 and
> 46 each found a claim resting on the structure's own coordinate where the **published cell** was
> meant: 8,033 of 78,627 (10.2%) becomes **7,271 of 80,067 (9.1%)**, and 23,330 structures carry a
> different flag between the two. The script now always computes both and labels the published one
> as the only unit a disclosure figure may use. Even that is the *source* grid's: the WGS84
> re-tiling and MapLibre's Mercator placement each move the lookup again, and **no flag plane
> ships**, so every count is a candidate disclosure.
>
> *Superseded 2026-11-13 by `5e5118f`:* the plane ships. The shipped figure is **8.95% at
> *T* = 10* against the source grid's 9.09%, and 1,316 structures the shipped raster includes
> were flagged at source and ship unflagged. See
> [s3-8-shipped](../experiments/s3-8-shipped-disclosure.json).
>
> **A real defect in the flag**: a point sitting *on* a node was flagged for the edge leading to
> it, which it never walks. `_snap_network` already permits zero on-edge travel at an endpoint and
> the flag ignored that convention. Fixed and pinned.
>
> **Three claims withdrawn from the report**: "nearest qualifying grocery" (the rule selects on
> cost — with costs (700, 650) and times (500, 650) it reports 650 s while a 500 s walk exists);
> "about one household in ten" (frame B is a frame of **structures**); and the attachment row,
> which still credited **convention B, which is not implemented** — the artifact holds A, C and D,
> over **843,685** census points rather than 844,685, a total that included two 500-point samples.
>
> **And the release prerequisites are longer than "publish the flag".** None of the three
> disclosures a household is owed can be delivered *(the flag was persisted on 2026-11-13;
> the rest of this stands)*: the flag is not persisted, the selected
> destination is not persisted and a node does not identify a shop (550 places on 510 nodes, 75
> sharing one), and the per-criterion card is unbuilt. Phone latency is unmeasured, the
> recomputation UI is absent, and the browser implementation is `v2/spikes/g3-render` — **a spike,
> not a product**. The report now carries that list. *(All three disclosures were implemented by
> 2026-11-14 and none has been rendered in a browser; this paragraph is pass 48's finding as it
> stood and is left as written.)*
>
> **What survived**: the refactored arrival sweep matched the old implementation exactly on 1,000
> seeded random multigraphs including ties, parallel edges, unreachable nodes and cutoffs; the flag
> rides the same predecessor forest as the reported time, with ties moving them together; and all
> four published rows reproduced — the failure was their attribution, not their arithmetic.
>
> **Still owed on step 8, as of 2026-11-13:** the flag **is** published in the layer bundle —
> `published-v3`, an optional third plane, `5e5118f`. The design question the earlier wording
> flagged was settled in favour of the plane, and pass 48 established that it was settled on
> the wrong grounds: a versioned bit field would have been contract-legal and **4,555 bytes
> cheaper**, so the plane is a choice about *optionality*, not a necessity. What is still owed
> is **showing** a flagged answer — the per-criterion card is unbuilt, so the decoder counts
> the disclosure and no interface displays it — and the selected destination. The household
> sessions are the owner's. *(Both landed on 2026-11-14: `published-v4` carries the destination
> and the card renders the flag. What is owed now is a browser that draws it.)*

**Step 2 changed what gets reported**, so it was an owner decision: it was drafted as an additive
§13 amendment and flagged rather than adopted silently, and **the owner adopted it on 2026-11-10**.

> **Adopted 2026-11-10, after a review that ran before any code existed.** Design revision 12 adds
> **E1c**, `Pr(comparator = FAIL | product = PASS)`, as a reported measure with **no threshold and no
> acceptance role**, and the interval is **Clopper-Pearson declared approximate**. E1c's denominator
> is the *claimed* subset — about **37 observations** on frame C at *T* = 10, not the 417 the
> design's old example implied — so a 1.0% bar is impractical at this exposure.
>
> **If a bar is ever wanted, the cost is ~299-628 claim observations, not 8.9× the survey.** The
> 8.2×/8.908× figures are the cost of reaching the denominator by enlarging the **full-frame** draw.
> A conditional sample drawn from the PASS domain — the pattern §4's four diagnostics already use,
> 150-200 observations each — reaches it directly: 299 claims tolerate zero errors, 473 one, 628 two.
> Codex pass 32 confirmed such a sample introduces no selection mismatch for E1c, provided it is
> kept out of the full-frame estimates and frame C's two-stage design is preserved.
>
> **Codex pass 31 reviewed the draft before any code was written, and that ordering paid for
> itself.** Its verdict: the estimand is legitimate, **the interval specification must not be
> adopted**. The prescribed frame C bootstrap returns `(0.0, 0.0)` at zero errors — certainty — and
> would do so for 69.2% of samples against a constructed true rate of 1.00227%. It is withdrawn, and
> **the interval method is now an open question with two named candidate routes**, which is part of
> what the owner is being asked. Five further claims were narrowed, including that a 1.0% gate is
> unreachable at "all four" denominators (there are eight published combinations, and at *T* = 45 on
> frame B it is reachable) and that the inclusion/exclusion asymmetry holds generally (it reverses at
> *T* = 45 on frame B, inside this layer).
>
> **Phases C-E — `stats.py`, its tests, and wiring into T6 and T11 — remain not begun**, and now for
> a sharper reason than caution: there is no interval method to implement until one is chosen. Had
> the review come after the code, the degenerate bootstrap would already be in the report.

> **Step 1 closed three of §12's four items, not four.** Its row lists non-finite query coordinates,
> the numerical domain, the cost discriminator and the uniqueness promise — §12 items 2, 3 and 4,
> plus the query-coordinate half of 3. **§12 item 1, the geometry arithmetic, was never in it**, and
> this row's silence about it is why revision 11 read as though step 1 finished the amendment. It is
> still open, Codex pass 30 found two further witnesses inside the declared numerical domain, and
> **T3 remains gated on it**. It needs exact binary-rational arithmetic in the projection — a
> revision-12 design change, not a cheap debt.

### Cut, on pass 25's recommendation

Further general-purpose mutation or invariant expansion; portable bitwise comparator equivalence;
unique reconstruction beyond what an output actually consumes; certifying every future mode before
this narrow release. Existing tests and the historical mutants stay — including
`revision9-per-record-exact-minimum`, because a withdrawn estimand needs a guard as much as a fixed
defect does. **The rule going forward: no more apparatus without a named product risk.**

---

## 1. Scope

**In:** walk / grocery / Triangle, the 100 m grid, *T* ∈ {10, 15, 25, 45}, frames B and C, E0, E1,
E2, the four diagnostics, the conformance suite, the wire-format migration, and the encoding freeze.

**Out:**

- **drive, bike, transit.** No Triangle-scale layer exists: the walk surface, its reason raster,
  buildings-per-cell and one-way mask are all (514, 643), while every drive, bike and Valhalla layer
  in `v2/data/layers/` is (401, 550) — the earlier slice. The §8 verdict is reported **for walk /
  grocery / Triangle only and named as such**, and the gate re-runs per mode as layers land in S6.
- **walking the E3 journeys** — the owner's. T9 builds ingestion and scoring so the verdict is
  mechanical rather than a hand calculation.
- **setting the coverage requirement** — the owner's. T4 computes and reports E0; design §8 blocks
  only the coverage claim, so nothing here waits on it.
- **any claim about households.** Frame B is a frame of structures.

---

## 2. Tasks

### T0 — the attachment prevalence-and-impact pilot

**Depends on:** **stages 1 and 2, nothing that is not already built and on disk.** Confirmed by
running them on 2026-11-10: the enumeration is `STRtree.query_nearest` for the global minimum plus
`STRtree.query` over a band-radius buffer for the window, which is complete because a segment's
distance is never less than its parent record's. (The pre-run note named
`query_nearest(max_distance=..., all_matches=True)` for the window; that returns the nearest
neighbours within a limit, not every record within it, so the buffer query is what the window
actually needs.) **Stage 3 needs a routing comparator**, which is step 4 and is
itself gated on §12 item 1, so stage 3 is the part that can expire. Earlier revisions said "depends
on nothing" flat and that was wrong about a third of the task. **This is the next task**, ahead of
T3 and ahead of choosing a candidate convention; if the comparator is not ready when stages 1 and 2
land, publish the attachment result and leave verdict impact explicitly unknown, as the time box
below already requires. Codex pass 26 designed it after five rounds of choosing
attachment rules by argument produced revision 9; the owner's stated trust order is **experimental
results > research > priors**, and the rule has been chosen from priors throughout.

**What it answers.** How often does any of the attachment ambiguity we have been legislating actually
occur on the real Triangle graph, and when it occurs, does it change anything a user sees? That
decides between the four conventions — **A** per-segment plus band (the current provisional one),
**B** an exact rational predicate with degree-two normalisation, **C** revision 9 with record
dependence declared, **D** exact minima globally with no band.

**Time box: one developer day**, including a routing-cost estimate. If route comparison turns out
unaffordable, publish the attachment result and leave verdict impact **explicitly unknown** — do not
substitute candidate frequency for it.

**Stage 1 — attachment only.** Pin the prepared walk graph, geometry, coordinates, caps, runtime and
rule versions. Reuse a **recorded** random sample from each existing frame: 500 structure centroids
(frame B) and 500 independent within-cell points (frame C). Audit all **550** grocery coordinates
too, including eligibility changes — one destination's attachment change can affect many origins.
Benchmark the first batch before choosing a larger sample or a census. An indexed query must enumerate
every segment potentially inside the global-minimum-plus-band window; a nearest-record-only API is
insufficient. Keep occurrence deduplication and cap order identical across variants.

**Stage 2 — retain separate counts.** These are different events and must not be pooled: points with
multiple candidates; points with candidates on multiple distinct **records**; points with multiple
occurrences on **one** record; within-record band survivors that an exact filter would remove; and
candidate-set differences between A, revision 9 and D. On the local segment sets, exact rational
squared-distance checks distinguish genuine ties from merely close residuals — keep that diagnostic
separate from a full B implementation, and **do not label a floating-point near-tie window as
exact-tie detection**. Record denominators, residual gaps, statuses and timing. Add a small separate
set of lawful subdivision transformations: the untransformed graph cannot measure representation
sensitivity.

**Stage 3 — route only where candidates or eligibility differ.** Use a scalable development
comparator, not the exhaustive toy oracle. Cache shared routing work. If destination candidates
change, every sampled origin is potentially affected even when its own candidates agree. Compare
paired seconds, objective-specific selections, exact threshold verdicts **and actual whole-minute
encoded verdicts** at the release limits. Report absolute changes, tails, maximum and false-inclusion
direction separately — pass 24's exact ten-minute flip is **not** itself an encoded-minute flip.
Retain timeouts and unresolved comparisons rather than counting them as agreement. Keep targeted
transformation results separate from population estimates.

**What the numbers can and cannot support.** With **zero events in 1,000 random observations per
frame**, the conservative one-sided 95% upper bound is about **0.30%** — a small pilot can identify a
common problem, it cannot establish extreme rarity. Keep the two frames separate. Census the cheap
attachment stage if benchmarking supports it; a ground-area sample still does not count every affected
location within each cell. Also report impact **among displayed PASS results**, where a low
full-frame rate can conceal concentrated harm.

**Allocate the sensitivity budget before looking.** Take it from the existing product requirements —
median ≤10% and p90 ≤20% of the limit is an *aggregate real-world* target, not an allowance to spend
entirely on the attachment rule — and do not invent a new release tolerance from the data.

**Then choose:**

| pick | if |
|---|---|
| **A** (current) | its consequential differences fit the budget and no repeatable harmful pattern emerges |
| **B** | meaningful harm is attributable to exact-tie loss or lawful representation changes, representation independence is still required, **and** a bounded implementation meets the measured runtime budget |
| **C** | the within-record minimum shows a demonstrated benefit over A, exact ties need preserving, and record dependence is expressly acceptable |
| **D** | extra band attachments produce harmful competing routes and the owner deliberately accepts losing across-road alternatives |

"Thousands of candidates" alone selects none of these. Differences between conventions also do not
identify truth — inspect consequential cases against legal access and usable grocery journeys.

### T1 — `v2/locfinder/measure/stats.py`

**Depends on:** nothing. **Built** 2026-11-05, corrected 2026-11-06 after pass 19. 140 tests.

```python
def clopper_pearson_upper(failures: int, n: int, *, confidence: float = 0.95) -> float
def clopper_pearson_lower(failures: int, n: int, *, confidence: float = 0.95) -> float
def tolerated_failures(n: int, threshold: float, *, confidence: float = 0.95) -> int
def srs_variance(p: float, n: int, N: int) -> float                      # p(1-p)/n * (N-n)/(N-1)
def two_stage_variance(q: np.ndarray, n: int, N: int) -> float           # design §6
def percentile_bootstrap(values, *, replicates: int = 2000, seed: int,
                         statistic=np.median, confidence: float = 0.95
                         ) -> tuple[float, float] | None                # None => not estimable
```

Both directions of the exact bound are required — design §4's screening needs the lower one and
revision 2 specified only the upper. No DEFF, no `effective_n`, no block machinery.

**Tests.** Revision 2's fixtures were the design's zero-event table alone, and pass 15 produced
`k/n + (1 - k/n) * (1 - 0.05 ** (1/n))`, which satisfies every one of them plus the endpoints and
monotonicity while giving **0.9943% at *k* = 1, *n* = 400 against the correct 1.1804%** — enough to
flip an E1b verdict. So:

- **Non-zero fixtures, at least one from a genuinely independent route.** "A declared tolerance"
  placed no limit on the tolerance, and at an absolute tolerance of **0.002** an implementation
  correct everywhere *except* `n=400, k=1` — returning the old defective **0.009943** against the
  correct **0.011804** — passes every stated fixture, both tolerated-count assertions and every
  endpoint check **while flipping the 1% decision**. So:
  - fixtures are stored at full precision and compared at **1e-10 absolute**, not at a tolerance wide
    enough to hide a decision-flipping error — and passed as `rel=0, abs=1e-10`, because
    `pytest.approx(x, abs=...)` retains pytest's default *relative* tolerance and at an expected 0.8
    allows about 8e-7 (pass-19 F3);
  - **every exact fixture is parametrised over the confidence level**, at 0.90, 0.95 and 0.99. With
    the level fixed at the default, one global miscalibration — `c* = 0.95 + (c − 0.95)/2` — passed
    all 65 tests while delivering the 92.5% bound for a requested 90% and the 97% bound for a
    requested 99%, because the non-default tests checked only direction (pass-19 F3). The level is
    also checked to reach `acceptance` and `tolerated_failures`, and the percentile interval's
    **central two-sided** convention is pinned separately from the one-sided bounds;
  - at least one oracle is derived by **binomial-tail inversion** — solving `P(X ≤ k | p) = α` by
    bisection on the binomial CDF — rather than by calling the same `BetaInv` the implementation
    calls;
  - **non-zero lower-bound fixtures** are included, because a mistakenly **two-sided** lower bound
    passes the zero endpoint and confidence-direction checks: at `k=1, n=500` the correct one-sided
    value is **0.000102581** and the two-sided is **0.000050634**;
  - **complementary upper/lower identities** are asserted, e.g. `CP_lower(k, n, c)` against
    `1 − CP_upper(n − k, n, c)`.
- **Two closed forms at zero failures**, independent of the table: exact `1 − α^(1/n)`; and Wilson at
  zero events `z²/(n + z²)` — which is a check on *that* formula, **not** an expected value for the
  Clopper–Pearson function.
- `tolerated_failures(500, 0.01) == 1` and `(500, 0.02) == 4`, pinning design §8's stated
  consequence in code.
- Confidence-level variation at 90% and 99% moves both bounds in the right direction; the lower bound
  is 0.0 at *k* = 0 and the upper is exactly 1.0 at *k* = *n*.
- **The bootstrap is tested in two separable halves**, because a single test conflates percentile
  arithmetic with RNG reproduction:
  1. **percentile calculation on a fixed replicate vector** supplied directly, with no resampling —
    including the case that exposes the convention, 50 zeros and 1,950 ones, whose 0.025 quantile is
    **0.975** by linear interpolation against 0 or 1 under other conventions;
  2. **resampling reproducibility** from a recorded seed, generator and bit generator, with pairing
    preserved.
  **No width-monotonicity assertion** — it is false (`[-1,0,1]` → `[-1,1]`; the smaller `[0,0]` →
  `[0,0]`), and revision 2 required it. Ties are admissible and may give a degenerate interval; an
  empty or single-point domain returns **not estimable**.
- `srs_variance` and `two_stage_variance` against hand-computed values, including the case the wrong
  formula gets wrong: with every cell half erroneous the two-stage variance is `0.25/n` at `n = N`,
  **not zero**.

### T2 — `v2/locfinder/measure/frames.py`, plus frozen artifacts

**Depends on:** T1. **Built** 2026-11-05, corrected 2026-11-06 after pass 19. 30 tests. Development frames `51a59463` (B) and `7914e80a` (C).

Design §1. Two SRSs at ***n* = 500***, digests, never overwritten.

- **Frame B** from `overture_buildings_accepted.parquet`: 522,160 rows, **512,633** projected
  centroids inside the grid — verified, and independently reproduced at pass 17 against the saved
  buildings-per-cell raster.
- **Frame C**: SRS of cells, then one uniform point inside each, **the two offsets drawn
  independently**.

**Tests.** Revision 2's tests admitted centre-only placement; the replacement I wrote then admitted
worse — marginal means and spreads accept `(u, u)` for both offsets, which over 100,000 draws gives
correct marginals (means 49.9574 m, sd 28.8447 m) with **correlation 1**, every point on a diagonal.
So the test is **not** a distributional check on marginals:

- **A deterministic RNG mapping oracle on an enumerated toy grid**: for a fixed seed the exact
  expected (cell, offset) sequence is computed independently and compared element-wise. This is a
  **mapping regression test** — it catches centre-only placement, repeated offsets and row-direction
  errors — but it does **not** establish joint uniformity merely because a second implementation
  emits the same sequence. So it is paired with **independently specified RNG inputs whose two
  offsets are drawn from distinct draws**, asserting the implementation consumes them that way, which
  is what rules out the `(u, u)` diagonal.
- **Enumerated-frame inclusion**: on a toy frame small enough to enumerate, every unit is reachable
  and selection is uniform without replacement.
- Fixed seeds and **declared tolerances** throughout; no "many seeded draws" with an unstated
  parameter.
- **The population is constructed in a test, not supplied to one.** Pass-19 F4: every draw test
  handed in an already ordered synthetic population, so none called `structure_population` and
  deleting its stable sort passed all 17 tests. Real parquet populations now exercise projection
  before centroids, the half-open filter on all four sides, and the same sample from a file written
  in either order.
- **Both entry points enforce the population's order**, since the cached path took the caller's order
  as given and returned two different digests for two orderings of the same two units (F5). The
  frozen counts live on the builder as `expect_population_n`, not only in a build script.
- **The artifact's identity resists its own holder**: arrays are copied read-only and the digest is
  verified on construction and before writing, because `frozen=True` did not stop a 999 m in-place
  move under an unchanged digest (F7). `kind` and `crs` are in the identity, bytes are explicitly
  little-endian and ids length-delimited UTF-8 (F7, F10).
- Frame C points fall inside the cell their flat index names, tested at the **first and last row**,
  since the grid origin is `(x_min, y_max)` = (661900, 4003500) with `y_min` = 3952100 and rows
  running **downward**.
- Same seed reproduces bit-for-bit; the digest changes when any point changes.

### T3 — `v2/locfinder/measure/comparator.py` — the reference implementation

**Depends on:** T2, T4. **The task with the real risk in it, and the one pass 19 refused to
authorise.**

Implements design §2's decision rules. Built **fixture-first**, and the fixtures are T4's, derived
from the design and from the four reviews' counterexamples rather than from this code.

**Four refusals, each over rules that were revisions of the previous refusal's fix.** Pass 19 named
two preconditions: §2.2's candidate domain was a continuum rather than a set, and §2.6 let the
independent engine remove destinations from E1. Revision 6 settled both — and pass 20 found its
*replacements* opened four more: the candidate key merged distinct occurrences and distinct weight
alternatives (F2, F4), closed edges had no directed identity (F3), and cost summation order could
decide a verdict (F7). Revision 7 settled those; pass 21 refuted three of them in turn, and revision
8 settled those. Pass 22 then refused again.

Pass 20's standing instruction is unchanged in form: *"Do not start a purportedly frozen T3 yet.
Ordinary development and the unambiguous fixture subset can proceed."*

**What revision 9 must settle before a freeze**, with the counterexample for each in the build
record's "Not yet built":

0. **Deferred to measurement, not settled — the candidate universe.** Design revision 9 adopted an
   exact per-record minimum and **revision 10 reverted it within the hour**: the exact test compared
   *computed* residuals, which discards genuine geometric ties (996.764 s FAIL against 16.912 s PASS
   on two arms at exact squared distance 1), did not fix the subdivision case it was adopted for, and
   made the answer depend on record segmentation. §2.2 now **declares** per-segment minima plus the
   band as a convention, provisionally, with its sensitivities listed. **T0 below is what settles
   it.**
1. **The geometry arithmetic — the one still open, and what T3 is gated on.** Revision 8 froze
   `f × (cost_base + penalty)` as one term and left the *fraction* unfrozen. `sum` against left accumulation of one three-segment edge's lengths gives
   0.16666666666666669 against 0.16666666666666666 as the first-vertex fraction, which loses or wins
   a cost argmin and reports **1,000 s or 1 s**. Needs: segment-length summation, prefix arclength,
   the projection parameter, the traversal fraction, the same-edge interval formula, and the
   zero-total-length convention.
2. **What uniqueness §2.4 promises — SETTLED, revision 11.** Node simplicity makes the route set
   finite, not a reconstruction unique: three direct partial journeys over one zero-weight self-crossing edge tie
   on every declared field at lengths 50, 450 and 50 m, flipping T10's boundary-touch between **0%
   and 100%**. Either traversal intervals and a tie convention enter the key, or §2.4 states the
   weaker promise and T10 gets its own reconstruction spec.
3. **The admissible numerical domain — SETTLED, revision 11** (extended after pass 30). Finite fields are not a domain: a `(0,0)→(1e-200,0)` segment
   underflows to degenerate and reports 7.94e-201 s where 1,000 s is required; `1e308` base plus
   `1e308` penalty validates, totals to `inf`, reaches `0*inf` and raises from `min()`. Query
   coordinates are unvalidated.
4. **The final cost discriminator.** `toy.py` ranks by `(time, destination_id, route, cost)`;
   normative §2.4 stops at the route sequence, so a conforming reader may report a different selected
   cost. Implemented, not amended.

The pattern is worth naming, because it has now run four times: closing the blockers opens new ones,
and only an adversarial pass over the fix finds them. Pass 22 showed it running inside the
**instrument** too — the affine law written to replace a refuted proportionality was itself refuted —
and showed that a uniform bound on path enumeration passed all 423 tests of both layers. Pass 23
then found a defect in every one of the four replacements written for pass 22, and defeated the
instrument twice more.

T4's **17 cases** and the oracle in `toy.py` already cover eight of the nine rules below; the ninth,
the independent engine's connector charge, is deliberately absent from the corpus because it depends
on Valhalla's observed correlation position and belongs to T6. Coverage of the *rules* is not
coverage of their domains: five mutants escape the corpus and one escapes the invariant layer.

Required shape, from design §2.3: **objective-specific views, correctly paired, never hybrid** —
sharing immutable geometry and the spatial tree with per-objective weight views, or processing
objectives sequentially. The real index holds **713,452 geometries** whose numeric arrays alone are
**34.2 MB**, so two complete indices are not built; peak memory and build time are measured here.

What this task must get right, each with its conformance case in T4:

| design rule | the defect it closes |
|---|---|
| objective 1 from time-selected views; objective 2 from cost-selected views | a hybrid gives 10.5 or 6 where the answers are 1.5 and 15 |
| the normative **tie rule** (§2.4) | equal-cost coincident alternatives currently return 10 or 1 **on insertion order** |
| partial-edge time, cost and **penalty apportionment**; direction legality | a one-way `u→v` origin at 0.8 cannot reach 0.2 directly |
| same-edge traversal as a **candidate** competing with network routes | a direct 800 s traversal must lose to 100 + 1 + 100 = 201 s |
| destination **eligibility** at 300 m, the eligible set recorded by identity | 549 of 550 eligible under edge attachment |
| bound **metric, strictness, soundness** (§2.5) | a cost limit of 60 on an edge of time 1 / cost 121 must not fail *T* = 60 |
| `NO_PATH` only from an unbounded search | `status.py` requires keyword-only `search_bounded` |
| E2 pairs **cost-`argmin` then its time** on both engines | the wrong functional reports −9 s with identical engines |
| the independent engine's **connectors made explicit** | a ~19 m residual is currently uncharged |

### T4 — the conformance suite

**Depends on:** T1, the design. **Written before T3 is complete, and not derived from it.** **Built** 2026-11-06: `toy.py`, `conformance.py`, `conformance_cases.py`, **17 cases, 112 tests**, corpus digest `47f4beb6`. Five cases came from pass 20, which found both a strict-cap comparator and a connector-cost defect that passed the original twelve.

**Second layer, same date:** `invariants.py`, `mutants.py`, **459 invariant tests and 31 mutation-guard tests**. 31 scenarios tagged by structural shape, hop depth, destination cardinality and subdivision sensitivity, 14 mutants — the last being the candidate universe design revision 9 superseded, kept executable because a withdrawn estimand needs a guard too. Eight mutants escape the case corpus and one escapes the invariants, each caught by the other, and `EXPECTED_COVERAGE` pins the split so a drift in it is visible. Three mutants defeated both layers at once when they were written — a bounded path enumeration, a bounded destination list and a coordinate-dependent orientation — which is why `CHAIN_DEPTHS`, the five-spoke scenarios and the multi-offset orientation anchor exist, and why all three are anchored to numbers rather than compared across transforms.

Every cell of design §7's cross-tab, every rule of §2, with **independently derived** expected
answers. Contains every counterexample from passes 15, 16 and 17, plus objective-specific property
checks — which **supplement** exact answers and never replace them, since even monotonicity is
objective-specific: adding a *cheaper* destination correctly raises objective 2's reported time from
10 to 100 s.

The suite is a frozen artifact with a digest (design §12) — and **"derived independently of T3" is
an obligation that must be evidenced, not asserted.** "Written before T3 is complete" is not
evidence, and a digest proves immutability rather than correctness. So each case ships with its
**derivation, its provenance, and a review against the normative quantity in design §2**; where an
expected answer is computed, it is computed by a route that does not call T3.

### T5 — `v2/locfinder/measure/diagnostics.py`

**Depends on:** T2, T3.

Design §4. Four **conditional SRSs from frame B's 512,633-structure population**, A and B drawn **per
threshold** (150 each × 4), D1 and D2 at 200.

- **A excludes `UNKNOWN` verdicts, not `OFF_NETWORK` reasons.** `OFF_NETWORK` is a genuine FAIL
  where its bound exceeds *T* — **2,439 cells at *T* = 10, 298 at *T* = 15** — so those are eligible.
  Revision 2's test asserted the opposite and contradicted the layer contract.
- The **14 `BEYOND_HORIZON` cells 4-adjacent to a passing cell at *T* = 10** are reproduced as a
  cross-check.
- **D1 and D2 audit abstention**: the comparator at an abstaining point either confirms the
  abstention or returns a definitive verdict the product declined to give. The latter is
  **unwarranted abstention**, reported with its own conditional rate and interval.
- The comparison against the population is **descriptive screening**, labelled as such, with
  **zero-reference behaviour defined** and the word "distinguishable" unused.
- Every membership survives routing deduplication.

### T6 — the run manifest and persistence

**Depends on:** T2, T3, T5.

Design §12's final bullet. Revision 2's `PointResult` could not do this: one unkeyed
`product_outcome` cannot represent four thresholds, and `OFF_NETWORK` at 250 m and 1,000 m share a
reason while differing at *T* = 10.

Persisted **per point and per threshold**: product outcome, reason and bounds; per objective, the own
comparator's status, bound metric, strictness and value; the independent engine's status, bound and
horizon; the selected destination and its cost; path references; the origin's access distance **and**
the product cell's own bound, which are different quantities; and every diagnostic membership.

**Pass-19 F9 found this list insufficient**, and the gap is not stylistic: two bundles can satisfy
every field above and still make E2 unrecoverable. With `objective2_own` = 100 s on both and the
independent engine at 100 s in one bundle and 200 s in the other, equal *selected generalised costs*
and no retained raw times leave E2 at **0 s against +100 s** and the `|d| > 60 s` share at **0
against 1**, from rows that each look complete and each show four PASSes. So, additionally required,
and a regeneration test must **fail** a bundle missing any of them:

- **design §12's five numeric values per point and threshold** — objective 1 own, objective 2 own,
  the **float product**, the **decoded encoded product**, and the independent engine's objective 2 —
  never a difference in place of its operands. Revision 5's first attempt at this bullet named the
  two *selected costs* in place of the two product values, which pass-20 F10 caught: two bundles can
  then agree on every listed number and four PASSes while their float/decoded product pairs are
  100/120 s and 200/240 s, making the snapping deviation from objective 1 **0 against 100 s** and the
  encoding deviation **20 against 40 s**, neither recoverable once the source rasters are gone;
- **the two selected generalised costs as well** — ours and the engine's — which are additional
  values, not substitutes for the product pair;
- **both own objective-2 operands** (design §2.1 revision 7): `objective2_own_full_s` over the fixed
  549 for the H2 selection gap, and `objective2_own_intersection_s` over §2.6's intersection for E2,
  each with its own selected destination, cost and status. Keeping one made reconstructed E2 **+990 s**
  or the reconstructed selection gap **990 s** on pass-20 F6's two-destination case — and **only the
  intersection value is ever paired with the engine**;
- **both connector residuals** (ours and the engine's correlation residual), per design §2.6
  revision 6, since E2 is declared inclusive of attachment disagreement and the components must stay
  separable;
- **the retained attachment candidate set** per point, which design §2.2 revision 6 makes part of
  what determines the answer;
- **self-contained path references** — a route identity resolvable from the bundle alone, not a key
  into a graph the bundle does not carry;
- **the E0 census numerators and denominators** by frame, threshold and reason, since §3's area
  census cannot be reconstructed from a digest.

Manifest digests: float, encoded and status rasters; the prepared graph; eligible and selected
destination lists plus **E2's recorded intersection** (§2.6 revision 6); **the independent engine's
tileset, version and costing configuration**; frame artifacts; seeds; code, profile and grid
versions; and the conformance suite.

**Pass-22 F12 found the list still insufficient for the whole report**, not just for E2. The routing
rows can be complete and identical while a *mandatory report result* is undetermined, because T6 says
nothing about the inputs of T9, T10, the diagnostics or the certification history. With an E3
reported time of 300 s, an observed 300 s yields `UNVERIFIED` and an observed 1200 s yields `FAILED`
with a 900 s discrepancy — and neither the observation nor the walked/missing flag is required
anywhere. Implementing the T9 scorer does not persist what it scored. Likewise a retained path 15 m
from the extraction boundary counts under a 20 m band and not under a 10 m band, and route geometry
alone supplies neither the band nor the footprint; saving only surviving paths also loses T10's
denominator.

So the regeneration bundle must additionally require, in T6 or in named companion artifacts, and the
regeneration test must **disable** every source including implicit access to these:

1. **T9's inputs** — journey ids, reported seconds, observed seconds *or* an explicit
   unwalked/missing state, and the scoring configuration and version. Planned journeys are preserved
   as well as completed ones, since a silently dropped plan changes the denominator.
2. **T10's inputs** — the extraction footprint and its CRS, the boundary band width and predicate,
   which objective and population the counted routes come from, point and route membership, missing
   path statuses, and the complete denominator. Either traversal intervals and geometry, or
   sufficient boundary statistics computed under that exact predicate.
3. **The diagnostic screening inputs** — actual frame and stratum memberships with counts, the
   population-reference estimates and counts with their domains, the chosen predicates and
   thresholds, and enough sampling metadata to recover the conditional denominators and the
   empty-stratum behaviour. Sampled memberships cannot reconstruct an omitted population summary.
4. **The certification history** — the independently timestamped registration, the designated
   attempt, the seed-generation, stopping and replacement policy, and every attempt identity and
   outcome **including voided runs**. A successful run manifest alone cannot regenerate the mandatory
   failed-attempt account, which is the whole point of §8's registration.
5. **The analysis configuration itself**, not only its identifiers and digests — units, frame and
   grid specifications, population qualifications, uncertainty and bootstrap settings with seeds, and
   the decoder/lookup version where one is used. Every selected destination, cost, status and
   residual is qualified **by objective and by full-set or intersection population**; "both
   residuals" names each of the origin and destination residual with the journey it belongs to,
   rather than an unqualified aggregate.
6. **Any development figure the report quotes** — the paired grid-comparison observations and their
   configuration, and the phone latency and transfer observations and theirs. Conditional on those
   figures appearing in the report; they are not extra operands for the routing distributions.

**Test:** the report is regenerated from the saved bundle **with routing and the original source
artifacts unavailable**. Revision 2's test would have passed by re-querying a live engine. The test
must also reject a bundle that omits any required value above, because a developer happening to save
extra fields is not the same as the format requiring them.

### T7 — development: everything that can change a measured quantity

**Depends on:** T1–T6. **All of it completes before the freeze** — revision 2 scheduled the encoding
change after certification, violating the design's own freeze.

1. **Conformance suite green** (T4) on constructed fixtures. Branch coverage is never a criterion on
   real data: genuine `NO_PATH` need not occur on the prepared walk graph.
2. **Development sample**, own seed, for shakedown and timing. Its observations are never substituted
   for certification estimates. Success is **complete records** — every value a number or an explicit
   reason-coded absence.
3. **End-to-end benchmark.** Revision 2 estimated 1–3 s per Dijkstra and was 40× pessimistic
   (measured 0.057 s), then used that false premise to authorise an E2 subsample. **E2 is collected
   in full**, and no design change may cite computation before this benchmark exists. The costs to
   measure are graph preparation, both objective views, attachment, cost-path reconstruction, and
   ≈2,600 × 549 ≈ **1.43 M** independent pairs.
4. **Candidate grid comparison (S3.1)** — the same frame-C points against the 200 m grid, holding
   coordinates and destination attachment fixed so only the grid varies. Here, because its outcome
   can influence selection.
5. **The encoding and its wire format (S3.5).** 120 minutes, whole minutes, 121–254 a versioned
   status plane — but **one code per reason is insufficient**, so the format carries the reason plus
   the bound or horizon metadata its verdict needs, and the decoder implements the **verdict and
   combination algebra**. Changed together: writer, exporter, `worker.js`, derived-layer transforms
   and the manifest. Fix the two repository defects in the same change — the exporter discovers only
   `<engine>_<category>_<mode>` and so **omits `own_triangle_grocery_walk.tif`**, and it targets the
   401 × 550 slice while its padding helper scales every non-255 byte as a minute value. Legacy
   dispatch is explicit, because `encode_minutes([121*60, 254*60])` still returns `[121, 254]`.
   Status codes are never interpolated during reprojection.
6. **Browser conformance tested in a browser** (design §8): PASS/FAIL/UNKNOWN decoding,
   known-failure-beats-unknown, threshold and horizon boundaries, recomputation eligibility, every
   failing criterion, and unavailable rendered distinctly from excluded. A Python round-trip cannot
   protect the browser.
7. **Phone decode latency and compressed transfer size** per candidate. Reference: the current
   Triangle walk layer is 174 KB deflated.
8. **Final diagnostic predicates fixed**, since A depends on product verdicts and B on the encoding
   increment, so both move when the encoding does.

### T8 — freeze, then certify

**Depends on:** T7.

**Freeze** the five artifacts of design §12 with frames, allocations, thresholds and analysis. Then:

- **E0 as a census** (design §3) by frame, threshold and reason, on the **frozen published
  representation** — **not** "over every cell", which revision 4 still said and which pass-19 F8
  showed is the wrong partition. The census integrates the frozen `published_lookup` over its
  intersection with the **original projected domain** for frame C, and evaluates **every retained
  centroid** for frame B. In the documented shifted-export case a centre-based original-cell census
  reports **0%** for a cell whose required area answer is **20%**, and a structure in that strip must
  be counted individually whatever its old cell's centre says. The cell sums remain shortcuts, valid
  only once `published_lookup` is shown constant on every original frame cell.
  - This requires that the export **retain its georeferencing, projection, status and bound planes
    and footprint policy**, since none of the census can be computed from a digest. Exterior area is
    `UNKNOWN` and is additionally reported as an **export defect** (design §3 revision 6).
  - It also **recomputes the reference table in design §3**, which was carried from pass 17 and
    cannot be reproduced from the saved rasters because `cell_arrival_with_provenance` computes
    `min_possible_s` without saving it.
  - Any numerical approximation in the area integration has **its error quantified separately**, and
    the result is then not called uncertainty-free.
- **Certification**: an **independent full-frame SRS** at *n* = 500 per frame plus the diagnostics —
  **development points are not excluded from eligibility**, because excluding them would target the
  complement of the development set while claiming all 512,633. Accidental overlap is permitted;
  reusing a development *observation* is not.
- **Attempt registration, which revision 4 reduced to a sentence.** "Every attempt's identity and
  outcome is retained, and one final attempt is prespecified" is satisfied by retaining twenty
  outcomes and *then* naming the first success "final" — which moves the boundary-pass probability
  from **0.0397547** per attempt to **0.5557336** over twenty, and is exactly what design §10's
  registration exists to forbid. Carried over from the design, and binding here:
  - each attempt is **registered before it is drawn**, with an independent timestamp, its seed and
    its intended analysis;
  - the **seed-generation rule, the stopping rule and the replacement rule** are fixed in that
    registration, so "one more attempt" is not available after seeing an outcome;
  - **which attempt is the final one is named before its outcome is known**;
  - every attempt's identity and outcome is retained whether or not it is the final one, and the
    report lists them all.
  At *p* = 0.01 a single attempt meets E1b's count rule with probability 0.0398, which is why
  outcome-selected attempts and prespecified ones are not the same measurement.

### T9 — E3 ingestion and scoring

**Depends on:** T1. **Built** 2026-11-06: `measure/e3.py`, 15 tests.

`score_e3(journeys)` implementing design §3 as a **disjunction**: `failed` if any journey exceeds its
reported time by more than a factor of 1.5 **and** by more than 5 minutes, **or** if the median
signed difference exceeds 25% of the median reported time; otherwise UNVERIFIED, never "supported".

**Tests.** Revision 2's fixture was impossible: it asserted that a journey 1.6× over but only 3
minutes over does not fail, when for a single journey of reported 5 and observed 8 the **median limb
fires** (3 > 25% of 5). So both limbs are tested independently **and** the complete OR is tested on
that singleton; an unwalked record leaves UNVERIFIED and **can never erase a failure** established by
completed journeys.

### T10 — the extraction-truncation diagnostic

**Depends on:** T3.

A **warning diagnostic**, not a bound. Revision 2 claimed boundary-touch share bounds extraction
damage; it cannot — a slow interior path survives while a fast path through outside is gone, giving
**0% boundary touch and 100% affected**. This reports a declared boundary band and a missing-path
denominator. A real bound needs a larger-extract comparison, which is named as the way to get one and
is not attempted here.

**It owes a reconstruction specification, and cannot report boundary touch without one.** Design
§2.4's ranking was weakened in revision 11: it selects a unique reported answer and a unique route
*identity*, but a directed-edge identity carries no arclength interval, so it does **not** select a
unique traversal. Measured on the committed oracle, a 500 m zero-weight edge's traversals 25→75,
25→475 and 425→475 produce one identical six-key rank — and touch a boundary band over 0% and 100%
of their length. So T10 must state, for itself, which traversal of a selected route it measures and
how ties among traversals are broken. Until it does, the boundary-touch share is not a function of
the inputs and must not be reported as one.

### T11 — the report

**Depends on:** T8, **T9 and T10** — the report may not be issued without E3's outcome and the
extraction warning, which revision 3 left able to complete without them.

`docs/experiments/s3-walk-grocery-measurement.md`:

- **E0 by frame, threshold and reason**, as a census with no interval, and the coverage claim marked
  **BLOCKED** pending the owner's requirement.
- **E1a and E1b per frame per *T*** as full-frame joint rates, with point estimate, one-sided 95%
  exact upper bound, and the **tolerated failure count** alongside so a near-miss is legible — and an
  explicit statement that tolerance is **not** power (at true rates 0.001/0.005/0.01 the pass
  probability at *n* = 500 is 90.99%/28.65%/3.98%).
- The §8 verdict for **all eight** frame-by-threshold combinations (1 mode × 4 thresholds × 2
  frames), **none averaged**, together with all **sixteen** directional bounds (8 × 2 directions) —
  and a note that the sixteen are **not** simultaneous 95% bounds.
- The **comparator-unresolved** bucket bounded **in one direction only** per design §7, with
  INCONCLUSIVE declared where the bounds straddle a threshold.
- **Unwarranted abstention** from D1 and D2.
- The **selection gap** (objective 2 − objective 1) as its own signed distribution, since it is
  inside E1 by construction.
- **E2** on its declared jointly-finite domain, per frame, with denominators and a status
  cross-tabulation — never silently dropping pairs — reporting **median, IQR, the bootstrap interval
  and the share with |d| above one encoding increment**, all four.
- **E3's outcome** from T9 and the **extraction warning** from T10, both required.
- Each diagnostic's conditional rate and bound as **descriptive screening**.
- The full manifest, and **run failures** recorded rather than deleted.
- Zero-failure results as **"0 observed, 95% upper bound x%"**, never "0%".

**Acceptance-boundary tests**: the verdict function at exactly the threshold, immediately either
side, and under direction-specific unresolved bounds.

**What the report may not say:** that the layer *set* is construction-verified (one mode); that
**coverage** is certified (blocked); that building *service* is established (both connectors are now
modelled, which is a real advance over the pass-14 nearest-node proxy, but the frame is structures);
that real-world accuracy is supported (E3 returns UNVERIFIED absent a counterexample); or anything
containing the word "household".

---

## 2a. The decision procedure, after five rounds of choosing a rule by argument

Codex pass 26 supplied this, and it is recorded as a rule rather than as advice because the failure it
addresses has now happened five times — each replacement rule became the next pass's finding, and twice
the replacement was mine, adopted on evidence whose scope I overstated.

1. Write **one page** naming the product decision, the supported scope, the required claims, the
   sensitivity budget and the time box.
2. Run the **paired pilot** (T0).
3. **Inspect the consequential cases** — not the aggregate.
4. Choose the **simplest convention supported by that evidence**.
5. **Version it** and proceed to real recommendation checks.

**Reopen only** for a measured budget breach, a reproducible consequential error, or a required scope
change. A new **synthetic** witness updates the declared limitation; it does not reopen the choice
unless it contradicts a retained claim.

> **Do not convert success on the latest corpus into a property of the rule again.**

## 3. What would invalidate this plan

- **The development sample shows rates near 0.5.** The allocations are sized for small rates, which
  is a planning assumption, not evidence. The result says so; re-sizing is a design amendment and
  voids the certification sample.
- **The end-to-end benchmark shows E2 infeasible in full.** Then a subsample is a design amendment
  with its size, frames, diagnostic coverage and interval fixed **before** it is drawn.
- **Coordinate attachment proves intractable** on the real graph — for instance partial-edge
  traversal interacting with the one-way mask. Then owner decision 2 is revisited explicitly rather
  than quietly falling back to snapped nodes.
- **The E0 census differs materially from design §3's carried table.** Then the carried figures were
  wrong and the discrepancy is the finding.
- **The comparator and the surface disagree pervasively rather than at the margins.** E1 doing its
  job: a defect in the pipeline, and S3 stops while S2 reopens.

## 4. What this plan does not do

- It does not change an estimand, an allocation, an acceptance threshold, an uncertainty convention,
  or the adaptation and selection policy. Those are design amendments.
- It does not set the coverage requirement, and does not wait on it.
- It does not schedule the G4 device matrix, the G3 phone render or the G5a household sessions.
