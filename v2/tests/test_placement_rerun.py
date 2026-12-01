"""The current browser evidence, pinned to the oracle it was actually read against. Ask 26.

`docs/experiments/s3-14-placement-rerun-headless.json` is the run that answers the question
`s3-11` and `s3-12` used to: does the page draw the published raster where the publication says
it is? It replaces them for two reasons, and both are why it needs its own tests.

**It is about the layer a household opens.** Both earlier runs were read against an oracle for
`own_triangle_grocery_walk`. The page has opened with `own_triangle_supermarket_walk` since the
ask-7 republish of 2026-11-22, and `measure_drawn_pixel.py` named its layer in a string constant,
so every figure in that oracle described a layer nobody sees unless they tick it. The oracle now
follows the page's own `default_on`, which is also what lets this run probe the OPENING state and
touch no control at all.

**It moved a real pointer.** Both earlier runs dispatched a synthetic `MouseEvent` at the canvas,
which skips hit testing: whatever is layered over the map is invisible to it. This run does the
same pass and then repeats it with `Input.dispatchMouseEvent` over the same screen pixels. The two
agree everywhere a pointer can reach the map -- which retires the question -- and at the one place
it cannot they disagree, because the attribution control covers the footprint's SE corner. That is
a finding about the page, recorded rather than smoothed over, and pinned here so it cannot drift.

What these tests do NOT do is re-run anything. This is a record of a session like the other two.
What they can do is stop it being quoted after the thing it describes has changed.
"""
from __future__ import annotations

import json
import pathlib
import re

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-14-placement-rerun-headless.json"
ORACLE = DOCS / "experiments" / "s3-10-drawn-pixel.json"
RUNNER = V2 / "scripts" / "run_placement_probe_headless.py"


@pytest.fixture(scope="module")
def doc() -> dict:
    if not ARTIFACT.exists():
        pytest.skip(f"{ARTIFACT.name} has not been written")
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def run(doc) -> dict:
    return doc["the_run"]


def test_the_run_is_against_the_oracle_that_is_committed(run, oracle):
    """A run against a different oracle is not evidence for this one.

    This is the check that failed when ask 26 retargeted the layer, and failing was correct: the
    two historical records stopped being runs against the committed file, so they were separated
    out and this run took their place. If it fails again, the oracle has moved under THIS record
    too and the answer is another run, not an edit.
    """
    assert run["ran"] is True
    assert run["oracle"]["max_offset_rows"] == oracle["displacement"]["max_offset_rows"]
    assert run["oracle"]["max_offset_metres"] == oracle["displacement"]["max_offset_metres"]
    assert [p["id"] for p in run["probes"]] == [p["id"] for p in oracle["probes"]]
    for seen, want in zip(run["probes"], oracle["probes"]):
        assert seen["sensitive"] == bool(want.get("sensitive")), seen["id"]
        assert seen.get("card_cell") == want.get("expected_published_cell"), seen["id"]

    # **Recomputed from the probes, never read from the summary** -- pass 55 F7. A run doctored
    # to contain timed-out hovers, wrong card text and explicit per-probe disagreements once
    # passed the equivalent test, because nothing read the probes.
    counted = sum(len(p.get("disagreements") or []) for p in run["probes"])
    assert counted == 0, f"{counted} disagreements recorded in the probes"
    assert run["disagreements_with_the_oracle"] == counted, (
        f"the summary says {run['disagreements_with_the_oracle']} and the probes say {counted}")


def test_the_run_is_about_the_layer_a_household_opens(doc, oracle):
    """The whole point of ask 26, asserted where a reader meets the claim.

    A record naming the right layer beside an oracle naming another is the drift again, one file
    along, so both halves are checked against each other rather than against a constant.
    """
    read_against = doc["the_oracle_it_was_read_against"]
    assert read_against["layer"] == oracle["published"]["layer"], (
        f"the record says it was read against {read_against['layer']!r} and the committed "
        f"oracle is for {oracle['published']['layer']!r}")
    assert oracle["which_layer_and_why"]["is_the_layer_a_household_meets_first"] is True
    assert read_against["is_the_layer_the_page_opens_with"] is True
    assert read_against["page_default_threshold_min"] == oracle["page_default_threshold_min"]


def test_it_ran_on_the_opening_state_with_nothing_touched(doc, oracle):
    """One criterion enabled, and it is the one the oracle is about.

    `worker.js` folds every enabled layer into `anyFail`, so a run with a second criterion ticked
    compares a single layer's oracle against an intersection and reports disagreements that have
    nothing to do with placement. Being able to probe the opening state without clicking anything
    is a consequence of the retarget: before it, the oracle's layer had to be ticked on by hand.
    """
    state = doc["the_opening_state_it_ran_in"]
    assert state["enabled"] == [oracle["published"]["layer_label"]], state["enabled"]
    assert state["threshold_min"] == oracle["page_default_threshold_min"]
    # Reset goes live at the FIRST MASK PAINT -- `app.js` enables it alongside Polygonize and
    # Auto-bench inside the `firstPaintDone` branch -- so a run that found it enabled is a run
    # whose overlay had painted before any probing. That is what s3-11's `what_would_restore_it`
    # said was in the way of an unattended run: the page was believed to need a panel scrollbar
    # drag before first paint. It does not here, and this is the evidence.
    # (This test first asserted the opposite, reading an enabled Reset as a sign something had
    # been clicked. Nothing had; the button simply does not mean that.)
    assert state["reset_enabled"] is True, (
        "Reset is still disabled, so the overlay had not painted when the probe ran and the "
        "mask it read was not the one a household sees")
    assert state["card_before_any_pointer"] == "Move the pointer over the map.", (
        "the card was not idle, so a pointer had been over the map before this run started")
    # Every criterion in the bundle is on screen: a panel with rows missing has fewer places for
    # the fold to go wrong, and the oracle assumes the page carries the bundle it was built from.
    assert len(state["rows"]) == len(
        json.loads((V2 / "spikes" / "g3-render" / "fixtures" / "published" / "manifest.json")
                   .read_text(encoding="utf-8"))["layers"])


def test_the_sensitive_probes_showed_the_displacement_in_the_live_page(run):
    """The result, and the shape that makes it a result rather than a tautology."""
    sensitive = [p for p in run["probes"] if p["sensitive"]]
    assert len(sensitive) == 3 == run["sensitive_probes"]
    for p in sensitive:
        assert p["drawn_minus_published_row"] == 1, p["id"]
        assert p["the_picture_contradicts_the_card_here"] is True, p["id"]
    assert run["sensitive_probes_where_the_picture_contradicted_the_card"] == 3

    # The controls: two cell centres, where the two placement rules agree at all 514 rows, had to
    # agree and did. Agreement at a sensitive probe would be the measurement failing; agreement
    # here is what makes agreement non-automatic.
    for pid in ("inert_interior", "shared_destination_node"):
        inert = next((p for p in run["probes"] if p["id"] == pid), None)
        assert inert is not None, f"the control {pid} is gone from the run"
        assert inert["drawn_minus_published_row"] == 0, pid
        assert inert["the_picture_contradicts_the_card_here"] is False, pid


def test_a_real_pointer_and_a_synthetic_event_read_the_same_card(doc):
    """The debt this run was asked to pay, and the reason it could be paid.

    Every hover result this project had recorded came from `new MouseEvent('mousemove', …)`,
    which is JavaScript asking the page to pretend. A run over the DevTools Protocol can dispatch
    a real browser input event. If the two had disagreed about the words on the card, every
    recorded hover would have been describing nothing a household gets.
    """
    real = doc["the_real_pointer_pass"]
    assert real["ran"] is True
    agreement = doc["do_the_two_kinds_of_pointer_agree"]
    assert agreement["compared"] is True
    assert agreement["differences"] == [], agreement["differences"]
    assert agreement["probes_the_real_pass_did_not_cover"] == []
    assert agreement["probes_compared"] >= 11, agreement["probes_compared"]
    assert "Input.dispatchMouseEvent" in real["probes"][0]["pointer"]["dispatched_by"]

    for probe in real["probes"]:
        assert probe["card_was_reset_before_this_probe"] is True, (
            f"{probe['id']}: the card was not driven back to its idle sentence first, so this "
            "reading could be the previous probe's card")
        if probe["the_pointer_reaches_the_map_here"]:
            assert not probe["timed_out"], probe["id"]
            assert probe["card_text"] != probe["the_card_this_reading_replaced"], probe["id"]


def test_the_attribution_covering_the_map_stays_recorded_and_measured(doc):
    """The finding the real pointer turned up, pinned so it cannot quietly change size.

    A synthetic event dispatched at the canvas reaches the hover handler whatever is drawn on
    top, so two recorded sessions read a card at the footprint's SE corner and reported
    agreement. A household moving a pointer there lands on `MapLibre | © OpenStreetMap
    contributors` and gets no card for the cell underneath.

    This is NOT repaired: the attribution has to stay visible and clickable, so making it ignore
    the pointer is a decision rather than a refactor. What is asserted is that the record keeps
    saying so, with the measurement rather than an impression.
    """
    findings = doc["findings"]
    assert findings, (
        "the record carries no findings. If the attribution no longer covers the map, delete "
        "this test and say so in the note; do not let a finding disappear from a record")
    covering = next((f for f in findings if "covered" in f["what"]), None)
    assert covering is not None, [f["what"] for f in findings]
    assert covering["probes_affected"] == ["corner_se"], covering["probes_affected"]

    measured = covering["how_much_of_the_map_pane"]
    assert measured["sample_step_px"] == 4
    assert measured["points_sampled"] > 50_000, measured["points_sampled"]
    # Around 0.6% of the pane, a strip at the bottom right. The band is wide enough not to fail
    # on a different window size and narrow enough that the control growing to cover a corner of
    # the map proper would break it.
    assert 0.2 < measured["share_of_the_map_pane_percent"] < 2.0, (
        measured["share_of_the_map_pane_percent"])
    box = measured["bounding_box_of_the_covered_points"]
    canvas = measured["map_canvas"]
    assert box["height"] < 0.1 * canvas["height"], (
        "the unreachable area is no longer a strip along one edge, which is what made this a "
        "footnote rather than a hole in the middle of the map")
    assert box["top"] > canvas["top"] + 0.5 * canvas["height"], "it has moved off the bottom edge"

    landed_on = " ".join(e["element"] for e in measured["what_a_pointer_lands_on_instead"])
    assert "attrib" in landed_on, (
        f"something other than the attribution is now covering the map: {landed_on}")
    assert "hit test the browser itself uses" in measured["how_this_was_measured"], (
        "the measurement no longer says it used the browser's own hit test; bounding boxes "
        "answered a different question and the record has to say which was used")


def test_the_claim_stays_inside_the_evidence(doc):
    """Every one of these is a sentence a later summary would drop."""
    nots = " ".join(doc["what_this_does_not_establish"])
    assert "phone" in nots
    assert "walked route" in nots, (
        "the record no longer says the walk belongs to another layer. band15min_pass-03 was "
        "walked for own_triangle_grocery_walk, so the probe at that coordinate is a located "
        "cell centre here and not a check against a walk")
    assert "AFFINE" in nots or "affine" in nots
    assert "THIS SPOT" in nots, (
        "the record no longer says which parts of the page this run does not touch, and the "
        "real-pointer pass covers hover cards only")
    assert re.search(r"devicePixelRatio 1", doc["where"]["browser"]), doc["where"]["browser"]
    assert doc["where"]["browser"].startswith("Chrome")
    assert "DevTools Protocol" in doc["where"]["driven_by"]
    assert (DOCS.parent / doc["the_screenshot"]).exists(), doc["the_screenshot"]


def test_the_runner_is_committed_beside_the_record():
    """`CLAUDE.md`: anything needed to rebuild a published artifact is committed alongside it.

    The spec and generator of one live page once existed only in a session temp directory. A
    browser run that cannot be repeated is an anecdote, and the thing that makes this one
    repeatable is the script -- so the record names it and the script has to be there.
    """
    assert RUNNER.exists(), f"{RUNNER.name} is gone and the run cannot be repeated"
    source = RUNNER.read_text(encoding="utf-8")
    assert "Input.dispatchMouseEvent" in source
    assert "elementFromPoint" in source, (
        "the runner no longer asks what a pointer actually lands on, which is the check that "
        "found the attribution covering the map")
    assert "wire.opening_layer" in source, (
        "the runner no longer refuses an oracle for a layer the page does not open with")
