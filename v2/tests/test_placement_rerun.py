"""The current browser evidence, pinned to the oracle it was actually read against. Asks 26, 27.

`docs/experiments/s3-15-placement-after-the-credit-moved.json` is the run that answers the
question `s3-11` and `s3-12` used to: does the page draw the published raster where the
publication says it is? It replaces them for two reasons, and both are why it needs its own
tests.

**It is about the layer a household opens.** Both earlier runs were read against an oracle for
`own_triangle_grocery_walk`. The page has opened with `own_triangle_supermarket_walk` since the
ask-7 republish of 2026-11-22, and `measure_drawn_pixel.py` named its layer in a string constant,
so every figure in that oracle described a layer nobody sees unless they tick it. The oracle now
follows the page's own `default_on`, which is also what lets this run probe the OPENING state and
touch no control at all.

**It moved a real pointer.** Both earlier runs dispatched a synthetic `MouseEvent` at the canvas,
which skips hit testing: whatever is layered over the map is invisible to it. This run does the
same pass and then repeats it with `Input.dispatchMouseEvent` over the same screen pixels. The two
agree at every probe, which retires the question.

**And s3-14 is kept here as the before.** The first real-pointer run, on the same day, found the
OpenStreetMap credit covering the footprint's SE corner: a household hovering there got no card.
Ask 27 was answered `render the credit in teh strip below the map`, the credit moved, and s3-15 is
the run against the repaired page. The measurement of the defect is pinned below exactly as it
was, because a fixed defect with no record of its size is indistinguishable from one that was
never there.

What these tests do NOT do is re-run anything. These are records of sessions like the other two.
What they can do is stop one being quoted after the thing it describes has changed.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
DOCS = V2.parent / "docs"
sys.path.insert(0, str(V2 / "scripts"))
import run_placement_probe_headless as runner  # noqa: E402
sys.path.insert(0, str(V2))
from locfinder import wire  # noqa: E402
ARTIFACT = DOCS / "experiments" / "s3-15-placement-after-the-credit-moved.json"
#: The run that found the credit over the map, kept as the before. Ask 27 repaired it.
BEFORE = DOCS / "experiments" / "s3-14-placement-rerun-headless.json"
ORACLE = DOCS / "experiments" / "s3-10-drawn-pixel.json"
RUNNER = V2 / "scripts" / "run_placement_probe_headless.py"
CREDIT_GUARD = V2 / "scripts" / "check_credit_outside_the_map.py"


@pytest.fixture(scope="module")
def doc() -> dict:
    if not ARTIFACT.exists():
        pytest.skip(f"{ARTIFACT.name} has not been written")
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def before() -> dict:
    """s3-14: the same probe set against the page BEFORE the credit moved."""
    if not BEFORE.exists():
        pytest.skip(f"{BEFORE.name} has not been written")
    return json.loads(BEFORE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def run(doc) -> dict:
    return doc["the_run"]


def _same_colour(a, b) -> bool:
    """`probe_placement.js::sameColour`, in Python: alpha exactly, channels to within one count.

    A browser canvas stores a translucent pixel premultiplied in eight bits, so `getImageData`
    cannot return the byte that was written -- the page's blue (24, 119, 242, 150) reads back as
    (24, 119, 241, 150). The tolerance is the browser's, and alpha is what separates included from
    unknown from excluded, so alpha is compared exactly.
    """
    if not (isinstance(a, list) and isinstance(b, list) and len(a) == len(b) == 4):
        return False
    return a[3] == b[3] and all(abs(x - y) <= 1 for x, y in zip(a[:3], b[:3]))


def _recompute_disagreements(probe: dict, want: dict) -> list[str]:
    """What this probe's `disagreements` list MUST hold, derived from its own saved readings.

    A mirror of the rules in `spikes/g3-render/probe_placement.js`, which is the only place they
    otherwise exist. Review finding F2: counting the saved list asks the record whether the record
    is happy. Every value below is a primitive the browser wrote -- a cell, a row, four bytes, a
    label -- and every conclusion is derived here rather than read.
    """
    bad: list[str] = []
    trip = probe.get("round_trip_degrees") or {}
    if abs(trip.get("lon", 1)) > 1e-6 or abs(trip.get("lat", 1)) > 1e-6:
        bad.append(f"project/unproject round trip {trip}")

    card = probe.get("card_cell")
    expected = want.get("expected_published_cell")
    if bool(card) != bool(expected):
        bad.append(f"the page resolves a cell here: {card} against {expected}")
    elif card and expected and (card["row"] != expected["row"] or card["col"] != expected["col"]):
        bad.append(f"the cell the card names: {card} against {expected}")

    if card and expected:
        drawn = probe.get("drawn_cell") or {}
        if drawn.get("row") != want.get("expected_drawn_row"):
            bad.append(f"the row the page draws here: {drawn.get('row')} against "
                       f"{want.get('expected_drawn_row')}")
        if drawn.get("col") != card["col"]:
            bad.append(f"the column the page draws here: {drawn.get('col')} against "
                       f"{card['col']}")
        # The offset is arithmetic over two cells in the same record, so it is recomputed rather
        # than read: mutation 2 of finding F2 moved `drawn_cell.row` to 999 and left it alone.
        if probe.get("drawn_minus_published_row") != drawn.get("row", 0) - card["row"]:
            bad.append(
                f"drawn_minus_published_row says {probe.get('drawn_minus_published_row')} and the "
                f"two cells give {drawn.get('row', 0) - card['row']}")
        named = probe.get("rgba_of_the_cell_the_card_names")
        under = probe.get("rgba_under_the_pointer")
        if not _same_colour(named, (want.get("expected_card") or {})
                            .get("rgba_of_the_cell_the_card_names")):
            bad.append(f"the painted input for the card's cell: {named}")
        if not _same_colour(under, want.get("expected_rgba_under_the_pointer")):
            bad.append(f"the painted input under the pointer: {under}")
        # **The flag against the bytes it is a statement about.** Mutation 2 of F2 zeroed one
        # colour and kept the flag, so the record said the two colours agree AND that the picture
        # contradicts the card. Note `same`, not `sameColour`: the probe compares the two
        # readings exactly here, because both come from the same canvas in the same call.
        contradicts = named != under
        if probe.get("the_picture_contradicts_the_card_here") != contradicts:
            bad.append(
                f"the contradiction flag says {probe.get('the_picture_contradicts_the_card_here')} "
                f"and the two saved colours are {named} and {under}")
        if contradicts != bool(want.get("the_picture_contradicts_the_card_here")):
            bad.append("whether the picture contradicts the card here, against the oracle")

    hover = probe.get("hover") or {}
    reached = hover.get("cell_under_the_pixel_the_pointer_reached")
    if hover:
        # The label is checked against the cell the pointer REACHED, which is how the probe
        # itself judges it. Mutation 3 of F2 set both passes' labels to `(row 999, col 999)`.
        wanted = f"(row {reached['row']}, col {reached['col']})" if reached else ""
        if reached and (hover.get("cell_label") or "").strip() != wanted:
            bad.append(f"the cell label the card shows: {hover.get('cell_label')!r} against "
                       f"{wanted!r}")
        if not reached and "Outside the published area" not in (hover.get("card_text") or ""):
            bad.append(f"the card for a point outside the footprint: {hover.get('card_text')!r}")
        # `placed_on_the_probe_cell` is a statement about two cells in the record, so it is
        # derived: mutation 4 of F2 set it false in BOTH passes, where equality held and truth
        # did not. **For a probe outside the footprint the rule inverts** -- `g3MakePointerPlacer`
        # uses `hit = !cell` when there is no cell to want, so landing outside IS landing right,
        # and a mirror that compared cells called the record wrong at `outside_west`.
        if expected:
            placed = bool(reached and reached["row"] == expected["row"]
                          and reached["col"] == expected["col"])
        else:
            placed = reached is None
        if bool(hover.get("placed_on_the_probe_cell")) != placed:
            bad.append(
                f"placed_on_the_probe_cell says {hover.get('placed_on_the_probe_cell')} while the "
                f"pointer reached {reached} and the probe cell is {card}")
        if hover.get("timed_out"):
            bad.append("the synthetic hover timed out, so its card was never read")
    return bad


def _lattice_population(canvas: dict, step: int) -> int:
    """How many sample sites a `step`-pixel lattice has over this rectangle.

    `for (x = left + step/2; x < right; x += step)`, counted rather than believed: mutation 6 of
    finding F2 changed the saved count from 60,976 to 50,001 and the test asked only for more
    than 50,000.
    """
    def sites(length: float) -> int:
        return max(0, int((length - step / 2 - 1e-9) // step) + 1) if length > step / 2 else 0
    return sites(canvas["width"]) * sites(canvas["height"])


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


@pytest.mark.skipif(
    not (V2 / "spikes" / "g3-render" / "fixtures" / "published" / "manifest.json").exists(),
    reason="run scripts/export_published_layers.py to build the bundle")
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
    man = json.loads(
        (V2 / "spikes" / "g3-render" / "fixtures" / "published" / "manifest.json")
        .read_text(encoding="utf-8"))
    assert len(state["rows"]) == len(man["layers"])
    # **And the LIVE manifest still opens where this record says it did** -- review finding R9.
    # Reading only the layer count let somebody flip `default_on` to another criterion while
    # every saved-evidence test went on passing, which is the drift this whole ask was about.
    assert wire.opening_layer(man)["id"] == oracle["published"]["layer"], (
        f"the bundle now opens with {wire.opening_layer(man)['id']!r} and this record was made "
        f"against {oracle['published']['layer']!r}. Regenerate the oracle and re-run the probe; "
        "this record is no longer about the page a household gets")
    bounds = wire.slider_bounds(
        (V2 / "spikes" / "g3-render" / "app.js").read_text(encoding="utf-8"))
    assert state["threshold_min"] == wire.opening_slider_min(
        wire.opening_layer(man), **bounds), (
        "the minute the page's slider holds has moved since this run")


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
    assert "Input.dispatchMouseEvent" in real["probes"][0]["pointer"]["dispatched_by"]

    # **RECOMPUTED from the two saved probe lists, never read from the summary** -- review
    # finding R1, which is pass 55's F7 a second time. This test used to assert
    # `agreement["differences"] == []`, a value the runner wrote beside the run. Rewriting one
    # real probe's `card_text` to "Fabricated disagreement" left every assertion true, and
    # keeping only that one probe still satisfied `probes_compared >= 11`. The runner's own
    # function is used, so there is one implementation of what agreement means.
    recomputed = runner.compare_passes(doc["the_run"], real)
    assert recomputed["compared"] is True
    assert recomputed["differences"] == [], (
        "a real pointer and a synthetic MouseEvent read different words, recomputed from the "
        f"saved probes: {recomputed['differences']}")
    assert recomputed["probes_the_real_pass_did_not_cover"] == []

    # And the summary is checked AGAINST the recomputation, so a summary that disagrees with its
    # own run is a failure rather than the thing being trusted.
    summary = doc["do_the_two_kinds_of_pointer_agree"]
    for field in ("compared", "differences", "probes_compared",
                  "probes_the_real_pass_did_not_cover"):
        assert summary[field] == recomputed[field], (
            f"the saved summary says {field}={summary[field]!r} and the probes say "
            f"{recomputed[field]!r}")

    # Completeness and uniqueness of the real list, so a truncated list cannot pass by having
    # nothing left to disagree.
    synthetic_ids = [p["id"] for p in doc["the_run"]["probes"]]
    real_ids = [p["id"] for p in real["probes"]]
    assert real_ids == synthetic_ids, (
        f"the real pass covered {real_ids} and the synthetic pass {synthetic_ids}")
    assert len(set(real_ids)) == len(real_ids), f"a probe id appears twice: {real_ids}"

    # Comparability is its own quantity -- review finding R4. Coverage is reported as a finding,
    # and a run that compared almost nothing because the map was covered is not evidence of
    # agreement, however few differences it then has to report.
    reachable = [p for p in real["probes"] if p["the_pointer_reaches_the_map_here"]]
    assert recomputed["probes_compared"] == len(reachable), (
        f"{recomputed['probes_compared']} probes compared against {len(reachable)} where the "
        "pointer reached the map")
    # **All of them, not all but one.** s3-14 could only manage eleven, because the credit
    # covered the twelfth; after ask 27 a pointer reaches the map at every probe, and anything
    # less means something is over the map again.
    assert len(reachable) == len(synthetic_ids), (
        f"only {len(reachable)} of {len(synthetic_ids)} probes could be compared: "
        f"{[p['id'] for p in real['probes'] if not p['the_pointer_reaches_the_map_here']]} "
        "cannot be reached by a pointer")

    for probe in real["probes"]:
        assert probe["card_was_reset_before_this_probe"] is True, (
            f"{probe['id']}: the card was not driven back to its idle sentence first, so this "
            "reading could be the previous probe's card")
        if probe["the_pointer_reaches_the_map_here"]:
            assert not probe["timed_out"], probe["id"]
            assert probe["card_text"] != probe["the_card_this_reading_replaced"], probe["id"]


def test_the_attribution_that_covered_the_map_stays_measured_in_the_before(before):
    """The finding the real pointer turned up, pinned so the repair cannot erase its size.

    A synthetic event dispatched at the canvas reaches the hover handler whatever is drawn on
    top, so two recorded sessions read a card at the footprint's SE corner and reported
    agreement. A household moving a pointer there lands on `MapLibre | © OpenStreetMap
    contributors` and gets no card for the cell underneath.

    **Repaired on 2026-12-01**, by moving the credit into a strip below the map rather than by
    making it ignore the pointer -- it has to stay visible and clickable. s3-15 is the run against
    the repaired page and the rest of this module is about it. What is asserted here is that the
    before keeps its measurement, because that is the only evidence the defect was real.
    """
    findings = before["findings"]
    assert findings, (
        "s3-14 carries no findings any more. It is the record of a defect that was real; a "
        "repair belongs in a new record, never in this one")
    repaired = before["repaired_by"]
    assert repaired["when"] == "2026-12-01", repaired
    assert "s3-15" in repaired["what_the_measurement_reads_now"], (
        "the before does not say where the after is, so a reader meeting this finding has no way "
        "to tell it has been repaired")
    covering = next((f for f in findings if "covered" in f["what"]), None)
    assert covering is not None, [f["what"] for f in findings]
    assert covering["probes_affected"] == ["corner_se"], covering["probes_affected"]

    measured = covering["how_much_of_the_map_pane"]
    assert measured["sample_step_px"] == 4
    assert measured["points_sampled"] > 50_000, measured["points_sampled"]

    # **The share is of THIS pane at THIS window, and the record has to say so** -- review
    # finding R7. The control's own size barely changes with the window, so the same strip is a
    # much larger share of a narrow pane; a band wide enough to survive any viewport is a band
    # that cannot fail. The configuration is pinned and the band is tight around what was
    # measured.
    assert "1600,1000" in before["where"]["browser"], before["where"]["browser"]
    canvas = measured["map_canvas"]
    assert (canvas["width"], canvas["height"]) == (1184, 848), canvas
    assert 0.50 < measured["share_of_the_map_pane_percent"] < 0.75, (
        f"{measured['share_of_the_map_pane_percent']}% of the pane is unreachable, against "
        "0.609% when this was measured. Either the control has changed size or the pane has; "
        "re-measure and re-pin rather than widening this band")

    # Recomputed, never read: the share is arithmetic over two counts in the same record.
    recomputed = round(100 * measured["points_a_pointer_cannot_reach_the_map_at"]
                       / measured["points_sampled"], 3)
    assert recomputed == measured["share_of_the_map_pane_percent"], (
        f"the record says {measured['share_of_the_map_pane_percent']}% and its own counts give "
        f"{recomputed}%")
    assert (sum(e["points"] for e in measured["what_a_pointer_lands_on_instead"])
            == measured["points_a_pointer_cannot_reach_the_map_at"]), (
        "the per-element sample counts do not add up to the covered total, so one of the two is "
        "describing something else")

    box = measured["bounding_box_of_the_covered_sample_cells"]
    assert box["height"] < 0.1 * canvas["height"], (
        "the unreachable area is no longer a strip along one edge, which is what made this a "
        "footnote rather than a hole in the middle of the map")
    # It must reach the bottom-right CORNER, not merely start in the lower half: a strip floating
    # in the middle of the lower half would have passed the first version of this.
    assert box["top"] + box["height"] >= canvas["top"] + canvas["height"] - 4 * 4, (
        f"the unreachable strip no longer reaches the bottom edge of the pane: {box} against "
        f"{canvas}")
    assert box["left"] + box["width"] >= canvas["left"] + canvas["width"] - 4 * 4, (
        f"the unreachable strip no longer reaches the right edge of the pane: {box} against "
        f"{canvas}")
    assert "lattice" in measured["how_this_was_measured"].lower(), (
        "the record no longer says this is a lattice estimate rather than an area, which is the "
        "difference between what was measured and what a reader would assume")

    landed_on = " ".join(e["element"] for e in measured["what_a_pointer_lands_on_instead"])
    assert "attrib" in landed_on, (
        f"something other than the attribution was covering the map: {landed_on}")
    assert "hit test the browser itself uses" in measured["how_this_was_measured"], (
        "the measurement no longer says it used the browser's own hit test; bounding boxes "
        "answered a different question and the record has to say which was used")


def test_the_record_carries_its_own_verdict(doc):
    """A record of a run that did not come out clean is a record of a problem. Finding R5.

    The artifact used to be written BEFORE the failures were evaluated, and its
    `what_this_establishes` asserted unconditionally that the two pointers agreed "at every
    probe" -- already false for `corner_se` in the very file that sentence was written into. The
    runner now validates first and writes its verdict in, so a reader can tell which kind of
    record they have without re-deriving it.
    """
    verdict = doc["the_runs_own_verdict"]
    assert verdict["clean"] is True, verdict["problems"]
    assert verdict["problems"] == []
    # The claim must carry the COUNT, not a universal. A string check for "at every probe" was
    # the first attempt and it failed on the record's own history sentence, which quotes the
    # phrase it replaced -- the quote is the point of keeping it. The count is the property.
    establishes = doc["what_this_establishes"]
    total = len(doc["the_run"]["probes"])
    compared = doc["do_the_two_kinds_of_pointer_agree"]["probes_compared"]
    assert f"{compared} of {total} probes" in establishes, (
        f"the record does not say how many of the {total} probes were actually compared, so it "
        f"reads as a universal: {establishes}")
    assert compared == total, (
        f"only {compared} of {total} probes were comparable. In s3-14 that number was 11, "
        "because the credit covered the twelfth; after ask 27 it is all of them")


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
def test_the_credit_no_longer_stands_between_a_pointer_and_the_map(doc, before):
    """Ask 27, measured on both sides of the repair with the same instrument.

    The claim is not "the credit was moved" -- that is visible in a diff and says nothing about
    what a household can reach. It is that the browser's own hit test, over the whole map pane,
    now reaches the map at every sampled point, where it previously did not at 382 of them.

    `scripts/check_credit_outside_the_map.py` is the guard that runs this continuously, at two
    viewports and over all three pages with a map. This pins the one run that is also a placement
    record, so the before and the after are the same probe set read the same way.
    """
    after = doc["the_furniture_over_the_map_pane"]
    was = before["the_furniture_over_the_map_pane"]
    assert after["sample_step_px"] == was["sample_step_px"] == 4, "different lattices"
    assert after["points_sampled"] > 50_000, after["points_sampled"]
    assert after["points_a_pointer_cannot_reach_the_map_at"] == 0, (
        f"{after['points_a_pointer_cannot_reach_the_map_at']} sampled points over the map pane "
        f"still do not reach the map: {after['what_a_pointer_lands_on_instead']}")
    assert after["share_of_the_map_pane_percent"] == 0
    assert after["what_a_pointer_lands_on_instead"] == []
    assert after["bounding_box_of_the_covered_sample_cells"] is None

    # The two runs are the same question: same window, same pane width. The pane is SHORTER by
    # the height of the strip, which is the cost of the repair and is recorded rather than
    # smoothed over.
    assert doc["where"]["browser"] == before["where"]["browser"], (
        "the two runs were not made in the same browser configuration, so the before and after "
        "are not comparable")
    assert after["map_canvas"]["width"] == was["map_canvas"]["width"]
    lost = was["map_canvas"]["height"] - after["map_canvas"]["height"]
    assert 15 <= lost <= 40, (
        f"the map pane lost {lost}px of height to the credit strip. Much more than the strip's "
        "own height means something else changed with it")

    # And the probe that found the defect reads a card now.
    corner = next(p for p in doc["the_real_pointer_pass"]["probes"] if p["id"] == "corner_se")
    assert corner["the_pointer_reaches_the_map_here"] is True
    assert corner["covered_by"] is None
    assert corner["card_text"], "corner_se reaches the map and still has no card"
    was_corner = next(p for p in before["the_real_pointer_pass"]["probes"]
                      if p["id"] == "corner_se")
    assert was_corner["the_pointer_reaches_the_map_here"] is False, (
        "s3-14 no longer records corner_se as unreachable, so there is nothing to have repaired")


def test_the_credit_guard_is_committed_beside_the_record():
    """The browser check that keeps the credit out of the map, named and present.

    `CLAUDE.md`: anything needed to rebuild a published artifact is committed alongside it. The
    record above is a single run; what keeps the page from drifting back is the guard, and a
    guard that is only described is not a guard.
    """
    assert CREDIT_GUARD.exists(), f"{CREDIT_GUARD.name} is gone"
    source = CREDIT_GUARD.read_text(encoding="utf-8")
    assert "elementFromPoint" in source, (
        "the guard no longer asks the browser's own hit test what a pointer lands on, which is "
        "the measurement the whole of ask 27 rests on")
    assert "credit-check-decoy" in source, (
        "the guard no longer draws a decoy over the map, so nothing establishes that it could "
        "see a cover at all -- and a clean reading from a blind instrument is not a result")
    assert "openstreetmap.org/copyright" in source, (
        "the guard no longer checks that the licence link is there and reachable; a credit that "
        "cannot be followed does not answer for the tile licence")
def test_every_probe_verdict_is_recomputed_from_its_own_readings(run, oracle):
    """Finding F2: the saved `disagreements` list is a conclusion, not a reading.

    The earlier review caught this one level up -- a summary beside a run, asserted instead of
    recomputed -- and the repair moved the trust from the run's summary to each probe's summary.
    Six mutations then kept every other assertion in this module true. Here each probe's verdict
    is derived again from the cells, rows, bytes and labels the browser wrote, with
    `probe_placement.js`'s own rules mirrored in Python, and the saved list is checked against it.
    """
    by_id = {p["id"]: p for p in oracle["probes"]}
    for probe in run["probes"]:
        want = by_id[probe["id"]]
        recomputed = _recompute_disagreements(probe, want)
        assert recomputed == [], (
            f"{probe['id']}: the saved readings do not support the saved verdict: {recomputed}")
        saved = [d["what"] for d in probe.get("disagreements") or []]
        assert saved == [], f"{probe['id']} records disagreements: {saved}"


def test_the_findings_and_the_verdict_belong_to_this_record(doc):
    """A finding in the current record must be a finding, and a clean verdict must mean one.

    Mutation 5 of finding F2: a finding appended to the CURRENT record passed everything, because
    the only findings any test read were the before's. The after of a repair is the record that
    has to be empty.
    """
    assert doc["findings"] == [], (
        f"the record carries findings and this module treats it as clean: {doc['findings']}")
    assert doc["the_runs_own_verdict"]["clean"] is True
    furniture = doc["the_furniture_over_the_map_pane"]
    assert furniture["points_a_pointer_cannot_reach_the_map_at"] == 0, (
        "the record has no findings and its own lattice says part of the map cannot be reached")
    # And the per-probe reachability flags against that lattice, in the direction that matters:
    # a probe cannot be covered on a pane where nothing covers anything.
    covered = [p["id"] for p in doc["the_real_pointer_pass"]["probes"]
               if not p["the_pointer_reaches_the_map_here"]]
    assert covered == [], (
        f"{covered} are recorded as unreachable while the lattice found nothing over the pane")


def test_the_lattice_population_is_recomputed_from_the_pane(doc, before):
    """The sample count is arithmetic over a rectangle and a step, so it is done rather than read.

    Mutation 6 of finding F2 changed 60,976 to 50,001, which satisfied a `> 50_000` floor.
    """
    for which, record in (("after", doc), ("before", before)):
        furniture = record["the_furniture_over_the_map_pane"]
        canvas = furniture["map_canvas"]
        step = furniture["sample_step_px"]
        expected = _lattice_population(canvas, step)
        assert furniture["points_sampled"] == expected, (
            f"the {which} record says {furniture['points_sampled']:,} points were sampled over a "
            f"{canvas['width']}x{canvas['height']} pane at {step}px, and that rectangle holds "
            f"{expected:,} sites")
