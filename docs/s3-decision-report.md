# S3 decision report — walk to a grocery, Triangle, 100 m grid

**2026-11-13, rewritten the same day after Codex pass 46.** For one decision: whether to put this
in front of a bounded set of households. Every number links to the measurement behind it.

> **This report has now had its central verdict corrected twice, in opposite directions, and the
> answer is neither of them.** The first draft said real-world accuracy was "UNVERIFIED, the
> owner's call", which bypassed the predeclared scorer and understated the evidence (Codex pass
> 46). The second said `FAILED`, quoting that scorer's output, which **overstated** it: the scorer
> cannot be applied to this observation at all (pass 47). What follows is the third framing, and it
> states what is missing rather than supplying a verdict in its place.

## Real-world accuracy: one unresolved discrepancy, and no admissible observation

The owner walked `band15min_pass-03` and reported **about 25 minutes** against a published **14
minutes**. That is a 1.85× discrepancy and it is unexplained. It is **not a scored failure**,
because the audit record does not document the things `E3` compares:

| what E3 needs | what the record has |
|---|---|
| the door the walk started from, inside the cell | not recorded |
| the destination actually reached | not confirmed |
| whether the private approach was used or avoided | **unresolved** — the owner asked the question and it is open |
| a timed duration | "closer to 25 mins", not stopwatch-timed |

**The audit sheet already said this, and both of my framings ignored it.** Its own notes column
records the walk as "OWNER-REPORTED, APPROXIMATE, NOT STOPWATCH-TIMED", gives the owner's words
verbatim, and says of the avoiding route that matches their distance — 2,139.9 m, 1,533.1 s —
that it is **"a reproducible candidate and not proof of the route walked"**. That is the correct
status, written when the journey was logged. The README acknowledges the same gaps, and the
diagnosis note calls the two journeys "potentially different journeys". A sensitivity sweep over the duration cannot
repair a missing journey identity, so the earlier "flips at 16.9 minutes" paragraph is withdrawn —
and it was wrong twice over: `E3`'s `reported_s` is **what the product said**, which is the encoded
**840 s**, not the raw model's 810.8185424804688, and against 840 s the binding boundary is **17.5
minutes**, not 16.9. At exactly 17 minutes the scorer returns `UNVERIFIED`.

**What is established is the model's behaviour, not the walk's.** The published route takes a
**private track**, which beats a 968-second detour even after 360 seconds of penalty. That is a
fact about what the pipeline selects. Saying "the walked journey took a private track" — as the
previous draft did — asserts something about the owner's route that nothing records.

**So E3's status is "no admissible observation", which is a third thing from both "unverified" and
"failed".** What would make this one scorable: a repeat walk from a recorded door inside the cell,
to the destination the layer selected, timed, with the approach route noted. That is one walk.

> **The status is now computed rather than argued, 2026-11-14.** The table above was the only
> statement of what E3 compares, and it was prose: `measure/e3.py` had two states — walked and not
> walked — so "walked but not admissible" had to be reached by a person reading the audit record,
> and the two drafts before this one reached it wrongly in opposite directions.
> `measure/admissible.py` is that table in code, `scripts/score_walked_audit.py` is the path from
> a sheet to a score, and the sheets gained `duration_timed` and `route_followed` so the predicate
> reads columns instead of a sentence in `notes`. On the sheet as it stands the one walked row is
> refused on all four counts, and `E3Result.no_admissible_observation` is `True`:
> [s3-e3-admissibility-chapelhill](experiments/s3-e3-admissibility-chapelhill.json).
>
> This changes no threshold and adds no outcome. `E3Outcome` still has exactly two values, because
> a third would change what the design says E3 reports. What changed is that the refusal is now
> mechanical, and a refused walk is reported with its reasons instead of vanishing: UNVERIFIED on
> an empty set and UNVERIFIED after refusing a walk are different claims, and the result object now
> distinguishes them.

## The three outcomes

| outcome | status |
|---|---|
| **Construction fidelity** | partly evidenced — no reference comparator exists (T3 is gated on design §12 item 6) |
| **Engine disagreement** | **measured historically, not at this extent.** G1 compared 600 stratified walk cells on the **old 401 × 550 slice** (599 finite): signed median **+12.05 s**, median absolute **30.75 s**, p90 absolute **173.45 s**. Old slice, old configuration, speed-controlled reference, different access treatment, and no real-world accuracy implication. Not replicated on the current 514 × 643 Triangle layer. [g1](experiments/g1-routing.md) |
| **Real-world accuracy** | **no admissible observation.** One unresolved 1.85× discrepancy, above |

## What the product answers

For each 100 m cell in the Triangle, the walking time to **the grocery the routing cost rule
selects** — not the nearest by walking time. Those differ: with costs `(700, 650)` and times
`(500, 650)`, the rule selects the 650-second journey and reports 650 seconds while a 500-second
walk exists. The published number is a whole-minute rounding of the **modelled journey from the
cell centre**; it is not an upper bound on the household's real walk. The standing discrepancy
above is one unresolved case of it reading short, and is not a measured error rate.

Scope is **walk / grocery / Triangle only**. Drive, bike and transit have no layer at this extent.

## What is established

| | |
|---|---|
| **The grid decision** | Keep 100 m. The 200 m candidate roughly doubles the rate at which the published cell answer differs from the answer at the structure's own coordinate — 4.38% against 2.52% at 15 minutes, over 512,633 structures. [s3-1](experiments/s3-1-candidate-grids.md) |
| **The encoding** | `published-v3`: two uint8 planes, plus an **optional** third carrying the restricted-route flag. The decoder reproduces `status.evaluate` **cell for cell** on all 330,502 cells at ten thresholds, and the browser's JavaScript reproduces the Python. The two planes cost 18.2% more bytes than v1; the flag plane takes the bundle to 1.33×. A bit in the status byte would have been **4,555 bytes cheaper**, and was rejected on contract grounds and not on size — the commit message claimed measurement supported the choice and that claim is withdrawn. [s3-5](experiments/s3-5-browser-path.md), [s3-8-cost](experiments/s3-8-flag-format-cost.json) |
| **Three outcomes reach the browser** | 18,648 cells the pipeline can *prove* are over the threshold used to arrive as "unknown", and a known failure in one layer could be overridden by an unknown in another. Both fixed. |
| **Attachment prevalence** | Conventions **A, C and D** measured by census over **843,685** points; eligibility invariant on every point measured. **B is not implemented.** The choice between them is open on verdict impact, which needs the comparator. [t0](experiments/t0-attachment-pilot.md) |

## The known optimistic bias, and who is exposed

**The published route takes a private track that wins on cost.** What the owner walked is not
recorded — that is the unresolved question above, and this section used to say "the walked journey
took a private track", which is exactly the assertion the correction on the previous page
withdraws. A document that withdraws a claim on one page and makes it on another has not withdrawn
it (corrected 2026-11-15, Codex pass 54).

Measured over the **published cell each structure falls in** — the answer the product would
actually give that household:

| *T* | structures included | of those, route uses a restricted way |
|---|---|---|
| 10 min | 80,067 | **7,271 (9.1%)** |
| 15 min | 163,875 | 15,294 (9.3%) |
| 25 min | 298,716 | 30,971 (10.4%) |
| 45 min | 424,886 | 47,236 (11.1%) |

About one in eleven of the **structures** the product includes — this is a structure count, not a
household count, and frame B is a frame of structures.

**The flag now ships, and these are still not the shipped figures.** The layer bundle carries
the plane as of 2026-11-13, so the format no longer blocks the disclosure. The figures above are
the *source grid's*: the browser receives a WGS84 re-tiling and MapLibre places that in
Mercator, and each step moves which pixel a structure reads.

Measured through both steps, the **share** barely moves — 9.09% on the source grid, **8.95%
at the shipped pixel**, 8.87% at the row MapLibre places, at *T* = 10 — but the **set** does:
1,608 structures lose the disclosure and 1,502 gain one between the source grid and the shipped
raster. So the aggregate is robust and the individual answer is not, and the figure a report may
quote is the shipped one, because the cell the product answers for is now the shipped pixel.

What makes that tolerable rather than alarming is that every shipped pixel's minutes, status and
flag come from **one** source cell — 0 of 330,502 are mixed — so the re-tiling cannot
hand a household a time whose disclosure describes a different journey. What it moves is which
cell answers, which is the 2.1% verdict movement already measured in s3-5.

**The card renders a flagged answer, and on 2026-11-15 a browser drew it.** The decoder counts
the disclosure and `card.js` prints it, in words checked against the shipped bundle — and a hover
on a restricted-route cell put those words on a screen, with the destination junction and the cell
identity in the same card. What has not happened is a *household* seeing it. *(Corrected 2026-11-15: this said "the per-criterion card is
unbuilt" for a day after it was built, as did the release prerequisites below and four lines of
the execution plan. Codex pass 54 found the instance in the progress note; these were the rest.)*
[s3-8](experiments/s3-8-restricted-routes.json),
[s3-8-shipped](experiments/s3-8-shipped-disclosure.json)

The statistic the owner's 2026-11-10 decision owes is the **signed error on restricted-route
journeys**. This supplies the denominator and leaves the numerator empty: one journey, in the
optimistic direction.

## What else is not established

**The destination list is screened, not validated.** Nine records carry a closure flag and **must
not be filtered on current evidence** — four sit within 150 m of an open destination we already
publish. 1,473 structures at ten minutes depend on one of those records. Separately **Target,
Costco, Sam's Club and BJ's are not destinations at all**, and Walmart is split by format.
[s3-7](experiments/s3-7-destination-truth.md)

**The shipped raster is not the measured grid**: a WGS84 re-tiling moves 2.42% of structures at
fifteen minutes and omits 12,182; MapLibre's placement shifts 131,571 by one row (analytical, not a
screenshot). **And that second number now has a household form.** The drawn raster sits up to
**0.37 of a row — 36 m — north** of the published one, zero at the footprint's north and south
edges and largest in the middle, so at the twenty minutes the page opens on, **6,274 structures
stand where the colour the map paints contradicts their own card** — **3,014** of them painted
*outside* the coloured area although the publication includes them, which is an exclusion a
household can act on without ever opening a card.

*(**Both figures were corrected on 2026-12-01 and they went UP.** They read 5,801 and 2,771 until
then, which was the `Any grocery shop, walk` layer measured before three republishes.
`measure_drawn_pixel.py` named its layer in a string constant, and the page's opening criterion
became `Supermarket, walk` on 2026-11-22. Of the 473 difference, 351 is the layer and the rest is
the republishes:
[the measurement was of the wrong layer](engineering-notes/project-phase1-s3-the-measurement-was-of-the-wrong-layer.md).)*

**Confirmed in a browser on 2026-12-01**: twelve predeclared probes, zero disagreements, and all
three sensitive probes showed the live page naming one cell while painting the colour of the row
below it. The 2026-11-15 session that first established this was read against the grocery oracle
and is superseded; the current run is `s3-14-placement-rerun-headless.json`, driven headlessly
over the DevTools Protocol with nothing clicked. The placement error
the probe cannot see — a whole-row offset — is ruled out by a picture at a colour edge with the
alternatives drawn beside it.
[s3-10](experiments/s3-10-drawn-pixel.json), [s3-11](experiments/s3-11-browser-placement.json)

**E1c has no interval method chosen**, so the conditional estimand is specified and not computed.

**The geocoding audit is unstarted** — whether a household's address resolves to the right cell.
*(Corrected 2026-12-11: it was measured on 2026-12-07, from both ends. With the US Census
geocoder, about one structure in twenty (4.93%, structure-weighted) gets the wrong yes or no at
20 minutes on the switchable grocery walk layer. The layer the page opens on, the supermarket
walk, was not measured, so the rate a household meets first is unknown. Census also failed to
resolve 7 of 40 addresses. (A first version of this correction said "one household in twenty
... at the threshold the page opens on"; review finding U1-1.)
[s3-19](experiments/s3-19-what-one-cell-of-error-costs.json),
[s3-20](experiments/s3-20-what-a-geocoder-costs.json).)*

## Release prerequisites, which are longer than "publish the flag"

**All three things a household is owed are implemented, and none of them has been shown to
anybody.** This section described all three as missing for a day after the last one landed, which
is why it now carries dates:

1. ~~**The restricted-route flag** — computed, not persisted in the layer bundle.~~ **DONE
   2026-11-13**, `5e5118f`: `published-v3` carries it as an optional third plane, and the card
   prints it.
2. ~~**The destination the time was measured to** — not persisted either.~~ **DONE 2026-11-14**,
   `4685158`: `published-v4` carries the plane and a side table, and the card names **every**
   place on a shared node instead of choosing one — 550 places snap to 510 nodes and 75 share one,
   so presenting one of them as *the* destination would be a claim the pipeline never made.
3. ~~**Which criterion was unknown, and why** — the per-criterion card is unbuilt.~~ **DONE
   2026-11-14**: `explainAt` computes it per layer per cell and `card.js` renders it. **Reworded
   2026-11-16**: it said "Every criterion you have on is satisfied here", which claims a fact
   about the place. It now says "The model estimates this cell meets your limits", and every card
   carries "Times are estimates: measured from the centre of this cell, and rounded up to the
   whole minute" — the minute is `ceil`, so the number shown overstates by up to 60 s.

**What is not done is being seen by a household.** *(Corrected 2026-12-11: on 2026-12-02 a person
who had not built the page read it, the reading test of
[s3-13](experiments/s3-13-reading-test.md); it was reported passed with no observations recorded.
Still no household.)* A browser drew this page on 2026-11-15 and
all three disclosures appeared in one card, so they have now reached one reader: the model that
wrote them. The placement they are drawn at was confirmed in the same session, and again on
2026-12-01 against the current bundle — twelve predeclared probes, zero disagreements — so the
cost above is measured rather than modelled: **6,274** structures at twenty minutes stand where
the picture contradicts the card, and nothing about that changed when a browser was finally
pointed at it. `s3-14-placement-rerun-headless.json`.

**And one thing a browser found that nothing else could — now fixed.** The 2026-12-01 run moved
a REAL pointer, not the synthesised event both earlier runs used, and at the footprint's
south-east corner a real pointer landed on the OpenStreetMap credit rather than the map: MapLibre
draws its credit inside the map pane, and the credit takes the pointer. It covered 0.609% of the
pane at a wide window and 1.883% at a narrow one, so a household hovering there got no card for
the place underneath.

*(**Repaired the same day, ask 27:** the credit now renders in a strip directly below the map
rather than on top of it, which keeps it visible and clickable and gives the map its corner back.
The whole pane is reachable again — 0 of 60,976 sampled points cannot reach the map, against 382
of 62,752 before — and the probe that found this reads `(row 513, col 642)`. The cost is 23px of
map height. `docs/experiments/s3-15-placement-after-the-credit-moved.json`, and
[[engineering-notes/project-phase1-s3-the-credit-was-standing-on-the-map]].)*

Also outstanding: **phone decode latency is unmeasured** (it needs a device), the
**recomputation-eligibility UI** is absent although the format carries what it needs, there is
**no persistent selection at all** — the page reads an explanation on `mousemove` and clears it on
`mouseout`, so a household cannot pick a home, keep its explanation, read it on a phone or reach
it without a mouse (Codex pass 54) — and the browser implementation discussed above is
**`v2/spikes/g3-render`, a spike**, not an identified household product.

## A proposed ordering, not a measured one

No comparative error rates or return-per-hour figures exist, so this is a judgement about where to
look next, not a finding:

1. **Re-walk `band15min_pass-03` with the record E3 needs** — a door you choose and record
   inside the cell whose query coordinate is lon -79.062476, lat 35.902334 (that coordinate is the
   computed origin, not a door; `start_lon`/`start_lat` are blank), the selected destination, a
   timed duration, and whether the private approach was used. The page was read there on 2026-11-16 and shows 14 min, PASS at a
   15-minute limit, the restricted-route warning and Hill's Family Asian Markets, so what the
   walk would confirm or refute is now a specific displayed claim rather than a row in a sheet. It is one
   walk, and it is the only thing that turns the standing discrepancy into evidence either way.
   More walks **cannot** clear a scored failure once one exists: a thousand accurate journeys
   leave an offending one in the set, so what moves a verdict is resolving that observation or
   changing the model, not averaging it away.
2. **More walked journeys on restricted routes** — the only check that consults the world, aimed
   at the ~9% of included structures whose route uses one. Whether that class is *more* often
   wrong is **not measured**; what is known is that the one discrepancy we have is on such a
   route.
3. **The grocery definition decision** — moves 3,912 structures at ten minutes and is currently
   arbitrary at the branch level.
4. **28 candidate destinations and 4 masked identities** checked by someone who can look.
