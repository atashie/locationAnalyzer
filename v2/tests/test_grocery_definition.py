"""What a household means by "ten minutes from a grocery".

Owner decision, 2026-11-17: *"the general meaning should default to 'a supermarket you could do a
weekly shop at'"*, with specialty grocers selectable separately or in combination; and for the
classification, *"use big brands, and a curated list for the independents that we can build / add
to over time."*

So membership is decided by two explicit tables and nothing else. No heuristic on the name, because
the name is exactly where this data is worst: the 26 brands in the open grocery set include
**Bitcoin Depot**, **Regency Centers** (a shopping-centre REIT), **Pet Dairy**, and a
**"Food Lion- Summersville, WV"** — in North Carolina.
"""
import geopandas as gpd
import pytest
from shapely.geometry import Point

from locfinder.places.grocery import (CURATED_INDEPENDENT_SUPERMARKETS, NOT_A_GROCERY_BRANDS,
                                      SPECIALTY_BRANDS, SUPERMARKET_BRANDS, classify_grocery)


def rec(brand=None, place_id="x", primary="grocery_store"):
    return {"id": place_id,
            "brand": ({"names": {"primary": brand}} if brand else None),
            "taxonomy": {"primary": primary, "hierarchy": ["grocery_store"]}}


def test_the_big_chains_are_supermarkets():
    for b in ("Food Lion", "Harris Teeter", "Lowes Foods", "Publix", "ALDI", "Lidl",
              "Trader Joe's", "Whole Foods Market", "Walmart"):
        assert classify_grocery(rec(brand=b)) == "supermarket", b


def test_specialty_brands_are_not_supermarkets():
    for b in ("Patel Brothers", "Grand Asia Market", "Suvidha Indo-Pak Groceries"):
        assert classify_grocery(rec(brand=b)) == "specialty", b


def test_a_brand_naming_a_non_grocery_BUSINESS_is_rejected():
    """A property REIT on a place named 'Market at Colonnade Center' -- that is the mall, not a
    shop in it -- a dairy brand on a place named 'Pet Dairy', and a misbranded depot."""
    for b in ("Regency Centers", "Pet Dairy", "Food Lion- Summersville, WV"):
        assert classify_grocery(rec(brand=b)) == "not_a_grocery", b


def test_a_brand_naming_a_VENDOR_INSIDE_the_shop_is_not_a_rejection():
    """'Bitcoin Depot' is the crypto ATM standing in a place actually named *Casablanca Market*.

    The brand is junk; the shop may be a perfectly real grocery. Rejecting on it would delete a
    business because of a machine in its corner, so the record falls through to `unclassified`
    and waits for somebody to look at it. The distinction that matters is whether the brand names
    the BUSINESS AT THAT ADDRESS or merely something standing inside it.
    """
    assert classify_grocery(rec(brand="Bitcoin Depot")) == "unclassified"


def test_an_unbranded_record_is_unclassified_until_somebody_curates_it():
    """323 of 541 carry no brand. The owner's rule is a curated list, so the honest default for a
    record nobody has looked at is 'unclassified' -- NOT 'supermarket' and NOT 'specialty'."""
    assert classify_grocery(rec(brand=None, place_id="never-seen")) == "unclassified"


def test_a_curated_independent_is_a_supermarket():
    assert CURATED_INDEPENDENT_SUPERMARKETS, "the curated list is empty"
    some_id = next(iter(CURATED_INDEPENDENT_SUPERMARKETS))
    assert classify_grocery(rec(brand=None, place_id=some_id)) == "supermarket"


def test_every_curated_independent_records_why():
    for place_id, reason in CURATED_INDEPENDENT_SUPERMARKETS.items():
        assert len(place_id) == 36, f"{place_id!r} is not an Overture uuid"
        assert len(reason) > 30, f"{place_id} has no usable reason: {reason!r}"


def test_a_specialty_taxonomy_primary_is_specialty_even_without_a_brand():
    """The 18 records carrying `mexican_grocery_store` and friends are self-declaring."""
    assert classify_grocery(rec(brand=None, primary="mexican_grocery_store")) == "specialty"
    assert classify_grocery(rec(brand=None, primary="organic_grocery_store")) == "specialty"


def test_the_three_brand_tables_do_not_overlap():
    assert not (SUPERMARKET_BRANDS & SPECIALTY_BRANDS)
    assert not (SUPERMARKET_BRANDS & NOT_A_GROCERY_BRANDS)
    assert not (SPECIALTY_BRANDS & NOT_A_GROCERY_BRANDS)


def test_select_target_supermarket_returns_only_supermarkets():
    from locfinder.places.categories import select_target
    tax = {"primary": "grocery_store", "hierarchy": ["grocery_store"]}
    spec = {"primary": "mexican_grocery_store", "hierarchy": ["grocery_store"]}
    g = gpd.GeoDataFrame(
        {"id": ["a", "b", "c"],
         "taxonomy": [tax, spec, tax],
         "brand": [{"names": {"primary": "Food Lion"}}, None,
                   {"names": {"primary": "Bitcoin Depot"}}]},
        geometry=[Point(0, 0), Point(1, 0), Point(2, 0)], crs="EPSG:32617")
    assert list(select_target(g, "supermarket")["id"]) == ["a"]


def test_grocery_still_means_what_it_meant():
    """The published layer is built from `grocery`, and changing its meaning silently would
    change every published grocery number without a rebuild saying so."""
    from locfinder.places.categories import select_target
    tax = {"primary": "grocery_store", "hierarchy": ["grocery_store"]}
    spec = {"primary": "mexican_grocery_store", "hierarchy": ["grocery_store"]}
    g = gpd.GeoDataFrame(
        {"id": ["a", "b"], "taxonomy": [tax, spec], "brand": [None, None]},
        geometry=[Point(0, 0), Point(1, 0)], crs="EPSG:32617")
    assert sorted(select_target(g, "grocery")["id"]) == ["a", "b"]


# ---------------------------------------------------------------- closures

def test_the_confirmed_kroger_closure_is_excluded():
    """Overture-signals at confidence 1.0, and OSM shows a Harris Teeter operating at that spot."""
    from locfinder.places.exclusions import EXCLUDED_PLACE_IDS
    assert any("Kroger" in r for r in EXCLUDED_PLACE_IDS.values())


#: Held on 2026-11-17, then removed under owner ask 15 on 2026-11-23 for a different and stronger
#: reason. Named here so the table shrinking from eight to seven is a fact a test knows, not a
#: number that moved.
SUPERSEDED_PENDING_CLOSURES = (
    "4f318935-7d66-4a5e-833a-1131fdf4b4fe",   # Longview Poole Road -- a municipal asset record
    "dc09b073-d0ac-4141-8275-3127c748878d",   # Roofing Inc. -- a roofing contractor
)


def test_the_registry_closures_are_pending_not_applied():
    """BrightQuery is a business registry. A deregistered entity is not a closed storefront, so
    these are recorded for triage and deliberately NOT removed.

    Six, not the original eight. `Longview Poole Road` and `Roofing Inc.` left the layer under ask
    15, on what the records ARE rather than on whether a registry entity deregistered. A record
    cannot be both held and removed, and the next test asserts both supersessions are written down
    rather than the count merely being smaller.
    """
    from locfinder.places.exclusions import EXCLUDED_PLACE_IDS, PENDING_CLOSURES
    assert len(PENDING_CLOSURES) == 6, f"{len(PENDING_CLOSURES)} pending, expected 6"
    for place_id, reason in PENDING_CLOSURES.items():
        assert place_id not in EXCLUDED_PLACE_IDS, f"{place_id} is pending AND excluded"
        assert "BrightQuery" in reason, f"{place_id} does not record its source"


def test_the_superseded_hold_is_recorded_and_not_merely_dropped():
    """A table that quietly loses a row has lost the decision with it. The record must be out of
    the pending table, in the excluded table, and its history must still be readable."""
    import inspect

    from locfinder.places import exclusions
    from locfinder.places.exclusions import EXCLUDED_PLACE_IDS, PENDING_CLOSURES

    for place_id in SUPERSEDED_PENDING_CLOSURES:
        assert place_id not in PENDING_CLOSURES, place_id
        assert place_id in EXCLUDED_PLACE_IDS, place_id
    module = inspect.getsource(exclusions)
    assert "SIX REMAIN" in module, "the supersessions are not recorded beside the table"
    note = module.split("SIX REMAIN")[1][:3000]
    assert note.count("BrightQuery") >= 2, (
        "the note does not keep what BrightQuery asserted for both records")
    for place_id in SUPERSEDED_PENDING_CLOSURES:
        assert place_id in note, f"{place_id} is not named in the supersession note"
# ----------------------------------------------------------------------------------------------
# Owner ask 18, 2026-11-23: the three admitted chain stores the automatic routes cannot see.

#: Owner admissions that classified as `unclassified` until this table existed, so they were
#: selected into `grocery` and dropped from `supermarket`.
ASK_18_IDS = {
    "5074229c-e884-4097-8759-4308ddbab7e8": "Publix Super Market at Buffaloe Bend",
    "c7fee873-a3c5-4691-8b12-f2c76bb101b9": "Publix Super Market at Middle Creek Crossings",
    "182dc975-ff2e-4be1-8811-0dc710b42547": "Walmart Supercenter",
}


def test_each_ask_18_record_is_a_supermarket():
    """Not `unclassified`. The default layer is the one a household opens with, and these are a
    Publix, a Publix and a Walmart Supercenter."""
    from locfinder.places.grocery import CURATED_CHAIN_SUPERMARKETS, classify_grocery

    for place_id, name in ASK_18_IDS.items():
        assert place_id in CURATED_CHAIN_SUPERMARKETS, name
        assert classify_grocery({"id": place_id}) == "supermarket", name


def test_the_curated_chain_table_is_not_consulted_through_the_name_flag():
    """`classify_grocery(consult_name_table=False)` exists so `recover_brandless_by_name.py` can
    ask what the answer would be WITHOUT its own output, which is how it keeps finding its
    candidates after writing them down. A hand-curated decision is not that script's output and
    must survive the flag being off -- otherwise the recovery script would keep re-proposing these
    three forever."""
    from locfinder.places.grocery import classify_grocery

    for place_id, name in ASK_18_IDS.items():
        assert classify_grocery({"id": place_id}, consult_name_table=False) == "supermarket", name


def test_the_curated_chain_table_is_written_by_no_script():
    """It is a judgement, not a derivation. `NAME_CONFIRMED_SUPERMARKETS` is regenerated by
    `recover_brandless_by_name.py` and `OSM_CONFIRMED_SUPERMARKETS` by `prefill_from_osm.py`, so an
    entry in either is erased by the next data refresh. This asserts no script under `scripts/`
    emits this table's name, which is what "curated" has to mean to be worth anything."""
    import pathlib

    scripts = pathlib.Path(__file__).resolve().parents[1] / "scripts"
    writers = [p.name for p in sorted(scripts.glob("*.py"))
               if "CURATED_CHAIN_SUPERMARKETS" in p.read_text(encoding="utf-8")]
    assert writers == [], f"a script emits the curated table: {writers}"


def test_every_ask_18_entry_names_its_own_evidence():
    """A host building is NOT available for two of the three -- our data holds nothing within
    10.6 km and 2.8 km. So each entry has to name what it actually rests on, and a reader must be
    able to re-check it without this module."""
    from locfinder.places.grocery import CURATED_CHAIN_SUPERMARKETS

    for place_id in ASK_18_IDS:
        reason = CURATED_CHAIN_SUPERMARKETS[place_id]
        assert len(reason) > 120, reason
        assert "2026-11-23" in reason, f"{place_id} does not date the decision"
        assert "OSM" in reason, f"{place_id} does not name the OSM evidence"
        # The footprint may be MENTIONED, but only to say it cannot settle the question -- never
        # as support. For two of the three there is no building data at all; for the third the
        # area is covered and only this store's own footprint is missing. Demanding the phrase
        # "no building data" from all three, as a first draft of this test did, would have forced
        # a false statement into the Buffaloe Bend entry, where 38 buildings stand within 500 m.
        lowered = reason.lower()
        if "footprint" in lowered:
            assert ("says nothing" in lowered or "cannot be consulted" in lowered), reason
        assert "corroborated by" not in lowered, f"{place_id} offers the geometry as support"


def test_the_curated_chain_table_does_not_overlap_the_regenerable_ones():
    """The same id in a curated table and a regenerable one is a contradiction waiting for a data
    refresh to resolve it in the wrong direction."""
    from locfinder.places.grocery import (CURATED_CHAIN_SUPERMARKETS,
                                          CURATED_INDEPENDENT_SUPERMARKETS,
                                          NAME_CONFIRMED_SUPERMARKETS,
                                          OSM_CONFIRMED_SUPERMARKETS)

    curated = set(CURATED_CHAIN_SUPERMARKETS)
    assert not (curated & set(NAME_CONFIRMED_SUPERMARKETS))
    assert not (curated & set(OSM_CONFIRMED_SUPERMARKETS))
    assert not (curated & set(CURATED_INDEPENDENT_SUPERMARKETS))
# ----------------------------------------------------------------------------------------------
# Ask 22, 2026-11-30: the eighth name-recovery proposal, examined and REFUSED.

#: The id `recover_brandless_by_name.py` accepts and the owner-reviewed table does not hold.
ASK_22_ID = "a2a12800-15dc-4554-a2bd-eeceab1e1fde"

#: The record it duplicates, already published as a supermarket on OSM evidence.
ASK_22_DUPLICATE_OF = "2b6dba45-4184-45ea-a387-246bdc12c796"


def test_the_eighth_name_recovery_proposal_is_refused_and_the_entry_carries_the_evidence():
    """`recover_brandless_by_name.py` accepts EIGHT ids; the table holds seven. The eighth is a
    duplicate record for a store already in the layer, so the gap is a decision, not an oversight,
    and it has to be written down where the next reader of the script will find it.

    A reader must be able to re-check the refusal without this module, so the entry names the
    record it duplicates, how far apart they are, and what each one rests on.
    """
    from locfinder.places.grocery import NAME_RECOVERY_REFUSED

    reason = NAME_RECOVERY_REFUSED[ASK_22_ID]
    assert "2026-11-30" in reason, "the refusal is not dated"
    assert ASK_22_DUPLICATE_OF[:8] in reason, "the refusal does not name the record it duplicates"
    assert "616" in reason, "the refusal does not say how far apart the two records are"
    assert "6325" in reason and "6661" in reason, "the refusal does not contrast the addresses"
    assert "0.44" in reason or "0.439" in reason, "the refusal does not give the confidence"
    # The 2026-11-30 review found evidence that outranks the proximity this refusal first rested
    # on, and conflicting evidence that has to travel with it. Both are pinned: a refusal resting
    # on the weaker argument alone is one a future reader can reasonably overturn.
    assert "2008" in reason, "the refusal does not carry the relocation evidence"
    assert "CONFLICTING EVIDENCE" in reason, (
        "the refusal does not record the chain's own 2026 page still giving the old address")
    # And the overstated sentence must not come back. 616 m is the distance between two POINTS.
    assert "616 m nearer" not in reason, (
        "the refusal claims a per-cell walking error that was never measured")
    assert "UNMEASURED" in reason, "the refusal does not say which part is unmeasured"


def test_a_refused_proposal_reaches_none_of_the_supermarket_tables():
    """The whole point of recording a refusal is that the id cannot arrive by another door."""
    from locfinder.places.grocery import (CURATED_CHAIN_SUPERMARKETS,
                                          CURATED_INDEPENDENT_SUPERMARKETS,
                                          NAME_CONFIRMED_SUPERMARKETS,
                                          NAME_RECOVERY_REFUSED,
                                          OSM_CONFIRMED_SPECIALTY,
                                          OSM_CONFIRMED_SUPERMARKETS)

    refused = set(NAME_RECOVERY_REFUSED)
    assert refused, "the refusal table is empty"
    for name, table in (("NAME_CONFIRMED_SUPERMARKETS", NAME_CONFIRMED_SUPERMARKETS),
                        ("OSM_CONFIRMED_SUPERMARKETS", OSM_CONFIRMED_SUPERMARKETS),
                        ("CURATED_CHAIN_SUPERMARKETS", CURATED_CHAIN_SUPERMARKETS),
                        ("CURATED_INDEPENDENT_SUPERMARKETS", CURATED_INDEPENDENT_SUPERMARKETS),
                        ("OSM_CONFIRMED_SPECIALTY", OSM_CONFIRMED_SPECIALTY)):
        overlap = refused & set(table)
        assert not overlap, f"a refused id is also in {name}: {sorted(overlap)}"


def test_the_refused_proposal_still_classifies_as_unclassified_not_a_supermarket():
    """Refusing the PROMOTION is not the same as removing the record, and this says which one
    happened. The record keeps answering cells in the switchable `grocery` layer exactly as it did
    before; what it does not do is enter the layer a household opens with. Removing it from
    `grocery` as well is a separate decision and is in the owner asks.
    """
    assert classify_grocery(rec(brand=None, place_id=ASK_22_ID)) == "unclassified"


def test_the_recovery_script_consults_the_refusal_table():
    """Without this the next `--emit` prints an eight-entry table and the refusal is undone by a
    workflow somebody followed correctly. The same failure the module's own docstring records for
    a derivation that erased itself on re-run.
    """
    import pathlib

    script = (pathlib.Path(__file__).resolve().parents[1]
              / "scripts" / "recover_brandless_by_name.py")
    source = script.read_text(encoding="utf-8")
    assert "NAME_RECOVERY_REFUSED" in source, (
        "the recovery script does not consult the refusal table, so a re-run re-proposes the "
        "record the owner's review refused")
def test_the_hand_added_doubt_on_the_aldi_entry_survives():
    """`--emit` prints the RAW derivation. The DOUBT paragraph on the ALDI entry was added by
    hand afterwards, so the emitted block does not contain it, and the workflow the module
    documents -- run `--emit`, paste the block -- deletes it.

    Measured 2026-11-30: the emitted block for this id is the one-line evidence sentence only.
    So this pins the judgement rather than the derivation. If it goes red after a regeneration,
    the paste dropped something a person decided.
    """
    from locfinder.places.grocery import NAME_CONFIRMED_SUPERMARKETS

    aldi = NAME_CONFIRMED_SUPERMARKETS["1630d1dc-61cd-4764-bc2b-2da3ebd2f5af"]
    assert "DOUBT" in aldi, "the hand-added doubt on the ALDI entry is gone"
    assert "4241 Louisburg" in aldi, "the doubt no longer names the address it concerns"
    assert "RELOCATED" in aldi, "the doubt no longer says what is doubted"
# ----------------------------------------------------------------------------------------------
# Ask 19, 2026-11-30: publishing `specialty_grocery` put its membership rule under load for the
# first time. `supermarket` is decided by explicit tables; `specialty` is still decided by
# Overture's own `taxonomy.primary`, and that field is wrong about chains.


def named(name, primary, place_id="y", brand=None):
    """A record with a NAME, which `rec` above does not carry."""
    return {"id": place_id,
            "names": {"primary": name},
            "brand": ({"names": {"primary": brand}} if brand else None),
            "taxonomy": {"primary": primary, "hierarchy": ["grocery_store"]}}


def test_a_supermarket_chain_name_is_not_a_specialty_grocer_whatever_the_taxonomy_says():
    """Overture files a `Food Lion` at 55 Ford Meadows Dr as `international_grocery_store`, with
    confidence 0.99 and an EMPTY brand field. Nothing but the name contradicts it, and the name
    matches a chain `SUPERMARKET_BRANDS` already holds.

    The answer is `unclassified`, not `supermarket`: promoting a record into the weekly-shop layer
    needs footprint corroboration and a review, and a name alone has never been allowed to do it.
    What the name CAN do is refuse the taxonomy field's claim, which is a lookup in the same
    explicit table the brand field is looked up in -- the owner's ruling of 2026-11-18.
    """
    verdict = classify_grocery(named("Food Lion", "international_grocery_store"))
    assert verdict != "specialty", "a Food Lion is published as a specialty grocer"
    assert verdict == "unclassified", verdict


def test_the_screen_leaves_the_real_specialty_grocers_alone():
    """The 13 tiendas, tortillerias and Asian, Indian and Korean markets reach the layer through
    this same taxonomy field. The screen must cost none of them."""
    for name, primary in (("Tienda El Primo", "mexican_grocery_store"),
                          ("Tortilleria Exxpress", "mexican_grocery_store"),
                          ("Far East Market", "asian_grocery_store"),
                          ("Chapola Brothers Indian Groceries", "indian_grocery_store"),
                          ("Shilla Oriental Market", "korean_grocery_store"),
                          ("Earth Fare", "organic_grocery_store")):
        assert classify_grocery(named(name, primary)) == "specialty", name


def test_explicit_specialty_evidence_outranks_the_chain_name_screen():
    """`OSM_CONFIRMED_SPECIALTY` is a surveyed shop tag, not a guess. A name lookup must not be
    able to overturn it -- the screen exists to refuse an UNSUPPORTED taxonomy claim, and this
    claim is supported.
    """
    from locfinder.places.grocery import OSM_CONFIRMED_SPECIALTY

    confirmed = sorted(OSM_CONFIRMED_SPECIALTY)[0]
    # The worst case the screen could do damage in: an OSM-confirmed specialty grocer whose name
    # happens to carry a supermarket chain's.
    record = named("Food Lion", "international_grocery_store", place_id=confirmed)
    assert classify_grocery(record) == "specialty"


def test_the_screen_cannot_catch_a_chain_that_is_not_in_the_table():
    """Two real `Save-A-Lot` stores -- 812 Liberty St and 1610 Martin Luther King Jr Blvd, two
    DIFFERENT stores, not duplicates -- are also filed `international_grocery_store`. Save-A-Lot
    is NOT in `SUPERMARKET_BRANDS`, so this screen cannot see them, and it must not pretend to:
    **adding a chain to the table is a decision**, never a side effect of a classifier noticing a
    name. Both records stay in the specialty layer until somebody rules on the chain.

    This test exists so the screen's reach is written down rather than assumed. If Save-A-Lot is
    added to `SUPERMARKET_BRANDS`, this test goes red and says so, and that is the moment to
    rebuild the layer.
    """
    from locfinder.places.grocery import SUPERMARKET_BRANDS

    assert not any("save" in brand.lower() for brand in SUPERMARKET_BRANDS), (
        "Save-A-Lot reached SUPERMARKET_BRANDS, so the two records at 812 Liberty St and 1610 "
        "Martin Luther King Jr Blvd now leave the specialty layer -- rebuild it")
    assert classify_grocery(named("Save-A-Lot", "international_grocery_store")) == "specialty"
