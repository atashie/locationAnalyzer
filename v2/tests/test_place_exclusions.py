"""Records excluded by an owner decision about what counts as the thing, not by a tag.

The owner's rule, 2026-11-17, on the Overture park points inside the Shearon Harris nuclear
plant site: *"if it is designated as a public park then yes, if it is just open space but not
designated as a park then no."*

The data answers it cleanly. The plant's OSM polygon is 9,627.8 ha and contains **nine** accepted
park records. **Seven** of them also fall inside `Harris Lake County Park` (`leisure=park`,
`access=yes`, `ownership=county`, 256.3 ha) and are designated public park. **Two** -- the lake
and the reservoir themselves -- fall only inside the plant, which carries no park designation at
all.

**Why this is a list and not a rule.** A containment rule looked obvious and was measured before
being written: screening every park record whose containing OSM polygons carry no park designation
would drop **25** records, and almost all of them are real parks that happen to sit inside a school
ground or a state recreation area whose polygon lacks the tag -- Lynn Road Park, Barwell Road Park,
Sandling Beach State Recreation Area, Falls Dam Playground. It would delete roughly twenty-three
genuine parks to remove two. The OSM designation tags are not reliable enough to carry a general
rule, so the decision is recorded per record, with its evidence, where it can be reviewed.
"""
import pathlib
import re

import geopandas as gpd
import pytest
from shapely.geometry import Point

from locfinder.places import exclusions
from locfinder.places.categories import select_overture
from locfinder.places.exclusions import (
    DROPPED_PLACE_IDS,
    EXCLUDED_PLACE_IDS,
    HELD_SERVICE_POINTS,
    INCLUDED_PLACE_IDS,
    drop_excluded,
    forced_into,
    inclusion_reason,
)

HARRIS_LAKE = "5a1c8da5-ce62-41fc-af4a-fa2c0c4bd703"
HARRIS_RESERVOIR = "dc218eca-83a0-4889-acde-0ec39b54224d"
HARRIS_COUNTY_PARK = "ba9952f9-4b3b-4812-bd57-faa21fa2928b"


def park_frame(ids):
    """A minimal Overture-shaped frame: `id`, `taxonomy`, geometry."""
    tax = {"primary": "park", "hierarchy": ["sports_and_recreation", "park"]}
    return gpd.GeoDataFrame(
        {"id": list(ids), "taxonomy": [tax] * len(ids)},
        geometry=[Point(i, 0) for i in range(len(ids))],
        crs="EPSG:32617",
    )


def test_every_exclusion_records_why_it_is_there():
    """An id with no reason beside it is unreviewable, which is the whole point of a list."""
    assert EXCLUDED_PLACE_IDS, "the table is empty"
    for place_id, reason in EXCLUDED_PLACE_IDS.items():
        assert len(place_id) == 36, f"{place_id!r} is not an Overture uuid"
        assert len(reason) > 40, f"{place_id} has no usable reason: {reason!r}"


def test_the_two_harris_water_bodies_are_excluded():
    assert HARRIS_LAKE in EXCLUDED_PLACE_IDS
    assert HARRIS_RESERVOIR in EXCLUDED_PLACE_IDS


def test_the_county_park_on_the_same_site_is_not_excluded():
    """Seven of the nine records on the plant site are inside a designated county park, and the
    owner's rule keeps them. Excluding by site rather than by designation would lose all nine."""
    assert HARRIS_COUNTY_PARK not in EXCLUDED_PLACE_IDS


def test_drop_excluded_removes_exactly_the_listed_records():
    g = park_frame([HARRIS_LAKE, HARRIS_COUNTY_PARK, HARRIS_RESERVOIR, "kept-id"])
    out = drop_excluded(g)
    assert list(out["id"]) == [HARRIS_COUNTY_PARK, "kept-id"]


def test_drop_excluded_is_a_no_op_on_a_frame_with_no_listed_records():
    g = park_frame(["a", "b"])
    assert len(drop_excluded(g)) == 2


def test_drop_excluded_survives_a_frame_without_an_id_column():
    """`select_named` returns frames built by hand, which carry no Overture id."""
    g = gpd.GeoDataFrame({"name": ["x"]}, geometry=[Point(0, 0)], crs="EPSG:32617")
    assert len(drop_excluded(g)) == 1


def test_select_overture_applies_the_exclusions():
    """The chokepoint, so no builder or script can route around it by accident."""
    g = park_frame([HARRIS_LAKE, HARRIS_COUNTY_PARK])
    out = select_overture(g, "park")
    assert list(out["id"]) == [HARRIS_COUNTY_PARK]


@pytest.mark.parametrize("place_id", [HARRIS_LAKE, HARRIS_RESERVOIR])
def test_the_excluded_ids_name_the_owner_decision_that_made_them(place_id):
    reason = EXCLUDED_PLACE_IDS[place_id]
    assert "2026-11-17" in reason, "the reason does not date the decision"
    assert "Harris" in reason
# --------------------------------------------------------------------------- FSQ closures, 2026-11-18
# Owner decision 2026-11-18: *"accept the 10 closures"* -- the 12 name-agreeing, within-60 m
# `date_closed` records from `measure_fsq_coverage.py`, MINUS the two held back for an OSM
# cross-check. See `docs/engineering-notes/project-phase1-s3-fsq-coverage.md`.
#
# SUPERSEDED THE SAME DAY. The cross-check ran, both held records went back to the owner with
# what it found, and the owner answered *"1-4) yes, proceed"*. ALL TWELVE ARE NOW APPLIED.
#
# These tests are about the SHAPE of the decision, not about FSQ being right:
#   * all twelve are applied, so a household is not routed to a shop that closed;
#   * the two that were held carry the cross-check that released them, and Sam's Club carries the
#     objection that was NEVER resolved -- it was accepted over a stated doubt, which is the
#     owner's call to make and the record's job to keep;
#   * each entry names its date and its source, so a reader can re-check it without the sheet;
#   * the table stays SEPARATE from `EXCLUDED_PLACE_IDS`, because it is a regenerable derivation
#     from a dated snapshot and a hand-curated judgement is not.
from locfinder.places.exclusions import (  # noqa: E402
    FSQ_CLOSURES_HELD,
    FSQ_CONFIRMED_CLOSURES,
    FSQ_FLAGGED_CLOSURES,
    flagged_closure_reason,
)

#: All twelve, with FSQ's `date_closed`. The last two were accepted on a second pass the same
#: day, after the cross-check; Sam's Club went flag -> applied later the same day on a WARN filing.
ACCEPTED = {
    "c7c31e4e-79a8-43d3-aa0c-4c1bf098747e": "2018-02-03",   # Sam's Club
    "790e99cf-ceef-415a-babb-849e75732fa4": "2013-06-25",   # Kroger
    "3e8b0d81-ca69-4cd5-9948-c8d858ff0a59": "2016-09-27",   # Southern Season
    "4fe3f836-f1f6-45e9-9553-a92a6c9f8752": "2024-06-26",   # El Atoron
    "2f30a8c1-497f-4ca7-9be4-0654fe808c57": "2024-07-07",   # Family Market
    "0aa4c24d-6a8f-4d54-a1b3-bd684db6bbfc": "2024-11-04",   # Usf Sales
    "d3de68dd-7695-47a3-bff5-ece45da1a8b1": "2019-08-02",   # Kroger Pharmacy
    "f389d1a5-5f4a-48a5-8055-e00206faba86": "2020-02-11",   # Rite Aid
    "837e9f0d-d5b0-4e16-b3c4-9119c9700e9a": "2021-02-08",   # Walgreens Pharmacy
    "6ee316ab-d82f-4890-9a1e-84874d0438c7": "2021-03-13",   # Walgreens
    "13e62ef8-c843-42c7-8be0-7bbaa070a70d": "2024-01-26",   # Rite Aid
    # Released by the cross-check and accepted on the owner's second pass, 2026-11-18.
    "1937d785-1a98-49c5-9d32-51b7ec7c97af": "2017-09-25",   # Harris Teeter
}

#: Sam's Club, 2018-02-03. The one record that went applied -> flagged -> applied, all on
#: 2026-11-18. The flag was right while the CATEGORY OBJECTION stood: FSQ's closed record is the
#: warehouse club, not a pharmacy counter. The third adversarial review retired the objection with
#: evidence from outside this dataset -- NC's 2018 WARN report, Sam's Club #6668, permanent,
#: effective 2018-01-26, at this record's own address, with the pharmacies wound down over about
#: two weeks. Absence of an OSM feature was never going to settle it; a state filing does.
SAMS_CLUB = "c7c31e4e-79a8-43d3-aa0c-4c1bf098747e"

#: The two that were held for one day, and what released each.
#:
#: **Harris Teeter: the hold had no subject.** It was held because a Kroger in
#: `EXCLUDED_PLACE_IDS` was dropped precisely BECAUSE OSM shows a Harris Teeter trading on its
#: site, so a closed Harris Teeter had to be shown to be a different address first. It is
#: 15,249 m from that Kroger.
#:
#: **Sam's Club: the objection was never resolved.** FSQ's closed record is the WAREHOUSE CLUB
#: rather than a pharmacy counter, and a counter closing inside a club that keeps trading looks
#: identical in this data. All the cross-check added is that OSM holds no Sam's Club within 300 m,
#: which is CONSISTENT with the club having closed but is absence, not observation. It was
#: accepted over the doubt, so the entry has to keep saying so.
LATE = {
    "c7c31e4e-79a8-43d3-aa0c-4c1bf098747e": "Sam's Club",
    "1937d785-1a98-49c5-9d32-51b7ec7c97af": "Harris Teeter",
}


def test_the_applied_closures_are_exactly_the_twelve():
    """Set equality both ways. A missing entry fails to drop a shop that closed; an extra one
    removes a shop nobody decided about, from a PUBLISHED layer."""
    assert set(FSQ_CONFIRMED_CLOSURES) == set(ACCEPTED), (
        "missing: " + ", ".join(sorted(set(ACCEPTED) - set(FSQ_CONFIRMED_CLOSURES)))
        + " | unexpected: " + ", ".join(sorted(set(FSQ_CONFIRMED_CLOSURES) - set(ACCEPTED)))
    )


def test_all_twelve_are_applied_and_nothing_is_flagged():
    """Ten on the first pass, two on the second, and Sam's Club on the third after its objection
    was answered by a state filing. The flag table is empty and still exists."""
    assert len(FSQ_CONFIRMED_CLOSURES) == 12
    assert FSQ_FLAGGED_CLOSURES == {}


def test_the_club_is_removed_from_the_layer():
    """It closed permanently on 2018-01-26 and a household must not be routed to it."""
    g = park_frame([SAMS_CLUB, "kept-id"])
    assert list(drop_excluded(g)["id"]) == ["kept-id"]


def test_the_club_is_in_the_applied_table_and_not_flagged():
    assert SAMS_CLUB in FSQ_CONFIRMED_CLOSURES
    assert SAMS_CLUB not in FSQ_FLAGGED_CLOSURES


def test_the_read_seam_survives_the_table_being_empty():
    """`flagged_closure_reason` is kept for the next genuinely uncertain closure. It must answer
    `None` cleanly now rather than raise, or the seam is only as good as its first user."""
    assert flagged_closure_reason(SAMS_CLUB) is None
    assert flagged_closure_reason("not-a-real-id") is None


def test_the_entry_records_the_filing_that_retired_the_objection():
    """The whole decision turns on this evidence, so it has to be re-checkable from the entry
    alone: who closed, when it took effect, and where it is recorded."""
    reason = FSQ_CONFIRMED_CLOSURES[SAMS_CLUB]
    assert "WARN" in reason, "the filing is not named"
    assert "2018-01-26" in reason, "the effective date is missing"
    assert "6668" in reason, "the club number is missing"
    assert "1101 Shiloh Glenn" in reason, "the address that matches is missing"
    assert "prescriptions were transferred" in reason, "the pharmacy-specific detail is missing"


def test_the_entry_still_says_what_the_objection_WAS():
    """A resolved doubt that stops being written down becomes a decision nobody can audit."""
    reason = FSQ_CONFIRMED_CLOSURES[SAMS_CLUB]
    assert "arehouse" in reason, "the category objection is no longer stated"
    assert "crosscheck_fsq_closures" in reason


def test_nothing_is_both_dropped_and_flagged():
    """The two tables answer opposite questions; an id in both would make the layer's behaviour
    depend on which one a reader happened to look at."""
    assert not (set(FSQ_FLAGGED_CLOSURES) & set(DROPPED_PLACE_IDS))


def test_nothing_is_held_any_more_and_the_table_still_exists():
    """The hold is resolved, so the table is empty -- but it still EXISTS, so a later session
    reads "this was decided" rather than having to reconstruct that it ever happened."""
    assert FSQ_CLOSURES_HELD == {}


def test_the_late_closures_name_the_cross_check_that_released_them():
    """Their evidence is not in the FSQ sheet, so each entry points at the script that produced
    it. Both are applied now, so neither needs the flag table looked up."""
    for place_id, name in LATE.items():
        assert place_id in FSQ_CONFIRMED_CLOSURES, f"{name} is no longer applied"
        assert "crosscheck_fsq_closures" in FSQ_CONFIRMED_CLOSURES[place_id], (
            f"{name} misses the cross-check"
        )


def test_each_applied_closure_is_actually_dropped():
    """The applied table exists to remove records. An entry that is not in `DROPPED_PLACE_IDS`
    would read as applied while changing nothing."""
    for place_id in FSQ_CONFIRMED_CLOSURES:
        assert place_id in DROPPED_PLACE_IDS, f"{place_id} is listed but never removed"


def test_each_closure_names_its_date_and_its_source():
    """A date and a source are what make the entry re-checkable without the sheet."""
    for place_id, reason in FSQ_CONFIRMED_CLOSURES.items():
        assert len(place_id) == 36, f"{place_id!r} is not an Overture uuid"
        assert "FSQ" in reason, f"{place_id} does not name the source"
        assert ACCEPTED[place_id] in reason, (
            f"{place_id} does not carry its date_closed {ACCEPTED[place_id]}"
        )
        assert "2026-11-18" in reason, f"{place_id} does not date the owner decision"
        assert len(reason) > 60, f"{place_id} has no usable reason: {reason!r}"


def test_the_closures_are_kept_apart_from_the_curated_exclusions():
    """A regenerable derivation from a dated snapshot is not a hand-made judgement, and a data
    refresh must not be able to overwrite one by touching the other."""
    assert not (set(FSQ_CONFIRMED_CLOSURES) & set(EXCLUDED_PLACE_IDS))


def test_drop_excluded_removes_an_accepted_closure():
    kept = "kept-id"
    closed = next(iter(ACCEPTED))
    g = park_frame([closed, kept])
    assert list(drop_excluded(g)["id"]) == [kept]


def test_drop_excluded_removes_both_records_that_were_held():
    """The two held together landed on opposite sides for one day -- Harris Teeter applied, Sam's
    Club flagged -- and then on the SAME side once the WARN filing retired the category objection.
    This is the clearest single assertion of where they finally landed."""
    harris = "1937d785-1a98-49c5-9d32-51b7ec7c97af"
    g = park_frame([harris, SAMS_CLUB, "kept-id"])
    assert list(drop_excluded(g)["id"]) == ["kept-id"]


def test_select_overture_applies_the_closures_too():
    """Same chokepoint as the curated exclusions, so no builder can route around it."""
    closed = next(iter(ACCEPTED))
    g = park_frame([closed, HARRIS_COUNTY_PARK])
    assert list(select_overture(g, "park")["id"]) == [HARRIS_COUNTY_PARK]
# ---------------------------------------------------------------------------
# Owner ask 3 of 2026-11-18 said "come out" for eleven records. On 2026-11-19 the fifth
# adversarial review found that the removal erased the only published record at SEVEN sites, and
# the owner HELD the ten collection bays while keeping the Food House removed.
#
# WHY THE HOLD. A collection bay is not a weekly shop, but it IS a way to get one, so "not a
# weekly shop" is a policy judgement about eligible shopping methods rather than a fact about food
# access. At three of the bay sites the real parent store exists in the data, recorded as plain
# `Walmart` -- 63.4 m, 20.0 m and 27.4 m away -- and is absent from the published layer, so the bay
# had been standing in for the store. Removal and replacement ship together or not at all.
#
# The Food House removal is independent and stands: a meat-processing plant and bakery that
# supplies the shops is not a shop by any reading, and nothing else represents that site as a
# destination except an office record the owner has not decided on.
#
# THESE TESTS NOW ASSERT THE HOLD. They are rewritten, not deleted, because yesterday they
# asserted the opposite and the diff is the record of the decision changing.
# ---------------------------------------------------------------------------

FOOD_HOUSE = "1e99e399-b118-4d95-8c78-6770a47287c8"

#: Bay id -> the parent store that was admitted so the bay could be removed, 2026-11-19.
#:
#: **The hold always said these come out "together with their replacements".** This is that
#: condition met, per bay rather than all at once: each bay left `HELD_SERVICE_POINTS` only once a
#: same-brand store was published within 400 m of it.
LIFTED_BAY_PARENTS: dict[str, str] = {
    "686a0d8f-b451-45c5-af0b-1dc3cc76a426": "ccff8ac5-0b7d-4ac7-8d5d-3a7f5e0fa768",
    "b570ea04-a662-4fee-9823-16d464eb02a2": "84059dec-19b8-4741-aa20-0f2cad92744c",
    "8226f374-206c-4e30-88d5-8dfed581b3ee": "30614a3f-db5b-4c11-94c6-116a59512152",
    "38c97738-83e4-4227-bffe-e352043c8606": "88f1168d-25de-48ae-b495-73dde8fe674e",
    "2023f7f8-de17-4056-8d77-67f8cf180b0f": "182dc975-ff2e-4be1-8811-0dc710b42547",
    "ea38688f-cdfe-46e4-8ab4-d6373e611d63": "d3a09343-a70b-4444-a5d8-543fca5b91ec",
    "cee0e25b-aef4-410c-ae89-a0be7ad2bf41": "aec747a0-3bc4-4b87-81fe-94fae9b03f24",
}

#: The three bays STILL held -> metres to the nearest OTHER published grocery record, re-measured
#: 2026-11-19 in EPSG:32617 after the +23/-7 change moved the published set.
#:
#: **The description these three carried on 2026-11-19 was wrong and the correction matters.** They
#: were called "standalone collection points" on the strength of an absence: no Walmart STORE record
#: nearby in Overture. Looking at the other two sources instead of the one that came back empty,
#: TWO OF THE THREE have a real Walmart Supercenter at the site -- OSM `shop=supermarket` 40.0 m
#: from `9011ca8b`, an open FSQ 'Walmart Supercenter' 83.4 m from it and 229.7 m from `0f2b2452`.
#: The hold is right; the reason was the opposite of the truth. [[feedback-verify-the-shape-of-the-risk]]
#: instance 61: an empty search measures the search.
STILL_HELD_BAYS: dict[str, float] = {
    "9011ca8b-301c-40d9-a7c1-a61f6894a42d": 567.7,
    "0f2b2452-b74f-422d-b081-ccbf625ad2fb": 577.7,
    "fb500d70-085c-4652-b9bd-fd3545550483": 681.0,
}

#: Held bay -> metres to the nearest Overture WALMART STORE record. Each number was real on
#: 2026-11-19 and each was attached to the WRONG BAY in the note and the commit message: the set
#: {6.3, 11.8, 13.7} was quoted in id order when the measured order is 13.67, 6.06, 11.78.
HELD_BAY_NEAREST_WALMART_STORE_KM: dict[str, float] = {
    "9011ca8b-301c-40d9-a7c1-a61f6894a42d": 13.67,
    "0f2b2452-b74f-422d-b081-ccbf625ad2fb": 6.06,
    "fb500d70-085c-4652-b9bd-fd3545550483": 11.78,
}

#: Held bay -> whether a real STORE is corroborated at its site by a source other than Overture.
#:
#: **ALL THREE ARE `True`, and this table said `False` for one of them for several hours.** The
#: sixth review executed the check that the repair had not: `fb500d70` has an open FSQ
#: `Walmart Supercenter` at its OWN ADDRESS, 462.9 m away, a Walmart bakery and pharmacy at 0.0 m,
#: an OSM Walmart polygon 413.5 m away, and a store number on Walmart's own locator. The search
#: behind the `False` looked 250 m from a point and never compared the ADDRESS the record carries.
#:
#: So there is no "lone pickup kiosk" in this data, and a `False` here now means only *"no store
#: found yet"* -- which is a statement about the search. Any future `False` must name the extent
#: searched AND say that the record's own address was checked.
HELD_BAY_STORE_IS_CORROBORATED: dict[str, bool] = {
    "9011ca8b-301c-40d9-a7c1-a61f6894a42d": True,
    "0f2b2452-b74f-422d-b081-ccbf625ad2fb": True,
    "fb500d70-085c-4652-b9bd-fd3545550483": True,
}

#: Walmart STORE records that DO reach the published grocery layer, and must keep reaching it.
PUBLISHED_WALMART_STORES = (
    "dbf82b6a-815f-41a8-8738-809754aafd4f",
    "ccff8ac5-0b7d-4ac7-8d5d-3a7f5e0fa768",
    "b934ffcb-7823-4b48-8c42-8c6bd8ced65d",
    "84059dec-19b8-4741-aa20-0f2cad92744c",
)

BAY_NAME = "Walmart Grocery Pickup and Delivery"


def grocery_frame(ids, names=None):
    """A minimal Overture-shaped frame the `grocery` wedge matches.

    **Carries a `names` field.** The version written on 2026-11-18 did not, which made
    `test_the_published_layer_excludes_by_id_and_never_by_name` vacuous: the record it called
    "bay-shaped" had no name at all, so a name rule added to the published path would not have
    failed it. The fifth review demonstrated exactly that.
    """
    ids = list(ids)
    tax = {"primary": "grocery_store", "hierarchy": ["eat_and_drink", "grocery_store"]}
    if names is None:
        names = [f"Shop {i}" for i in range(len(ids))]
    return gpd.GeoDataFrame(
        {
            "id": ids,
            "taxonomy": [tax] * len(ids),
            "names": [{"primary": n} for n in names],
        },
        geometry=[Point(i, 0) for i in range(len(ids))],
        crs="EPSG:32617",
    )


def test_the_food_house_is_excluded():
    """A meat-processing plant and bakery that supplies the shops is not a shop."""
    assert FOOD_HOUSE in EXCLUDED_PLACE_IDS


def test_the_food_house_does_not_reach_the_published_grocery_layer():
    """The END of the pipeline, not the end of the change. `grocery` is what households get."""
    g = grocery_frame([FOOD_HOUSE, HARRIS_COUNTY_PARK])
    assert list(select_overture(g, "grocery")["id"]) == [HARRIS_COUNTY_PARK]


def test_every_lifted_bay_is_excluded_and_its_parent_is_published():
    """THE INVARIANT THIS WHOLE EPISODE IS ABOUT: a bay may only be removed when the shop it
    stood in for is in the layer. If a bay is ever dropped without a published parent, a site
    loses its only grocery record -- which is what the fifth review caught."""
    for bay, parent in LIFTED_BAY_PARENTS.items():
        assert bay in EXCLUDED_PLACE_IDS, f"{bay} was lifted but is not excluded"
        assert bay not in HELD_SERVICE_POINTS, f"{bay} is both lifted and held"
        assert (parent in INCLUDED_PLACE_IDS["grocery"]
                or parent in PUBLISHED_WALMART_STORES), \
            f"{bay} was removed but its parent {parent} reaches no published layer"
        assert parent not in DROPPED_PLACE_IDS, f"the parent {parent} is itself excluded"


def test_each_lifted_bay_entry_names_the_parent_that_justified_it():
    """A removal whose justification is not written beside it cannot be reviewed, and these
    reverse a decision taken hours earlier."""
    for bay, parent in LIFTED_BAY_PARENTS.items():
        reason = EXCLUDED_PLACE_IDS[bay]
        assert parent in reason, f"{bay}'s entry does not name its parent {parent}"
        assert "PRELIMINARY" in reason, f"{bay}'s entry is not marked preliminary"


def test_the_three_remaining_bays_are_still_held():
    """All three sit at a real Walmart Supercenter that Overture does not record as a store, so
    there is nothing to admit in their place and removing one would erase the site. The name of
    this test used to be `..._standalone_bays_...`, which asserted the falsehood in the one place
    a reader cannot miss it."""
    for bay in STILL_HELD_BAYS:
        assert bay in HELD_SERVICE_POINTS, f"{bay} should still be held"
        assert bay not in DROPPED_PLACE_IDS, f"{bay} is held but also dropped"


def test_every_still_held_bay_still_reaches_the_published_grocery_layer():
    g = grocery_frame(list(STILL_HELD_BAYS))
    assert len(select_overture(g, "grocery")) == len(STILL_HELD_BAYS)


def test_the_hold_records_its_reason_for_every_remaining_bay():
    assert HELD_SERVICE_POINTS, "the held table is empty"
    assert len(HELD_SERVICE_POINTS) == len(STILL_HELD_BAYS)
    for bay, metres in STILL_HELD_BAYS.items():
        reason = HELD_SERVICE_POINTS[bay]
        assert len(reason) > 40, f"{bay} has no usable reason: {reason!r}"
        assert f"{metres:.1f} m" in reason, f"{bay} does not carry its measured {metres:.1f} m"


def test_no_held_bay_is_called_standalone_without_checking_the_other_sources():
    """THE DEFECT THIS REPLACES: all three bays were called "standalone collection points" because
    Overture had no Walmart store record near them. Two of the three have a real Supercenter at the
    site according to OSM and FSQ. An absence in one source is not an absence in the world, so an
    entry may only claim standalone where the OTHER sources were checked and also came back empty.
    """
    for bay, corroborated in HELD_BAY_STORE_IS_CORROBORATED.items():
        reason = HELD_SERVICE_POINTS[bay]
        if corroborated:
            # NOT `"STANDALONE" not in ... or "NOT" in ...`, which was the first version of this
            # assertion and is vacuous: "NOTHING TO ADMIT" contains the letters NOT.
            assert "STANDALONE COLLECTION POINT" not in reason.upper(), \
                f"{bay} has a corroborated store at its site and must not be called standalone"
            # The `fb500d70` entry QUOTES the phrase in order to retract it, so the rule is
            # not "never say the word" -- it is "never say it without the retraction".
            if "STANDALONE" in reason.upper():
                assert "AND IT IS NOT" in reason.upper(), (
                    f"{bay} may mention standalone only while retracting it; this entry says it"
                )
            assert "OSM" in reason or "FSQ" in reason, \
                f"{bay} must name the source that corroborates the store at its site"
        else:
            # No bay is in this branch any more. It stays because the day one is, the entry has to
            # say how far it looked AND that the record's own address was checked -- the two things
            # the `False` that used to live here did not say.
            assert "STANDALONE" in reason.upper(), \
                f"{bay} has no corroborating store and the entry should say so plainly"
            assert "250 m" in reason, f"{bay} must say how far the empty search looked"
            assert "address" in reason.lower(), \
                f"{bay} must say the record's own address was checked, not just a radius"


def test_each_held_bay_carries_its_own_nearest_store_distance():
    """The three km figures were each real and each attached to the wrong bay. Pinning them per id
    is what makes that impossible to repeat."""
    for bay, km in HELD_BAY_NEAREST_WALMART_STORE_KM.items():
        reason = HELD_SERVICE_POINTS[bay]
        assert f"{km:.2f} km" in reason, f"{bay} does not carry its measured {km:.2f} km"
    assert len(set(HELD_BAY_NEAREST_WALMART_STORE_KM.values())) == 3, \
        "three distinct distances; if two collide the pairing cannot be checked by eye"


def test_the_corrected_total_oriental_foods_distance_names_both_pairs():
    """`aec747a0`'s entry quoted the BAY's 147.9 m in a sentence about the STORE, whose distance is
    133.6 m. Both numbers are real, which is exactly why the entry has to say which is which.

    THE FIRST VERSION OF THIS TEST ASSERTED ONLY THAT BOTH NUMBERS AND THE PHRASE WERE PRESENT, and
    the sixth review showed it passes over prose that SWAPS them. So it now checks the ORDER: the
    store's distance has to come before the phrase naming the store, and the bay's after it.
    """
    reason = INCLUDED_PLACE_IDS["grocery"]["aec747a0-3bc4-4b87-81fe-94fae9b03f24"]
    assert "133.6 m" in reason and "147.9 m" in reason
    assert "THIS STORE" in reason
    store_m, phrase, bay_m = reason.index("133.6 m"), reason.index("THIS STORE"), \
        reason.index("147.9 m")
    assert store_m < phrase < bay_m, (
        "the store's 133.6 m must precede 'THIS STORE' and the bay's 147.9 m must follow it; "
        "swapping them is the defect this test exists for"
    )


#: The real accepted frame. Every other test in this module reads the tables or a synthetic frame,
#: so none of them can tell whether a table names a record that EXISTS.
#:
#: NOT named `ACCEPTED`: that name is already taken in this file by the set of applied closures,
#: and the first version of this constant shadowed it and broke four passing tests.
ACCEPTED_PLACES_PARQUET = (pathlib.Path(__file__).resolve().parents[1] / "data" / "triangle"
                           / "overture_places_accepted.parquet")


# ---- the six rules that need the real frame, and the controls that prove they can object -----
#
# **A SKIP READS LIKE A PASS.** Six tests below carry
# `skipif(not ACCEPTED_PLACES_PARQUET.exists())`, because `data/triangle/` is gitignored: the
# frame is 19,745,620 bytes of Overture extract and is not in the repository. On this machine
# they run; on a fresh checkout, on another machine, or in any environment that has only the
# repository, all six skip and the suite still reports green. Nothing then says that the rules
# they carry -- which include every owner admission reaching the layer a household gets --
# were never checked.
#
# So each rule is a FUNCTION here, used twice: once by the real-data test, which is the claim
# about the published selection, and once by a positive control that builds a tiny frame
# violating it on purpose. The control runs everywhere. If the rule stops being able to object,
# the control fails on a machine with no data at all.
#
# The functions read the tables from the `exclusions` MODULE rather than from the names imported
# at the top of this file, so a control can replace a table with `monkeypatch.setattr` and have
# `select_overture` see the replacement too -- it consults the same module.


def _primary_name(record) -> str:
    """Overture's `names.primary`, which is a struct and not a column."""
    names = record.get("names")
    return str(names.get("primary") or "") if hasattr(names, "get") else ""


def missing_or_misplaced_table_ids(places, *, lifted: dict | None = None) -> list[str]:
    """The four promises every table makes about the data, as a list of what is broken.

    The sixth review replaced an admitted id with a nonexistent UUID, kept its reason and the
    count, and all 49 tests passed while the published selection fell by one. Every assertion in
    this module was about the shape of a table; this is the one that consults the world.
    """
    # `LIFTED_BAY_PARENTS` lives in this module rather than in `exclusions`, so a control cannot
    # reach it with `monkeypatch.setattr(exclusions, ...)` like the rest. Taking it as an argument
    # is what lets the controls below exercise the bay promise AND leave it out of a frame that is
    # meant to break nothing -- the quiet control found this by reporting seven real bays missing
    # from a two-record synthetic frame.
    lifted = LIFTED_BAY_PARENTS if lifted is None else lifted
    ids = set(places["id"])
    selected = set(select_overture(places, "grocery")["id"])
    tables = {
        "EXCLUDED_PLACE_IDS": exclusions.EXCLUDED_PLACE_IDS,
        "HELD_SERVICE_POINTS": exclusions.HELD_SERVICE_POINTS,
        "INCLUDED_PLACE_IDS['grocery']": exclusions.INCLUDED_PLACE_IDS["grocery"],
    }
    bad = [f"in a table and not in the data: {label}:{pid}"
           for label, table in tables.items() for pid in table if pid not in ids]
    bad += [f"admitted but not published: {pid}"
            for pid in exclusions.INCLUDED_PLACE_IDS["grocery"] if pid not in selected]
    bad += [f"excluded but still published: {pid}"
            for pid in exclusions.EXCLUDED_PLACE_IDS if pid in selected]
    bad += [f"held but not published, so the site lost its only record: {pid}"
            for pid in exclusions.HELD_SERVICE_POINTS if pid not in selected]
    bad += [f"a bay was removed and its replacement is not published: {bay}->{parent}"
            for bay, parent in lifted.items() if parent not in selected]
    return sorted(bad)


#: The three published counts the notes record, kept beside the rule that checks them rather than
#: inline in an assertion: a count quoted without a date is meaningless, and the dates and the
#: reasons for every move are in the test's docstring below.
RECORDED_COUNTS = {"grocery": 539, "supermarket": 265, "specialty_grocery": 26}


def published_counts(places) -> dict[str, int]:
    """What the selector returns for the three published categories."""
    return {name: len(select_overture(places, name))
            for name in ("grocery", "supermarket", "specialty_grocery")}


def count_mismatches(places, expected: dict[str, int]) -> list[str]:
    """Every published count that is not the number the notes record."""
    got = published_counts(places)
    return [f"{name}: the selector returns {got[name]} and the notes record {want}"
            for name, want in expected.items() if got[name] != want]


def admissions_missing_from_the_default_layer(places) -> list[str]:
    """Owner admissions that do not reach `supermarket`, or that it files as something else.

    The fixture test in `test_categories` pins the MECHANISM on a hand-built frame. This is the
    OUTCOME on whatever frame it is given: no record the owner admitted by hand is missing from
    the layer a household actually gets.
    """
    admitted = set(exclusions.INCLUDED_PLACE_IDS["grocery"])
    in_default = set(select_overture(places, "supermarket")["id"])
    rows = places[places["id"].isin(admitted)]
    # **One assertion, because the second one could not fail.** This also checked that every
    # admitted record IN the default layer classifies as `supermarket`, and the positive control
    # below showed that unfalsifiable: `supermarket` carries `grocery_classes: {"supermarket"}`
    # and `select_overture` applies that filter with `&` AFTER the inclusions, so nothing in that
    # selection can classify as anything else. A line no mutation can reach is not doing anything
    # (ledger 72); what is left is the claim the test was written for -- that no record the owner
    # admitted by hand is missing from the layer a household gets.
    return [f"admitted and not in the default layer: {_primary_name(r)!r}"
            for _, r in rows.iterrows() if str(r["id"]) not in in_default]


def published_records_our_classifier_refuses(places) -> list[str]:
    """Published as a grocery while `classify_grocery` calls it `not_a_grocery`.

    A guard and deliberately NOT a filter: giving `grocery` a class filter would mean the next
    brand added to `NOT_A_GROCERY_BRANDS` silently removed published records. A red test puts a
    person in front of the contradiction instead.
    """
    from locfinder.places.grocery import classify_grocery

    published = select_overture(places, "grocery")
    return [f"{record['id']} {_primary_name(record)!r}"
            for _, record in published.iterrows()
            if classify_grocery(record) == "not_a_grocery"]


def ask_fifteen_entries_without_their_evidence(places) -> list[str]:
    """Ask-15 removals that are still published, or whose reason does not carry its evidence.

    The 2026-11-18 decision forbids parsing a name to guess what KIND of shop something is, so
    each reason rests on the record's own fields or on an external check. This asserts the SHAPE
    of that evidence, because content is what a reader checks and shape is what a test can.
    """
    published = set(select_overture(places, "grocery")["id"])
    bad = []
    for place_id, why in exclusions.EXCLUDED_PLACE_IDS.items():
        # **Recognised by `ask 15` alone, and the DATE is then required.** This used to gate on
        # `"ask 15, 2026-11-23"` and then ask whether `"2026-11-23"` was missing -- a branch no
        # input could reach, and a hole besides: an ask-15 reason that lost its date was not
        # reported, it was skipped, so it left the rule's attention entirely. Review 2026-12-02,
        # finding 10. Measured when this changed: both markers select the same eleven entries, so
        # nothing about the real table moved.
        if "ask 15" not in why:
            continue
        if place_id in published:
            bad.append(f"{place_id} is still published")
        if "2026-11-23" not in why:
            bad.append(f"{place_id} does not carry its date")
        if "answered cells" not in why:
            bad.append(f"{place_id} does not say what it was answering")
        if "Nearest surviving grocery" not in why:
            bad.append(f"{place_id} does not say whether removing it orphans the site")
        if not ("websites" in why or "address" in why.lower() or "names.primary" in why
                or "owner named this record" in why):
            bad.append(f"{place_id} names no evidence")
    return bad


#: The words this metro's records actually use, rather than a general idea of "ethnic". All three
#: of our sources under-record shops in the neighbourhoods these serve, so a missing record there
#: is evidence about the sources and not about the shop.
PROTECTED_WORDS = ("tienda", "tortill", "halal", "carniceria", "mercado", "oriental", "asian",
                   "african", "caribbean", "mexican", "latino", "ranchito", "variedades")


def protected_records_removed_by_ask_fifteen(places) -> list[str]:
    """Ask-15 removals whose name carries one of the words the owner protected by name."""
    ask15 = {pid for pid, why in exclusions.EXCLUDED_PLACE_IDS.items()
             if "ask 15, 2026-11-23" in why}
    rows = places[places["id"].isin(ask15)]
    return [_primary_name(r) for _, r in rows.iterrows()
            if any(word in _primary_name(r).lower() for word in PROTECTED_WORDS)]


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_every_table_id_exists_in_the_accepted_frame_and_lands_where_it_should():
    """THE ONLY TEST HERE THAT CONSULTS THE WORLD, and it exists because of a demonstrated hole.

    The sixth review replaced an admitted id with the nonexistent UUID
    `00000000-0000-4000-8000-000000000123`, kept its reason and the count of 23, and **all 49
    tests passed** while the real published selection fell 555 to 554. Every assertion in this
    module was about the shape of a table.

    So this one asserts the four things the tables actually promise about the data:

    * every id in every table **exists** in the accepted frame;
    * every admitted record **reaches** the published `grocery` selection;
    * every excluded record does **not** reach it;
    * every held bay **does** reach it, and every lifted bay's parent **does** too -- which is the
      invariant the whole bay episode was about, checked against the selector rather than against
      another table.
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    assert missing_or_misplaced_table_ids(places) == []


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_the_published_grocery_count_is_the_one_recorded_in_the_notes():
    """A count quoted without a date is meaningless, so the number the notes carry is pinned here.

    **This is a count of what the SELECTOR returns, not of what the published bundle contains.**
    The published walk bundle was rebuilt from this selector on 2026-11-22 (ask 7) and agrees with
    the 555; the published DRIVE layer was built on 2026-11-16 and does not. If this test and a
    published artifact disagree, that is a rebuild, not an edit to these numbers.

    `grocery` moved 555 -> 553 -> 542 on 2026-11-23. Ask 14 removed `Pet Dairy` and
    `Market at Colonnade Center`, both of which `classify_grocery` already refused; ask 15 removed
    eleven records that are not shops you can walk into. Neither ask touched a `supermarket`, so
    that count does not move with them. `specialty_grocery` 33 -> 32 because one of the eleven,
    `Body Agape Holistic`, carried Overture primary `organic_grocery_store` and was therefore
    published as a specialty grocer rather than as unclassified.

    `specialty_grocery` 32 -> 31 on 2026-11-30, under owner ask 19. Publishing the category for
    the first time put its membership rule under load, and 18 of the 32 rested on Overture's
    `taxonomy.primary` field alone -- the one grocery rule in this project still decided by the
    data rather than by an explicit table. That field files a `Food Lion` at 55 Ford Meadows Dr
    as `international_grocery_store`, confidence 0.99, brand field empty. `classify_grocery` now
    refuses a `SPECIALTY_PRIMARIES` claim where the NAME carries a chain `SUPERMARKET_BRANDS`
    already holds, and answers `unclassified`. It cost the layer 48 cells and moved no threshold
    out to 45 minutes, so that record was nobody's nearest specialty grocer within a walk.

    The screen reaches exactly as far as the table does. Two real `Save-A-Lot` stores were filed
    the same way and were not caught, because Save-A-Lot was not in `SUPERMARKET_BRANDS` and
    adding a chain is a decision. Owner ask 23 made it, 2026-11-30.

    `specialty_grocery` 31 -> 26 and `grocery` 542 -> 539, under ask 23, in two separate moves:

    * **Save-A-Lot into `SUPERMARKET_BRANDS`** takes both stores out of `specialty_grocery` --
      `chain_in_name` now reads the chain, so the taxonomy claim is refused and they answer
      `unclassified`. It does NOT put them into `supermarket`: their brand field is empty, and
      that route needs footprint corroboration and a review. `supermarket` stays 265 with an
      identical id set, which is the control on this change.
    * **Three records removed by id**: `Akea`, a health-and-nutrition company at a suite address;
      `Aloe Verapol, Llc`, with no listing anywhere and the lowest confidence of the five;
      and `Carolina Hemp Traders`, a hemp and CBD business. All three arrived through Overture's
      `organic_grocery_store` value, which holds four records in this metro of which exactly one,
      `Earth Fare`, is a grocery -- so the value was kept and the three went individually. They
      leave `grocery` too, because none is a shop you can buy groceries in.

    `supermarket` moved 242 -> 262 -> 265 on 2026-11-23, and every step is a decision rather than
    drift. Ask 18 added the last three: two Publix and a Walmart Supercenter whose Overture `brand`
    field is empty, admitted by id in `CURATED_CHAIN_SUPERMARKETS` on their OSM and store-locator
    evidence. The footprint could not speak for them -- we hold no building data within 500 m of
    two of the three sites. Owner ask 13(a) made `supermarket` the layer a household is served by default, which
    made it a published category for the first time; the 23 owner admissions had been keyed on
    `grocery` alone, so the narrow selector could not see them. 20 of the 23 are Aldi, Walmart and
    Publix records our own classifier calls supermarkets, and they now select. The other three
    carry no `brand` field and are pinned separately below.
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    assert count_mismatches(places, RECORDED_COUNTS) == []


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_every_admission_a_supermarket_reaches_the_default_layer():
    """The fixture test in `test_categories` pins the MECHANISM on a hand-built frame. This pins
    the OUTCOME on the real data, because the mechanism working on a fixture is not the claim --
    the claim is that no record the owner admitted by hand is missing from the layer a household
    actually gets.

    All 23 reach it as of owner ask 18, 2026-11-23. The three that used to stay out were brandless
    records whose names carry a chain already in `SUPERMARKET_BRANDS`; they are now admitted by id
    in `CURATED_CHAIN_SUPERMARKETS` against their OSM and store-locator evidence.

    The expectation is an EMPTY LIST rather than a count of zero, so that a record falling out
    again names itself here instead of reporting a number that moved.
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    assert admissions_missing_from_the_default_layer(places) == []


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_no_published_grocery_record_is_one_our_own_classifier_refuses():
    """Two parts of this codebase disagreeing, with the published layer carrying the one that was
    never asked, is not a judgement call -- it is a defect.

    `grocery` is taxonomy-based and never calls `classify_grocery`, so a record whose BRAND is in
    `NOT_A_GROCERY_BRANDS` was published as a grocery destination anyway. Owner ask 14, 2026-11-23:
    remove them.

    This is a guard and deliberately NOT a filter. Giving `grocery` a class filter would mean the
    next brand added to `NOT_A_GROCERY_BRANDS` silently removed published records, and a published
    number may not move as a side effect of a name being typed into a table. A red test puts a
    person in front of the next contradiction instead, which is the whole difference.
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    refused = published_records_our_classifier_refuses(places)
    assert not refused, (
        "published as a grocery while `classify_grocery` refuses them: " + "; ".join(refused))


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_every_ask_fifteen_removal_is_gone_and_names_its_own_evidence():
    """Owner ask 15, 2026-11-23: eleven records that are not shops you can walk into.

    The 2026-11-18 decision forbids parsing a name to guess what KIND of shop something is, so
    each reason has to rest on something else. Every one of these rests on the record's OWN fields
    -- the `websites` value Overture carries, or the address shape -- and the four largest were
    also checked against a public source. This asserts the shape of that evidence rather than its
    content, because content is what a reader checks and shape is what a test can.
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    ask15 = {pid: why for pid, why in EXCLUDED_PLACE_IDS.items() if "ask 15, 2026-11-23" in why}
    assert len(ask15) == 11, f"{len(ask15)} ask-15 removals, expected 11"
    assert ask_fifteen_entries_without_their_evidence(places) == []


@pytest.mark.skipif(not ACCEPTED_PLACES_PARQUET.exists(),
                    reason="the accepted places frame is not on this machine")
def test_no_tienda_tortilleria_or_ethnic_market_was_removed():
    """The explicit condition on ask 15, and the one worth a test of its own.

    All three of our sources under-record shops in the neighbourhoods these serve, so a missing
    record there is evidence about the sources and not about the shop. The owner excluded them by
    name when approving the removal; this asserts no removal reaches one, matching on the words
    that actually appear in this metro's records rather than on a general idea of "ethnic".
    """
    places = gpd.read_parquet(ACCEPTED_PLACES_PARQUET)
    hits = protected_records_removed_by_ask_fifteen(places)
    assert hits == [], f"ask 15 removed a protected record: {hits}"


def test_nothing_is_both_held_and_dropped():
    assert not (set(HELD_SERVICE_POINTS) & set(EXCLUDED_PLACE_IDS))
    assert not (set(HELD_SERVICE_POINTS) & set(DROPPED_PLACE_IDS))


def test_no_admitted_record_is_also_excluded():
    """Admitting and excluding the same record is a contradiction the chokepoint would resolve
    silently in favour of exclusion. Better to fail here."""
    assert not (set(INCLUDED_PLACE_IDS["grocery"]) & set(DROPPED_PLACE_IDS))


def test_the_three_ask_six_records_are_excluded():
    """The office at the Food House coordinate, the distribution centre our own classifier calls
    `not_a_grocery`, and `Variety Pick-Up`."""
    for pid in ("4ff51c50-4e5d-4b0d-8bbe-ddb55a26be53",
                "ee14e175-556e-4b89-af7b-adea914d618c",
                "c8899cfc-9df9-4d98-b186-063ed5581515"):
        assert pid in EXCLUDED_PLACE_IDS
        assert "PRELIMINARY" in EXCLUDED_PLACE_IDS[pid]


def test_variety_pickup_records_that_it_is_the_weakest_entry():
    """It was removed on its name plus the absence of corroboration, which is the thinnest basis
    in the table. The entry has to say so, because the next session will not remember."""
    reason = EXCLUDED_PLACE_IDS["c8899cfc-9df9-4d98-b186-063ed5581515"]
    assert "WEAKEST" in reason
    assert "REVISIT" in reason.upper()


def test_the_four_published_walmart_stores_are_not_excluded():
    for store in PUBLISHED_WALMART_STORES:
        assert store not in DROPPED_PLACE_IDS, f"{store} is a real Walmart store"
    g = grocery_frame(PUBLISHED_WALMART_STORES)
    assert len(select_overture(g, "grocery")) == len(PUBLISHED_WALMART_STORES)


def test_the_published_layer_excludes_by_id_and_never_by_name():
    """A record NAMED like a collection bay, whose id nobody listed, is still published.

    REWRITTEN 2026-11-19. The previous version passed a frame with no `names` field, so it
    asserted nothing: the fifth review added a name filter to the published path and all 33 tests
    still passed. This version supplies the name, so collapsing the id table into a name rule
    fails here.
    """
    from locfinder.places.grocery import names_a_service_point
    assert names_a_service_point(BAY_NAME), "the screen must reject this name for the test to bite"
    unlisted = "7c0ffee0-0000-4000-8000-000000000000"
    assert unlisted not in DROPPED_PLACE_IDS
    g = grocery_frame([unlisted], names=[BAY_NAME])
    assert g.iloc[0]["names"]["primary"] == BAY_NAME, "the frame must actually carry the name"
    assert list(select_overture(g, "grocery")["id"]) == [unlisted]


def test_the_food_house_is_in_dropped_place_ids():
    """The one derived set every builder goes through, so none can route around the decision."""
    assert FOOD_HOUSE in DROPPED_PLACE_IDS
# ---------------------------------------------------------------------------
# The INCLUSION mechanism, added 2026-11-19 when ask 5 was rebuilt. `EXCLUDED_PLACE_IDS` only ever
# removed; there was no way to admit a record whose taxonomy fails to claim something it IS, which
# is why a real Walmart Supercenter filed as `department_store` could not reach the `grocery`
# wedge no matter how good the evidence was.
#
# POPULATED 2026-11-19 with 23 records. These tests are the seam's proof, NOT evidence that any
# admitted record is a shop -- see `test_every_table_id_exists_in_the_accepted_frame` for the only
# test here that consults the world. Adding a record
# moves a published number upward and is the owner's decision.
# ---------------------------------------------------------------------------

FORCED = "11111111-2222-4333-8444-555555555555"


def department_store_frame(ids):
    """A frame the `grocery` wedge does NOT match: the Walmart Supercenter problem exactly."""
    tax = {"primary": "department_store", "hierarchy": ["shopping", "department_store"]}
    return gpd.GeoDataFrame(
        {
            "id": list(ids),
            "taxonomy": [tax] * len(ids),
            "names": [{"primary": "Walmart"} for _ in ids],
        },
        geometry=[Point(i, 0) for i in range(len(ids))],
        crs="EPSG:32617",
    )


def test_the_inclusion_table_is_populated_and_every_entry_is_preliminary():
    """POPULATED 2026-11-19 on the owner's instruction to push through. 23 records: 20 from the
    screen, two Publix stores the screen could only list for review because Overture gives them
    no category at all, and one Walmart the proximity-doubt gate flagged against a different
    shop. Every entry must carry its evidence AND say the data are preliminary."""
    entries = INCLUDED_PLACE_IDS["grocery"]
    assert len(entries) == 23, f"expected 23 admitted records, got {len(entries)}"
    for place_id, reason in entries.items():
        assert len(place_id) == 36, f"{place_id!r} is not an Overture uuid"
        assert len(reason) > 80, f"{place_id} has no usable evidence: {reason!r}"
        assert "PRELIMINARY" in reason, f"{place_id} is not marked preliminary"


def test_a_department_store_does_not_reach_grocery_on_its_own():
    """The defect the mechanism exists for. If this ever passes without an inclusion, the wedge
    has been widened and `grocery` now means something else."""
    g = department_store_frame([FORCED])
    assert list(select_overture(g, "grocery")["id"]) == []


def test_an_included_id_reaches_grocery_despite_its_taxonomy(monkeypatch):
    monkeypatch.setitem(INCLUDED_PLACE_IDS["grocery"], FORCED, "a real Supercenter, corroborated")
    g = department_store_frame([FORCED])
    assert list(select_overture(g, "grocery")["id"]) == [FORCED]


def test_exclusion_beats_inclusion(monkeypatch):
    """A record in BOTH tables is dropped. The exclusion table is the owner saying the record is
    not the thing it claims to be, which outranks counting it in; if this ever flips, an excluded
    record could be forced back into a published layer by a second table."""
    monkeypatch.setitem(INCLUDED_PLACE_IDS["grocery"], HARRIS_LAKE, "mistakenly admitted")
    g = department_store_frame([HARRIS_LAKE])
    assert list(select_overture(g, "grocery")["id"]) == []


def test_inclusion_is_per_category_and_does_not_leak(monkeypatch):
    """A grocery inclusion must not admit the record to `park`, or one decision would silently
    become several."""
    monkeypatch.setitem(INCLUDED_PLACE_IDS["grocery"], FORCED, "grocery only")
    assert FORCED in forced_into("grocery")
    assert FORCED not in forced_into("park")
    g = park_frame([FORCED])
    g["id"] = [FORCED]
    assert list(select_overture(g, "grocery")["id"]) == [FORCED]


def test_the_seam_answers_cleanly_with_an_empty_table():
    """A seam is only worth having if it survives its first user leaving -- the same reason
    `flagged_closure_reason` stayed when its table emptied."""
    assert len(forced_into("grocery")) == 23, "grocery was populated 2026-11-19"
    assert forced_into("park") == frozenset(), "no category but grocery has inclusions"
    assert forced_into("a category that does not exist") == frozenset()
    assert inclusion_reason("grocery", FORCED) is None, "an id nobody admitted has no reason"
    assert inclusion_reason("park", FORCED) is None


#: Every name a reason quotes as its witness: `FSQ 'X'`, `named 'X'`.
WITNESS_RE = re.compile(r"(?:FSQ|named) '([^']+)'")


def witnesses(reason: str) -> list[str]:
    """The record names a reason offers as evidence, as a person reading it would list them."""
    clause = reason.split("Corroborated: ", 1)
    return WITNESS_RE.findall(clause[1] if len(clause) > 1 else reason)


def test_no_inclusion_is_witnessed_by_a_bay_or_a_department():
    """**The guard that was missing.** Twenty of the 23 reasons were rewritten and nothing failed.

    Before `dcf3516` the screen applied `names_a_service_point` to the Overture candidate and not
    to the Foursquare row it matched, so nine of fourteen proposed Walmarts were corroborated by a
    department or a bay -- and TWICE by `Walmart Grocery Pickup and Delivery`, the exact record
    type this project spends its time removing. That fix went into the screen and the TABLE kept
    the sentences, which is `3859f26` fixing the entries and not the header with the halves
    swapped.

    A reason is not prose. It is the record of why a published number went up, so what it NAMES as
    its witness has to survive the same test the witness itself would.
    """
    from locfinder.places.grocery import names_a_service_point, names_part_of_a_store

    offenders = []
    for category, entries in INCLUDED_PLACE_IDS.items():
        for place_id, reason in entries.items():
            for name in witnesses(reason):
                if names_a_service_point(name) or names_part_of_a_store(name):
                    offenders.append(f"{category}/{place_id[:8]} cites {name!r}")
    assert not offenders, "a reason cites a record that is not a shop:\n  " + "\n  ".join(offenders)


def test_the_witness_check_can_actually_fail(monkeypatch):
    """A guard nobody has watched fail is decoration."""
    monkeypatch.setitem(
        INCLUDED_PLACE_IDS["grocery"], FORCED,
        "Walmart at 1 Example Rd. Corroborated: FSQ 'Walmart Grocery Pickup and Delivery' at "
        "20.0 m, no closure recorded in the 2025-01-10 snapshot. PRELIMINARY.")
    with pytest.raises(AssertionError, match="not a shop"):
        test_no_inclusion_is_witnessed_by_a_bay_or_a_department()


def test_no_reason_asserts_that_a_record_is_open():
    """Nothing in these sources reports that a shop is trading TODAY.

    The Foursquare snapshot is dated 2025-01-10 and a blank `date_closed` in it means no closure
    had been recorded by then -- twenty-two months ago. Every reason that said `open at 19.8 m`
    was converting an absent field into a present fact, which is ledger instance 61 wearing a
    different hat: *an empty search measures the search, not the world.*
    """
    for category, entries in INCLUDED_PLACE_IDS.items():
        for place_id, reason in entries.items():
            lowered = reason.lower()
            assert "' open at" not in lowered, f"{category}/{place_id}: {reason}"
            assert "is open at" not in lowered, f"{category}/{place_id}: {reason}"


def test_every_fsq_witness_dates_itself_to_the_snapshot():
    """A claim read off a snapshot carries the snapshot's date, so its age is visible."""
    for category, entries in INCLUDED_PLACE_IDS.items():
        for place_id, reason in entries.items():
            if "FSQ '" not in reason:
                continue
            assert "2025-01-10" in reason, (
                f"{category}/{place_id} quotes a Foursquare record without dating it: {reason}")


def test_every_inclusion_would_have_to_record_why(monkeypatch):
    """No longer vacuous: the table holds 23 records. It is here so that an entry with no
    reason fails rather than being noticed later."""
    for category, entries in INCLUDED_PLACE_IDS.items():
        for place_id, reason in entries.items():
            assert len(place_id) == 36, f"{place_id!r} is not an Overture uuid"
            assert len(reason) > 40, f"{category}/{place_id} has no usable reason: {reason!r}"
    monkeypatch.setitem(INCLUDED_PLACE_IDS["grocery"], FORCED, "too short")
    bad = [pid for pid, why in INCLUDED_PLACE_IDS["grocery"].items() if len(why) <= 40]
    assert bad == [FORCED], "the check above must actually be able to fail"
# ---- the positive controls, which run with no data at all ------------------------------------
#
# Every rule above is a claim about the published selection, and every test of it skips when
# `data/triangle/overture_places_accepted.parquet` is absent. A skip reads like a pass, so each
# rule is exercised here against a frame built to break it. **If a rule stops being able to
# object, these fail where the real-data tests would say nothing.**
#
# They are controls in the strict sense: the planted violation is named in the assertion, so a
# rule that objects for some OTHER reason -- progress-note instance 30, a positive control that
# can pass on the wrong cause -- fails them too.

#: A record Overture files as a grocery, which is what makes it selectable without an admission.
GROCERY_TAXONOMY = {"primary": "grocery_store", "hierarchy": ["eat_and_drink", "grocery_store"]}


def _places(*rows):
    """A frame shaped like the accepted Overture extract, with only the fields the rules read."""
    from shapely.geometry import Point

    filled = []
    for i, row in enumerate(rows):
        record = {
            "id": row.get("id", f"synthetic-{i}"),
            "taxonomy": row.get("taxonomy", GROCERY_TAXONOMY),
            "names": {"primary": row.get("name", f"Synthetic Shop {i}")},
            "brand": row.get("brand", {"names": {"primary": ""}}),
            "confidence": row.get("confidence", 0.9),
        }
        filled.append(record)
    return gpd.GeoDataFrame(filled, geometry=[Point(0, i) for i in range(len(filled))],
                            crs="EPSG:4326")


def test_the_table_contract_objects_to_an_id_that_is_not_in_the_data(monkeypatch):
    """The hole the sixth review demonstrated: a nonexistent UUID in a table, every test green.

    The real-data test is the only one in this module that consults the world. This proves it
    would notice, on a machine that has no world to consult.
    """
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS",
                        {"00000000-0000-4000-8000-000000000123": "a record that does not exist"})
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    bad = missing_or_misplaced_table_ids(_places({"id": "real-shop"}), lifted={})
    assert any("in a table and not in the data" in line and "000000000123" in line
               for line in bad), bad


def test_the_table_contract_objects_to_an_admission_that_does_not_reach_the_layer(monkeypatch):
    """An admission is the owner saying this record IS the thing. If it does not select, the
    decision was recorded and not applied -- which is the failure mode the admissions exist for.

    **The record EXISTS and is still not published.** The first version planted an id that was
    in no frame at all, so the "not in the data" promise broke in the same breath: weakening the
    rule's test from `pid not in selected` to `pid not in ids` left this control green, because
    an absent id satisfies both (review 2026-12-02, finding 9). Admitted AND excluded is the
    shape that isolates it: exclusion beats inclusion, so the record is in the frame, is named by
    the admissions table, and does not reach the layer.
    """
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS",
                        {"admitted-and-excluded": "excluded, for the control"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", frozenset({"admitted-and-excluded"}))
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS",
                        {"grocery": {"admitted-and-excluded": "owner admission, for the control"}})
    bad = missing_or_misplaced_table_ids(_places({"id": "admitted-and-excluded"}), lifted={})
    assert bad == ["admitted but not published: admitted-and-excluded"], bad


def test_the_table_contract_objects_to_an_exclusion_that_is_still_published(monkeypatch):
    """The other direction, and the one a careless filter order would produce."""
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    # Excluded in the table that `missing_or_misplaced_table_ids` reads, and NOT excluded in the
    # one `drop_excluded` reads, which is how a record can be in both states at once.
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {"still-here": "excluded, for the control"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", set())
    bad = missing_or_misplaced_table_ids(_places({"id": "still-here"}), lifted={})
    assert any("excluded but still published: still-here" in line for line in bad), bad


def test_the_table_contract_objects_to_a_held_bay_that_is_not_published(monkeypatch):
    """A held bay is a service point kept BECAUSE it is the only record at its site.

    If it stops being published the site loses its only record, which is the invariant the whole
    bay episode was about. Planted: held in the table, dropped from the selection.
    """
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS",
                        {"held-bay": "the only record at this site, for the control"})
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", frozenset({"held-bay"}))
    bad = missing_or_misplaced_table_ids(_places({"id": "held-bay"}), lifted={})
    assert bad == ["held but not published, so the site lost its only record: held-bay"], bad


def test_the_table_contract_objects_to_a_lifted_bay_whose_parent_is_gone(monkeypatch):
    """Lifting a bay is only safe while the record that replaces it is published.

    The bay is removed because its parent site carries a proper record; if that parent is not in
    the selection, the lift removed the site's representation instead of improving it.
    """
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS", {})
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", frozenset())
    bad = missing_or_misplaced_table_ids(_places({"id": "the-bay"}),
                                         lifted={"the-bay": "absent-parent"})
    assert bad == ["a bay was removed and its replacement is not published: "
                   "the-bay->absent-parent"], bad


def test_the_counts_rule_objects_when_the_selector_returns_something_else():
    """A count quoted without a date is meaningless; a count nothing compares is worse.

    The real test pins 539 / 265 / 26. This proves the comparison happens, against a frame whose
    answer is one.
    """
    bad = count_mismatches(_places({"id": "the-only-shop"}), RECORDED_COUNTS)
    assert any("grocery: the selector returns 1" in line for line in bad), bad
    assert len(bad) == 3, bad


def test_the_admissions_rule_objects_when_an_admission_misses_the_default_layer(monkeypatch):
    """The defect that actually happened, planted: an admission keyed on `grocery` alone.

    Three of the 23 stayed out of `supermarket` until owner ask 18, because the admissions were
    keyed on `grocery` and Overture files those records outside `grocery_store` -- an Aldi as
    `discount_store`, a Walmart as `department_store`. The taxonomy mask drops them and only a
    `supermarket` key brings them back. This plants exactly that shape: admitted in `grocery`,
    filed as a department store, absent from the layer a household gets by default.

    **This control is also what showed the rule's other half was unfalsifiable.** It first planted
    a specialty-branded admission and expected the classifier assertion to object; what objected
    was this one, because `grocery_classes` makes the other impossible. The inert half is gone.
    """
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS",
                        {"grocery": {"admitted-department-store": "owner admission, for the "
                                     "control"}})
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", set())
    frame = _places({"id": "admitted-department-store", "name": "Walmart Supercenter",
                     "taxonomy": {"primary": "department_store",
                                  "hierarchy": ["shopping", "department_store"]}})
    bad = admissions_missing_from_the_default_layer(frame)
    assert bad == ["admitted and not in the default layer: 'Walmart Supercenter'"], bad


def test_the_classifier_rule_objects_to_a_published_record_it_refuses(monkeypatch):
    """`grocery` is taxonomy-based and never calls `classify_grocery`, which is how a record whose
    brand is in `NOT_A_GROCERY_BRANDS` was published as a grocery destination (owner ask 14)."""
    from locfinder.places.grocery import NOT_A_GROCERY_BRANDS

    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", set())
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    refused_brand = sorted(NOT_A_GROCERY_BRANDS)[0]
    frame = _places({"id": "not-a-grocery", "name": refused_brand,
                     "brand": {"names": {"primary": refused_brand}}})
    bad = published_records_our_classifier_refuses(frame)
    assert any("not-a-grocery" in line for line in bad), (bad, refused_brand)


def test_the_ask_fifteen_rule_objects_to_a_reason_with_no_evidence(monkeypatch):
    """Each ask-15 reason must carry what it was answering, whether it orphans the site, and
    evidence from the record's own fields -- never the name alone (the 2026-11-18 decision)."""
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS",
                        {"thin-reason": "ask 15, 2026-11-23: it looked wrong"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", set())
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    bad = ask_fifteen_entries_without_their_evidence(_places({"id": "some-shop"}))
    assert any("does not say what it was answering" in line for line in bad), bad
    assert any("names no evidence" in line for line in bad), bad
    assert any("orphans the site" in line for line in bad), bad


def test_the_ask_fifteen_rule_objects_to_a_removal_that_lost_its_date(monkeypatch):
    """The branch that could not fire, now that `ask 15` alone marks an entry.

    A reason with everything else and no date was previously SKIPPED rather than reported, which
    is worse than a dead check: the entry left the rule's attention altogether. Review
    2026-12-02, finding 10.
    """
    monkeypatch.setattr(
        exclusions, "EXCLUDED_PLACE_IDS",
        {"undated": "ask 15: answered cells 0 at 20 min; Nearest surviving grocery 1.1 km; "
                    "websites field empty"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", {"undated"})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    bad = ask_fifteen_entries_without_their_evidence(_places({"id": "some-shop"}))
    assert bad == ["undated does not carry its date"], bad


def test_the_ask_fifteen_rule_objects_to_a_removal_that_is_still_published(monkeypatch):
    """The other branch no control reached: removed in the table, still in the layer.

    This is the state the whole exclusion machinery exists to prevent, and until now only the
    real-data test spoke for it -- which is to say, only on this machine.
    """
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {"still-there": WELL_FORMED_ASK15})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", frozenset())
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    bad = ask_fifteen_entries_without_their_evidence(_places({"id": "still-there"}))
    assert bad == ["still-there is still published"], bad


def test_the_protected_words_rule_objects_to_a_tortilleria_being_removed(monkeypatch):
    """The explicit condition on ask 15. All three of our sources under-record shops in the
    neighbourhoods these serve, so a missing record there is evidence about the sources."""
    monkeypatch.setattr(
        exclusions, "EXCLUDED_PLACE_IDS",
        {"a-protected-shop": "ask 15, 2026-11-23: answered cells; Nearest surviving grocery 1km; "
                             "websites field empty"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", {"a-protected-shop"})
    frame = _places({"id": "a-protected-shop", "name": "Tortilleria La Perla"})
    assert protected_records_removed_by_ask_fifteen(frame) == ["Tortilleria La Perla"]


def test_the_protected_words_rule_is_quiet_about_a_record_it_should_not_object_to(monkeypatch):
    """The other half of a control: it must not object to everything.

    A removal whose name carries none of the protected words is an ordinary ask-15 removal, and a
    rule that flagged it would make the real-data test unfailable in the useful direction.
    """
    monkeypatch.setattr(
        exclusions, "EXCLUDED_PLACE_IDS",
        {"an-office": "ask 15, 2026-11-23: answered cells; Nearest surviving grocery 1km; "
                      "websites field names a staffing agency"})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", {"an-office"})
    frame = _places({"id": "an-office", "name": "Acme Staffing Solutions"})
    assert protected_records_removed_by_ask_fifteen(frame) == []


#: An ask-15 reason with everything the rule requires, used by the quiet control below. Written
#: once: a reason that satisfies the shape is as much a part of the rule as one that does not.
WELL_FORMED_ASK15 = ("ask 15, 2026-11-23: answered cells 0 at 20 min; Nearest surviving grocery "
                     "1.1 km; websites field names a staffing agency")


def test_every_rule_is_quiet_on_a_frame_that_breaks_none_of_them(monkeypatch):
    """The half of a control nobody writes, and the one that makes the other eight mean something.

    A rule that objects to EVERYTHING passes every positive control above. So all six are given a
    frame they should have nothing to say about -- two records, one of them an ask-15 removal with
    a well-formed reason, tables that agree with the frame -- and silence is the assertion.

    Progress-note instance 30: a positive control that can pass on the wrong cause is not a
    control. This is how the eight above are kept from passing on the wrong cause.
    """
    monkeypatch.setattr(exclusions, "EXCLUDED_PLACE_IDS", {"dropped-shop": WELL_FORMED_ASK15})
    monkeypatch.setattr(exclusions, "DROPPED_PLACE_IDS", frozenset({"dropped-shop"}))
    monkeypatch.setattr(exclusions, "HELD_SERVICE_POINTS", {})
    monkeypatch.setattr(exclusions, "INCLUDED_PLACE_IDS", {"grocery": {}})
    frame = _places({"id": "dropped-shop", "name": "Acme Staffing Solutions"},
                    {"id": "kept-shop", "name": "Corner Grocery"})

    assert missing_or_misplaced_table_ids(frame, lifted={}) == []
    assert admissions_missing_from_the_default_layer(frame) == []
    assert published_records_our_classifier_refuses(frame) == []
    assert ask_fifteen_entries_without_their_evidence(frame) == []
    assert protected_records_removed_by_ask_fifteen(frame) == []
    # The counts rule is compared against what this frame actually holds, since the recorded
    # numbers are about the real extract: one record published, the dropped one gone.
    assert count_mismatches(frame, published_counts(frame)) == []
    assert published_counts(frame)["grocery"] == 1, (
        "the dropped record is still published, so this frame is not the clean one this control "
        "needs and every assertion above was about something else")
