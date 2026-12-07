"""The published wire format, S3.5.

The claim these pin down is not "the encoder runs". It is that **a browser holding only the two
planes reaches the same verdict as `status.evaluate` on the full surface**, for every threshold a
slider can produce. Everything else here exists to stop that claim being true by accident.
"""
from __future__ import annotations

import json
import math
import pathlib
import re

import numpy as np
import pytest

from locfinder import wire
from locfinder.status import Outcome
from locfinder.status import (CATEGORY_COST_SELECTED, Criterion, Outcome, Reason,
                              Surface, Verdict, combine, evaluate)

LAYERS = pathlib.Path(__file__).resolve().parents[1] / "data" / "layers"
PUBLISHED = LAYERS / "own_triangle_grocery_walk.npy"
#: The exported bundle's manifest. Both are gitignored build outputs, and a test that reads one
#: without checking FAILS in a fresh checkout rather than skipping -- which tells somebody who has
#: just cloned the repository that the code is broken. Measured 2026-12-07,
#: `docs/experiments/s3-18-the-suite-in-a-fresh-checkout.json`.
BUNDLE = (pathlib.Path(__file__).resolve().parents[1]
          / "spikes" / "g3-render" / "fixtures" / "published" / "manifest.json")


def surface_from(seconds, reason, lower, horizon_s=7200.0) -> Surface:
    return Surface(mode="walk", engine="own-graph", target="grocery",
                   aggregation=CATEGORY_COST_SELECTED, horizon_s=horizon_s,
                   seconds=np.asarray(seconds, dtype=np.float64),
                   reason=np.asarray(reason, dtype=np.int8),
                   min_possible_s=np.asarray(lower, dtype=np.float64)).validate()


def criterion(t_min: int) -> Criterion:
    return Criterion(label=f"grocery-{t_min}", mode="walk", target="grocery",
                     kind="category", threshold_s=float(t_min) * 60.0)


def hand_built() -> Surface:
    """One cell per case the format has to tell apart, with the bounds that decide them.

    No layer-wide reason appears here, and that is not an oversight: `Surface.validate` requires a
    layer-wide reason to cover **every** cell, so `LAYER_UNKNOWN` is an all-or-nothing plane and
    gets its own test below.
    """
    seconds = [300.0, 600.0, 601.0, np.inf, np.inf, np.inf, np.inf]
    reason = [Reason.OK, Reason.OK, Reason.OK, Reason.OFF_NETWORK, Reason.OFF_NETWORK,
              Reason.BEYOND_HORIZON, Reason.NO_PATH]
    #                 a 3-minute bound        a 40-minute bound    the horizon     unreachable
    lower = [300.0, 600.0, 601.0, 180.0, 2400.0, 7200.0, np.inf]
    return surface_from(seconds, reason, lower)


# --------------------------------------------------------------------------- the central claim


@pytest.mark.skipif(not PUBLISHED.exists(), reason="the published layer is not on this checkout")
@pytest.mark.parametrize("t_min", [1, 5, 10, 15, 25, 45, 60, 119, 120, 121])
def test_the_wire_planes_reach_evaluates_verdict_on_the_published_layer(t_min):
    """The whole point of the format. 330,502 real cells, every threshold a slider can produce,
    and the two decoders must agree **cell for cell** — not in aggregate, which would let an
    over-exclusion in one place cancel an under-exclusion in another."""
    seconds = np.load(PUBLISHED).astype(np.float64)
    reason = np.load(LAYERS / "own_triangle_grocery_walk_reason.npy")
    lower = np.load(LAYERS / "own_triangle_grocery_walk_min_possible_s.npy").astype(np.float64)
    horizon = json.loads(
        (LAYERS / "own_triangle_grocery_walk_build.json").read_text())["horizon_s"]
    surf = surface_from(seconds, reason, lower, horizon_s=horizon)

    value, status = wire.encode_planes(surf)
    from_wire = wire.outcome_planes(value, status, threshold_min=t_min, horizon_s=horizon)
    from_surface = evaluate(criterion(t_min), surf)
    disagreements = int((from_wire != from_surface).sum())
    assert disagreements == 0, f"{disagreements} cells differ at T={t_min}"


def test_every_distinguishable_case_survives_the_round_trip():
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    assert list(status) == [wire.OK, wire.OK, wire.OK, wire.OFF_NETWORK, wire.OFF_NETWORK,
                            wire.BEYOND_HORIZON, wire.NO_PATH]
    # minutes rounded UP, and the bound rounded up too; an infinite bound saturates
    assert list(value) == [5, 10, 11, 3, 40, 120, wire.VALUE_MAX]


@pytest.mark.parametrize("t_min", [1, 3, 5, 10, 11, 39, 40, 41, 120, 121])
def test_the_hand_built_cases_match_evaluate(t_min):
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    got = wire.outcome_planes(value, status, threshold_min=t_min, horizon_s=surf.horizon_s)
    assert list(got) == list(evaluate(criterion(t_min), surf))


# --------------------------------------------------------------------------- what v1 could not say


def test_a_bounded_off_network_cell_is_a_known_failure_and_not_an_unknown():
    """The defect the second plane exists to fix. A cell with no road within 200 m but a 40-minute
    lower bound is **excluded** at ten minutes. The old format carried one NODATA code, so the
    browser could only call it unknown."""
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    at10 = wire.outcome_planes(value, status, threshold_min=10, horizon_s=surf.horizon_s)
    assert at10[4] == int(Outcome.FAIL)      # off network, 40-minute bound
    assert at10[3] == int(Outcome.UNKNOWN)   # off network, 3-minute bound: genuinely unknown
    assert at10[5] == int(Outcome.FAIL)      # beyond a 120-minute horizon


def test_beyond_horizon_becomes_unknown_only_above_the_horizon():
    """It is a known failure at every threshold at or below the horizon, and unknown above it —
    the one case `needs_recomputation` exists for."""
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    assert wire.outcome_planes(value, status, threshold_min=120,
                               horizon_s=surf.horizon_s)[5] == int(Outcome.FAIL)
    assert wire.outcome_planes(value, status, threshold_min=121,
                               horizon_s=surf.horizon_s)[5] == int(Outcome.UNKNOWN)


def test_a_known_failure_beats_an_unknown_across_layers():
    """The browser's `break` on the first missing value inverted exactly this rule."""
    unknown = np.array([int(Outcome.UNKNOWN)])
    fail = np.array([int(Outcome.FAIL)])
    ok = np.array([int(Outcome.PASS)])
    assert wire.combine_planes([unknown, fail])[0] == int(Verdict.EXCLUDED)
    assert wire.combine_planes([unknown, ok])[0] == int(Verdict.UNKNOWN)
    assert wire.combine_planes([ok, ok])[0] == int(Verdict.INCLUDED)
    assert wire.combine_planes([fail, unknown])[0] == int(Verdict.EXCLUDED)


def test_combine_planes_agrees_with_status_combine():
    rng = np.random.default_rng(11)
    for _ in range(50):
        planes = [rng.integers(0, 3, size=97).astype(np.int8) for _ in range(rng.integers(1, 4))]
        assert np.array_equal(wire.combine_planes(planes), combine(planes))


# --------------------------------------------------------------------------- the safe direction


def test_an_oversized_bound_saturates_because_a_weaker_bound_is_always_safe():
    surf = surface_from([np.inf], [Reason.OFF_NETWORK], [1e9])
    value, status = wire.encode_planes(surf)
    assert value[0] == wire.VALUE_MAX
    # saturated downward, so it can only fail to exclude — never wrongly exclude
    assert wire.outcome_planes(value, status, threshold_min=wire.VALUE_MAX,
                               horizon_s=surf.horizon_s)[0] == int(Outcome.UNKNOWN)


def test_an_ok_minute_above_the_cap_is_refused_rather_than_capped():
    """Capping an OK minute downward would turn a failing cell into a passing one. The format
    refuses instead, which narrows what it can publish and never misreports what it does."""
    surf = surface_from([wire.VALUE_MAX * 60.0 + 60.0], [Reason.OK],
                        [wire.VALUE_MAX * 60.0 + 60.0], horizon_s=1e9)
    with pytest.raises(ValueError, match="above the format"):
        wire.encode_planes(surf)


def test_a_status_code_the_decoder_does_not_define_is_refused():
    with pytest.raises(ValueError, match="does not define"):
        wire.outcome_planes(np.array([5], dtype=np.uint8), np.array([99], dtype=np.uint8),
                            threshold_min=10, horizon_s=7200.0)


def test_outside_is_unknown_and_is_not_the_same_code_as_off_network():
    """A pixel the export covers and the source did not is not a cell with no road near it. v1 had
    one code for both."""
    assert wire.OUTSIDE != wire.OFF_NETWORK
    got = wire.outcome_planes(np.array([wire.VALUE_NONE], dtype=np.uint8),
                              np.array([wire.OUTSIDE], dtype=np.uint8),
                              threshold_min=10, horizon_s=7200.0)
    assert got[0] == int(Outcome.UNKNOWN)


def test_legacy_minute_values_are_still_minute_values():
    """S3.5's constraint: 251–254 are real answers in artifacts on disk, so no sentinel scheme may
    reinterpret them. In this format they are ordinary minutes and the status plane carries the
    sentinels instead."""
    surf = surface_from([251 * 60.0, 254 * 60.0], [Reason.OK, Reason.OK],
                        [251 * 60.0, 254 * 60.0], horizon_s=1e9)
    value, status = wire.encode_planes(surf)
    assert list(value) == [251, 254]
    assert list(status) == [wire.OK, wire.OK]
    got = wire.outcome_planes(value, status, threshold_min=252, horizon_s=1e9)
    assert list(got) == [int(Outcome.PASS), int(Outcome.FAIL)]

def test_a_layer_wide_failure_encodes_to_an_all_unknown_plane():
    """`Surface.validate` requires a layer-wide reason to cover every cell, so this code can never
    appear beside a per-cell one. A layer that could not be built knows nothing anywhere, and the
    format says so rather than publishing a region."""
    surf = Surface.layer_failure(
        mode="walk", engine="own-graph", target="grocery",
        aggregation=CATEGORY_COST_SELECTED, horizon_s=7200.0, shape=(3, 4),
        reason=Reason.NO_DESTINATIONS).validate()
    value, status = wire.encode_planes(surf)
    assert (status == wire.LAYER_UNKNOWN).all()
    assert (value == wire.VALUE_NONE).all()
    got = wire.outcome_planes(value, status, threshold_min=10, horizon_s=7200.0)
    assert (got == int(Outcome.UNKNOWN)).all()
    assert np.array_equal(got, evaluate(criterion(10), surf))


def test_no_path_is_a_known_failure_at_every_threshold():
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    for t_min in (1, 10, 120, 254):
        got = wire.outcome_planes(value, status, threshold_min=t_min, horizon_s=surf.horizon_s)
        assert got[6] == int(Outcome.FAIL), t_min


def test_a_v1_artifact_lifts_without_inventing_provenance():
    """`UNKNOWN_CAUSE` is what v1's single NODATA becomes. It can never be a known failure, which
    is exactly what v1 could assert — so lifting an old layer changes no verdict, and the 10,000
    structures v1 had to call unknown stay unknown rather than being guessed into an exclusion."""
    value = np.array([5, wire.VALUE_NONE], dtype=np.uint8)
    status = np.array([wire.OK, wire.UNKNOWN_CAUSE], dtype=np.uint8)
    for t_min in (1, 10, 254):
        got = wire.outcome_planes(value, status, threshold_min=t_min, horizon_s=7200.0)
        assert got[1] == int(Outcome.UNKNOWN), t_min
    assert wire.UNKNOWN_CAUSE not in (wire.OFF_NETWORK, wire.BEYOND_HORIZON, wire.OUTSIDE)


def test_every_unknown_code_is_unknown_at_every_threshold():
    for code in wire.UNKNOWN_CODES:
        got = wire.outcome_planes(np.array([0], dtype=np.uint8),
                                  np.array([code], dtype=np.uint8),
                                  threshold_min=1, horizon_s=7200.0)
        assert got[0] == int(Outcome.UNKNOWN), code


def test_a_fractional_threshold_is_refused_rather_than_truncated():
    """Pass 43 F7. `ceil(x/60) > T` is equivalent to `x > 60T` only for integer `T`, so the minute
    planes cannot answer a fractional threshold exactly. Truncating one turned a 610-second cell
    that passes 10.5 minutes into a failure, and turned a non-strict bound into an exclusion —
    manufacturing the one direction of error this format must not have."""
    surf = surface_from([610.0, np.inf], [Reason.OK, Reason.OFF_NETWORK], [610.0, 610.0])
    value, status = wire.encode_planes(surf)
    assert list(evaluate(Criterion(label="g", mode="walk", target="grocery", kind="category",
                                   threshold_s=630.0), surf)) == [int(Outcome.PASS),
                                                                  int(Outcome.UNKNOWN)]
    with pytest.raises(ValueError, match="whole number of minutes"):
        wire.outcome_planes(value, status, threshold_min=10.5, horizon_s=surf.horizon_s)
    # An integer-valued float is still a whole number of minutes and is accepted.
    assert len(wire.outcome_planes(value, status, threshold_min=10.0,
                                   horizon_s=surf.horizon_s)) == 2


def test_a_beyond_horizon_cell_carries_the_horizon_as_its_bound():
    """Which makes the value plane redundant for that code — and therefore a checksum. The
    decoder compares against the manifest's horizon and never against the stored bound, so if the
    two disagree the manifest is not describing these planes. `worker.js` refuses that at init."""
    surf = hand_built()
    value, status = wire.encode_planes(surf)
    bh = status == wire.BEYOND_HORIZON
    assert bh.any()
    assert (value[bh] == min(int(math.ceil(surf.horizon_s / 60.0)), wire.VALUE_MAX)).all()


# --------------------------------------------------------------------------- the route flag


def test_a_route_flag_may_only_be_set_where_there_is_a_published_journey():
    """Step 8's disclosure. Only an `OK` cell has a route to describe, so a flag anywhere else
    asserts something the format denies — and this invariant caught a real defect before the plane
    shipped: the flag had been computed without the surface's horizon, so 5,145 cells disclosed a
    route for a journey that had become BEYOND_HORIZON."""
    status = np.array([wire.OK, wire.OFF_NETWORK, wire.BEYOND_HORIZON], dtype=np.uint8)
    good = wire.encode_route_flag(np.array([True, False, False]), status)
    assert list(good) == [wire.ROUTE_RESTRICTED, wire.ROUTE_CLEAR, wire.ROUTE_CLEAR]
    for bad in ([False, True, False], [False, False, True]):
        with pytest.raises(ValueError, match="no route"):
            wire.encode_route_flag(np.array(bad), status)


def test_the_flag_is_never_an_eligibility_input():
    """A disclosure must not be able to move a verdict, and the guarantee is structural:
    `outcome_planes` does not take the flag as an argument at all."""
    import inspect
    assert "flag" not in inspect.signature(wire.outcome_planes).parameters
    assert "flag" not in inspect.signature(wire.combine_planes).parameters


def test_disclosed_restricted_reads_the_flag_only_where_the_outcome_passes():
    outcomes = np.array([int(Outcome.PASS), int(Outcome.FAIL), int(Outcome.UNKNOWN)],
                        dtype=np.int8)
    flag = np.array([wire.ROUTE_RESTRICTED] * 3, dtype=np.uint8)
    got = wire.disclosed_restricted(flag, outcomes)
    assert list(got) == [True, False, False]


def test_a_layer_with_no_flag_plane_discloses_nothing_rather_than_being_clean():
    """The `UNKNOWN_CAUSE` lesson again: absence of provenance is not evidence of cleanliness. A
    caller asking about a layer that carries no plane gets an error, not a `False`."""
    with pytest.raises(ValueError, match="discloses nothing"):
        wire.disclosed_restricted(None, np.array([int(Outcome.PASS)], dtype=np.int8))


def test_every_earlier_encoding_is_readable_and_v4_is_the_one_written():
    """Each version adds an optional plane and reinterprets no code, so every earlier bundle
    stays readable and simply carries fewer facts. The written encoding is the newest."""
    assert wire.ENCODING == "published-v4"
    assert set(wire.READABLE_ENCODINGS) == {"published-v2", "published-v3", "published-v4"}
    assert wire.ENCODING in wire.READABLE_ENCODINGS

# --------------------------------------------------------------- the selected-destination plane


def test_a_destination_may_only_be_named_where_the_status_is_ok():
    status = np.array([wire.OK, wire.OFF_NETWORK], dtype=np.uint8)
    with pytest.raises(ValueError, match="no published journey for it to be the destination OF"):
        wire.encode_selected_destination(np.array([3, 4]), status)


def test_a_published_time_with_no_destination_is_a_contradiction_not_a_silence():
    """**The direction the route-flag plane cannot have.**

    Pass 48 F3: a *clear* flag asserts nothing, so a flag plane cannot be validated from its own
    contents -- one flag flipped down and one up passed every check in the pipeline. `DEST_NONE`
    beside a published time is a different kind of value. A published time is a time *to
    somewhere*, so this is the plane and the surface disagreeing about whether a journey exists,
    and it is refusable.
    """
    status = np.array([wire.OK, wire.OK], dtype=np.uint8)
    with pytest.raises(ValueError, match="publish a time and name no destination"):
        wire.encode_selected_destination(np.array([wire.DEST_NONE, wire.DEST_NONE]), status)


def test_both_directions_together_accept_only_the_consistent_plane():
    status = np.array([wire.OK, wire.OFF_NETWORK, wire.OK, wire.BEYOND_HORIZON], dtype=np.uint8)
    got = wire.encode_selected_destination(
        np.array([0, wire.DEST_NONE, 509, wire.DEST_NONE]), status)
    assert list(got) == [0, wire.DEST_NONE, 509, wire.DEST_NONE]
    assert got.dtype == np.dtype(wire.DEST_DTYPE)


def test_a_destination_plane_of_the_wrong_shape_is_refused():
    with pytest.raises(ValueError, match="cell for cell"):
        wire.encode_selected_destination(np.zeros((2, 2), dtype=np.uint16),
                                         np.zeros(4, dtype=np.uint8))


def test_an_ordinal_outside_the_representable_range_is_refused():
    status = np.array([wire.OK], dtype=np.uint8)
    with pytest.raises(ValueError, match="outside"):
        wire.encode_selected_destination(np.array([wire.DEST_NONE + 1]), status)


def test_the_destination_plane_goes_on_the_wire_little_endian_whatever_the_host():
    """**The only plane with a byte order, and the reason is the failure mode.**

    A `uint16` plane read with the wrong order yields ordinals that are *valid* -- they index real
    destinations -- and wrong. That produces a confident incorrect shop name rather than an error,
    which is why the order is declared in the manifest and written through an explicit dtype
    rather than through `tobytes()` on whatever the caller happened to hold.
    """
    plane = np.array([[1, 258], [wire.DEST_NONE, 0]], dtype=wire.DEST_DTYPE)
    raw = wire.destination_plane_bytes(plane)
    assert raw[:4] == bytes([0x01, 0x00, 0x02, 0x01])          # 1, then 258 = 0x0102
    assert np.array_equal(wire.decode_destination_plane(raw, plane.shape), plane)
    # Big-endian input is the counterfactual: the same bytes read the wrong way round are a
    # DIFFERENT valid plane, not an error. Nothing in the bytes themselves can catch it.
    swapped = np.frombuffer(raw, dtype=np.dtype(">u2")).reshape(plane.shape)
    assert not np.array_equal(swapped, plane)
    assert int(swapped[0, 0]) == 256


def test_a_destination_plane_that_does_not_fit_the_layer_is_refused_rather_than_reshaped():
    raw = wire.destination_plane_bytes(np.zeros(5, dtype=wire.DEST_DTYPE))
    with pytest.raises(ValueError, match="refusing to reshape"):
        wire.decode_destination_plane(raw, (2, 3))


def test_the_destination_is_never_an_eligibility_input():
    """Same structural guarantee as the flag, and the same limit on what a signature proves:
    pass 48 found a coupling that changes no signature, so `mutate_worker.mjs` carries the
    mutation and the two-layer fixtures that catch it."""
    import inspect
    for name in ("dest", "destination", "selected"):
        assert name not in inspect.signature(wire.outcome_planes).parameters
        assert name not in inspect.signature(wire.combine_planes).parameters


def test_named_destination_reads_the_plane_only_where_the_outcome_passes():
    outcomes = np.array([int(Outcome.PASS), int(Outcome.FAIL), int(Outcome.UNKNOWN)],
                        dtype=np.int8)
    plane = np.array([7, 8, 9], dtype=wire.DEST_DTYPE)
    got = wire.named_destination(plane, outcomes)
    assert list(got) == [7, wire.DEST_NONE, wire.DEST_NONE]


def test_a_layer_with_no_destination_plane_says_nothing_rather_than_having_no_destination():
    """*Absence is not evidence of cleanliness*, for the fourth plane as for the third."""
    with pytest.raises(ValueError, match="does not say"):
        wire.named_destination(None, np.array([int(Outcome.PASS)], dtype=np.int8))


def executable_mask(text: str) -> str:
    """`text` with comments and string/template *contents* blanked, character for character.

    The output is exactly as long as the input and has newlines in the same places, so a match
    found here can be read back out of the original text at the same offsets. Use
    `declarations(text, pattern)` rather than this directly.

    A character scanner, not a line heuristic, because both simpler versions were defeated:

    * A regex for a block comment deleted 200 lines of real code, because `fixtures/*.bin` inside
      a line comment opened a block that closed at the next doc comment. A comment stripper that
      removes executable code is worse than none.
    * Dropping whole lines that *begin* with a comment hid `/* note */ const READABLE = [...]`,
      whose executable declaration follows the comment on the same line -- and it kept
      declaration-shaped text inside a template literal, so a decoy string satisfied the check
      while the real declaration was commented out. Both are pass 50 finding G3.

    This is a scanner, not a JavaScript parser: it does not understand regular-expression
    literals, which may contain quotes and slashes. Nothing checked here needs it to, and no
    textual check can establish what the page DOES in any case.
    """
    out = []
    i, n = 0, len(text)
    blank = lambda c: "\n" if c == "\n" else " "        # noqa: E731 - length-preserving
    while i < n:
        ch = text[i]
        two = text[i:i + 2]
        if two == "//":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
            continue
        if two == "/*":
            out.append("  ")
            i += 2
            while i < n and text[i:i + 2] != "*/":
                out.append(blank(text[i]))
                i += 1
            if i < n:
                out.append("  ")
                i += 2
            continue
        if ch in "'\"`":
            out.append(ch)
            i += 1
            while i < n and text[i] != ch:
                if text[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                out.append(blank(text[i]))
                i += 1
            if i < n:
                out.append(ch)
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def declarations(text: str, pattern: str) -> list[str]:
    """Every match of `pattern` in the EXECUTABLE part of `text`, read from the real characters.

    The pattern is matched against the mask, so commented-out declarations and decoys inside
    string literals are not found; the captured group is then taken from `text` at the same
    offsets, so the real contents come back.
    """
    mask = executable_mask(text)
    assert len(mask) == len(text), "the mask is not length-preserving, so offsets do not align"
    found = []
    for m in re.finditer(pattern, mask):
        start, end = m.span(1)
        found.append(text[start:end])
    return found


def test_the_declaration_scanner_finds_executable_declarations_and_only_those():
    """**The positive control for the two checks below**, now including pass 50's attacks.

    The checks are only worth something if `declarations` does four things: find a real
    declaration and read its real contents, ignore one that is commented out, ignore one that is
    only text inside a string, and *not* lose executable code to a comment marker it misreads.
    Every one of those was broken in some earlier version of this helper.
    """
    pattern = r"const READABLE = \[([^\]]*)\]"

    # 1. It finds a real declaration and reads the real strings back.
    plain = "const READABLE = ['published-v2', 'published-v4'];"
    assert declarations(plain, pattern) == ["'published-v2', 'published-v4'"]

    # 2. A commented-out declaration is not a declaration. Both comment forms, and the
    #    same-line form that the line-oriented version swallowed whole.
    for attack in (
        "// const READABLE = ['a', 'b', 'c'];\nconst READABLE = ['real'];",
        "/* const READABLE = ['a', 'b', 'c']; */\nconst READABLE = ['real'];",
        "/* note */ const READABLE = ['real'];",
    ):
        got = declarations(attack, pattern)
        assert got == ["'real'"], (attack, got)

    # 3. Pass 50 finding G3's attack: a decoy inside a template literal, with the executable
    #    declaration commented out behind a same-line block comment.
    g3 = (
        "const example = `\n"
        "const READABLE = ['published-v2', 'published-v3', 'published-v4'];\n"
        "`;\n"
        "/* supported versions */ const READABLE = ['published-v2', 'published-v3'];\n"
    )
    assert declarations(g3, pattern) == ["'published-v2', 'published-v3'"], (
        "the decoy inside the template literal was taken for the declaration, or the real "
        "declaration behind the block comment was lost")

    # 4. The false positive that deleted 200 lines of app.js: a comment marker inside a line
    #    comment must not open a block that swallows the code after it.
    survives = (
        "  // ---- loads fixtures/*.bin once ----\n"
        "  const READABLE = ['published-v4'];\n"
        "  /** a doc comment */\n"
    )
    assert declarations(survives, pattern) == ["'published-v4'"]

    # 5. A quote inside a comment must not start a string that swallows the declaration.
    quoted = "// it's a comment\nconst READABLE = ['published-v4'];"
    assert declarations(quoted, pattern) == ["'published-v4'"]

    # 6. The mask is length-preserving, which is what makes offsets usable at all.
    for sample in (plain, g3, survives, quoted):
        assert len(executable_mask(sample)) == len(sample)

    # 7. Two executable declarations are two, so the duplicate check below can fire.
    assert len(declarations("const READABLE = ['a'];\nconst READABLE = ['b'];", pattern)) == 2


def test_the_scanner_agrees_with_the_real_sources():
    """And on the files it is actually pointed at, it finds exactly one declaration each.

    A helper correct on its own fixtures and wrong on the real file is the failure this project
    keeps finding, so the real sources are part of the control.
    """
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
    for name, pattern in (
        ("worker.js", r"const READABLE_ENCODINGS = \[([^\]]*)\]"),
        ("app.js", r"const READABLE = \[([^\]]*)\]"),
    ):
        text = (spike / name).read_text(encoding="utf-8")
        assert len(executable_mask(text)) == len(text), f"{name}: the mask changed length"
        found = declarations(text, pattern)
        assert len(found) == 1, f"{name} has {len(found)} executable declarations"
        assert "published-v4" in found[0], f"{name}: {found[0]}"


def test_v4_reads_every_earlier_encoding():
    assert wire.ENCODING == "published-v4"
    for older in ("published-v2", "published-v3"):
        assert older in wire.READABLE_ENCODINGS

def test_the_javascript_encoding_lists_match_the_python_one():
    """**The encoding set lives in five places and a bump missed three of them.**

    `wire.py` is the source. `worker.js` and `app.js` each hold their own literal, because a
    browser worker cannot import Python, and two tests used to hold a third and fourth. Adding
    `published-v4` broke the conformance harness on the worker's copy and would have shipped a
    page that refused the manifest it had just helped produce.

    The duplication is unavoidable; going unchecked was not. This fails once, here, with the two
    lists printed side by side.

    **Pass 49 finding 10:** the first regex match could be a COMMENT. Commenting the real
    declaration out and writing a stale one underneath it satisfied the check while the
    executable list drifted, so comments are stripped first and exactly one declaration must
    remain. The executable behaviour is checked too, below.
    """
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"

    for name, pattern in (
        ("worker.js", r"const READABLE_ENCODINGS = \[([^\]]*)\]"),
        ("app.js", r"const READABLE = \[([^\]]*)\]"),
    ):
        found = declarations((spike / name).read_text(encoding="utf-8"), pattern)
        assert found, f"{name} no longer declares a readable-encoding list under a known name"
        assert len(found) == 1, (
            f"{name} declares the readable-encoding list {len(found)} times in executable code; "
            "which one the decoder uses is then a question of order")
        listed = tuple(s.strip().strip("'\"") for s in found[0].split(",") if s.strip())
        assert listed == tuple(wire.READABLE_ENCODINGS), (
            f"{name} reads {listed} and locfinder.wire reads "
            f"{tuple(wire.READABLE_ENCODINGS)}")


def test_the_javascript_code_name_tables_match_the_python_ones():
    """**The same duplication, one layer down: the card prints a status by NAME.**

    `explainAt` reports `statusName` and `outcomeName` so a card can say *why* a criterion is
    unknown, which means the spelling of every code now reaches a household. `worker.js` holds
    its own table because a worker cannot import Python, and `worker_conformance.mjs` holds a
    third so the harness is not checking the worker against the worker's own names.

    Three copies, and nothing would have noticed them drifting. A table indexed by code also
    fails silently when a code is *inserted*: every name after it shifts by one and every entry
    stays a plausible string. So the order is compared, not the set.
    """
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
    expected_status = tuple(wire.STATUS_CODES[k] for k in sorted(wire.STATUS_CODES))
    assert sorted(wire.STATUS_CODES) == list(range(len(wire.STATUS_CODES))), (
        "the status codes are no longer 0..n-1, so a table indexed by code is wrong")
    expected_outcome = ("PASS", "FAIL", "UNKNOWN")
    assert tuple(o.name for o in sorted(Outcome, key=int)) == expected_outcome

    for name in ("worker.js", "worker_conformance.mjs"):
        text = (spike / name).read_text(encoding="utf-8")
        for const, expected in (("STATUS_NAMES", expected_status),
                                ("OUTCOME_NAMES", expected_outcome)):
            found = declarations(text, rf"const {const} = \[([^\]]*)\]")
            assert len(found) == 1, (
                f"{name} declares {const} {len(found)} times in executable code")
            listed = tuple(s.strip().strip("'\"") for s in found[0].split(",") if s.strip())
            assert listed == expected, f"{name} {const} reads {listed}, python reads {expected}"


def test_the_page_accepts_the_encoding_the_exporter_writes():
    """A list that matches `wire.py` is not the same as a page that loads the artifact.

    Pass 49 finding 10's second half: `app.js` holds the only copy of the readable-encoding list
    that no harness exercises, and the hazard that produced this family of bugs was "a page that
    refused the manifest it had just helped produce". So compare against the manifest actually on
    disk rather than against another list.
    """
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
    manifest_path = spike / "fixtures" / "published" / "manifest.json"
    if not manifest_path.exists():
        pytest.skip("no published fixture bundle to check")
    encoding = json.loads(manifest_path.read_text(encoding="utf-8"))["encoding"]
    assert encoding == wire.ENCODING, (
        f"the published manifest says {encoding!r} and wire.py writes {wire.ENCODING!r}; the "
        "bundle on disk was produced by a different version of the format")
    for name, pattern in (
        ("worker.js", r"const READABLE_ENCODINGS = \[([^\]]*)\]"),
        ("app.js", r"const READABLE = \[([^\]]*)\]"),
    ):
        listed = [s.strip().strip("'\"") for s in
                  declarations((spike / name).read_text(encoding="utf-8"), pattern)[0].split(",")
                  if s.strip()]
        assert encoding in listed, (
            f"{name} would refuse {encoding!r}, which is the encoding of the bundle in "
            f"fixtures/published")


# ---- which layer the page opens with --------------------------------------------------------


def test_the_opening_layer_is_the_one_the_page_opens_with():
    """`measure_drawn_pixel.py` named its layer in a string constant and the default moved out
    from under it, so a measurement about what the page shows was taken on a layer no household
    sees unless they tick it. The manifest already carries the answer."""
    man = {"layers": [{"id": "a", "default_on": False}, {"id": "b", "default_on": True}]}
    assert wire.opening_layer(man)["id"] == "b"


@pytest.mark.parametrize("value", [None, 0, "", "false", "no"])
def test_only_an_explicit_false_closes_a_layer(value):
    """`card.js` asks `layer.default_on !== false`, so every falsy value that is not `false`
    itself opens on. A Python mirror using `not layer["default_on"]` would disagree with the
    page on all five of these, and the bundle is written by Python."""
    assert wire.opens_on({"id": "a", "default_on": value}) is True


def test_a_layer_with_no_default_on_field_opens_on():
    """An absent field is not `false`. A bundle written before the field existed opened every
    layer it carried, and that is still what the page does with one."""
    assert wire.opens_on({"id": "a"}) is True
    assert wire.opening_layer({"layers": [{"id": "a"}]})["id"] == "a"


def test_the_opening_layer_refuses_to_guess():
    """Both failures are real states of a manifest and neither has a sensible single answer, so
    the call raises rather than picking. With several layers open the page shows their
    INTERSECTION, which is no single layer's planes; with none open it shows the empty
    intersection, which is every cell -- the 81.15% finding from the first render."""
    with pytest.raises(ValueError, match="opens on no layer"):
        wire.opening_layer({"layers": [{"id": "a", "default_on": False}]})
    with pytest.raises(ValueError, match="opens on 2 layers"):
        wire.opening_layer({"layers": [{"id": "a"}, {"id": "b", "default_on": True}]})


@pytest.mark.skipif(not BUNDLE.exists(),
                    reason="run scripts/export_published_layers.py to build the bundle")
def test_the_shipped_bundle_opens_on_exactly_one_layer():
    """The id is deliberately not asserted: pinning it here would re-create the constant this
    function exists to remove. What matters is that the page has one opening answer and that it
    is usable as one -- a finite opening threshold, and planes to read."""
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
    man = json.loads((spike / "fixtures" / "published" / "manifest.json").read_text("utf-8"))
    layer = wire.opening_layer(man)
    assert layer["value_file"] and layer["status_file"]
    assert isinstance(layer["default_threshold_min"], (int, float))
    assert math.isfinite(layer["default_threshold_min"])


# ---- the minute the page's slider actually holds -------------------------------------------
#
# MEASURED IN CHROME on 2026-12-01, over a range input built exactly as `app.js` builds it
# (`min="1" max="60" step="1"`), by assigning each published value and reading back
# `parseInt(el.value, 10)` -- which is what `getState()` in app.js does. Five of the eight
# diverge from `opening_threshold_min`, which is review finding C3: the function is a faithful
# mirror of `card.js` and the page still opens somewhere else.
#
# These are observations, not a specification. If Chrome's sanitisation ever changes, this table
# is what has to be re-measured, and `verify_slider.py` in the session scratchpad is how.
SLIDER_OBSERVATIONS = [
    # (published default, what parseInt(slider.value) read back)
    (20, 20),
    (0, 1),
    (1, 1),
    (-5, 1),
    (90, 60),
    (12.5, 13),
    (60, 60),
    (61, 60),
]


def test_the_python_slider_rule_is_what_chrome_was_measured_to_do():
    """`wire.opening_slider_min` against eight values read back out of a real range input.

    The two that matter most are the ones a careless rule gets wrong in opposite directions: `0`
    clamps UP to 1, and `12.5` snaps to 13 rather than truncating to 12.
    """
    disagreements = []
    for published, measured in SLIDER_OBSERVATIONS:
        got = wire.opening_slider_min({"mode": "walk", "default_threshold_min": published},
                                      lo=1, hi=60, step=1)
        if got != measured:
            disagreements.append((published, got, measured))
    assert not disagreements, (
        "the Python rule disagrees with what Chrome was measured to hold: "
        + "; ".join(f"published {p!r} -> wire {g!r}, Chrome {m!r}"
                    for p, g, m in disagreements))
    # And the table has to separate the cases it was written for, or it is eight copies of one.
    assert len({m for _, m in SLIDER_OBSERVATIONS}) >= 3, SLIDER_OBSERVATIONS
    assert any(wire.opening_threshold_min({"mode": "walk", "default_threshold_min": p}) != m
               for p, m in SLIDER_OBSERVATIONS), (
        "no published value in this table now diverges between the function and the slider, so "
        "the reason `opening_slider_min` exists has gone and the two should be merged")


def test_the_slider_bounds_are_read_from_the_page_and_not_restated():
    """A default for `lo`/`hi`/`step` would be the fourth copy of a page constant here.

    The first three -- the layer stem, the opening minute, and the opening minute again -- all
    drifted. `slider_bounds` raises rather than guessing, so markup that moves is loud.
    """
    spike = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
    app_js = (spike / "app.js").read_text(encoding="utf-8")
    bounds = wire.slider_bounds(app_js)
    assert bounds == {"lo": 1.0, "hi": 60.0, "step": 1.0}, bounds
    with pytest.raises(ValueError, match="threshold-slider declarations"):
        wire.slider_bounds("nothing resembling a slider in here")
    # Two declarations must also be refused: a page with two sliders has no single answer.
    with pytest.raises(ValueError, match="threshold-slider declarations"):
        wire.slider_bounds(app_js + app_js)


@pytest.mark.skipif(not BUNDLE.exists(),
                    reason="run scripts/export_published_layers.py to build the bundle")
def test_the_opening_slider_minute_is_what_the_measurement_uses():
    """The published artifact has to record the minute the page holds, and say both numbers.

    A record that carries only the function's answer is the drift again: a reader cannot tell
    whether the figure describes the slider a household sees.
    """
    v2 = pathlib.Path(__file__).resolve().parents[1]
    spike = v2 / "spikes" / "g3-render"
    artifact = v2.parent / "docs" / "experiments" / "s3-10-drawn-pixel.json"
    if not artifact.exists():
        pytest.skip("s3-10-drawn-pixel.json has not been generated")
    doc = json.loads(artifact.read_text(encoding="utf-8"))
    where = doc["where_that_threshold_comes_from"]
    assert isinstance(where, dict), (
        "the artifact records a sentence where it needs two numbers; review finding C3")
    man = json.loads((spike / "fixtures" / "published" / "manifest.json")
                     .read_text(encoding="utf-8"))
    opening = wire.opening_layer(man)
    bounds = wire.slider_bounds((spike / "app.js").read_text(encoding="utf-8"))
    assert where["what_the_slider_holds"] == wire.opening_slider_min(opening, **bounds)
    assert where["the_sliders_bounds_read_from_app_js"] == bounds
    assert where["what_the_function_returns"] == wire.opening_threshold_min(opening)
    assert where["the_sliders_bounds_read_from_app_js"] == bounds
    assert doc["page_default_threshold_min"] == where["what_the_slider_holds"], (
        "the figure the exposure table is keyed on is not the minute the page holds")
