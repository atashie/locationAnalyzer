"""The oracle the browser probe is compared against, and the one duplicated constant behind it.

`docs/experiments/s3-10-drawn-pixel.json` is predeclared: `probe_placement.js` reads it in a
browser and compares the live page against it. That makes two things worth pinning here.

**The palette is copied.** `measure_drawn_pixel.paint_rgba` restates `worker.js`'s three pixels and
its hatch, because Python cannot call the worker. If the worker's palette changed, every expected
RGBA in the artifact would be quietly wrong and the browser session would report a page defect that
is really a drift in the oracle. This reads the literals out of `worker.js` with the comment
stripper `test_wire.py` already uses for the encoding lists, and fails with both values printed.

**The artifact can go stale.** A committed expectation file that no longer matches the planes it
was computed from is worse than none, so each probe is re-derived from the `.bin` files here. This
is deliberately a different path from the script's: it reads the bytes directly rather than through
the script's own helpers, so a bug in those helpers cannot agree with itself.

And the probes are checked for the property that makes them worth running: at a cell centre the two
placement rules agree at all 514 rows, so a probe set without points near a row boundary could only
ever report agreement.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np
import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2 / "scripts"))

from tests.test_wire import declarations, executable_mask  # noqa: E402

SPIKE = V2 / "spikes" / "g3-render"
PUBLISHED = SPIKE / "fixtures" / "published"
ARTIFACT = V2.parent / "docs" / "experiments" / "s3-10-drawn-pixel.json"

sys.path.insert(0, str(V2))
from locfinder import wire  # noqa: E402


def manifest() -> dict:
    return json.loads((PUBLISHED / "manifest.json").read_text(encoding="utf-8"))


# **This module used to take the whole suite down in a fresh clone.** `STEM` below calls
# `manifest()` at import time, and the published bundle is a gitignored build output, so in a
# checkout without it the read raised `FileNotFoundError` during COLLECTION -- and a collection
# error is not a skipped test: pytest reports `Interrupted: 1 error during collection` and runs
# NOTHING. Measured 2026-12-07 by holding `data/` and `fixtures/published/` aside:
# **2,289 tests here, 0 in a fresh checkout**, on account of this one line.
# `docs/experiments/s3-18-the-suite-in-a-fresh-checkout.json`.
#
# A module-level skip is the pytest-sanctioned way to say "this file has nothing to offer without
# its inputs" without destroying everybody else's run.
if not (PUBLISHED / "manifest.json").exists():
    pytest.skip(
        "the published bundle is absent: it is a gitignored build output, rebuilt with "
        "scripts/export_published_layers.py. Skipped at module level because reading it at import "
        "aborts collection and takes the entire suite with it",
        allow_module_level=True)


#: The layer under test, from the bundle's own `default_on` rather than a constant. This was a
#: literal `"own_triangle_grocery_walk"`, a third copy of a stem the script also held, and the
#: two agreed with each other long after both had stopped agreeing with the page. Ask 26.
STEM = wire.opening_layer(manifest())["id"]


@pytest.fixture(scope="module")
def artifact() -> dict:
    if not ARTIFACT.exists():
        pytest.skip(f"{ARTIFACT.name} has not been generated")
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def planes() -> dict:
    man = json.loads((PUBLISHED / "manifest.json").read_text(encoding="utf-8"))
    entry = next(l for l in man["layers"] if l["id"] == STEM)
    nrows, ncols = man["nrows"], man["ncols"]

    def read(key: str, dtype) -> np.ndarray:
        return np.frombuffer((PUBLISHED / entry[key]).read_bytes(),
                             dtype=dtype).reshape(nrows, ncols)

    return {"manifest": man, "entry": entry,
            "value": read("value_file", np.uint8), "status": read("status_file", np.uint8),
            "flag": read("flag_file", np.uint8), "dest": read("dest_file", np.dtype("<u2")),
            "table": json.loads((PUBLISHED / entry["dest_table"]).read_text(encoding="utf-8"))}


def js_literals() -> dict:
    """`worker.js`'s palette, from executable code only."""
    text = (SPIKE / "worker.js").read_text(encoding="utf-8")
    body = executable_mask(text)
    assert len(body) == len(text), "the comment stripper changed the file's length"
    out: dict[str, object] = {}
    for name in ("PX_IN", "PX_NODATA"):
        found = declarations(text, rf"const {name} = packRGBA\(([^)]*)\)")
        assert len(found) == 1, f"{name} is declared {len(found)} times in executable code"
        out[name] = [int(v.strip()) for v in found[0].split(",")]
    found = declarations(text, r"const PX_OUT = (\d+)")
    assert len(found) == 1, f"PX_OUT is declared {len(found)} times in executable code"
    out["PX_OUT"] = int(found[0])
    return out


def test_the_python_palette_is_the_workers_palette():
    import measure_drawn_pixel as m

    js = js_literals()
    assert m.PX_IN == js["PX_IN"], f"python {m.PX_IN} against worker.js {js['PX_IN']}"
    assert m.PX_NODATA == js["PX_NODATA"], (
        f"python {m.PX_NODATA} against worker.js {js['PX_NODATA']}")
    assert js["PX_OUT"] == 0 and m.PX_OUT == [0, 0, 0, 0], (
        f"worker.js paints an excluded cell {js['PX_OUT']} and python expects {m.PX_OUT}")


def test_every_outcome_paints_a_pixel_no_other_outcome_paints():
    """The pixel alone carries the outcome. It did not until 2026-11-16.

    This test replaces `test_an_unknown_cell_off_the_stripe_is_painted_like_an_excluded_one`,
    which **asserted the defect**: it required that an UNKNOWN cell off the hatch stripe be
    painted `PX_OUT`, byte-identical to an EXCLUDED one, and it passed for as long as that was
    true. A test can hold a bug in place as firmly as it can catch one, and this one did.
    """
    import measure_drawn_pixel as m
    from locfinder.status import Outcome

    painted = {int(c): m.paint_rgba(int(c))
               for c in (Outcome.PASS, Outcome.FAIL, Outcome.UNKNOWN)}
    assert painted[int(Outcome.PASS)] == m.PX_IN
    assert painted[int(Outcome.FAIL)] == m.PX_OUT
    assert painted[int(Outcome.UNKNOWN)] == m.PX_NODATA
    assert len({tuple(v) for v in painted.values()}) == 3, (
        f"two outcomes share a pixel, so the picture cannot distinguish them: {painted}")
    # The alpha channel alone must separate them, because probe_placement.js compares colour to
    # within one count per channel (canvas premultiplication) but compares alpha exactly.
    alphas = sorted(v[3] for v in painted.values())
    assert len(set(alphas)) == 3, f"alpha does not separate the three outcomes: {alphas}"


def test_the_worker_paints_every_unknown_cell_and_not_a_hatch():
    """The hatch must not come back. `mutate_worker.mjs` guards the browser side of this.

    It is worth a Python test as well because the hatch was invisible to every check that looked
    at counts, verdicts or the mask -- those are all identical with it and without it. Only
    something that reads the paint can see it.
    """
    text = (SPIKE / "worker.js").read_text(encoding="utf-8")
    body = executable_mask(text)
    assert "HATCH" not in body, "a hatch constant is back in worker.js's executable code"
    assert "& 7" not in body, "worker.js's executable code masks a cell index again"
    assert body.count("px[p] = PX_NODATA;") == 1, (
        "the unknown branch no longer paints every cell with the tint")


def test_the_published_row_rule_keeps_its_half_open_edges():
    """`cellForLonLat` includes the north edge and excludes the south one, and so must this."""
    import measure_drawn_pixel as m

    man = json.loads((PUBLISHED / "manifest.json").read_text(encoding="utf-8"))
    _west, south, _east, north = man["bounds_wgs84"]
    nrows = man["nrows"]
    rows = m.published_rows(np.array([north, south + 1e-12, north - 1e-12]),
                            north, south, nrows)
    assert rows[0] == 0, "the north edge must fall in row 0"
    assert rows[1] == nrows - 1, "a latitude just above the south edge must fall in the last row"
    assert rows[2] == 0


def test_every_probe_expectation_still_matches_the_planes(artifact, planes):
    man, value, status = planes["manifest"], planes["value"], planes["status"]
    flag, dest = planes["flag"], planes["dest"]
    records = planes["table"]["destinations"]
    nrows, ncols = man["nrows"], man["ncols"]
    west, south, east, north = man["bounds_wgs84"]
    assert artifact["published"]["bounds_wgs84"] == man["bounds_wgs84"]
    assert (artifact["published"]["nrows"], artifact["published"]["ncols"]) == (nrows, ncols)

    for probe in artifact["probes"]:
        lon, lat = probe["lon"], probe["lat"]
        inside = (west <= lon < east) and (south < lat <= north)
        if not inside:
            assert probe["expected_published_cell"] is None, probe["id"]
            assert probe["expected_card"] == {"outside": True}, probe["id"]
            continue
        # Re-derived here from the bytes, not from the script's helpers.
        row = int((north - lat) / (north - south) * nrows)
        col = int((lon - west) / (east - west) * ncols)
        assert probe["expected_published_cell"] == {"row": row, "col": col}, probe["id"]
        card = probe["expected_card"]
        assert card["value_byte"] == int(value[row, col]), probe["id"]
        assert card["status_byte"] == int(status[row, col]), probe["id"]
        assert card["route_flag_byte"] == int(flag[row, col]), probe["id"]
        di = int(dest[row, col])
        assert card["destination_index"] == (None if di == 65535 else di), probe["id"]
        if di != 65535:
            names = [p.get("name") for p in records[di].get("places", []) if p.get("name")]
            assert card["destination"]["place_names"] == names, probe["id"]
            assert card["destination"]["place_count"] == records[di]["place_count"], probe["id"]


def test_the_probes_can_fail_and_one_of_them_cannot(artifact):
    sensitive = [p for p in artifact["probes"] if p["sensitive"]]
    assert len(sensitive) >= 3, f"{len(sensitive)} probes able to show the displacement"
    for p in sensitive:
        assert p["expected_drawn_minus_published"] != 0, p["id"]
        assert p["the_picture_contradicts_the_card_here"], p["id"]
        assert p["expected_card"]["rgba_of_the_cell_the_card_names"] \
            != p["expected_rgba_under_the_pointer"], p["id"]

    # Both directions, because the two harms are different and a probe set that only ever shows
    # one of them would leave the other unexamined.
    outcomes = {(p["expected_card"]["outcome"], p["expected_outcome_under_the_pointer"])
                for p in sensitive}
    assert ("PASS", "FAIL") in outcomes, (
        f"no probe where the card includes a spot the picture paints out: {sorted(outcomes)}")
    assert ("FAIL", "PASS") in outcomes, (
        f"no probe where the picture paints in a spot the card excludes: {sorted(outcomes)}")

    inert = next((p for p in artifact["probes"] if p["id"] == "inert_interior"), None)
    assert inert is not None, "the control that must report agreement is gone"
    assert inert["expected_drawn_minus_published"] == 0
    assert inert["the_picture_contradicts_the_card_here"] is False


def test_the_displacement_is_sub_pixel_and_invisible_at_cell_centres(artifact):
    d = artifact["displacement"]
    assert d["row_centres_where_the_two_rules_disagree"] == 0, (
        "if the rules now disagree at a cell centre, the reason the probes sit near row "
        "boundaries no longer holds and the probe set needs rethinking")
    assert 0 < d["max_offset_rows"] < 1, d["max_offset_rows"]
    assert 20.0 < d["max_offset_metres"] < 60.0, d["max_offset_metres"]


def test_the_artifact_carries_its_own_controls(artifact):
    null = artifact["controls"]["null"]["result"]
    one_row = artifact["controls"]["one_row"]["result"]
    assert null and one_row
    for t, rec in null.items():
        assert rec["the_colour_contradicts_the_card"] == 0, (
            f"the null control reports {rec['the_colour_contradicts_the_card']} contradictions at "
            f"{t} minutes, so the comparison does not depend on the displacement")
    for t, rec in artifact["exposure"].items():
        assert one_row[t]["the_colour_contradicts_the_card"] > rec[
            "the_colour_contradicts_the_card"], (
            f"a whole-row shift reports no more than the real rule at {t} minutes")
        # The figure a report may quote: a household shown a colour its own card contradicts.
        assert rec["painted_excluded_card_included"] > 0, t
        assert rec["rows_that_move"] > 0, t


def test_the_artifact_says_what_it_does_not_establish(artifact):
    """A measurement of the page nobody had opened had to say so, in the file a reader quotes.

    A browser opened it on 2026-11-15 and agreed at all eleven probes, so the sentence now has to
    carry both halves: that this file alone did not establish the placement, and where the
    confirmation is. Dropping either one misleads in a different direction.
    """
    text = artifact["what_this_does_not_establish"]
    assert re.search(r"no browser had confirmed it when this was written", text), text
    assert "s3-11-browser-placement.json" in text, (
        "the artifact no longer points at the browser session that confirmed it, so a reader "
        "quoting it would under-claim a measured result")
    assert "s3-5-export-regrid.json" in text, (
        "the artifact no longer points at the other half of the comparison, which is how the two "
        "steps get folded back into one number")


def test_the_measured_layer_is_the_one_the_page_opens_with():
    """Ask 26. A measurement of what the page draws has to be about what the page draws.

    `measure_drawn_pixel.py` named its layer in a string constant. The ask-7 republish of
    2026-11-22 moved the default from `own_triangle_grocery_walk` to
    `own_triangle_supermarket_walk`, nothing compared the two, and a measurement whose entire
    subject is the picture a household gets went on describing a layer nobody sees unless they
    tick it. `wire.opening_layer` is the rule, checked against the real `card.js` under node by
    `test_browser_conformance.py`, so there is one answer rather than three constants.
    """
    import measure_drawn_pixel as m

    man = manifest()
    opens = wire.opening_layer(man)["id"]
    assert m.measured_layer(man)["id"] == opens, (
        f"the script measures {m.measured_layer(man)['id']!r} and the page opens with "
        f"{opens!r}. A figure about the wrong layer is worse than no figure: it reads as a "
        "statement about what households see."
    )


def test_the_artifact_names_the_layer_the_page_opens_with(artifact):
    """And the committed file says so, because the file is what a report quotes.

    A retargeted script beside a stale artifact is the same defect one step along, and this one
    is the half a reader meets.
    """
    opens = wire.opening_layer(manifest())["id"]
    assert artifact["published"]["layer"] == opens, (
        f"{ARTIFACT.name} describes {artifact['published']['layer']!r} and the page opens with "
        f"{opens!r}; regenerate it"
    )
