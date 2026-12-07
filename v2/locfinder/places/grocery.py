"""What a household means by "ten minutes from a grocery".

**Owner decision, 2026-11-17.** The default meaning is *"a supermarket you could do a weekly shop
at"*, with specialty grocers selectable separately or in combination. For the classification:
*"use big brands, and a curated list for the independents that we can build / add to over time."*

So membership is decided by **explicit tables and nothing else**. There is deliberately no
heuristic on the name, because the name and the brand are exactly where this data is worst. The 26
brands carried by the 541 open grocery records include:

* **Bitcoin Depot** -- on a place actually named *Casablanca Market*. The brand is the crypto ATM
  inside the shop.
* **Regency Centers** -- a shopping-centre REIT, on a place named *Market at Colonnade Center*.
  That is the mall, not a shop in it.
* **Pet Dairy** -- a dairy brand.
* **"Food Lion- Summersville, WV"** -- in North Carolina, on a place named *Food Line Distribution
  Center*. A distribution centre, misbranded, in the wrong state.
* **"Ray's Food Place"** -- a west-coast chain, on a place named *Ray's Supermarket*, which is a
  real local independent.

A rule that read any of those strings would get all of them wrong, in both directions. Hence tables.

**Narrowed 2026-11-18, and worth reading against the list above.** Every example in it is a case
where the **brand** is wrong and the **name** is right. So the refusal now applies to *parsing* a
name -- guessing what kind of shop it is from its words -- and not to *looking a name up in these
same tables*. See `chain_in_name` at the end of this module; 34 records with an empty `brand` carry
a chain name that `SUPERMARKET_BRANDS` already holds.

The tables are meant to grow. `CURATED_INDEPENDENT_SUPERMARKETS` is seeded with the independents
that are unambiguous from the data already held; everything else stays **`unclassified`**, which is
an honest answer and not a silent "no".
"""
from __future__ import annotations

#: Chains where a household can do a full weekly shop. Keyed on the Overture `brand` primary name.
SUPERMARKET_BRANDS = frozenset({
    "Food Lion", "Harris Teeter", "Lowes Foods", "Publix", "ALDI", "Lidl",
    "Family Fare", "Walmart", "Trader Joe's", "IGA", "Sprouts Farmers Market",
    "Whole Foods Market",
    # Full-service supermarkets serving a particular community. They are not "specialty" in the
    # sense that matters here -- you can do a weekly shop in them.
    "Compare Foods Apex",
    # Carrboro's co-op. One store, but a full grocery and the obvious weekly shop for its
    # neighbourhood.
    "Weaver Street Market",
    # OWNER ASK 9a, ANSWERED 2026-11-22: *"9a"*. Three real multi-store chains that the
    # uncorroborated screen surfaced because NOTHING in our sources could name them -- every
    # record of all three carries an EMPTY Overture brand field, so the brand route never saw
    # them, and the ones already in the `supermarket` layer got there by an OSM polygon matched
    # by id. Measured before adding: `grocery` 555 -> 555 and `supermarket` 242 -> 242, because
    # `classify_grocery` keys this table off the brand FIELD. What the entries change is that
    # `chain_in_name` can now read these chains out of a NAME, which is what feeds
    # `recover_brandless_by_name.py` and the corroboration gate of the uncorroborated screen.
    "Wegmans",
    # `The Fresh Market`, three words DELIBERATELY. A brand of `Fresh Market` also matches
    # `Las Carolinas Fresh Market` at 2107 Allendown Dr, Durham, which is a
    # `mexican_grocery_store` and a different shop.
    "The Fresh Market",
    # `Kroger`, the chain -- not `Kroger Store`, which is only what one Durham record is called.
    # Seventeen other Kroger-named records exist in the frame and none is in the published layer:
    # four check-cashing counters, three pharmacies, a sushi bar, a gas station. `Kroger Pharmacy`
    # is caught by `names_a_service_point` and `Jfe Sushi Bar In Kroger` by
    # `names_part_of_a_store`, which is what those two screens are for.
    "Kroger",
    # OWNER ASK 23, 2026-11-30: *"23) yes to both"*. A discount grocery chain, and a weekly shop
    # by the owner's own definition. It came up because publishing `specialty_grocery` for the
    # first time showed Overture filing BOTH its Triangle stores as `international_grocery_store`,
    # which put a discount supermarket in a layer labelled for specialty grocers.
    #
    # Both records carry the chain's OWN store pages, which is why this is a chain and not a
    # guess: `savealot.com/grocery-stores/durham-27701-60012` at 812 Liberty St and
    # `stores.save-a-lot.com/raleigh-nc` at 1610 Martin Luther King Jr Blvd. Two different
    # addresses, so two stores, not a duplicate pair.
    #
    # MEASURED BEFORE ADDING, the way ask 9a was: `grocery` 542 -> 542 and `supermarket`
    # 265 -> 265, because `classify_grocery` keys this table off the brand FIELD and no record in
    # the frame carries `Save-A-Lot` as a brand. What it changes is `chain_in_name`, so the two
    # records leave `specialty_grocery` for `unclassified` -- 31 -> 29. Entering `supermarket`
    # would need footprint corroboration and a review, which is `recover_brandless_by_name.py`'s
    # job and not this table's.
    #
    # One spelling, deliberately: `_normalise` turns both `Save-A-Lot` and `Save A Lot` into
    # `save a lot`, so a single entry reads both. `Savers`, the thrift chain, has three records in
    # the frame and does not collide -- `_contains_words` matches whole words.
    #
    # A THIRD record named `Save-A-Lot`, at 101 Reed St, is filed `drugstore` and is therefore
    # outside the `grocery_store` hierarchy every grocery category selects on. This entry cannot
    # admit it and does not try to. If it is a real grocery store, it needs an
    # `INCLUDED_PLACE_IDS` decision, which nobody has made.
    "Save-A-Lot",
    # NOT ADDED, and the fourth name in ask 9a: `Rowe's supermarket`. It is ONE record
    # (`3bc821c2`) whose address is the bare word "Raleigh" with no street, and it sits in the 78
    # uncorroborated because no source corroborates it. A table of chains is the wrong home for a
    # single independent; `CURATED_INDEPENDENT_SUPERMARKETS` by id is the right one, once there is
    # evidence the shop exists. Left for ask 9b.
})

#: Grocers people make a special trip to, for a particular range. Real shops; not a weekly shop.
SPECIALTY_BRANDS = frozenset({
    "Suvidha Indo-Pak Groceries", "Grand Asia Market", "Patel Brothers",
    "Fresh International Market Group", "Little India",
})

#: Brands that mean the record is not a shoppable grocery at all. These are data defects rather
#: than categories, and they are listed here so the grocery layer does not route a household to
#: a dairy plant, a mall, or a distribution centre.
NOT_A_GROCERY_BRANDS = frozenset({
    "Pet Dairy",                    # a dairy brand
    "Regency Centers",              # a shopping-centre REIT; the place is the mall
    "Food Lion- Summersville, WV",  # "Food Line Distribution Center" -- a depot, wrong state
})

#: Overture taxonomy primaries that declare themselves specialty without needing a brand.
SPECIALTY_PRIMARIES = frozenset({
    "mexican_grocery_store", "organic_grocery_store", "international_grocery_store",
    "indian_grocery_store", "korean_grocery_store", "asian_grocery_store",
})

#: Independent supermarkets, by Overture id, with why. **This list is meant to grow**: the owner
#: adds to it as independents are recognised. Seeded only with ones the held data makes
#: unambiguous.
CURATED_INDEPENDENT_SUPERMARKETS: dict[str, str] = {
    "f260ab10-ef18-42bf-8ace-865d6f674431":
        "Ray's Supermarket. Overture brands it 'Ray's Food Place', a west-coast chain that does "
        "not operate in North Carolina, so the brand is a bad match on a real local independent. "
        "Confidence 1.00 and the place name says Supermarket. Seeded 2026-11-17.",
    "d01fa46e-86cd-44ed-a3a4-57b5990990ba":
        "Tropicana Supermarket. Branded 'Tropicana Supermarket Greenville', with a city 130 km "
        "away in the brand string; the place itself is in the Triangle at confidence 0.98. A "
        "full-service Hispanic supermarket, which is a weekly shop. Seeded 2026-11-17.",
}


#: CHAIN supermarkets admitted by an owner decision, by Overture id, with the evidence each one
#: rests on. **Hand-curated and written by no script**, which a test asserts, and kept apart from
#: `NAME_CONFIRMED_SUPERMARKETS` because that table has a generator and this one does not.
#:
#: The warning that used to stand here -- that a judgement placed in `NAME_CONFIRMED_SUPERMARKETS`
#: or `OSM_CONFIRMED_SUPERMARKETS` "is erased the next time `recover_brandless_by_name.py` or
#: `prefill_from_osm.py` runs" -- was true of one table and one script, and is no longer true of
#: either. `prefill_from_osm.py` prints no table to paste at all; it writes a sheet. And
#: `recover_brandless_by_name.py --emit` now MERGES: an id already in `NAME_CONFIRMED_SUPERMARKETS`
#: comes back with the module's own text, a derivation that disagrees is reported for a person to
#: decide, and an id the derivation has stopped proposing is kept and named. It printed the raw
#: derivation until 2026-12-07, and the hand-added DOUBT paragraph on the ALDI entry was the
#: judgement that would have been deleted by following the documented workflow correctly.
#:
#: Kept apart from `CURATED_INDEPENDENT_SUPERMARKETS` because that table is for independents the
#: owner recognises one at a time. These are the opposite case: large chains whose Overture record
#: carries an EMPTY `brand` field, so every automatic route misses them while the name says Publix
#: or Walmart in plain sight.
#:
#: **Owner ask 18, 2026-11-23.** All three were already admitted to the published `grocery` layer
#: by an owner decision; `classify_grocery` returned `unclassified` for them, so when `supermarket`
#: became the layer a household opens with they fell out of it. Two Publix stores and a Walmart
#: Supercenter missing from a supermarket map is not defensible.
#:
#: **WHY NOT THE FOOTPRINT.** The first plan was to corroborate them with their host buildings.
#: That plan is dead, and finding out why produced the `UNSURVEYED` verdict: we hold NO BUILDING
#: DATA within 500 m of two of these three sites, and the nearest building of any size is 10.6 km
#: and 2.8 km away. The geometry cannot speak for or against them, so these entries rest on OSM and
#: on each chain's own store locator, which is what their inclusion reasons already carried.
CURATED_CHAIN_SUPERMARKETS: dict[str, str] = {
    "5074229c-e884-4097-8759-4308ddbab7e8":
        "Publix Super Market at Buffaloe Bend, 7330 Buffaloe Rd, Raleigh. Overture carries NO primary "
        "category and an EMPTY brand field, which is absence of information rather than a claim to be "
        "something else. Evidence: OSM carries 'Publix At Buffaloe Bend' at this site, recorded in "
        "`docs/experiments/audit/s3-7-destinations-to-check.csv`, and Publix's own locator lists store "
        "#1886 at this address with a grocery department. A Publix with a grocery department is a "
        "weekly shop by the owner's definition of 2026-11-17. THE FOOTPRINT SAYS NOTHING EITHER WAY: "
        "38 buildings stand within 500 m so the area IS covered, but nothing within 120 m clears the "
        "650 m2 floor -- this store's own footprint is missing from our data while its neighbours' are "
        "not. Nearest published grocery was 2,433.2 m, so it adds real coverage. Owner ask 18, "
        "2026-11-23.",
    "c7fee873-a3c5-4691-8b12-f2c76bb101b9":
        "Publix Super Market at Middle Creek Crossings, 16100 North Carolina 50, Garner. Overture "
        "carries NO primary category and an EMPTY brand field. Evidence: an OSM supermarket polygon "
        "sits 71.8 m away and Publix's own locator lists store #2031 at this address with a grocery "
        "department. THE FOOTPRINT CANNOT BE CONSULTED HERE AT ALL: we hold NO BUILDING DATA for this "
        "place -- the nearest building of ANY size is 10,606 m away and there are none within 500 m -- "
        "so the geometry supports no conclusion in either direction. Reading that absence as 'no "
        "supermarket stands here' is exactly the error the `UNSURVEYED` verdict was added to stop. "
        "Nearest published grocery 320.3 m. Owner ask 18, 2026-11-23.",
    "182dc975-ff2e-4be1-8811-0dc710b42547":
        "Walmart Supercenter, 805 Town Centre Blvd, Clayton. Overture primary=department_store, so "
        "outside the `grocery_store` hierarchy and invisible to the wedge, with an EMPTY brand field. "
        "Evidence: OSM `shop=supermarket` named 'Walmart Supercenter' at 6.6 m, and FSQ 'Walmart "
        "Supercenter' at 111.3 m with no closure recorded in the 2025-01-10 snapshot -- a 22-month-old "
        "absence of a closure, which is not a report that it is open, but the OSM tag is a positive "
        "record of a supermarket. THE FOOTPRINT CANNOT BE CONSULTED: we hold NO BUILDING DATA for this "
        "place, nearest building of ANY size 2,857 m, none within 500 m. A Walmart Supercenter is "
        "roughly 20,000 m2 of building, so that absence is a hole in our data and nothing about the "
        "site. Nearest published grocery 110.7 m. Owner ask 18, 2026-11-23.",
}


#: Records OSM independently confirms as `shop=supermarket`, seeded 2026-11-17 by
#: `scripts/prefill_from_osm.py` on the owner's instruction to "start with osm to
#: prefill". Admitted only where the evidence is unambiguous: OSM carries
#: `shop=supermarket`, the two names agree EXACTLY, and the feature is within 100 m.
#:
#: Kept apart from the hand-curated table above on purpose. These are a REGENERABLE
#: derivation from a dataset -- re-run the script against a newer OSM extract and the set
#: moves -- whereas a hand-curated entry is a judgement somebody made and should not be
#: silently overwritten by a data refresh.
#:
#: Two things a reader should know before trusting the whole table:
#:
#: * It recovers chains the BRAND tables miss entirely. Wegmans appears five times and is
#:   absent from `SUPERMARKET_BRANDS`, because those Overture records carry no brand at
#:   all; the same goes for six Food Lion records, two Lidl, an ALDI and a Trader Joe's.
#: * **The ethnic and international markets in here are the ones most likely to be
#:   disputed.** OSM tags Li Ming's Global Mart, Total Oriental Foods, Toyo Shokuhin,
#:   Harmony Mediterranean Market and friends as `shop=supermarket`. Some are genuinely a
#:   weekly shop; some are a special trip. The tag cannot tell them apart and neither can
#:   this script, so they are admitted on OSM's word and flagged here for the owner to
#:   strike any they disagree with.
OSM_CONFIRMED_SUPERMARKETS: dict[str, str] = {
    "18d18746-17c3-43e5-b274-2246eb402701":
        "ALDI -- OSM `shop=supermarket` named 'ALDI' at 16.1 m, names agree exactly.",
    "8120bde2-f007-49d8-ac6c-2a247082e592":
        "Bobbitt Grocery -- OSM `shop=supermarket` named 'Bobbitt Grocery' at 4.2 m, names agree exactly.",
    "cb3cd813-531c-48f3-9866-4288ca056163":
        "Durham Co-Op Grocery -- OSM `shop=supermarket` named 'Durham Co-op Market' at 11.3 m, names agree exactly.",
    "5426718a-c8eb-4d78-8e39-f493c65cf5ad":
        "Efland Supermarket -- OSM `shop=supermarket` named 'Efland Supermarket' at 4.9 m, names agree exactly.",
    "680bd93b-779d-4d00-8ef0-556625ffc747":
        "El Mandado Supermarket -- OSM `shop=supermarket` named 'El Mandado Supermarket' at 18.1 m, names agree exactly.",
    "2e3448ca-dc0e-491d-89c0-21a7b90a946c":
        "El Super Inc. -- OSM `shop=supermarket` named 'El Super' at 20.4 m, names agree exactly.",
    "92b2a1e9-19ff-456a-bdac-620db78f1786":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 9.0 m, names agree exactly.",
    "b1e61ea2-feae-4569-959d-3c7304353b45":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 0.0 m, names agree exactly.",
    "b5850e36-ffa4-4c97-9723-353cf9305f15":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 17.3 m, names agree exactly.",
    "b7e3fa6b-b24e-47d5-ba68-a425a14bc56b":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 0.0 m, names agree exactly.",
    "c2190603-0050-4ef8-bad6-8a9b38eb7f83":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 6.6 m, names agree exactly.",
    "e2dcd014-dcec-43e1-abe9-2b6656c8201f":
        "Food Lion -- OSM `shop=supermarket` named 'Food Lion' at 16.1 m, names agree exactly.",
    "4dd0b255-4049-4181-83a8-7f801c4cf989":
        "Harris Teeter -- OSM `shop=supermarket` named 'Harris Teeter' at 79.8 m, names agree exactly.",
    "2d7cfc39-c292-44dc-b7c0-5d2c83860321":
        "Interfood Plaza Supermarket -- OSM `shop=supermarket` named 'Interfood Plaza Supermarket' at 0.0 m, names agree exactly.",
    "d4993941-48a2-4de2-8545-0e8f7625bf3d":
        "Las Carolinas Supermarket -- OSM `shop=supermarket` named 'Las Carolinas Supermarket' at 15.2 m, names agree exactly.",
    "33cfcc33-53d2-435c-898b-dadd29fab06f":
        "Lidl -- OSM `shop=supermarket` named 'Lidl' at 0.0 m, names agree exactly.",
    "70ada52e-202a-4793-a4d5-08bd07d732a1":
        "Lidl -- OSM `shop=supermarket` named 'Lidl' at 0.0 m, names agree exactly.",
    "2605e7fa-3010-440f-be17-636538f2ff97":
        "The Fresh Market -- OSM `shop=supermarket` named 'The Fresh Market' at 0.0 m, names agree exactly.",
    "2b6dba45-4184-45ea-a387-246bdc12c796":
        "The Fresh Market -- OSM `shop=supermarket` named 'The Fresh Market' at 32.4 m, names agree exactly.",
    "53c1ff38-e72d-499d-885e-c7a9a3572245":
        "The Fresh Market -- OSM `shop=supermarket` named 'The Fresh Market' at 10.3 m, names agree exactly.",
    "7f8f13a4-0120-4d39-a04a-bf644e29fd6f":
        "The Fresh Market -- OSM `shop=supermarket` named 'The Fresh Market' at 3.6 m, names agree exactly.",
    "87c2282b-1f03-4070-95b9-16e2773be120":
        "The Fresh Market -- OSM `shop=supermarket` named 'The Fresh Market' at 18.0 m, names agree exactly.",
    "9c19bf7c-7ff9-4d56-abaa-8d82ecd119ae":
        "Trader Joe's -- OSM `shop=supermarket` named 'Trader Joe's' at 18.0 m, names agree exactly.",
    "ccff8ac5-0b7d-4ac7-8d5d-3a7f5e0fa768":
        "Walmart Neighborhood Market -- OSM `shop=supermarket` named 'Walmart Neighborhood Market' at 14.3 m, names agree exactly.",
    "63bcd4e0-16ce-49a7-a0c6-118a9551367f":
        "Wegmans -- OSM `shop=supermarket` named 'Wegmans' at 92.3 m, names agree exactly.",
    "88d010aa-d027-4f22-a194-79fa4fc606c4":
        "Wegmans -- OSM `shop=supermarket` named 'Wegmans' at 52.8 m, names agree exactly.",
    "e02d2023-cd17-4bc9-aa1f-04d6fc49c8f4":
        "Wegmans -- OSM `shop=supermarket` named 'Wegmans' at 16.1 m, names agree exactly.",
    "eabb0f08-e18a-45a4-85d0-c3dc67ce7793":
        "Wegmans -- OSM `shop=supermarket` named 'Wegmans' at 47.4 m, names agree exactly.",
}

#: Records OSM tags `shop=supermarket` that the owner has placed in **specialty** instead.
#:
#: Owner decision 2026-11-17: *"move to specialty, and note in documentaiton that we'll want to
#: revisit this decision later, and apply a more robust mechanism for categorization."*
#:
#: OSM's `shop=supermarket` is one tag doing two jobs. It is applied to a full-service
#: weekly-shop grocer and to a large ethnic or international market alike, and the tag cannot
#: separate them. Neither can a name. So the eight below are placed by hand, and the decision is
#: a judgement about what a household means rather than a fact about the data.
#:
#: **THIS IS EXPLICITLY A HOLDING POSITION.** The owner asked for it to be recorded as such. The
#: line being drawn here -- "you could do a weekly shop at it" -- is about the range a shop
#: carries, and nothing in Overture or OSM measures range. A more robust mechanism would need
#: something that does: floor area, aisle or department counts, a product-range signal from a
#: source that holds one, or simply asking people in the neighbourhood. Until then this table is
#: a list of calls somebody made, and it should be read that way.
#:
#: **The boundary is genuinely unclear and the two sides are listed so the line is visible.**
#: Four Hispanic full-service supermarkets were deliberately LEFT as supermarkets -- El Mandado
#: Supermarket, El Super, Interfood Plaza Supermarket and Las Carolinas Supermarket -- because
#: they are the same kind of shop as `Compare Foods`, which is already in `SUPERMARKET_BRANDS`.
#: Whether that line is in the right place is exactly what a revisit should test.
OSM_CONFIRMED_SPECIALTY: dict[str, str] = {
    "9b0928de-84cf-4e31-b13c-5b350862e10d":
        "Casablanca Market -- OSM `shop=supermarket` named 'Casablanca Market' at 9.9 m, names agree exactly.",
    "3e8bd78c-2e9c-4df2-8298-cba07a9eb5b1":
        "Harmony Mediterranean Market -- OSM `shop=supermarket` named 'Harmony Mediterranean Market' at 19.4 m, names agree exactly.",
    "e2c81dad-9c7b-470e-9309-d5dcc6d9919b":
        "International Foods -- OSM `shop=supermarket` named 'International Foods' at 14.0 m, names agree exactly.",
    "93963195-26f4-43e9-a83d-0fee5248132c":
        "Li Ming's Global Mart -- OSM `shop=supermarket` named 'Li Ming's Global Mart' at 22.3 m, names agree exactly.",
    "a129a3de-a492-4829-90e4-62deb5d56c54":
        "Nc International Grocery Store -- OSM `shop=supermarket` named 'NC International Grocery Store' at 13.1 m, names agree exactly.",
    "1c3c4e7b-c2b2-409f-9e59-2acde8033977":
        "Oriental Store of Raleigh -- OSM `shop=supermarket` named 'Oriental Store of Raleigh' at 34.3 m, names agree exactly.",
    "033f8604-b9e4-4f3a-a882-a294c71d04ca":
        "Total Oriental Foods -- OSM `shop=supermarket` named 'Total Oriental Foods' at 13.2 m, names agree exactly.",
    "54a8fe50-6043-4814-bca9-52ace122c4eb":
        "Toyo Shokuhin & Gifts -- OSM `shop=supermarket` named 'Toyo Shokuhin & Gifts' at 8.1 m, names agree exactly.",
}


#: Records whose Overture `brand` field is EMPTY but whose NAME carries a chain that
#: `SUPERMARKET_BRANDS` already holds, corroborated by a building big enough to be a supermarket.
#: Generated by `scripts/recover_brandless_by_name.py` on the owner's decision of 2026-11-18.
#:
#: **Kept apart from the hand-curated tables for the usual reason**: this is a REGENERABLE
#: DERIVATION -- re-run the script against newer data and the set moves -- whereas a curated entry
#: is a judgement somebody made and must not be silently overwritten by a refresh. Same footing as
#: `OSM_CONFIRMED_SUPERMARKETS`.
#:
#: **Two screens stand between a chain name and an entry here, and each exists because the data
#: broke the rule without it.** Eleven of the 33 candidates were refused as SERVICE POINTS -- nine
#: `Walmart Grocery Pickup and Delivery` and a `Weaver Street Market Administration`, several of
#: them sitting on the chain's own full-size footprint, so no geometric signal could have caught
#: them. Nine more were refused because NO BUILDING over 650 m2 stands within 120 m of them:
#: defunct stores, lockers or phantom rows, which the name alone would have promoted.
#:
#: **One entry is marginal and is left visible rather than quietly dropped:** a `Lowes Foods`
#: corroborated by an 837 m2 building, just over the floor and small for that chain. It may be a
#: point sitting on a neighbouring structure. The number is in the entry so it can be struck.
#:
#: **Also visible here: two `Wal Mart` records share one 3,943 m2 building.** They are very
#: probably duplicate records for one store. That is a de-duplication problem, not a
#: classification one, and this table does not pretend to solve it.
#:
#: Licence: the corroboration uses ODbL building footprints to classify a record in a PUBLISHED
#: layer, which makes that layer an ODbL-derived database and so share-alike. Authorised by the
#: owner 2026-11-18; the Buildings row in `docs/experiments/source-registry.md` was widened to say
#: so. Footprints themselves are still never republished.
NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {
    "1630d1dc-61cd-4764-bc2b-2da3ebd2f5af":
        "ALDI -- name carries 'ALDI', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 1,441 m2 building the point SITS INSIDE. **DOUBT, 2026-11-18:** the third review reports this address, 4241 Louisburg Rd, as an ALDI that RELOCATED to 6101 Capital Blvd in October 2019. Reporting confirms a Louisburg Road ALDI moving then, but no source ties the move to this street number, so the record may be stale rather than wrong. Its own 1,441 m2 host building does clear the floor. Left in with the doubt attached rather than dropped on an unconfirmed match -- it is in the owner asks.",
    "e59e353c-6e8b-4ca8-b727-e4df899ac824":
        "Brier Creek Walmart -- name carries 'Walmart', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 20,903 m2 building the point SITS INSIDE.",
    "ac8293ab-9579-45e9-8e1c-d8bcff094fe9":
        "Carlie C’s Iga -- name carries 'IGA', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 6,942 m2 building the point SITS INSIDE.",
    "d544275c-dfa4-42aa-8ee4-fb789444be83":
        "Food Lion -- name carries 'Food Lion', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 11,617 m2 building the point SITS INSIDE.",
    "dd182894-0561-4ab9-81a3-1e97f0f78ef2":
        "Harris Teeter -- name carries 'Harris Teeter', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 4,181 m2 building the point SITS INSIDE.",
    "28efacfc-ccaf-4eda-bbe5-580213dc3d77":
        "Harris Teeter Supermarkets -- name carries 'Harris Teeter', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 8,937 m2 building the point SITS INSIDE.",
    "8c644ec3-24e8-419a-a81f-90a3bc84d4c6":
        "Lowes Foods On Rowlock Way -- name carries 'Lowes Foods', which is already in SUPERMARKET_BRANDS, while the Overture `brand` field is EMPTY. Corroborated by the 7,056 m2 building the point SITS INSIDE.",
}


#: Name-recovery proposals that were EXAMINED AND REFUSED, with the reason.
#:
#: This table holds the record the derivation reaches and a person refused, so that the gap
#: between what `--emit` proposes and what the module holds reads as a decision rather than as an
#: oversight. Without it, the next person to run `--emit` closes the gap by pasting a block --
#: undoing a decision by following the documented workflow correctly. The module has already been
#: bitten once by a derivation that moved under a re-run.
#:
#: **The arithmetic that used to be written here is now a coincidence, so it has gone.** It said
#: "accepts eight ids; the table holds seven", and the eighth WAS this refusal. Measured
#: 2026-12-07, the run accepts eight again, and the eighth is now a different record: a
#: `Save-A-Lot` that ask 23 made reachable by putting the chain in `SUPERMARKET_BRANDS`. The
#: refused id is screened out before acceptance and is not among the eight at all. A count that
#: stays true for a new reason is worse than one that goes wrong, because nothing goes red.
#:
#: So this is a judgement about one record, kept where judgements go, next to the derivation it
#: overrides rather than inside it. A refusal here is NOT a removal: the record keeps answering
#: cells in the switchable `grocery` layer. It is refused entry to `supermarket`.
NAME_RECOVERY_REFUSED: dict[str, str] = {
    "a2a12800-15dc-4554-a2bd-eeceab1e1fde":
        "The Fresh Market at 6661 Falls of Neuse Rd, Raleigh -- a STALE FORMER-LOCATION record "
        "for a store this layer ALREADY PUBLISHES at its current address, not a second store. "
        "`2b6dba45` is The Fresh Market at 6325 Falls of Neuse Rd, 616.5 m away, already in "
        "OSM_CONFIRMED_SUPERMARKETS. "
        "THE EVIDENCE THAT SETTLES IT, found by the 2026-11-30 review and stronger than the "
        "proximity I first rested this on: a Providence Group leasing brochure for the 6661 unit "
        "states that Fresh Market VACATED it in May 2008 and relocated to 6325. The chain's own "
        "store locator now gives 6325, with the same phone the published record carries. "
        "CONFLICTING EVIDENCE, recorded because it is the one thing that would overturn this: "
        "the chain's own 2026 recruitment page still gives 6661. "
        "The two records differ the way a stale record and a current one do. This one carries "
        "confidence 0.439 from a single Meta/Facebook page and the phone +1 919 676 1239, for "
        "which a reverse search found no listing; the published one carries 0.99 from DAC and "
        "Overture-signals and the phone +1 919 872 8501. Its host building is 962 m2, a unit "
        "rather than a full-size store, and the 10,990 m2 building within 120 m is the "
        "surrounding centre -- which is exactly why the footprint screen passed it: the host "
        "cleared the 650 m2 floor and a large neighbour stood nearby. "
        "**REFUSED 2026-11-30.** The owner approved it the same day on a recommendation that "
        "called it the same shape as ask 18; it is not. Ask 18's three stores were real shops "
        "whose Overture `brand` field happened to be empty. "
        "WHAT IS MEASURED, stated as measured. 236 cells name this record as their selected "
        "destination in the `grocery` walk layer, and 616.5 m is the distance between the two "
        "POINTS. Neither is a per-cell error: no walking time has been recomputed with this "
        "record removed, so how much any cell's published minutes would move is UNMEASURED. An "
        "earlier version of this entry described these cells as being told a shorter walk by that "
        "margin, which claimed a measurement nobody made. Admitting the record would carry "
        "the same unmeasured error into the layer a household opens with. Whether it should also "
        "LEAVE the `grocery` layer is a separate decision, in the owner asks.",
}


#: Place ids that are a chain's own NON-RETAIL site: a production plant, a depot, a commissary.
#:
#: **Found by the third adversarial review, 2026-11-18** (P1-1), which caught the name recovery
#: promoting `Weaver Street Market, Inc` to `supermarket`. Nothing in this module could have
#: stopped it: the name carries no service-point word -- it is the co-op's real legal name -- and
#: the footprint it stood near is the largest building for 100 m.
#:
#: So this is a **judgement about one record**, kept where judgements go, and distinct from
#: `SERVICE_POINT_WORDS`, which is a word list. A site here is not a weekly shop no matter what
#: any later rule concludes about it, which is why `classify_grocery` consults it before the
#: tables and why the regeneration seam cannot re-open it.
NOT_A_WEEKLY_SHOP_SITES: dict[str, str] = {
    "1e99e399-b118-4d95-8c78-6770a47287c8":
        "Weaver Street Market, Inc at 437 Dimmocks Mill Rd Ste 10 -- the co-op's FOOD HOUSE, not "
        "a shop: a commercial kitchen, an NC Dept of Agriculture meat-processing plant (P-317), a "
        "bread and bagel bakery, a pastry bakery and warehousing, which delivers to the four "
        "shops twice a day. The Hillsborough SHOP is a different address. Our record says "
        "`operating_status: open`, and it is: as a supplier. This is the second wrong destination "
        "from this one site -- the `Weaver Street Market Administration` record at the same place "
        "was caught by SERVICE_POINT_WORDS, and this one walked straight past it.",
}


def _brand_name(record) -> str | None:
    brand = record.get("brand") if hasattr(record, "get") else None
    if brand is None:
        return None
    try:
        names = dict(brand).get("names")
        return (dict(names).get("primary") if names is not None else None)
    except Exception:
        return None


def _record_name(record) -> str:
    """The record's own primary name. Empty string when there is none, never `None`.

    Separate from `_brand_name`: the whole point of the chain-name screen is that the BRAND field
    is empty on exactly the records that need screening.
    """
    names = record.get("names") if hasattr(record, "get") else None
    if names is None:
        return ""
    try:
        return str(dict(names).get("primary") or "")
    except Exception:
        return ""


def _primary(record) -> str | None:
    tax = record.get("taxonomy") if hasattr(record, "get") else None
    if tax is None:
        return None
    try:
        return dict(tax).get("primary")
    except Exception:
        return None


def classify_grocery(record, consult_name_table: bool = True) -> str:
    """One of `supermarket`, `specialty`, `not_a_grocery`, `unclassified`.

    `consult_name_table=False` answers the question **without**
    `NAME_CONFIRMED_SUPERMARKETS`, which only `recover_brandless_by_name.py` needs. That script
    picks its candidates by asking which records are still `unclassified`, so once it has written
    its own answers into that table it stops seeing them: the third review measured **20
    candidates where there should be 33**, meaning `--emit` would print a table missing all 13
    recoveries and the documented regeneration workflow would silently delete them. A derivation
    that erases itself on re-run is not regenerable, whatever its commit message says.

    `unclassified` is the answer for the records that carry no brand and are on none of the
    tables -- 323 when this was written, fewer now that OSM and the name recovery have taken
    their share. It is deliberately NOT `supermarket` -- that would put a corner shop in the
    weekly-shop layer -- and deliberately NOT `specialty` either, because nobody has looked at
    them and asserting a category nobody checked is how "Roofing Inc." became a grocery.
    """
    place_id = str(record.get("id"))
    # Before anything else: a site ruled out on its identity cannot be argued back in by a brand,
    # a name or a footprint. The Food House carries the co-op's own brand name.
    if place_id in NOT_A_WEEKLY_SHOP_SITES:
        return "not_a_grocery"
    brand = _brand_name(record)
    if brand in NOT_A_GROCERY_BRANDS:
        return "not_a_grocery"
    if brand in SUPERMARKET_BRANDS:
        return "supermarket"
    if place_id in OSM_CONFIRMED_SPECIALTY:
        return "specialty"
    if (
        place_id in CURATED_INDEPENDENT_SUPERMARKETS
        # Not behind `consult_name_table`. That flag exists so the name-recovery script can ask
        # what the answer would be WITHOUT its own output; a hand-curated decision is not that
        # script's output, and hiding it behind the flag would have the script re-propose these
        # three records on every run for ever.
        or place_id in CURATED_CHAIN_SUPERMARKETS
        or place_id in OSM_CONFIRMED_SUPERMARKETS
        or (consult_name_table and place_id in NAME_CONFIRMED_SUPERMARKETS)
    ):
        return "supermarket"
    if brand in SPECIALTY_BRANDS:
        return "specialty"
    if _primary(record) in SPECIALTY_PRIMARIES:
        # `SPECIALTY_PRIMARIES` is the one membership rule in this module that trusts Overture's
        # own `taxonomy.primary` field instead of an explicit table, and the field is wrong about
        # chains. Measured 2026-11-30, when `specialty_grocery` was published for the first time:
        # a `Food Lion` at 55 Ford Meadows Dr arrives as `international_grocery_store` with
        # confidence 0.99 and an EMPTY brand field. 18 of the 32 selected records rest on this
        # field alone.
        #
        # So the field's claim is refused where the NAME carries a chain that
        # `SUPERMARKET_BRANDS` already holds. That is a lookup in the SAME EXPLICIT TABLE the
        # brand field is looked up in -- permitted by the owner's ruling of 2026-11-18 -- and not
        # a heuristic about what kind of shop a name describes.
        #
        # The answer is `unclassified`, NOT `supermarket`. A name alone has never been allowed to
        # put a record in the weekly-shop layer; `NAME_CONFIRMED_SUPERMARKETS` needs footprint
        # corroboration and a review on top. `unclassified` says what is true: two sources
        # disagree and nobody has settled it. The record stays in `grocery`, which applies no
        # class filter, and leaves `specialty`.
        #
        # Its reach is exactly the table's. `Save-A-Lot`, filed the same way at two real stores,
        # is not in `SUPERMARKET_BRANDS` and is not caught -- adding a chain stays a decision.
        if chain_in_name(_record_name(record)) is None:
            return "specialty"
        return "unclassified"
    return "unclassified"
# ----------------------------------------------------------------------------------------------
# Reading the chain out of the NAME, when the `brand` field is empty.
#
# Owner decision 2026-11-18: the instruction above is NARROWED, not reversed.
#   * still refused: parsing a name to guess what KIND of shop something is;
#   * now allowed:   looking a name up in the SAME EXPLICIT TABLE the brand is looked up in.
#
# The case for it is in the paragraph above, read again: `Bitcoin Depot` is branded onto a place
# NAMED `Casablanca Market`; `Ray's Food Place` onto `Ray's Supermarket`; `Food Lion-
# Summersville, WV` onto `Food Line Distribution Center`. Every example given for distrusting this
# data is one where the BRAND is wrong and the NAME is right.
#
# Measured: 34 of the 272 unclassified brandless grocery records carry a chain name with an empty
# `brand`, so this is roughly an eighth of that blocker and none of it is new judgement.
# ----------------------------------------------------------------------------------------------

#: Words that mean the record is a place the chain OPERATES rather than a place you can shop.
#:
#: **This list is a heuristic, and saying otherwise was an overstatement.** Chain membership
#: below is a lookup -- an explicit table, edited deliberately. *This* is a word list chosen by
#: reading 34 rows, and the third review produced a real business it rejects wrongly:
#: `Norseman IGA and Post Office` is a combined supermarket and post office, refused here for the
#: word `office`. The review looked for a local false rejection among the current candidates and
#: found none, so this is a limit rather than a present defect -- but "a lookup, not a heuristic"
#: describes `chain_in_name` and not the classifier it is part of.
#:
#: **This screen is not optional and footprint evidence cannot replace it.** Nine of the 34 are
#: `Walmart Grocery Pickup and Delivery`, and several sit on the Supercenter's own 20,000 m2
#: footprint -- so every geometric signal says "supermarket" and only the name says "collection
#: bay". `Weaver Street Market Administration` is the same shape: an office, on the same site as
#: the shop, which the destination audit has already seen chosen as a destination.
SERVICE_POINT_WORDS = frozenset({
    "pickup", "delivery", "administration", "distribution", "warehouse", "depot",
    "corporate", "office", "headquarters", "pharmacy", "fuel", "vision", "photo",
})

#: Two-word forms of the above, matched on the normalised string.
SERVICE_POINT_PHRASES = ("pick up",)

#: Alternative SPELLINGS of a brand already in `SUPERMARKET_BRANDS`, normalised, mapped to the
#: table entry they mean.
#:
#: This replaces a whole-string comparison that the third review broke in one line: it tested
#: `"walmart" == collapsed(name)`, so `Wal Mart` matched and **`Wal Mart Supercenter` matched
#: nothing** -- nor did `Wal-Mart Supercenter`, which is the common historical spelling. Any
#: descriptive suffix defeated it.
#:
#: An explicit table rather than an "ignore the spaces" rule, for the same reason
#: `SUPERMARKET_BRANDS` is explicit: ignoring spaces would make `Food Li on` a Food Lion. Adding a
#: spelling stays a decision, and a test asserts every alias here names a brand that really is in
#: the table.
BRAND_NAME_ALIASES: dict[str, str] = {
    "wal mart": "Walmart",
}


def _normalise(name: str) -> str:
    """Lowercase, and every run of non-alphanumerics becomes one space.

    Punctuation is where these names differ most: `Carlie C's Iga` arrives with a mangled
    apostrophe, `Wal Mart` and `Walmart` are the same chain, `Weaver Street Market, Inc` carries a
    comma. Collapsing all of it means the comparison is about words.
    """
    spaced = "".join(ch if ch.isalnum() else " " for ch in (name or "").lower())
    return " ".join(spaced.split())


def _contains_words(haystack: str, needle: str) -> bool:
    """Whole-word containment on two already-normalised strings.

    Whole words, not substrings: `IGA` is three letters and would otherwise match inside
    `Rigaud`, and `ALDI` inside `Aldine`.
    """
    if not needle:
        return False
    return f" {needle} " in f" {haystack} "


def chain_in_name(name: str) -> str | None:
    """The `SUPERMARKET_BRANDS` entry named in this place's name, or `None`.

    Only that table is consulted, which is the whole point: `Kroger` and `Wegmans` trade in this
    metro and are **not** in it, so a record called `Kroger Store` matches nothing until somebody
    edits the table. Adding a chain stays a decision, not a side effect of a name.

    The longest match wins, so `Weaver Street Market` is preferred over any shorter entry that
    happens to be inside it. `BRAND_NAME_ALIASES` is searched with the brands, so `Wal Mart` and
    `Wal-Mart Supercenter` reach `Walmart` while `Food Li on` reaches nothing.

    **This function is the lookup.** `names_a_service_point` and the footprint screen are
    heuristics, so "a lookup, not a heuristic" is true of this and not of the classifier.

    This reports the match even when the record is a service point; `names_a_service_point` is the
    separate screen, so that a sheet can show both the chain and the reason it was skipped.
    """
    hay = _normalise(name)
    if not hay:
        return None
    # Aliases are searched alongside the brands, longest spelling first, so that a longer match
    # still wins: `Wal Mart` must not be beaten by a shorter brand that sits inside the name.
    spellings = [(_normalise(b), b) for b in SUPERMARKET_BRANDS]
    spellings += [(alias, brand) for alias, brand in BRAND_NAME_ALIASES.items()]
    for needle, brand in sorted(spellings, key=lambda pair: len(pair[0]), reverse=True):
        if _contains_words(hay, needle):
            return brand
    return None


def names_a_service_point(name: str) -> bool:
    """True when the name says this is a collection point, office, depot or counter.

    A household sent to a grocery pickup bay has been sent to the wrong place, and no geometry
    distinguishes the bay from the shop it is bolted to.
    """
    hay = _normalise(name)
    if any(phrase in f" {hay} " for phrase in (f" {p} " for p in SERVICE_POINT_PHRASES)):
        return True
    return any(_contains_words(hay, word) for word in SERVICE_POINT_WORDS)


#: Words that, standing beside a brand this project holds, name something INSIDE or ATTACHED TO a
#: store rather than the store itself.
#:
#: **Read off the data, not invented.** Every word here appears in `fsq_os_places_2025-01-10` in a
#: name that `chain_in_name` resolves to a brand, and a test asserts that. The list came from
#: counting the words that occur beside a brand in that snapshot and keeping the ones that are not
#: a shop: `Walmart Garden Center` (24 rows), `Walmart Bakery` (23), `Walmart Auto Care Centers`,
#: `Lowes Foods Gas Station`, `The Bar At Harris Teeter`, `Harris Teeter Parking Lot`,
#: `Presto! ATM at Publix`, `Wal-Mart DC` -- and `Wal-Mart's Shitter`, which is a real row in a
#: real snapshot and would otherwise have been admissible evidence that a Walmart trades.
#:
#: **Witnessed-only is a deliberate limit and it cuts the unsafe way.** A future snapshot naming a
#: `Walmart Deli` would not be caught here, and a department that corroborates a store is a wrong
#: ADDITION, which is the harmful direction. What covers that gap is not a longer guess: it is that
#: the screen writes the NAME of the record it accepted as support into its sheet, which is how
#: these eight words were found in the first place.
STORE_PART_WORDS = frozenset({
    "garden", "bakery", "auto", "care", "gas", "bar", "parking", "lot", "atm", "dc", "shitter",
})


def names_part_of_a_store(name: str) -> bool:
    """True when the name is a brand we hold PLUS a word naming a part of the store.

    The distinction from `names_a_service_point` is the brand, and it is load-bearing in both
    directions. That function is brand-independent, because a `Grocery Pickup` is a bay whoever
    runs it. This one requires the brand, because a **standalone** bakery is a real shop and
    `Sunrise Bakery` must stay one -- only `Walmart Bakery` is a counter.

    **The sixth adversarial pass found this missing in both directions at once.** An open
    `Walmart Vision & Glasses` beside a closed `Walmart Supercenter` was read as the store trading
    on, and a closed `Walmart Garden Center` was read as the store having shut. A part of a shop is
    evidence about that part. It is not evidence about the shop.
    """
    if chain_in_name(name) is None:
        return False
    hay = _normalise(name)
    return any(_contains_words(hay, word) for word in STORE_PART_WORDS)
