"""The controls pressed by a real pointer, pinned to what the page showed afterwards.

`docs/experiments/s3-16-the-controls-under-a-real-pointer.json` is the first record in this
project of a state change made by a person rather than by a script. Every earlier one was
`checkbox.click()` or `slider.value = ...`, which reach the node directly and skip hit testing --
and the ask-25 review found an Unmute button that a scripted click pressed happily while
`pointer-events: none` stopped a household pressing it at all (ledger 71).

These tests re-run nothing. What they do is refuse to let the record be quoted after the thing it
describes has changed, and -- following review finding F2 of the ask-27 review -- they recompute
each control's verdict from the before and after the record saved, rather than reading the
`did_it_happen` the runner wrote beside them.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-16-the-controls-under-a-real-pointer.json"
RUNNER = V2 / "scripts" / "press_the_controls_with_a_real_pointer.py"
SPIKE = V2 / "spikes" / "g3-render"
sys.path.insert(0, str(V2 / "scripts"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import reading_source                                                       # noqa: E402


@pytest.fixture(scope="module")
def doc() -> dict:
    if not ARTIFACT.exists():
        pytest.skip(f"{ARTIFACT.name} has not been written")
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _blank(value) -> bool:
    return value in (None, "", "–", "-")


#: Every control the run is supposed to have pressed. **Without this, the record could be cut
#: down to one entry and all of these tests would still pass**: nothing counted them and nothing
#: named them (review 2026-12-02, finding 8).
EXPECTED_CONTROLS = ("Polygonize", "Clear polygon", "Auto-bench", "Reset")


def test_the_record_covers_every_control_and_the_page_it_was_taken_from(doc):
    """A record of six controls on one page, pinned to both.

    Two holes at once before this. The record could hold a single control and every other test
    here passed, because they all iterate what is there. And nothing tied the record to the page:
    change a button's stylesheet and these assertions went on describing a page that no longer
    existed, which is precisely the quotation this module's docstring says it prevents.
    """
    names = [control["control"] for control in doc["the_controls"]]
    for wanted in EXPECTED_CONTROLS:
        assert wanted in names, (
            f"the record has no entry for {wanted!r}, so this run did not press it and nothing "
            f"here was going to say so. It holds: {names}")
    assert any(name.startswith("criterion") for name in names), names
    assert any("slider" in name for name in names), names
    assert len(names) == len(set(names)) == 6, names

    recorded = doc["where"]["the_page_as_it_was"]
    assert recorded, "the record does not say which page it was taken from"
    now = {name: reading_source.digest(SPIKE / name)
           for name in recorded if (SPIKE / name).exists()}
    assert now == recorded, (
        "the page has changed since this record was written, so the record describes a page that "
        "no longer exists. Re-run `scripts/press_the_controls_with_a_real_pointer.py` and commit "
        f"the new record. Recorded {recorded}, now {now}")


def test_every_control_was_reached_by_a_pointer_not_just_by_a_script(doc):
    """The whole point of the run: a script presses what a person cannot.

    `elementFromPoint` at each control's own centre is the browser's own hit test, and it is the
    only thing that answers for `pointer-events`, for something drawn over a button, or for a
    control that has been moved off its own box.
    """
    controls = doc["the_controls"]
    assert controls, "the record contains no controls"
    for control in controls:
        assert control["the_pointer_reaches_it"] is True, (
            f"{control['control']}: a pointer at its centre landed on "
            f"{control['what_the_pointer_lands_on_instead']}")
        assert control["pointer_events"] == "auto", control["control"]
        assert control["disabled_before"] is False, (
            f"{control['control']} was disabled when it was pressed, so the press proves nothing")
        assert control["its_box"]["width"] > 0 and control["its_box"]["height"] > 0, (
            f"{control['control']} has no box to press")


def test_each_control_did_what_it_is_for_recomputed_from_the_two_states(doc):
    """Finding F2's lesson, applied before it could be made again.

    `did_it_happen` is a conclusion the runner wrote. What the record holds that cannot be argued
    with is the page's own surface before and after each press, so the verdict is derived from
    those two readings here -- and then the runner's conclusion is checked against it.
    """
    for control in doc["the_controls"]:
        before, after = control["before"], control["after"]
        assert before != after, (
            f"{control['control']}: the page reads exactly the same before and after the press, "
            f"so nothing about it changed: {before}")

        name = control["control"]
        if name == "Polygonize":
            assert _blank(before["area"]) and _blank(before["total"]), before
            assert not _blank(after["area"]) and not _blank(after["total"]), after
        elif name == "Clear polygon":
            assert not _blank(before["area"]), before
            assert _blank(after["area"]) and _blank(after["total"]), after
        elif name == "Auto-bench":
            # **Not "the timings are no longer blank".** By the time this button is pressed, the
            # criterion and the slider have each caused a recompute, so the medians are already
            # shown: the runner's first version waited for exactly that and recorded the button
            # as working without it having done anything. What it is for is twenty timed changes,
            # and the window filling is what says they happened.
            assert not _blank(after["total"]) and not _blank(after["compute"]), after
            was = int((before["samples"] or "0").split("/")[0].strip() or 0)
            now = int((after["samples"] or "0").split("/")[0].strip() or 0)
            assert now >= 20 > was, (
                f"the samples window went from {was} to {now} of 20, so twenty scripted changes "
                "did not run")
            # **A full window is not twenty changes.** `app.js` keeps the window at twenty by
            # shifting the oldest out, so from six it takes fourteen -- and a loop bound of
            # fourteen satisfied the line above (review 2026-12-02, finding 5). What says the run
            # happened and finished is the button going disabled and coming back.
            assert after["went_busy_while_running"] is True, (
                "Auto-bench never showed as running: its button stayed enabled throughout, so a "
                "full window at the end could have come from anything that recomputes")
            assert before["button_disabled"] is False and after["button_disabled"] is False, (
                f"the button was {before['button_disabled']} before and "
                f"{after['button_disabled']} after; a household cannot run it twice")
        elif name.startswith("criterion"):
            assert before["checked"] is False and after["checked"] is True, control
            assert after["off_class"] is False, (
                "the criterion is ticked and its row still reads as off")
        elif name.startswith("the ") and "slider" in name:
            assert before["value"] != after["value"], control
            assert f"{after['value']} min" in (after["shown"] or ""), (
                f"the slider holds {after['value']} and the panel reads {after['shown']!r}")
        elif name == "Reset":
            # **Element by element, against the state the page OPENED in.** "Any change, and not
            # everything checked" was the old test, and `resetAll` assigning `checked = false`
            # would have passed it (review 2026-12-02, finding 4). The opening state is in the
            # record because the runner read it before pressing anything.
            opening = after["the_opening_state"]
            assert before["had_moved_away_from_the_opening_state"] is True, (
                "the criteria were already in their opening state when Reset was pressed, so "
                "restoring them says nothing")
            assert after["checked"] == opening["checked"], (after["checked"], opening["checked"])
            assert after["values"] == opening["values"], (after["values"], opening["values"])
            # Everything on is the specific wrong answer `resetAll` gave once: with seven
            # criteria it is the intersection of all of them, the blank map `layerOpensOn`
            # exists to prevent. The equality above excludes it; naming it keeps the reason.
            assert not all(after["checked"]), (
                "Reset turned every criterion on, which hands a household a blank map")
        else:
            raise AssertionError(f"no recomputation is written for {name!r}, so its verdict is "
                                 "being taken on trust")
        assert control["did_it_happen"] is True, control["control"]


def test_the_run_came_out_clean_and_says_what_it_cannot_answer(doc):
    verdict = doc["the_runs_own_verdict"]
    assert verdict["clean"] is True, verdict["problems"]
    assert verdict["problems"] == []
    assert doc["the_state_it_ended_in"]["error_banner"] is None, (
        "the page was showing its error banner when the run finished")
    nots = " ".join(doc["what_this_does_not_establish"])
    for owed in ("phone", "keyboard", "how long"):
        assert owed in nots, f"the record no longer says it answers nothing about {owed}"
    assert "DevTools Protocol" in doc["where"]["driven_by"]
    assert (DOCS.parent / doc["the_screenshot"]).exists(), doc["the_screenshot"]


def test_the_runner_is_committed_and_still_moves_a_real_pointer():
    """`CLAUDE.md`: what is needed to rebuild an artifact is committed beside it."""
    assert RUNNER.exists(), f"{RUNNER.name} is gone and the run cannot be repeated"
    source = RUNNER.read_text(encoding="utf-8")
    # **Read where the token can only be operational.** `assert "Input.dispatchMouseEvent" in
    # source` passed on a file whose docstring explains that it dispatches
    # `Input.dispatchMouseEvent`: delete every call, keep the docstring, green. Instance 72, in a
    # guard written the day after instance 72 (review 2026-12-02, finding 7).
    called = reading_source.called_with_first_argument(source)
    assert "Input.dispatchMouseEvent" in called, (
        "the runner no longer CALLS `Input.dispatchMouseEvent`, so it is pressing controls the "
        f"way every earlier record did. The DevTools methods it calls are {sorted(called)}")
    assert "elementFromPoint" in reading_source.injected_js(source), (
        "the runner's injected JavaScript no longer asks what is at each control before pressing "
        "it")
    assert "REQUIRED_IDS" in source, (
        "the runner no longer checks that the fields it reads exist. A missing field reads as "
        "blank, and blank reads as `the control did nothing` -- which is exactly what its first "
        "run reported about Auto-bench")
