"""The flag plane's surface binding, and the controls that show it can fail.

The destination writer has earned its fingerprint since pass 49, and hardened it in pass 50. The
flag writer never did: it stamped `wire.surface_fingerprint` on whatever `<stem>.npy` happened to
sit beside it, with nothing establishing that the flags it had just computed described that
surface. The fingerprint then matched BY CONSTRUCTION, so the exporter's provenance check could
only ever pass -- a gate that cannot fail is decoration, and this one was guarding a disclosure a
household acts on.

Found by the 2026-11-23 review (finding 5) and recorded unrepaired; repaired 2026-11-30 because
publishing the specialty layer needed a flag plane and a new layer should not be born with it.

The repair is a shape, not a check bolted on: `wire.earned_surface_fingerprint` performs the
comparison and RETURNS the digest, so a caller cannot obtain one without having compared. The
previous arrangement -- a function that hands out digests and a separate gate somebody must
remember to call -- is what failed here for seven days.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))

from locfinder import wire                                      # noqa: E402

HORIZON = 7200.0


def _surface():
    """Three cells with a journey, one unreachable. The same fixture the destination gate uses,
    so the two gates are known to be tested against the same shape of surface."""
    seconds = np.array([[300.0, 600.0], [900.0, np.inf]], dtype=np.float32)
    reason = np.array([[0, 0], [0, 2]], dtype=np.int8)
    return seconds, reason


def test_the_gate_accepts_a_recomputation_that_matches_the_surface():
    seconds, _ = _surface()
    got = wire.check_seconds_describe_the_surface(
        seconds, seconds.astype(np.float64), label="s.npy")
    assert got["cells_compared"] == 3
    assert got["cells_differing"] == 0
    assert got["reachability_differing"] == 0
    assert got["compared_as"] == "float32"


def test_the_gate_catches_times_that_changed_while_the_mask_did_not():
    """The control the destination gate's first version failed, applied to this one.

    Sixty seconds on every cell with a journey. Each stays finite and inside the horizon, so a
    journey-presence mask cannot see it, while every published minute moves.
    """
    seconds, _ = _surface()
    altered = seconds.astype(np.float64)
    moved = np.isfinite(altered) & (altered <= HORIZON - 60)
    altered[moved] += 60.0
    assert int(moved.sum()) == 3, "the control did not move anything"
    before = np.isfinite(seconds) & (seconds <= HORIZON)
    after = np.isfinite(altered) & (altered <= HORIZON)
    assert np.array_equal(before, after), (
        "the control changed the journey mask, so it is the wrong control -- the point is a "
        "change no mask can see")
    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        wire.check_seconds_describe_the_surface(seconds, altered, label="s.npy")


def test_the_gate_catches_a_difference_of_one_float32_bit():
    """No tolerance to argue about: the comparison is exact after the storage cast."""
    seconds, _ = _surface()
    altered = seconds.astype(np.float64)
    altered[0, 0] = float(np.nextafter(np.float32(300.0), np.float32(400.0)))
    assert altered[0, 0] != 300.0
    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        wire.check_seconds_describe_the_surface(seconds, altered, label="s.npy")


def test_the_gate_catches_reachability_that_changed():
    seconds, _ = _surface()
    altered = seconds.astype(np.float64)
    altered[1, 1] = 1200.0            # was unreachable
    with pytest.raises(SystemExit, match="reachability differs|journey times recomputed"):
        wire.check_seconds_describe_the_surface(seconds, altered, label="s.npy")


def test_an_earned_fingerprint_is_the_same_digest_the_bare_function_gives():
    """The repair must not change what a fingerprint IS, or every stored one stops matching."""
    seconds, reason = _surface()
    digest, report = wire.earned_surface_fingerprint(
        seconds, reason, seconds.astype(np.float64), label="s.npy")
    assert digest == wire.surface_fingerprint(seconds, reason)
    assert report["cells_differing"] == 0


def test_no_fingerprint_comes_back_when_the_recomputation_disagrees():
    """The point of the shape: a caller cannot hold a digest it has not earned."""
    seconds, reason = _surface()
    altered = seconds.astype(np.float64)
    altered[0, 1] = 601.0
    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        wire.earned_surface_fingerprint(seconds, reason, altered, label="s.npy")


def test_a_recomputation_of_the_wrong_shape_is_refused_rather_than_broadcast():
    """A flat recomputation against a 2-D surface is the shape mistake this call invites, and
    numpy would broadcast some of them silently instead of complaining."""
    seconds, reason = _surface()
    with pytest.raises(SystemExit, match="shape"):
        wire.earned_surface_fingerprint(
            seconds, reason, seconds.astype(np.float64).ravel(), label="s.npy")


def test_the_flag_writer_cannot_stamp_a_fingerprint_it_has_not_earned():
    """The defect itself. `flag_restricted_routes.py` must reach its digest through the earned
    call and never through the bare one -- otherwise this whole file is a test of an unused
    function.
    """
    script = (pathlib.Path(__file__).resolve().parents[1]
              / "scripts" / "flag_restricted_routes.py")
    source = script.read_text(encoding="utf-8")
    assert "earned_surface_fingerprint" in source, (
        "the flag writer does not earn its fingerprint")
    assert "wire.surface_fingerprint(" not in source, (
        "the flag writer still has a path to an unearned digest")


def test_the_flag_writer_refuses_to_stamp_when_it_has_no_recomputation_to_compare():
    """`secs_grid` is filled inside a loop over a dict of populations. If the grid population is
    ever not among them -- renamed, reordered, filtered -- the comparison has nothing to compare
    and the honest answer is to refuse, not to stamp the old behaviour's digest.
    """
    script = (pathlib.Path(__file__).resolve().parents[1]
              / "scripts" / "flag_restricted_routes.py")
    source = script.read_text(encoding="utf-8")
    assert "no recomputed grid seconds" in source, (
        "the flag writer does not say what it does when it cannot compare")
