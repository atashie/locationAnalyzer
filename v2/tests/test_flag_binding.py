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
# ----------------------------------------------------------------------------------------------
# The 2026-11-30 review, F1. The repair above earned the fingerprint and still wrote the raster
# FIRST, so a refused build replaced the published flags while the old `_build.json` survived
# with a digest that still matched the unchanged surface -- and the exporter then accepted the new
# bytes against the old metadata. Same shape as the 2026-11-23 finding that the exporter refused
# AFTER overwriting the bundle.
#
# These tests write real bytes to a real directory, because the two source-scanning tests above
# passed throughout the defect: a test that reads the source for a call cannot see when the call
# happens.


def _laid_down(tmp_path):
    """A published flag plane already on disk, with metadata that matches its surface."""
    import json

    import numpy as np

    seconds, reason = _surface()
    np.save(tmp_path / "s.npy", seconds)
    np.save(tmp_path / "s_reason.npy", reason)
    raster = tmp_path / "s_restricted_route.npy"
    np.save(raster, np.array([[1, 0], [0, 0]], dtype=np.uint8))
    meta = tmp_path / "s_restricted_route_build.json"
    meta.write_text(json.dumps({
        "surface_fingerprint": wire.surface_fingerprint(seconds, reason),
        "horizon_s": HORIZON,
    }), encoding="utf-8")
    return seconds, reason, raster, meta


def test_a_refused_flag_build_leaves_the_published_raster_and_its_metadata_untouched(tmp_path):
    """**The defect.** A build whose recomputation disagrees with the stored surface must change
    nothing on disk. Before the repair it saved the raster and then raised, so the published
    flags were replaced by flags nothing had validated, under metadata that still matched.
    """
    import numpy as np

    import flag_restricted_routes as flagger

    seconds, reason, raster, meta = _laid_down(tmp_path)
    before_raster = raster.read_bytes()
    before_meta = meta.read_bytes()

    disagrees = seconds.astype(np.float64)
    disagrees[0, 0] += 1.0                      # one second, one cell

    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        flagger.write_flag_plane(
            raster, np.array([[0, 0], [0, 0]], dtype=np.uint8),
            stored_seconds=seconds, stored_reason=reason, recomputed=disagrees,
            base_meta={"horizon_s": HORIZON}, label="s.npy")

    assert raster.read_bytes() == before_raster, (
        "a refused flag build replaced the published raster")
    assert meta.read_bytes() == before_meta, (
        "a refused flag build changed the metadata the exporter reads")


def test_a_refused_flag_build_writes_nothing_even_where_no_raster_existed(tmp_path):
    """The other direction: a refusal must not leave a half-published pair behind either."""
    import numpy as np

    import flag_restricted_routes as flagger

    seconds, reason = _surface()
    raster = tmp_path / "fresh_restricted_route.npy"
    disagrees = seconds.astype(np.float64)
    disagrees[1, 0] += 1.0

    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        flagger.write_flag_plane(
            raster, np.array([[0, 0], [0, 0]], dtype=np.uint8),
            stored_seconds=seconds, stored_reason=reason, recomputed=disagrees,
            base_meta={"horizon_s": HORIZON}, label="fresh.npy")

    assert not raster.exists(), "a refused build created a raster"
    assert not pathlib.Path(str(raster).replace(".npy", "_build.json")).exists(), (
        "a refused build created metadata")


def test_a_missing_recomputation_refuses_before_writing(tmp_path):
    """`secs_grid` is filled from one population in a dict. If it is ever absent the writer must
    stop rather than stamp a digest nothing checked -- and it must stop before writing."""
    import numpy as np

    import flag_restricted_routes as flagger

    seconds, reason, raster, meta = _laid_down(tmp_path)
    before = raster.read_bytes()

    with pytest.raises(SystemExit, match="no recomputed grid seconds"):
        flagger.write_flag_plane(
            raster, np.array([[0, 0], [0, 0]], dtype=np.uint8),
            stored_seconds=seconds, stored_reason=reason, recomputed=None,
            base_meta={"horizon_s": HORIZON}, label="s.npy")

    assert raster.read_bytes() == before, "a build with nothing to compare wrote anyway"


def test_an_accepted_flag_build_writes_the_raster_and_its_metadata_together(tmp_path):
    """The positive control. Without it the tests above pass on a writer that never writes."""
    import json

    import numpy as np

    import flag_restricted_routes as flagger

    seconds, reason, raster, meta = _laid_down(tmp_path)
    flags = np.array([[0, 1], [1, 0]], dtype=np.uint8)

    written = flagger.write_flag_plane(
        raster, flags, stored_seconds=seconds, stored_reason=reason,
        recomputed=seconds.astype(np.float64),
        base_meta={"horizon_s": HORIZON}, label="s.npy")

    assert np.array_equal(np.load(raster), flags), "the accepted raster was not written"
    on_disk = json.loads(meta.read_text(encoding="utf-8"))
    assert on_disk["surface_fingerprint"] == wire.surface_fingerprint(seconds, reason)
    assert on_disk["surface_binding"]["cells_differing"] == 0
    assert written["horizon_s"] == HORIZON, "the caller's own metadata was dropped"


# ------------------------------------------------------------------- F3: the non-finite blind spot


def test_an_infinity_replaced_by_a_nan_is_caught():
    """**Reproduced from the 2026-11-30 review, F3.** `np.isfinite` is False for both `inf` and
    `NaN`, so the reachability masks agreed and the `both` mask excluded the cell: the comparison
    reported ZERO differences for a surface whose unreachable cell had become undefined.
    """
    stored = np.array([[300.0, np.inf]], dtype=np.float32)
    recomputed = np.array([[300.0, np.nan]], dtype=np.float64)
    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        wire.check_seconds_describe_the_surface(stored, recomputed, label="s.npy")


def test_a_nan_in_both_is_not_a_difference():
    """NaN is equal to nothing, itself included, so the explicit comparison has to allow this or
    every NaN cell would read as a disagreement."""
    stored = np.array([[300.0, np.nan]], dtype=np.float32)
    got = wire.check_seconds_describe_the_surface(
        stored, stored.astype(np.float64), label="s.npy")
    assert got["cells_differing"] == 0


def test_a_sign_flip_on_an_infinity_is_caught():
    """Both are non-finite, so the old mask comparison could not see this either."""
    stored = np.array([[np.inf]], dtype=np.float32)
    recomputed = np.array([[-np.inf]], dtype=np.float64)
    with pytest.raises(SystemExit, match="journey times recomputed here disagree"):
        wire.check_seconds_describe_the_surface(stored, recomputed, label="s.npy")


# ------------------------------------------- F6: what the destination gate's own tests never cover


def test_the_destination_gate_refuses_a_shape_mismatch_rather_than_broadcasting():
    """Delegating moved this from an `IndexError` to an explicit refusal. Pinned so the message
    stays a message rather than reverting to a traceback."""
    import numpy as np

    import persist_selected_destination as persist

    stored = np.array([[300.0, 600.0], [900.0, np.inf]], dtype=np.float32)
    ordinals = np.array([[0, 1], [1, wire.DEST_NONE]], dtype=wire.DEST_DTYPE)
    with pytest.raises(SystemExit, match="shape"):
        persist.check_plane_describes_the_surface(
            ordinals, stored, np.zeros((2, 2), dtype=np.int8),
            np.array([300.0, 600.0]), HORIZON, label="s.npy")


def test_the_destination_gate_reports_the_mask_failure_first_when_both_fail():
    """Two refusals at once resolve to the mask one, which is the more specific diagnosis: a
    plane naming a cell the surface gives no journey is wrong about the layer, not about floats."""
    import numpy as np

    import persist_selected_destination as persist

    stored = np.array([[300.0, 600.0], [900.0, np.inf]], dtype=np.float32)
    ordinals = np.array([[0, 1], [1, 0]], dtype=wire.DEST_DTYPE)   # names the unreachable cell
    altered = stored.astype(np.float64)
    altered[0, 0] += 60.0                                          # and the times disagree
    with pytest.raises(SystemExit, match="names 1 cells the surface gives no journey"):
        persist.check_plane_describes_the_surface(
            ordinals, stored, np.zeros((2, 2), dtype=np.int8), altered, HORIZON,
            label="s.npy")
