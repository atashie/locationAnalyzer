---
title: "Ask 22: the eighth name-recovery proposal is a duplicate of a store we already publish"
date: 2026-11-30
status: refused and recorded; the removal question is open with the owner
---

# What happened

`recover_brandless_by_name.py` accepts **eight** place ids as supermarkets recovered from the
name field. `NAME_CONFIRMED_SUPERMARKETS` holds **seven**. The eighth,
`a2a12800-15dc-4554-a2bd-eeceab1e1fde`, named `The Fresh Market`, had never been ruled on.

I put it to the owner as ask 22 with a recommendation to apply it, on the reasoning that it was
*the same shape as ask 18* — a real chain store whose Overture `brand` field happened to be
empty. The owner approved it. Checking the record before applying it showed the recommendation
was wrong: **it is a duplicate record for a store this layer already publishes.**

It was not applied. The refusal is in `NAME_RECOVERY_REFUSED` in
`locfinder/places/grocery.py`, with the evidence, and the recovery script now consults that
table.

# The evidence

| | candidate `a2a12800` | published `2b6dba45` |
|---|---|---|
| name | The Fresh Market | The Fresh Market |
| address | 6661 Falls of Neuse Rd | **6325** Falls of Neuse Rd |
| Overture confidence | **0.439** | **0.99** |
| sources | one Meta/Facebook page | DAC at 1.0, Overture-signals at 1.0 |
| phone | +1 919 676 1239 | +1 919 872 8501 |
| host building | 962 m² | OSM `shop=supermarket` |
| in the supermarket layer | no | **already yes** |

**They stand 616.5 m apart**, measured in EPSG:32617 from the accepted places frame.

The chain's own store locator gives **6325** Falls of Neuse Rd as the address of its one Falls of
Neuse store, and the phone on that page is the one the published record carries. A reverse search
for the candidate's phone number found no listing at all. The candidate's 962 m² host is a unit,
not a full-size store; the 10,990 m² building 120 m away is the surrounding centre.

**The decisive evidence came from the review, not from me.** A Providence Group leasing brochure
for the 6661 unit states that Fresh Market **vacated it in May 2008 and relocated to 6325**. That
is direct evidence for what I had inferred from proximity and a confidence gap, and it changes the
reading from "probably a duplicate" to "a stale former-location record".

**And there is conflicting evidence, which belongs here rather than nowhere:** the chain's own
2026 recruitment page still gives 6661. One current page from the operator disagreeing is exactly
what would reopen this, so it is recorded with the rest.

Two Fresh Markets 616 m apart is still not a configuration this chain operates.

# Why both screens passed it

`recover_brandless_by_name.py` applies two screens, and this record clears both:

1. **The service-point screen** reads the name for words like *pickup* or *administration*. The
   name here is the plain chain name, so nothing fires.
2. **The footprint corroboration** asks whether a building over 650 m² stands within 120 m. The
   host unit is 962 m², which clears the floor on its own, and the centre next door is 10,990 m².

So the geometry says, correctly, *a building big enough to hold a supermarket is here*. That is a
different question from the one that mattered.

## The lesson, which is not about this record

**Corroboration answers "is something here", never "is this a different thing from that".** Both
screens are about a single record against the ground. Neither can see a second record 616 m away,
so neither can distinguish a new store from a second copy of a known one. No amount of
strengthening either screen would have caught this: the ground truth they consult is real, and a
real shopping centre stands at the candidate's point.

The module already records the shape of this gap, in its own words, about a different pair:

> two `Wal Mart` records share one 3,943 m² building. They are very probably duplicate records
> for one store. That is a de-duplication problem, not a classification one, and this table does
> not pretend to solve it.

That paragraph was right, and this is the first case where the unsolved problem would have changed
a published layer. **A name-plus-footprint derivation needs a third screen that compares the
candidate against records already accepted for the same chain.** That screen does not exist. Until
it does, every proposal from this script needs a human to ask "do we already have this store?",
and the refusal table is where the answer goes.

# What it would have cost

**236 cells** name this record as their selected destination in the switchable `grocery` walk
layer. That is what was measured, and it is worth being exact about what it is not: 616.5 m is the
distance between two POINTS, not a per-cell walking error, and no travel time has been recomputed
with the record removed, so **how much any cell's published minutes would move is unmeasured**. An
earlier draft of this note and of the refusal entry said these cells were told a shop stands 616 m
nearer than it does, which claimed a measurement nobody made; the 2026-11-30 review caught it.

What is clear is the direction. Admitting the record to `supermarket` would carry the same
unmeasured error into the layer a household opens with, and that is the defect class ask 14
removed when `Pet Dairy` and `Market at Colonnade Center` stopped answering 303 cells.

# A second hazard, found in the same run

`--emit` prints the **raw derivation**. The `DOUBT` paragraph on the ALDI entry, recording that
the store may have relocated from 4241 Louisburg Rd in 2019, was added by hand afterwards and is
**absent from the emitted block**. The workflow this module documents — run `--emit`, paste the
block — therefore deletes a judgement somebody made, silently.

Not repaired, because the right repair is for `--emit` to merge rather than replace, and that is a
change to the regeneration contract. Pinned instead:
`test_the_hand_added_doubt_on_the_aldi_entry_survives`. If a future paste drops it, the suite says
so.

# What is open

**Should `a2a12800` also leave the `grocery` layer?** Refusing the promotion stops it entering the
layer a household opens with. It still answers 236 cells in the switchable layer, with the same
616 m error. Removing it is a removal decision, and in this project removals are the owner's —
asks 14 and 15 were both owner decisions, and the four held farms exist precisely because removal
is never a side effect of a classification. It is in the owner asks.

# How to re-check this in one command

```
cd v2
uv run python scripts/recover_brandless_by_name.py --emit
```

Expect: the refusal gate firing once, **7 ACCEPTED**, and an emitted block identical to the seven
entries in `locfinder/places/grocery.py`. Before this change the same command printed 8 and a
block with an eighth entry.
