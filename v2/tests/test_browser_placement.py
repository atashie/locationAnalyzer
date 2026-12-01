"""The browser run, pinned so it cannot quietly become a claim about nothing.

**THESE ARE HISTORY. The current evidence is `s3-14-placement-rerun-headless.json`**, pinned by
`tests/test_placement_rerun.py`.

`s3-11` (2026-11-15) and `s3-12` (2026-11-16) are the first two times a browser drew this
publication. Both were read against an oracle for `own_triangle_grocery_walk`. Two things have
happened since: the ask-7 republish of 2026-11-22 rebuilt the planes under them, and ask 26 on
2026-12-01 retargeted the oracle onto `own_triangle_supermarket_walk` -- the layer the page
actually opens with -- which renamed one probe and added another. So neither record is a run
against the committed oracle, and checking them against it asks a question that has no answer.

**What is still checkable without an oracle is most of what matters**, and it is what these tests
do:

**Each record must be a complete, internally consistent run.** Every probe present, no
disagreements inside its own probe list, the summary recomputed from the probes rather than read
off it, the hover landed on the cell it claims to describe, and both harm directions seen.

**Each must declare what superseded it, completely.** A record that quietly stops being current
is how a stale figure gets quoted. `test_every_historical_record_declares_what_superseded_it`
fails if either one lacks the declaration, and `test_the_supersession_declaration_is_complete`
fails if a declaration is vague.

**The two instrument defects must stay recorded.** They are the reason the first run reported
fourteen disagreements and the second zero, and a reader who sees only the zero would think the
expectation had been relaxed to meet the page. The repairs are in `probe_placement.js`, so the
record of why they are there has to survive beside them.

**The claim must stay inside its evidence.** Each run is one desktop Chrome at devicePixelRatio 1
at one view, and the affine check is read off an image. Those limits are asserted here because
they are exactly what a later summary would drop.
"""
from __future__ import annotations

import json
import pathlib
import re

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-11-browser-placement.json"
ORACLE = DOCS / "experiments" / "s3-10-drawn-pixel.json"
PROBE_JS = V2 / "spikes" / "g3-render" / "probe_placement.js"
SELFTEST_JS = V2 / "spikes" / "g3-render" / "probe_placement_selftest.mjs"


@pytest.fixture(scope="module")
def doc() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))


RERUN = DOCS / "experiments" / "s3-12-what-the-page-says-at-the-walked-cell.json"
CURRENT = DOCS / "experiments" / "s3-14-placement-rerun-headless.json"


@pytest.fixture(scope="module")
def rerun_doc() -> dict:
    if not RERUN.exists():
        pytest.skip(f"{RERUN.name} has not been written")
    return json.loads(RERUN.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def current_run(rerun_doc) -> dict:
    """The 2026-11-16 re-run, which was the current one for a fortnight and is now history too.

    **This name is kept rather than corrected on purpose.** It was the newest run from
    2026-11-16 until 2026-12-01, when the headless re-run replaced it; renaming it would make
    the diff harder to follow than the one sentence it takes to say so. `s3-14` is current.
    """
    return rerun_doc["the_rerun_against_the_corrected_oracle"]


def superseded(doc) -> dict | None:
    """The `superseded_by` block, or None. A record may declare that the world moved under it."""
    return doc.get("superseded_by")


def test_every_historical_record_declares_what_superseded_it(doc, rerun_doc, oracle):
    """**The guard that replaces the oracle comparison, and it is the stricter one.**

    A run may stop being current -- that is what regenerating a bundle and retargeting a layer
    do. What it may not do is stop being current SILENTLY, because then a reader finds the drift
    in a quoted number. The evidence that each of these needs the declaration is asserted here
    too: the committed oracle is about a different layer and a different probe set from the one
    either record was read against.
    """
    # **The premise, stated as a difference rather than as today's layer name.** This asserted
    # `oracle["published"]["layer"] == "own_triangle_supermarket_walk"` -- a forward dependency
    # that would make a legitimate future default change edit a test about history. What matters
    # is that the committed oracle is NOT the one these records were read against.
    assert oracle["published"]["layer"] != "own_triangle_grocery_walk", (
        "the committed oracle is for own_triangle_grocery_walk again, which is what both these "
        "records were read against. If the page now opens with it, these records may be live "
        "evidence once more -- check their probe sets against it rather than trusting the "
        "supersession declarations below")
    for name, record in (("s3-11", doc), ("s3-12", rerun_doc)):
        assert superseded(record), (
            f"{name} declares no `superseded_by`, and it was read against an oracle for "
            f"own_triangle_grocery_walk while the committed one is for "
            f"{oracle['published']['layer']}. Either re-run the session or record what "
            "superseded it; do not edit the record to agree with a file written after it.")


def test_the_supersession_declaration_is_complete(doc, rerun_doc):
    """A vague supersession is the same problem one level up.

    "superseded" on its own lets the next reader assume somebody checked. The declaration has to
    name the event, when, what is no longer established, and what would restore it.
    """
    for name, record in (("s3-11", doc), ("s3-12", rerun_doc)):
        s = superseded(record)
        assert s is not None, name
        for field in ("event", "when", "why", "what_is_no_longer_established",
                      "what_would_restore_it", "the_oracle_it_was_read_against"):
            assert field in s, f"{name}: the supersession does not say `{field}`"
        # `when` is a date, so the length floor the prose fields get would reject a correct value
        # -- it is checked for shape instead. The first version of this test asserted `len > 12`
        # on every field and failed on '2026-11-22', which is ten characters and exactly right.
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s["when"])), (name, s["when"])
        for field in ("event", "why", "what_is_no_longer_established",
                      "what_would_restore_it", "the_oracle_it_was_read_against"):
            assert len(str(s[field])) > 12, f"{name}: `{field}` says nothing: {s[field]!r}"
        assert any(word in s["event"].lower()
                   for word in ("republish", "rebuild", "retarget")), (name, s["event"])
        assert "what_is_current_instead" in s, (
            f"{name}: the declaration does not say where the current evidence is, which is the "
            "one thing a reader who has just been told to stop quoting this needs")
        assert "s3-14" in s["what_is_current_instead"], (name, s["what_is_current_instead"])


HISTORICAL_PROBE_IDS = [
    "corner_nw", "corner_ne", "corner_sw", "corner_se", "the_walked_cell",
    "boundary_north", "boundary_mid", "boundary_south", "inert_interior",
    "outside_west", "outside_north",
]


def test_the_rerun_is_kept_as_what_it_was(current_run):
    """s3-12's rerun was not pinned for completeness, and four probes satisfied everything.

    Review finding R10: keep only `boundary_north`, `boundary_mid`, `boundary_south` and
    `inert_interior` in the rerun's probe array and every loop in this file was still content --
    the run need not even have carried `ran: true`. A historical record that can be thinned
    until it says only what one wants is not a record.
    """
    run = current_run["run"]
    assert run["ran"] is True
    assert [p["id"] for p in run["probes"]] == HISTORICAL_PROBE_IDS, (
        [p["id"] for p in run["probes"]])
    assert current_run["disagreements"] == 0
    assert current_run["sensitive_probes_contradicting_the_card"] == 3


def test_the_first_run_is_kept_as_what_it_was(doc):
    """The 2026-11-15 record is not edited to agree with a file written after it.

    It is still a complete run of eleven probes with no disagreements against the oracle IT was
    read against. The probe ids are pinned to what that oracle carried, NOT to the committed one:
    comparing them to the current oracle is what broke when ask 26 renamed a probe, and the fix
    is to stop asking a historical record about a file written later.
    """
    run = doc["the_run"]
    assert run["ran"] is True
    assert [p["id"] for p in run["probes"]] == HISTORICAL_PROBE_IDS, (
        [p["id"] for p in run["probes"]])
    assert doc["oracle"].startswith("docs/experiments/s3-10-drawn-pixel.json"), doc["oracle"]


@pytest.fixture(scope="module")
def runs(doc, current_run) -> list:
    """Every run this repository presents as evidence, each with a label for the failure message.

    **Pass 55 F7.** The checks below used to take `doc` and therefore only ever examined the
    2026-11-15 run. The 2026-11-16 re-run is the one the oracle is now checked against -- the
    current confirmation -- and it was getting none of them.
    """
    runs = [("2026-11-15 (s3-11)", doc["the_run"]),
            ("2026-11-16 re-run (s3-12)", current_run["run"])]
    # **And the current one.** Pass 55 F7 was that these checks only ever examined the first
    # run; the same mistake one layer up is to leave the NEWEST run out of them, which is the
    # one a reader will quote. s3-14's `the_run` is the probe's own return value, the same
    # shape as the other two.
    if CURRENT.exists():
        runs.append(("2026-12-01 headless (s3-14)",
                     json.loads(CURRENT.read_text(encoding="utf-8"))["the_run"]))
    return runs


def test_every_probe_agreed_and_the_sensitive_ones_showed_the_contradiction(runs):
    """The result itself, and the shape that makes it a result rather than a tautology."""
    for label, run in runs:
        _every_probe_agreed(label, run)


def _every_probe_agreed(label, run):
    counted = sum(len(p["disagreements"]) for p in run["probes"])
    assert counted == 0, f"{label}: {counted} disagreements in the probes"
    assert run["disagreements_with_the_oracle"] == counted, (
        f"{label}: the run's own summary disagrees with its probes")
    sensitive = [p for p in run["probes"] if p["sensitive"]]
    assert len(sensitive) == 3 == run["sensitive_probes"], label
    contradicting = sum(1 for p in sensitive if p["the_picture_contradicts_the_card_here"])
    assert contradicting == 3, f"{label}: {contradicting}"
    assert run["sensitive_probes_where_the_picture_contradicted_the_card"] == contradicting, label
    for p in sensitive:
        assert p["drawn_minus_published_row"] == 1, (label, p["id"])
        assert p["the_picture_contradicts_the_card_here"] is True, (label, p["id"])
    # And the control that makes agreement non-automatic: a cell centre, where the two placement
    # rules agree at all 514 rows, had to agree and did.
    inert = next(p for p in run["probes"] if p["id"] == "inert_interior")
    assert inert["drawn_minus_published_row"] == 0, label
    assert inert["the_picture_contradicts_the_card_here"] is False, label


def test_both_harm_directions_were_seen_in_the_live_page(runs):
    """2,771 of the 5,801 are painted OUT while included. A run that only ever saw the other
    direction would not be evidence for the half that matters."""
    for label, run in runs:
        pairs = {(tuple(p["rgba_of_the_cell_the_card_names"]) == (0, 0, 0, 0),
                  tuple(p["rgba_under_the_pointer"]) == (0, 0, 0, 0))
                 for p in run["probes"] if p["sensitive"]}
        assert (False, True) in pairs, f"{label}: no probe painted out while the card included it"
        assert (True, False) in pairs, f"{label}: no probe painted in while the card excluded it"


def test_the_hover_landed_on_the_cell_it_claims_to_describe(runs):
    """The second instrument defect, inverted into a requirement: a card read one cell away is a
    card about somewhere else, and would have been reported as agreement.

    **Applied to every run, not only the first** -- pass 55 F7. Eleven timed-out hovers in the
    newest run passed every check in this file until this took `runs`.
    """
    for label, run in runs:
        for p in run["probes"]:
            hover = p["hover"]
            assert hover["placed_on_the_probe_cell"] is True, (label, p["id"])
            assert hover["timed_out"] is False, (label, p["id"])
            assert "Reading this spot" not in hover["card_text"], (label, p["id"])
            off = hover["pixels_from_the_probe_point"]
            assert abs(off["x"]) < 1 and abs(off["y"]) < 1, (label, p["id"], off)
            if p.get("card_cell"):
                assert hover["cell_under_the_pixel_the_pointer_reached"] == p["card_cell"], (
                    label, p["id"])


def test_the_card_a_household_gets_carried_all_three_disclosures(doc):
    """boundary_north is a PASS at exactly the default threshold, on a restricted route, to a
    junction carrying two places. This is the sentence those three disclosures were built for."""
    north = next(p for p in doc["the_run"]["probes"] if p["id"] == "boundary_north")
    text = north["hover"]["card_text"]
    assert north["hover"]["cell_label"].strip() == "(row 100, col 73)"
    assert "Weaver Street Market" in text
    assert "2 places at this junction" in text
    assert "restricted access" in text
    assert "20 min" in text


def test_the_two_instrument_defects_stay_recorded_beside_their_repairs(doc):
    """Fourteen disagreements became zero because the instrument was repaired, not because the
    expectation was relaxed. Both halves of that have to be readable together."""
    found = doc["the_first_run_found_two_defects_in_the_instrument_and_none_in_the_page"]
    assert sum(found["disagreements_by_probe_on_the_first_run"].values()) == 14
    assert "GEOMETRY agreed at all eleven probes" in found["what_happened"]
    colour = found["defect_1_translucent_colour_cannot_be_read_back"]
    assert "premultiplied" in colour["cause"]
    assert "OPAQUE" in colour["control_run_in_the_same_call"]
    pointer = found["defect_2_the_pointer_cannot_be_put_on_a_sub_pixel_point"]
    assert "464.378 arrives as 464" in pointer["cause"]

    probe_js = PROBE_JS.read_text(encoding="utf-8")
    assert "sameColour" in probe_js and "placePointer" in probe_js
    selftest = SELFTEST_JS.read_text(encoding="utf-8")
    assert "quantise" in selftest, "the stub no longer reproduces the canvas read-back"
    assert "Math.trunc(init.clientX)" in selftest, "the stub no longer truncates like a browser"


def test_the_affine_check_states_its_margin_and_what_is_judged_by_eye(doc):
    """The one error the probe cannot see, closed by a picture -- and a picture is weaker
    evidence than a number, which the record has to keep saying."""
    affine = doc["the_affine_check_the_probe_declares_it_cannot_make"]
    n = affine["numbers"]
    assert n["one_row_control_px"] == n["screen_pixels_per_row"]
    assert n["screen_pixels_per_row"] / n["published_minus_drawn_px"] > 3, (
        "the one-row control is no longer several times the sub-row gap, so the picture no "
        "longer separates the hypotheses")
    assert 0.2 < n["published_minus_drawn_rows"] < 0.37
    caveat = affine["what_is_still_judged_by_eye"]
    assert "read off an image, not computed" in caveat
    for rel in affine["images"]:
        assert (DOCS.parent / rel).exists(), rel


def test_the_claim_stays_inside_the_evidence(doc):
    """Every one of these is a sentence a later summary would drop."""
    nots = " ".join(doc["what_this_does_not_establish"])
    assert "phone" in nots
    assert "walked route" in nots
    assert "owner's call" in nots
    # Both halves, for the same reason as `test_the_artifact_says_what_it_does_not_establish`
    # in test_drawn_pixel.py: the sentence is what this run RECORDED, and it was changed the next
    # day. Dropping the first half rewrites a record; dropping the second leaves a reader quoting
    # a defect that has been fixed.
    assert "Every criterion you have on is satisfied here" in nots, (
        "the card's opening sentence as this run recorded it is gone, and the screenshot still "
        "shows it")
    assert "CHANGED 2026-11-16" in nots, (
        "the wording change is no longer recorded beside the sentence it replaced, so a reader "
        "of this artifact would report a fixed overclaim as live")
    assert (DOCS / "experiments" / "s3-11" / "card-after-pass54-wording.png").exists(), (
        "the screenshot of the new wording is missing, so the change is recorded only as prose")
    assert doc["where"]["browser"].startswith("Chrome")
    assert "devicePixelRatio 1" in doc["where"]["browser"]
