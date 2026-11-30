---
title: "Republish 2026-11-30: specialty grocers are selectable, and five records that were not grocers are gone"
date: 2026-11-30
status: published, ten layers; no owner asks outstanding on this republish
---

# What was republished, and what moved

Owner decisions of 2026-11-30: **19** publish a specialty grocer scope; **20** leave the four
farms held; **21** leave the 258 unchecked records in the switchable layer; **22** apply the
pending Fresh Market name recovery, which was **refused** on evidence after approval and is
written up in [[project-phase1-s3-ask22-a-duplicate-is-not-a-new-store]]; **23** add Save-A-Lot to
`SUPERMARKET_BRANDS` and remove three records that are not grocery shops.

**Ten layers, up from nine.** Asks 20 and 21 needed no code: the tree already did both.

| | records | |
|---|---:|---|
| `grocery` | 542 -> **539** | ask 23 removed three records that are not shops |
| `supermarket` | **265**, unchanged | and with an **identical id set**, which is the control |
| `specialty_grocery` | 32 -> 31 -> **26** | the chain screen took one, ask 23 took five |

## The bundle, before against after

| layer | cells answered | change against the 2026-11-23 bundle |
|---|---:|---|
| `own_triangle_specialty_grocery_walk` | 133,022 | **NEW**, 21,619 flagged, 25 destinations |
| `own_triangle_grocery_walk` | 258,048 | unchanged in count; 1,372 cells changed minute, 1,365 of them slower, median +2 and up to +7; 1,633 name a different shop |
| `own_triangle_grocery_drive` | 267,317 | unchanged in count; 1,016 cells slower, median +1, up to +2; 1,916 name a different shop |
| `own_triangle_supermarket_walk`, `own_triangle_supermarket_drive`, `park_walk`, `school_walk`, `coffee_bike`, `duke-hospital_drive`, `rdu-airport_drive` | — | **byte-identical** |

**21 of the bundle's files came out byte-identical**, including every supermarket plane. That is
the control, and it is a stronger one than usual: ask 23 edited `SUPERMARKET_BRANDS`, the table the
supermarket layer is built from, and the supermarket layer still did not move. It could not,
because the two Save-A-Lot records carry an **empty brand field**, so the table's brand route never
sees them; what changed is what `chain_in_name` can read out of a name.

**Nothing lost an answer in either grocery layer.** The three removed records were the nearest
grocery for 1,633 walking cells, which now walk to a real shop and a little further.

## The new layer

| | |
|---|---:|
| cells answered, **exported grid** | 133,022 of 330,502, 40.2% |
| cells answered, **source grid** | 128,490 |
| cells within 20 minutes | 7,368 |
| destinations in the side table | 25, one node carrying two shops |
| cells on a restricted route | 21,619 |

Both cell counts are correct and they are counts of **different grids** — the exporter reprojects
and crops. Quoting one beside the other layer's figure from the other grid was ledger instance 66,
so the grid is named every time from here on.

**The layer is sparse and that is the answer, not a defect.** For most households in this metro
there is no specialty grocer within a walk, and 40% coverage says so. It is also nowhere near
saturated, so unlike the drive-coverage totals of ledger 64 it can discriminate between places.

It is the third member of the `grocery-walk` scope group, off by default, at the same 20-minute
threshold and 100 m cell as its two siblings. Criteria are **intersected**, so picking it switches
the other two off; `enabledAfterToggle` in `card.js` enforces that and now has two checks written
against a group of **three**, where "switch the sibling off" and "switch every sibling off" can
finally be told apart.

## Publishing it put its membership rule under load, and the rule was weak

`supermarket` membership is decided by explicit tables, and `categories.py` says so in its own
comment: *decided by `places.grocery`, from explicit tables, NOT from the taxonomy*.
`specialty_grocery` had never been held to that. **18 of its 32 records rested on Overture's
`taxonomy.primary` field alone:**

| arrives via | records | sound? |
|---|---:|---|
| `OSM_CONFIRMED_SPECIALTY` | 8 | surveyed shop tags |
| `SPECIALTY_BRANDS` | 6 | curated table |
| `SPECIALTY_PRIMARIES` / `mexican_grocery_store` | 8 | the tiendas and tortillerias, all real |
| `SPECIALTY_PRIMARIES` / `international_grocery_store` | 3 | **none is a specialty grocer** |
| `SPECIALTY_PRIMARIES` / `organic_grocery_store` | 4 | **one of the four is a grocery** |
| `SPECIALTY_PRIMARIES` / indian, korean, asian | 3 | real |

A `Food Lion` at 55 Ford Meadows Dr arrives as `international_grocery_store` at confidence 0.99
with an empty brand field. `classify_grocery` now refuses a `SPECIALTY_PRIMARIES` claim where the
name carries a chain `SUPERMARKET_BRANDS` already holds, and answers `unclassified` — two sources
disagree and nobody has settled it. Not `supermarket`: a name alone has never been allowed to put a
record in the weekly-shop layer. That cost 48 cells and moved no inclusion mask at **any integer
minute from 1 to 45**, so that record was nobody's nearest specialty grocer within a walk.

The other five needed decisions, which is ask 23:

| record | cells it answered | what it is |
|---|---:|---|
| `Save-A-Lot`, 1610 Martin Luther King Jr Blvd | 11,576 | discount supermarket chain |
| `Carolina Hemp Traders`, 213 S White St | 10,477 | hemp and CBD business |
| `Akea`, 900 Ridgefield Dr Ste 170 | 8,307 | health-and-nutrition company, 201–500 staff |
| `Aloe Verapol, Llc`, 6409 Fayetteville Rd | 6,258 | no listing found; "Verapol" is an aloe extract powder |
| `Save A Lot`, 812 Liberty St | 2,616 | second Save-A-Lot store, a different address |
| | **39,234** | **26.8% of the layer**, three of them in its top ten destinations |

Both Save-A-Lot records carry the chain's **own store pages**, which is why this was a chain
addition and not a guess. The three `organic_grocery_store` records were removed by id rather than
by dropping the taxonomy value, because `Earth Fare` is in that same bucket and is a real grocer.
They leave `grocery` as well, because none is a shop you can buy groceries in.

Removing all five cost the specialty layer 18,123 source-grid cells, 146,613 -> 128,490. So about
21,000 of the 39,234 cells found a further specialty grocer and the rest now have no answer within
the horizon.

## Known and not fixed

* **Nothing has rendered this bundle in a browser.** Five republishes now. Still the largest gap.
* **`measure_drawn_pixel.py` still probes `own_triangle_grocery_walk`**, not the layer a household
  opens with. It was regenerated here rather than retargeted, deliberately: retargeting changes
  every probe expectation and belongs in its own change, not inside a republish carrying two owner
  decisions.
* **A third `Save-A-Lot`, at 101 Reed St, is filed `drugstore`** and so sits outside the
  `grocery_store` hierarchy every grocery category selects on. The brand entry cannot reach it. If
  it is a real grocery store it needs an `INCLUDED_PLACE_IDS` decision, which nobody has made.
* **24 `symmetrise` call sites outside the tests** are on the old pattern, all walk-mode and
  correct today. The product builder guards correctly, so the published drive layers are sound.
* **The destination writer reloads its arrays between checking and stamping**, so a concurrent
  surface replacement would let it check one surface and stamp another. Found by inspection
  2026-11-30, no race reproduced.
* Carried from before: the 43 WEAK rows, three held bays, the pharmacy shortlist, FSQ promotion to
  the identity pass, a reading test with a non-technical person, one click of Auto-bench, one
  repeat walk of `band15min_pass-03`, the Apache §4(b) publication question, the band choice for
  §12 item 6, E1c's interval method and the exact-distance cap, the 30-second-unit encoding
  decision, 28 candidate destinations and 4 masked identities.

## Runbook

From `v2/`. **Use `.venv/Scripts/python.exe`, not `uv run`** — see
[[reference-a-stale-junitxml-reports-another-day]]. Roughly two minutes per surface and per
destination plane, two and a half per flag plane, on a warm graph cache.

```
.venv/Scripts/python.exe spikes/s2_building_weighted_coverage.py grocery walk
.venv/Scripts/python.exe spikes/s2_building_weighted_coverage.py grocery drive
.venv/Scripts/python.exe spikes/s2_building_weighted_coverage.py specialty_grocery walk

.venv/Scripts/python.exe scripts/persist_selected_destination.py --category grocery           --mode walk  --write-raster
.venv/Scripts/python.exe scripts/persist_selected_destination.py --category grocery           --mode drive --write-raster
.venv/Scripts/python.exe scripts/persist_selected_destination.py --category specialty_grocery --mode walk  --write-raster

.venv/Scripts/python.exe scripts/flag_restricted_routes.py --category grocery           --mode walk --write-raster
.venv/Scripts/python.exe scripts/flag_restricted_routes.py --category specialty_grocery --mode walk --write-raster

.venv/Scripts/python.exe scripts/export_published_layers.py
.venv/Scripts/python.exe scripts/measure_drawn_pixel.py        # the oracle, after the bundle moves
.venv/Scripts/python.exe scripts/write_s3_12_walked_cell.py    # the walked-cell record, likewise
.venv/Scripts/python.exe -m pytest
node spikes/g3-render/card_selftest.mjs
```

`supermarket` is deliberately absent: its selection did not move, and rebuilding it would have
destroyed the control that says so.

Suite **1,880 passed / 0 failed / 26 skipped**, plus **55 card checks**.
