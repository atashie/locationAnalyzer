---
title: "Review findings, 2026-11-30: a rejected flag build still replaced the published raster"
date: 2026-11-30
status: findings recorded BEFORE any repair, per the standing rule
---

# Findings, recorded before repair

Prompt committed first in `7369782`; raw reply beside this file. Every checkable claim was
reproduced locally before being credited, and the reproduction is stated.

The review ran against `3965349` and `7113910`. One finding is a release-blocking defect **in the
repair I had just made**. Four claims of mine were overstated or measured against the wrong thing.
The substantive claims about the classifier all held, and the review instrumented them better than
I had.

## F1. A rejected flag build still replaced the raster the exporter publishes. **P1.**

`scripts/flag_restricted_routes.py` saves the replacement raster at **line 242** and validates at
**248** and **256**. So the order is: overwrite the published flag plane, then decide whether the
build was legitimate.

The consequence is not a failed run. The **old `_build.json` survives**, carrying a fingerprint
that still matches the unchanged surface, so the exporter's provenance check accepts the new flag
bytes against the old metadata. Codex executed the write block with the filesystem replaced by an
in-memory store: replacement flags saved, `SystemExit` raised, old metadata intact, exporter loader
accepting the result, and a previously restricted cell now reading clear.

**Reproduced** by reading the line order, which is unambiguous: `np.save(path, ...)` precedes both
checks.

**This is a repeat, and that is the part worth keeping.** The 2026-11-23 review's finding 4 was
the same shape in the exporter: the refusal fired *after* the bundle had been overwritten, so a
failed publish had already changed the publication. I fixed that by adding
`files_outside_these_layers`, which runs before a byte is touched, and wrote in that function's
docstring that a check needing the finished artifact "can only run once the bundle has been
written -- which was the defect". Seven days later I added a gate after the write in a different
writer. Knowing a rule is not the same as having the rule where the code can reach it.

Two of the new tests, at `test_flag_binding.py:116`, scan the source for the earned call. They
pass. They cannot see write order, so they attested to a repair that does not hold.

## F2. "A caller cannot obtain a digest it has not earned" is false. My claim, not the code's.

I wrote that in the commit message and in `earned_surface_fingerprint`'s docstring. It is wrong
three ways, and Codex verified each:

* `wire.surface_fingerprint` is still public and importable, and the destination writer still
  calls it directly after its own separate check.
* Passing `seconds` itself as `recomputed` satisfies the wrapper trivially, with no independent
  recomputation anywhere.
* The wrapper hashes `reason` without comparing it to anything.

The wrapper makes forgetting *less likely*, by putting the comparison on the path of least
resistance. It does not make an unearned digest unobtainable. The claim has to come down to what
is true, because an overstated safety claim is worse than none: it stops the next reader looking.

## F3. The comparison cannot see `+inf` replaced by `NaN`.

**Reproduced directly:**

```
stored   = [[300.0, inf]]  float32
recomputed = [[300.0, nan]]  float64
-> {'cells_compared': 1, 'cells_differing': 0, 'reachability_differing': 0}
```

`np.isfinite` is False for both, so the reachability masks agree and the `both` mask excludes the
cell. Inherited from the destination gate, not introduced here. Validated surface producers
exclude NaN, so this is a limit of the check rather than a live defect, and it is exactly the kind
of limit that should be written down rather than discovered later.

## F4. I compared two cell counts measured on different grids.

The commit sets specialty's **146,613** against supermarket's **246,950**. Those are not
comparable: 146,613 is a **source-grid** count straight from the build, and 246,950 is the
**exported** count after reprojection. The stored source-grid supermarket surface answers
**243,417**, which is the number that belongs beside it.

**Reproduced:** `np.isfinite(own_triangle_supermarket_walk.npy).sum()` is 243,417; the published
manifest records `named_cells: 246950`.

Codex called this a stale number. It is not stale -- both figures are current and correct, for
different grids. That distinction matters because the republish note of 2026-11-23 already states
both, so the fix is to quote the right one, not to re-measure.

This is the **fourth** instance in two weeks of a correct number quoted for a question it does not
answer: the saturated drive-coverage total, the 265 supermarkets that are not 265 shops on the map,
the gross-versus-net threshold loss, and now a source count against an exported one.

## F5. The refusal's own evidence is stronger than I wrote, and one sentence of it overstates.

Codex found what I did not: a [Providence Group leasing
brochure](https://www.yumpu.com/en/document/view/25539751/former-fresh-market-the-providence-group)
stating that Fresh Market **vacated 6661 in May 2008 and relocated to 6325**. That is direct
evidence of the thing I inferred from proximity and a confidence gap, and it should lead the
entry.

It also found **conflicting** evidence I must record: the chain's own 2026 recruitment page still
gives 6661. So the honest reading is a stale former-location record, with one current page
disagreeing.

And one sentence of mine overstates. The entry says the record tells 236 cells "a Fresh Market
stands 616 m nearer than it does". 616 m is the separation between two POI coordinates, not a
measured per-cell walking error, and 236 cells naming the record does not establish that removing
it would change 236 travel times. Both have to be restated as what was actually measured.

## F6. The destination refactor changed behaviour in two edge cases. No verdict changed.

| construction | before | after |
|---|---|---|
| valid, matching shapes | pass | pass |
| matching masks, stored `(2,2)`, recomputed `(2,)` | `IndexError` | explicit `SystemExit` about shape |
| bad mask **and** an uncastable recomputation | `ValueError` from the cast | `SystemExit` from the mask |

The cast used to happen before the mask check and now happens after. Returned keys are unchanged;
one explanatory string changed. Both differences are improvements or neutral, but they were
unintended and unmeasured by me, and the existing seven destination tests do not cover mismatched
shapes, simultaneous failures or cast-error precedence. Two of those seven concern the tie control
rather than this gate.

## F7. A pre-existing concurrency hazard, by inspection only.

The destination writer checks arrays loaded at line 343 and reloads them for its fingerprint at
line 402, so a concurrent surface replacement would let it check one surface and stamp another.
Codex did not reproduce a live race and neither did I. Recorded, not repaired.

## What held, and was measured better than I had measured it

* **The chain-name screen does exactly and only what I claimed.** Across all **107,484** accepted
  rows, under both settings of `consult_name_table`, there is **exactly one** transition:
  `0a9acaa4`, Food Lion, `specialty -> unclassified`. No `supermarket`, `not_a_grocery`, OSM-
  confirmed or brand-confirmed verdict moves.
* **`_record_name` agrees with all five `place_name` definitions in `scripts/` on every accepted
  row** -- zero disagreements. I had reasoned this rather than measured it.
* **The 48-cell cost is right, and the stronger claim is too.** 146,661 -> 146,613; **0** changed
  times among cells that kept an answer; the 48 lost cells had previous times of **111.6 to 119.8
  minutes**; and **0** inclusion-mask changes at *every integer minute from 1 to 45*, not only at
  the four thresholds the coverage script prints. My sentence "moved no threshold out to 45
  minutes" was true but rested on four sampled thresholds; this is the measurement that earns it.
* **The control is identity, not just count.** `grocery` 542 -> 542 and `supermarket` 265 -> 265
  with **identical id sets**, and specialty 32 -> 31 differing by exactly the Food Lion.
* **The reshape order is correct.** `cell_centers_xy` produces `(nrows, ncols)`, `ravel` and
  `reshape(nrows, ncols)` are inverse, the grid is non-square at 514 x 643 so a transpose would
  not silently fit, and reordering the population dict cannot break the assignment because it
  selects by the `"grid_cells"` key.
* Specialty is **built and not published**, absent from the exporter's `SOURCES`, as the hold
  intended.

## One consequence of the screen I had not noticed

The Food Lion is now `unclassified`, so `recover_brandless_by_name.py` will **examine** it on the
next run. Its footprint verdict is **`UNSURVEYED`** -- no building within the survey radius -- so
it becomes a candidate and **not** an accepted promotion. Worth knowing before somebody reads the
sheet and wonders why a Food Lion is on it.

## Disposition

| finding | action |
|---|---|
| F1 write order | **repair now**, with a test that fails on order rather than scanning source |
| F2 overstated guarantee | correct the claim in the docstring and record it here |
| F3 inf/NaN | repair the comparison; it is cheap and the limit is real |
| F4 wrong grid | correct the number |
| F5 refusal wording | add the relocation evidence and the conflicting page; restate the 616 m sentence |
| F6 edge-case behaviour | add the missing test coverage |
| F7 concurrency | recorded, not repaired |
