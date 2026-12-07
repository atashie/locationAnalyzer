"""The race the destination writer had, reproduced deterministically rather than argued about.

The 2026-11-30 note recorded the defect by inspection and wrote **"no race reproduced"** beside
it, which is honest and also what let it sit unrepaired for a week. A defect recorded without a
reproduction is a claim; a defect with one is a measurement. The surface is swapped at the exact
moment the old shape left open, so no concurrency and no timing is involved: the file simply
differs between the writer's first read and its second.

What each shape does, given the same swap:

* **The shape this writer had.** The gate compares read one, the surface is replaced, and the
  digest is taken of read two. The record then binds the plane to a surface nothing compared --
  and the plane on disk describes the other one. Nothing in the build complains, because every
  individual step did what it says.
* **The shape it has now.** The surface is read once, the gate returns the digest of the arrays it
  compared, and the swap arrives after the digest is already in hand.

The old shape is a RECONSTRUCTION, not the deleted code: it calls the repaired gate and throws
its digest away, then takes its own. That is precisely what the old writer did -- the gate's
verdict and the record's fingerprint were statements about two different reads -- so the
reconstruction is faithful on the point at issue, and it cannot drift from the production gate
because it calls it.
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

import numpy as np

V2 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2))
sys.path.insert(0, str(V2 / "scripts"))

import persist_selected_destination as persist                   # noqa: E402
from locfinder import wire                                       # noqa: E402

HORIZON = 7200.0

#: Three cells with a journey and one unreachable, the same construction the gate's own tests use.
FIRST = np.array([[300.0, 600.0], [900.0, np.inf]], dtype=np.float32)
#: The replacement. Sixty seconds on every journey: every published minute moves, and the journey
#: mask does not -- pass 50 finding A2's construction, so the swap is one the masks cannot see.
SECOND = np.array([[360.0, 660.0], [960.0, np.inf]], dtype=np.float32)
REASON = np.zeros((2, 2), dtype=np.int8)
ORDINALS = np.array([[0, 1], [1, wire.DEST_NONE]], dtype=wire.DEST_DTYPE)


def _swap(seconds_path: pathlib.Path) -> int:
    """Replace the surface on disk, and prove the bytes changed. Returns the number of swaps."""
    before = seconds_path.read_bytes()
    np.save(seconds_path, SECOND)
    after = seconds_path.read_bytes()
    if before == after:
        raise SystemExit(
            "the swap left the file identical, so this control proves nothing. Both surfaces "
            "must differ on disk or there is no second surface to mistake the first for")
    return 1


def the_shape_this_writer_had(seconds_path: pathlib.Path, reason_path: pathlib.Path,
                              recomputed) -> tuple[str, int]:
    """Gate on read one, digest on read two, with the file replaced in between."""
    persist.check_plane_describes_the_surface(
        ORDINALS, np.load(seconds_path), np.load(reason_path), recomputed, HORIZON,
        label=seconds_path.name)
    swaps = _swap(seconds_path)
    # The second read. This is the line the repair deletes.
    digest = wire.surface_fingerprint(np.load(seconds_path), np.load(reason_path))
    return digest, swaps


def the_shape_it_has_now(seconds_path: pathlib.Path, reason_path: pathlib.Path,
                         recomputed) -> tuple[str, int]:
    """One read, and the digest comes back from the function that compared it."""
    stored = np.load(seconds_path)
    reason = np.load(reason_path)
    digest, _binding = persist.check_plane_describes_the_surface(
        ORDINALS, stored, reason, recomputed, HORIZON, label=seconds_path.name)
    swaps = _swap(seconds_path)
    return digest, swaps


def run() -> dict:
    """Both shapes, same swap, in a temporary directory. Returns what each one stamped."""
    checked = wire.surface_fingerprint(FIRST, REASON)
    replacement = wire.surface_fingerprint(SECOND, REASON)
    if checked == replacement:
        raise SystemExit(
            "the two surfaces digest to the same value, so no shape could tell them apart and "
            "this control cannot distinguish the defect from the repair")

    recomputed = FIRST.astype(np.float64)
    rows = {}
    with tempfile.TemporaryDirectory(prefix="destination-fingerprint-") as tmp:
        tmp = pathlib.Path(tmp)
        seconds_path = tmp / "s.npy"
        reason_path = tmp / "s_reason.npy"
        np.save(reason_path, REASON)
        for name, shape in (("the_shape_this_writer_had", the_shape_this_writer_had),
                            ("the_shape_it_has_now", the_shape_it_has_now)):
            np.save(seconds_path, FIRST)          # the surface the gate will be given
            digest, swaps = shape(seconds_path, reason_path, recomputed)
            rows[name] = {
                "stamped": digest,
                "stamped_the_surface_it_checked": digest == checked,
                "stamped_the_surface_that_replaced_it": digest == replacement,
                "swap_applied": swaps,
            }

    return {
        "what_this_measures": (
            "whether the digest in a destination build record describes the surface the gate "
            "compared, when the surface on disk changes between the writer's two reads"),
        "the_two_surfaces_have_different_digests": checked != replacement,
        "digest_of_the_surface_the_gate_was_given": checked,
        "digest_of_the_surface_that_replaced_it": replacement,
        "the_swap_is_invisible_to_the_journey_mask": bool(
            np.array_equal(np.isfinite(FIRST) & (FIRST <= HORIZON),
                           np.isfinite(SECOND) & (SECOND <= HORIZON))),
        **rows,
    }


def main() -> int:
    got = run()
    print(json.dumps(got, indent=2))
    old = got["the_shape_this_writer_had"]
    new = got["the_shape_it_has_now"]
    print(f"\nthe shape this writer had: stamped the surface it checked = "
          f"{old['stamped_the_surface_it_checked']}, stamped the replacement = "
          f"{old['stamped_the_surface_that_replaced_it']}")
    print(f"the shape it has now:      stamped the surface it checked = "
          f"{new['stamped_the_surface_it_checked']}, stamped the replacement = "
          f"{new['stamped_the_surface_that_replaced_it']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
