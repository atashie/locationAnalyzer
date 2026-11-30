---
title: "Codex raw reply, 2026-11-30: the specialty layer, the refused duplicate, and the flag binding"
date: 2026-11-30
status: raw, unedited; my assessment is in the findings file beside it
---

Model `gpt-6.1-sol`. Prompt committed first in `7369782`. Reproduced before crediting; the
reproductions are in the findings file. Pasted unedited, including the parts I think are wrong.

---

The strongest defect is that **a rejected flag build can still replace the flags the exporter publishes**. I reproduced that path. The classification change and specialty coverage claims survived the checks below.

1. **P1: the flag writer writes before earning its binding.**  
   [flag_restricted_routes.py:242](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/scripts/flag_restricted_routes.py:242) saves the replacement raster before either the missing-recomputation check or the seconds comparison.

   I executed the actual write block with filesystem operations replaced by an in-memory store:

   - An existing surface and metadata matched.
   - The replacement recomputation differed by one second.
   - The writer saved replacement flags, then raised `SystemExit`.
   - The existing metadata remained.
   - The actual exporter loader accepted the replacement flags using that metadata’s matching surface fingerprint.

   In the construction, a previously restricted cell became clear, and `encode_route_flag` accepted it. The fingerprint covers the surface, so it cannot detect replacement flag bytes.

   Validate before writing anything, and make the raster/metadata pairing verifiable. The two source-string tests at [test_flag_binding.py:116](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/tests/test_flag_binding.py:116) do not exercise this failure path.

2. **The destination refactor changes behavior, although I found no changed verdict for valid, matching-shape inputs.**  
   At [persist_selected_destination.py:155](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/scripts/persist_selected_destination.py:155):

   | Construction | Before | After |
   |---|---|---|
   | Valid matching inputs | Pass | Pass |
   | Matching masks; stored `(2,2)`, recomputed `(2,)` | `IndexError` in my construction | Explicit `SystemExit` about shape |
   | Bad destination mask plus numeric time disagreement | Mask refusal first | Mask refusal first |
   | Bad destination mask plus uncastable recomputation, such as `"BAD"` | Cast raises `ValueError` first | Mask raises `SystemExit` first |

   The distinction is that **casting previously preceded the mask check; value comparison did not**. The new shape check runs after the mask check because delegation happens afterward.

   The returned dictionary’s **keys are unchanged**: `cells_compared`, `cells_differing`, `reachability_differing`, `compared_as`, and `why_this_is_here`. The last value’s text changed.

   The existing destination tests do not cover mismatched shapes, simultaneous failures, cast-error precedence, exact dictionary keys/text, non-finite distinctions, or storage rounding of a genuinely nonrepresentable float64 value. Two of its seven tests concern the tie control rather than this gate.

3. **“A caller cannot obtain a digest it has not earned” is false as an API guarantee.**  
   The tracked Python call sites are:

   | Path | Assessment |
   |---|---|
   | Exporter, [line 740](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/scripts/export_published_layers.py:740) | Uses the bare digest appropriately to verify stored metadata. |
   | Destination writer, [line 401](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/scripts/persist_selected_destination.py:401) | Still uses the bare digest after a separate check. |
   | Earned wrapper, [wire.py:269](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/locfinder/wire.py:269) | Checks seconds, then calls the bare function. |
   | Flag writer | Uses the wrapper, but has finding 1’s write-order failure. |
   | Test calls | Harmless; they compare digests and exercise refusals. |

   Any importing caller can still call `surface_fingerprint`. Even through the wrapper, passing `seconds` itself as `recomputed` succeeds without an independent recomputation. I verified that construction.

   The wrapper also hashes `reason` without checking it against recomputed reasons. Its comparison accepts stored `+inf` against recomputed `NaN`, reporting zero differences; I reproduced that too. This comparison behavior was inherited from the destination gate. Validated surface producers exclude NaN, so this is a limitation of the claimed safety shape, not evidence that the specialty build contains NaNs.

   There is also a **pre-existing concurrency hazard**, identified by inspection rather than a live race reproduction: the destination writer checks arrays loaded at line 343, then reloads them for its fingerprint at line 402. A concurrent surface replacement can therefore make it check one surface and stamp another.

4. **The reshape order is correct.**  
   [GridSpec.cell_centers_xy](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/locfinder/grid.py:65) produces `(nrows, ncols)` arrays. Default `ravel()` enumerates columns within each row; default `reshape(nrows, ncols)` reverses that operation. The surface builder and flag raster use the same convention.

   The actual grid is nonsquare, **514 × 643**. I also checked an explicit 2 × 3 coordinate construction. Nothing transposes here.

   A comparison of seconds alone cannot establish spatial alignment when permuted cells happen to have identical seconds. That is an inherent limitation of this check; I found no such permutation in the current pipeline. Reordering the population dictionary also does not break the assignment: it selects by the `"grid_cells"` key.

5. **The chain screen has the claimed verdict restriction, plus a recovery-script side effect.**  
   Comparing old and new classifiers across **107,484 accepted rows**, with each setting of `consult_name_table`, produced exactly one transition:

   `0a9acaa4…`, Food Lion: `specialty → unclassified`.

   Earlier returns protect `supermarket`, `not_a_grocery`, explicit specialty evidence, and specialty brands. For ordinary records, the inserted branch cannot change an earlier verdict.

   The recovery script now examines that Food Lion because it has become unclassified. I checked its footprint result: **`UNSURVEYED`**, with no building within the survey radius. It therefore becomes another recovery candidate but **does not become an accepted promotion**.

   All five script `place_name` functions agreed with `_record_name` on every accepted row: **zero disagreements**.

6. **The refusal is supported more strongly by relocation history than by proximity or confidence.**  
   I independently measured **616.465 m** between the accepted geometries. That distance and the confidence gap do not establish duplication.

   More useful evidence emerged:

   - The current [official store locator](https://stores.thefreshmarket.com/nc/raleigh/20) gives 6325 and the published record’s phone.
   - A [Providence Group leasing brochure](https://www.yumpu.com/en/document/view/25539751/former-fresh-market-the-providence-group) explicitly says Fresh Market vacated 6661 in May 2008 and relocated to 6325.
   - However, the chain’s [own 2026 recruitment page](https://jobs.thefreshmarket.com/job/raleigh/store-co-director/35614/101868475104) still gives 6661.

   My inference is **a stale former-location record**. The recruitment address is conflicting evidence that should appear in the refusal’s account. Current store-specific confirmation of reopening or a second operating location would change that conclusion.

   Refusing promotion while retaining the record is coherent as a staged owner-decision workflow. **It leaves the geographic defect in the broader layer.** I verified that 236 cells name this record, alone at its destination node.

   The wording at [grocery.py:355](C:/Users/arikt/Documents/GitHub/distanceFinder/v2/locfinder/places/grocery.py:355) overstates the measurement: those cells have not each been shown a store “616 m nearer.” That is separation between two POI coordinates, not a measured per-cell walking-distance or time error. Nor does 236 selected destinations establish that removing the record changes 236 travel times.

7. **The two requested control claims are experimentally supported—with narrower original instrumentation.**  
   I rebuilt the 31- and 32-record specialty surfaces in memory. The 31-record result exactly matched the stored float32 surface.

   | Measurement | Result |
   |---|---:|
   | Answers before → after | 146,661 → 146,613 |
   | Lost answers | 48 cells, containing 39 buildings |
   | Changed times among cells retaining answers | 0 |
   | Previous times of lost answers | 111.6–119.8 minutes |
   | Changed inclusion masks at every integer minute, 1–45 | 0 |

   The existing coverage script measures only **10, 15, 25, and 45 minutes**. Its tables alone do not establish the broader sentence “no threshold out to 45 minutes”; this review’s paired comparison does.

   I also compared selected **ID sets**, rather than just counts:

   - `grocery`: 542 → 542, identical IDs.
   - `supermarket`: 265 → 265, identical IDs.
   - `specialty_grocery`: 32 → 31, exactly the Food Lion removed.

   One further stale number: the commit compares specialty coverage with **246,950 supermarket cells**; the current stored supermarket walk surface answers **243,417**.

   Finally, specialty is **built but not published**: it remains absent from the exporter’s `SOURCES`, consistent with the commit’s explicit publication hold.

Validation: **103 targeted tests passed**, with zero failures or skips, counted through JUnit XML captured in memory. No files were changed.
