"""The page driven by keyboard alone, pinned to what it recorded.

`docs/experiments/s3-17-the-controls-under-a-keyboard.json` is the first record in this project of
anything pressing Tab. Every earlier one was a script reaching the node, or -- since 2026-12-02 --
a real pointer; `CLAUDE.md`'s first line names non-tech-savvy users, some of whom do not use a
mouse, and no measurement here had been of the page they get.

These tests re-run nothing. They recompute each verdict from the readings the record saved rather
than reading the conclusion beside them (ask-27 review finding F2), require every control to be
present rather than iterating whatever is there (2026-12-02 review finding 8), and refuse to let
the record be quoted for a page that has since changed.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-17-the-controls-under-a-keyboard.json"
RUNNER = V2 / "scripts" / "reach_the_controls_with_a_keyboard.py"
SPIKE = V2 / "spikes" / "g3-render"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import reading_source                                                       # noqa: E402

#: Every control the run must have operated, and the key it must have used. A record cut down to
#: one entry would otherwise satisfy every test that iterates what is there.
EXPECTED = {
    "a criterion's checkbox": "Space",
    "a criterion's threshold": "ArrowRight",
    "Polygonize": "Enter",
    "Clear polygon": "Space",
    "Auto-bench": "Enter",
    "Reset": "Enter",
    "the map": "ArrowRight x4",
}

#: The floor the runner judged focus against, repeated here so the verdict is recomputed rather
#: than read. Half of a one-pixel ring around the control's own perimeter.
MIN_FOCUS_RING = 0.5


@pytest.fixture(scope="module")
def doc() -> dict:
    if not ARTIFACT.exists():
        pytest.skip(f"{ARTIFACT.name} has not been written")
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_the_record_covers_every_control_and_the_page_it_was_taken_from(doc):
    """Seven controls, by name, on the page whose digest the record carries."""
    got = {row["control"]: row["key"] for row in doc["operated"]}
    for control, key in EXPECTED.items():
        assert control in got, f"the record has no entry for {control!r}; it holds {sorted(got)}"
        assert got[control] == key, (control, got[control], key)
    assert len(doc["operated"]) == len(EXPECTED), sorted(got)

    recorded = doc["the_page_as_it_was"]
    assert recorded, "the record does not say which page it was taken from"
    now = {name: reading_source.digest(SPIKE / name)
           for name in recorded if (SPIKE / name).exists()}
    assert now == recorded, (
        "the page has changed since this record was written, so it describes a page that no "
        "longer exists. Re-run `scripts/reach_the_controls_with_a_keyboard.py` and commit the new "
        f"record. Recorded {recorded}, now {now}")


def test_every_control_was_reached_by_tabbing_and_did_what_it_is_for(doc):
    """Arriving is half the claim, so `reached_by_tab` is asserted as well as the outcome."""
    for row in doc["operated"]:
        assert row["reached_by_tab"] is True, (
            f"{row['control']}: Tab never reached it, so it cannot be operated from a keyboard")
        assert row["did_it_happen"] is True, (row["control"], row["what_was_expected"])
        assert row["before"] != row["after"], (
            f"{row['control']}: the reading is identical before and after the key, so nothing "
            f"changed: {row['before']}")


def test_the_negative_controls_held(doc):
    """A key with no meaning at a control must do nothing.

    Without these, a pan or a recompute could be credited to whichever key happened to be sent.
    """
    negatives = {row["control"]: row for row in doc["negative_controls"]}
    assert set(negatives) == {"the map", "Reset"}, sorted(negatives)
    for control, row in negatives.items():
        assert row["did_it_happen"] is True, (
            f"{control}: {row['key']} was supposed to do nothing and something changed: "
            f"{row['before']} -> {row['after']}")
        assert row["before"] == row["after"], (control, row["before"], row["after"])


def test_every_tab_stop_says_what_it_is(doc):
    """Recomputed from each stop's own accessible name, not from the `has_a_name` beside it."""
    stops = [s for s in doc["stops"] if not s["key"].startswith("BODY")]
    assert len(stops) >= 20, f"only {len(stops)} stops: the walk did not cover the page"
    unnamed = [s["key"] for s in stops if not (s["accessible_name"] or "").strip()]
    assert unnamed == [], (
        f"{len(unnamed)} tab stop(s) have no accessible name, so a keyboard user lands on each "
        f"and the browser has nothing to announce: {unnamed}")
    assert doc["stops_without_a_name"] == [], doc["stops_without_a_name"]


def test_every_slider_speaks_its_unit(doc):
    """`20` is not `20 minutes`, and the unit is otherwise only in a span nothing points at."""
    sliders = [s for s in doc["stops"] if s.get("type") == "range"]
    assert len(sliders) >= 10, f"only {len(sliders)} sliders were walked"
    mute = [s["key"] for s in sliders if not (s.get("aria_valuetext") or "").strip()]
    assert mute == [], f"slider(s) announcing a bare number: {mute}"
    for slider in sliders:
        assert "minute" in slider["aria_valuetext"], (
            f"{slider['key']} says {slider['aria_valuetext']!r}, which does not name the unit")
        assert slider["value"] in slider["aria_valuetext"], (
            f"{slider['key']} holds {slider['value']} and announces "
            f"{slider['aria_valuetext']!r}, so a household is told a different number")


def test_focus_is_visible_at_every_stop_recomputed_from_the_pixels(doc):
    """A focus ring is a RING: its pixel count grows with the perimeter, not with the area.

    The first version of the runner judged this as a fraction of the control's area and failed
    the map on a complete one-pixel ring -- 4,026 pixels around a 1184x825 box is 0.4% of its
    area. The verdict is recomputed here from the saved pixel count and the saved box.
    """
    judged = [s for s in doc["stops"] if "focus_pixels_changed" in s]
    assert judged, "no stop carries a focus measurement"
    for stop in judged:
        box = stop["box"]
        perimeter = 2 * (box["width"] + box["height"])
        rings = stop["focus_pixels_changed"] / perimeter
        assert rings >= MIN_FOCUS_RING, (
            f"{stop['key']}: focus paints {stop['focus_pixels_changed']} pixels, {rings:.2f} of "
            f"a one-pixel ring around a perimeter of {perimeter:.0f}")
        assert stop["focus_visible"] is True, stop["key"]
    withheld = doc["stops_with_a_withheld_verdict"]
    assert withheld == [], f"{len(withheld)} stop(s) could not be judged: {withheld}"


def test_the_map_and_the_credit_are_both_in_the_tab_order(doc):
    """Two stops that are easy to lose and that matter for different reasons.

    The map is the product; a keyboard user who cannot reach it cannot pan or zoom. The credit is
    a licence obligation that moved below the map in ask 27, and `osm.org/copyright` has to be
    followable without a mouse.
    """
    stops = doc["stops"]
    assert any(s["in_the_map"] and s["tag"] == "canvas" for s in stops), (
        "the map canvas is not in the tab order, so the arrow keys can never reach it")
    credit = [s for s in stops if s["in_the_credit"]]
    assert credit, "the OpenStreetMap credit link is not in the tab order"
    assert any("openstreetmap.org" in (s["href"] or "") for s in credit), (
        f"the credit's tab stop does not link to openstreetmap.org: "
        f"{[s['href'] for s in credit]}")


def test_the_record_says_what_it_cannot_answer(doc):
    limits = " ".join(doc["limits"]).lower()
    for owed in ("screen reader", "viewport", "visual order"):
        assert owed in limits, f"the record no longer says it answers nothing about {owed}"
    assert doc["findings"] == [], doc["findings"]


def test_the_runner_is_committed_and_still_sends_real_key_events():
    """`CLAUDE.md`: what is needed to rebuild an artifact is committed beside it.

    Read where the token can only be operational. `assert "Input.dispatchKeyEvent" in source`
    would pass on a file whose docstring merely mentions it, which is ledger instance 72 and was
    found twice in this project's guards on 2026-12-02 alone.
    """
    assert RUNNER.exists(), f"{RUNNER.name} is gone and the run cannot be repeated"
    source = RUNNER.read_text(encoding="utf-8")
    called = reading_source.called_with_first_argument(source)
    assert "Input.dispatchKeyEvent" in called, (
        "the runner no longer CALLS `Input.dispatchKeyEvent`, so whatever it says about itself it "
        f"is not pressing keys. The DevTools methods it calls are {sorted(called)}")
    assert "Page.captureScreenshot" in called, (
        "the runner no longer screenshots anything, so its focus-visibility measurement cannot "
        "be of pixels")


def test_every_control_was_arrived_at_by_counted_tab_presses(doc):
    """Arrival by Tab, read from the record rather than asserted about the source.

    This was `assert "el.focus()" not in source`, which failed on the runner's own docstring --
    the sentence promising that nothing is focused from script. Ledger instance 72 in reverse: a
    negative text assertion is as easy to trip with documentation as a positive one is to satisfy.
    What is checkable is the count of Tab presses that got there, which the record keeps per
    control, and the runner does legitimately call `focus()` inside its injected JavaScript to put
    the walk back where it was after a blur.
    """
    for row in doc["operated"]:
        if row["control"] == "the map":
            continue                     # walked to by tag, since the canvas has no id
        assert isinstance(row["taps"], int) and row["taps"] > 0, (
            f"{row['control']}: the record does not say how many Tab presses reached it, so "
            f"nothing here says it was reached by tabbing at all: taps={row['taps']!r}")
