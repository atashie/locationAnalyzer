"""The published wire format — S3.5's encoding, and the decode algebra that goes with it.

**Why this module exists.** `docs/plans/layer-contract.md` is explicit: the integers in
`status.Reason` are in-memory array codes, **not** a wire format, and "must never be written into a
raster". S3.5 assigns the wire codes, and does it in a versioned format because minute values
251–254 are real answers in artifacts already on disk and may not be reinterpreted as sentinels.

**What a browser needs, and what one uint8 plane cannot give it.** `status.evaluate` decides a
cell from four things: the reason, the seconds, a lower bound on the seconds, and the layer's
horizon. The format on disk today carries one of them — minutes, with a single `NODATA` for every
missing value — so the browser cannot distinguish

* a cell with **no road within 200 m**, whose answer is genuinely unknown, from
* a cell **past the built horizon**, which is a *known* failure at any threshold below it, from
* a cell **off network but provably too far**, whose lower bound already settles the question.

Measured on the published Triangle walk layer, 330,502 cells: 57,541 `OFF_NETWORK` and 16,209
`BEYOND_HORIZON`. At a ten-minute threshold **18,648 of them are known failures** — every
`BEYOND_HORIZON` cell plus 2,439 `OFF_NETWORK` cells whose bound exceeds ten minutes — and the
current format cannot say so.

## The format: `published-v2`

Two uint8 planes of identical shape per layer.

| plane | meaning |
|---|---|
| `value` | where `status` is `OK`, the travel time in whole minutes, **rounded up**. Where `status` is `OFF_NETWORK`, `BEYOND_HORIZON` or `NO_PATH`, a **lower bound** on the travel time in whole minutes, rounded up. Otherwise meaningless, and written as `VALUE_NONE` |
| `status` | one wire code, below |

The wire codes are assigned here and are **not** `Reason`'s values, even where they happen to
coincide. `LAYER_UNKNOWN` deliberately merges the three layer-wide reasons, which differ in cause
but not in anything a decoder may do about them; the cause is named in the manifest, where it can
be read by a person. `OUTSIDE` is new at this layer: it is a pixel the exported grid covers and the
source raster did not, which the old format could only express as `NODATA` — the same code it used
for a cell that is merely off-network. `UNKNOWN_CAUSE` is how a **v1 artifact** is lifted into this
format without inventing provenance it never carried: its one `NODATA` becomes a cell that is
missing for an unrecorded reason, which can never be a known failure. That is precisely what v1
could assert, so lifting an old layer changes no verdict.

**Rounding up is what makes the bound exact rather than approximate.** For an integer-minute
threshold `T`, `ceil(x/60) > T` is equivalent to `x > 60T`, which is `evaluate`'s own comparison.
So a decoder working in whole minutes reaches `evaluate`'s verdict exactly, not nearly. The same
identity for the `OK` plane is why `encode_minutes` rounds up.

**Capping is sound in one direction only.** A bound above `VALUE_MAX` is written as `VALUE_MAX`,
which *weakens* it and can only turn a known failure into an unknown — it can never manufacture an
exclusion. An `OK` minute above `VALUE_MAX` would do the opposite, so `encode_planes` refuses one
instead of capping. The built horizon is 120 minutes, so no `OK` cell can reach the cap today, and
this is a guard rather than a live path.
"""
from __future__ import annotations

import hashlib
import math
import re

import numpy as np

from .status import LAYER_REASONS, Outcome, Reason, Verdict

#: Bumped whenever a code's meaning changes. The browser refuses a manifest it does not know.
#:
#: v3 adds an **optional third plane**, the route flag. Optional is load-bearing: a layer without
#: one does not disclose, which is a different statement from "no route is restricted", and the
#: decoder must not be able to confuse them. Existing v2 bundles stay readable and simply disclose
#: nothing, so this is an additive version rather than a reinterpretation of anything.
#:
#: v4 adds an **optional fourth plane**, the selected destination -- *which grocery* the published
#: time was measured to. It is `uint16` rather than `uint8`, so unlike every other plane it has a
#: declared byte order; see `DEST_BYTE_ORDER`. Each version is additive and refuses nothing that
#: came before.
ENCODING = "published-v4"

#: Encodings this decoder reads. Each later version adds an optional plane and reinterprets no
#: code, so an older bundle stays readable and simply carries fewer facts.
READABLE_ENCODINGS = ("published-v2", "published-v3", "published-v4")

# --------------------------------------------------------------------------- the route flag
#: The cost-optimal route behind this cell's published answer uses no access-restricted way.
ROUTE_CLEAR = 0
#: It uses at least one. Step 8's disclosure: the owner's 2026-11-10 decision to keep the
#: restricted-walk penalty at 120 s was conditional on this gap being disclosed, not priced away.
ROUTE_RESTRICTED = 1

#: **Why this is a plane and not a bit in the status byte.** The original answer here was that the
#: layer contract forbids reinterpreting a wire code, and **Codex pass 48 withdrew it**: that rule
#: binds v2, and v3 was a new encoding either way, so v3 could have declared `status = byte & 7`
#: and `restricted = byte & 8` exactly as explicitly as it declared a third plane. Measurement went
#: against the plane too -- the bit costs 21,096 deflated bytes against the plane's 25,651, so the
#: bundle would have been 4,555 bytes smaller (`docs/experiments/s3-8-flag-format-cost.json`).
#:
#: What actually decides it is **optionality**, which a bit cannot express. An absent plane says
#: THIS LAYER DOES NOT DISCLOSE. A clear bit, inside a byte that must be present, says NO ROUTE IS
#: RESTRICTED. Those are different statements and no consumer may confuse them. Orthogonality is
#: the secondary reason -- the status answers *why there is no time* and the flag answers *what the
#: route used* -- and a byte meaning "a code, or a code plus eight" cannot be validated against a
#: code table. That costs 2.00% of the compressed bundle.
ROUTE_FLAG_CODES = {ROUTE_CLEAR: "ROUTE_CLEAR", ROUTE_RESTRICTED: "ROUTE_RESTRICTED"}

# --------------------------------------------------------------------------- the wire codes
OK = 0
OFF_NETWORK = 1
BEYOND_HORIZON = 2
NO_PATH = 3
LAYER_UNKNOWN = 4
OUTSIDE = 5
#: Missing, with **no recorded cause**. This is what a v1 artifact's single `NODATA` becomes when
#: it is lifted into this format: the bytes on disk record that there was no time and nothing
#: about why, and `OFF_NETWORK` or `BEYOND_HORIZON` would be an invention. It can never be a known
#: failure, which is exactly what v1 could assert and no more — so the lift changes no verdict.
UNKNOWN_CAUSE = 6

#: Every code a `status` plane may hold. A decoder must reject anything else rather than guess.
STATUS_CODES = {
    OK: "OK",
    OFF_NETWORK: "OFF_NETWORK",
    BEYOND_HORIZON: "BEYOND_HORIZON",
    NO_PATH: "NO_PATH",
    LAYER_UNKNOWN: "LAYER_UNKNOWN",
    OUTSIDE: "OUTSIDE",
    UNKNOWN_CAUSE: "UNKNOWN_CAUSE",
}

#: Codes a decoder must treat as "nothing is known here". None of them can carry a bound.
UNKNOWN_CODES = (LAYER_UNKNOWN, OUTSIDE, UNKNOWN_CAUSE)

#: The largest representable minute. 255 is reserved for "this plane says nothing here".
VALUE_MAX = 254
VALUE_NONE = 255

_FROM_REASON = {
    int(Reason.OK): OK,
    int(Reason.OFF_NETWORK): OFF_NETWORK,
    int(Reason.BEYOND_HORIZON): BEYOND_HORIZON,
    int(Reason.NO_PATH): NO_PATH,
}


def _ceil_minutes(seconds: np.ndarray) -> np.ndarray:
    """`ceil(s/60)` as float, with non-finite left as-is for the caller to place."""
    with np.errstate(invalid="ignore"):
        return np.ceil(np.asarray(seconds, dtype=np.float64) / 60.0)


def encode_planes(surface) -> tuple[np.ndarray, np.ndarray]:
    """`(value, status)` uint8 planes for one `status.Surface`.

    Raises rather than capping an `OK` minute above `VALUE_MAX`: capping one downward would turn a
    cell that fails a high threshold into one that passes it, which is the single direction of
    error this format must not have.
    """
    reason = np.asarray(surface.reason)
    status = np.full(reason.shape, OUTSIDE, dtype=np.uint8)
    for r, code in _FROM_REASON.items():
        status[reason == r] = code
    for r in LAYER_REASONS:
        status[reason == int(r)] = LAYER_UNKNOWN

    value = np.full(reason.shape, VALUE_NONE, dtype=np.uint8)

    ok = status == OK
    if ok.any():
        minutes = _ceil_minutes(surface.seconds)[ok]
        if not np.all(np.isfinite(minutes)):
            raise ValueError("an OK cell has a non-finite travel time")
        if minutes.max() > VALUE_MAX:
            raise ValueError(
                f"an OK cell needs {minutes.max():.0f} minutes, above the format's {VALUE_MAX}. "
                "Capping it downward would turn a failing cell into a passing one, so the format "
                "refuses rather than silently narrowing the domain it can publish.")
        value[ok] = minutes.astype(np.uint8)

    bounded = np.isin(status, [OFF_NETWORK, BEYOND_HORIZON, NO_PATH])
    if bounded.any():
        lower = _ceil_minutes(surface.min_possible_s)[bounded]
        # A weaker bound is always safe, so an infinite or oversized one saturates.
        lower = np.where(np.isfinite(lower), lower, float(VALUE_MAX))
        value[bounded] = np.minimum(lower, float(VALUE_MAX)).astype(np.uint8)
    return value, status


def surface_fingerprint(seconds, reason) -> str:
    """A digest of the arrays a derived plane was computed against.

    Pass 48 F3: shape, aggregate count and `flag set implies status OK` cannot establish that a
    CLEAR flag is true, and they cannot in principle -- a clear flag is not an assertion, which is
    the property that makes the plane safe to make optional and the same property that makes it
    unverifiable from its own contents. Codex flipped one flag down and one up on the shipped
    plane and every check accepted it.

    What is checkable is **provenance**: this records which surface a flag describes, so a flag
    computed against a different one can be refused. It is a binding, not a proof -- it says
    nothing about whether the route the flag names is walkable.
    """
    h = hashlib.sha256()
    for arr in (np.ascontiguousarray(seconds, dtype=np.float64),
                np.ascontiguousarray(reason, dtype=np.int8)):
        h.update(str(arr.shape).encode("ascii"))
        h.update(arr.tobytes())
    return h.hexdigest()[:32]


def check_seconds_describe_the_surface(stored, recomputed, *, label: str) -> dict:
    """Compare a recomputation against a stored surface, exactly, and report.

    This is the comparison that **earns** `surface_fingerprint`. A fingerprint is a binding, and a
    binding taken of whatever happened to sit on disk binds nothing: it matches by construction,
    so the consumer's provenance check can only ever pass.

    **Pass 50 finding A2** is why the journey-presence mask is not enough. 256,276 cells of the
    grocery walk surface can have 60 seconds added while staying finite and inside the horizon --
    every published minute moves and no mask notices. So the values are compared.

    The surface is stored `float32` and a recomputation arrives `float64`. Comparing them directly
    disagrees at 251,506 cells by at most one `float32` ULP, 0.00049 s at 7,200 s: storage
    precision, not disagreement. So the recomputation is cast the way the surface was written and
    compared **exactly**, which leaves no tolerance to argue about -- a surface written from this
    computation is bit-identical to it, and one differing bit is a real difference.

    `SystemExit` rather than a custom error because every caller is a build step and that is the
    contract the destination gate established; raising something new would leave two conventions
    for the same refusal.
    """
    stored = np.asarray(stored)
    recomputed = np.asarray(recomputed)
    if stored.shape != recomputed.shape:
        raise SystemExit(
            f"the recomputation has shape {recomputed.shape} and {label} has shape "
            f"{stored.shape}, so they cannot be compared cell by cell. Reshape the recomputation "
            "to the surface's own shape rather than letting numpy broadcast part of it")
    as_stored = recomputed.astype(stored.dtype)
    finite_differs = int((np.isfinite(stored) != np.isfinite(as_stored)).sum())
    both = np.isfinite(stored) & np.isfinite(as_stored)
    # Compared over EVERY cell, not only the ones finite in both, and with NaN handled
    # explicitly because NaN equals nothing including itself.
    #
    # **2026-11-30 review, F3.** Restricting the comparison to `both` left a blind spot the
    # reachability mask could not cover either: `np.isfinite` is False for `inf` AND for `NaN`,
    # so a stored `+inf` against a recomputed `NaN` agreed on the mask and was excluded from the
    # values -- zero differences reported for a surface whose unreachable cell had become
    # undefined. A sign flip on an infinity was invisible the same way.
    agree = (stored == as_stored) | (np.isnan(stored) & np.isnan(as_stored))
    differing = int((~agree).sum())
    if differing or finite_differs:
        # Over cells finite in BOTH, because a difference against an infinity has no magnitude
        # worth printing. `differing` above still counts those cells.
        worst = (float(np.abs(stored[both].astype(np.float64)
                              - as_stored[both].astype(np.float64)).max())
                 if both.any() else float("nan"))
        raise SystemExit(
            f"the journey times recomputed here disagree with {label} at {differing:,} cells "
            f"(worst {worst:g} s) and their reachability differs at {finite_differs:,}. A "
            "fingerprint would then bind this plane to a surface it does not describe -- pass 50 "
            "finding A2. Rebuild the surface and this plane from the same graph")
    return {
        "cells_compared": int(both.sum()),
        "cells_differing": differing,
        "reachability_differing": finite_differs,
        "compared_as": str(stored.dtype),
        "why_this_is_here": (
            "the fingerprint binds a derived plane to a surface, and the binding has to be "
            "earned: these are the recomputed per-cell seconds against the stored ones, compared "
            "EXACTLY after the cast the surface was written through -- pass 50 finding A2"),
    }


def earned_surface_fingerprint(seconds, reason, recomputed, *, label: str) -> tuple[str, dict]:
    """The digest, and the comparison that earned it. Returns `(fingerprint, report)`.

    **This makes forgetting the comparison harder. It does not make an unearned digest
    impossible, and the first version of this docstring claimed it did.** The 2026-11-30 review
    took that claim apart, and the correction belongs here rather than in a note nobody reads:

    * `surface_fingerprint` is still public and importable, because the EXPORTER has to recompute
      a stored digest to compare against and has no recomputation of its own to offer.
    * The destination writer still calls the bare function, after its own separate gate.
    * **Passing `seconds` itself as `recomputed` satisfies this function trivially.** Nothing here
      can tell an independent recomputation from the stored array handed back.
    * `reason` is hashed and never compared against anything.

    What it does buy: the comparison is on the path of least resistance, so a writer that wants a
    digest gets the check for free instead of having to remember a separate call. That is worth
    having -- the flag writer had a check available and did not call it, and stayed that way for
    seven days after the 2026-11-23 review found it -- but it is a smaller claim than the one
    originally written here.
    """
    report = check_seconds_describe_the_surface(seconds, recomputed, label=label)
    return surface_fingerprint(seconds, reason), report


# ------------------------------------------------------------------- the selected destination
#: No published destination, because there is no published journey. The plane's sentinel.
DEST_NONE = 65535
#: The largest ordinal a destination may take. One more than this is the sentinel.
DEST_MAX = 65534
#: `uint16`, because the ordinal space is set by how many destinations the product NAMES. The
#: Triangle grocery layer routes to 510 candidate nodes, so a `uint8` plane cannot hold the
#: ordinals and a palette whose width depends on the data is a format that breaks silently when
#: the data changes. `scripts/price_destination_encodings.py` prices the alternatives so the
#: choice carries its cost rather than an assumption -- pass 48's twenty-fifth instance was
#: exactly this, a format defended with a measurement of the option that was chosen.
DEST_DTYPE = np.uint16

#: **The only plane with a byte order.** Every other plane is `uint8`, where the question does not
#: arise. This one is written little-endian and the manifest says so, because a `uint16` plane read
#: with the wrong order yields ordinals that are *valid* -- they index real destinations -- and
#: wrong, which is the failure mode that produces a confident incorrect answer rather than an
#: error. A decoder that cannot confirm the order must refuse the plane.
DEST_BYTE_ORDER = "little"


def encode_selected_destination(ordinals, status: np.ndarray) -> np.ndarray:
    """The destination plane, with **both** directions of its invariant enforced.

    A destination may only be named where the status is OK -- the route flag's rule, for the same
    reason: only a published journey has a destination.

    **And where the status is OK a destination must be named.** This is the direction the flag
    plane cannot have, and it is worth being explicit about why. Pass 48 F3 established that a
    *clear* route flag asserts nothing, so a flag plane cannot be validated from its own contents;
    Codex flipped one flag down and one up on the shipped plane and every check accepted it.
    `DEST_NONE` beside a published time is a different kind of value: it is a **contradiction**,
    because a published time is a time *to somewhere*. So this plane is checkable in both
    directions, and the hole F3 found does not exist for it.
    """
    out = np.asarray(ordinals)
    status = np.asarray(status)
    if out.shape != status.shape:
        raise ValueError(
            f"the destination plane is {out.shape} and the status plane is {status.shape}; a plane "
            "that does not describe this layer cell for cell cannot be published beside it")
    if not np.issubdtype(out.dtype, np.integer):
        raise ValueError(f"destination ordinals must be integers, not {out.dtype}")
    if out.min(initial=0) < 0 or out.max(initial=0) > DEST_NONE:
        raise ValueError(
            f"destination ordinals run {int(out.min())}..{int(out.max())}, outside 0..{DEST_NONE}")
    out = out.astype(DEST_DTYPE)

    named = out != DEST_NONE
    ok = status == OK
    orphan = named & ~ok
    if orphan.any():
        raise ValueError(
            f"{int(orphan.sum())} cells name a destination where the status is not OK, so there is "
            "no published journey for it to be the destination OF. A destination is a property of "
            "an answer; without the answer it asserts a journey the layer does not publish")
    missing = ok & ~named
    if missing.any():
        raise ValueError(
            f"{int(missing.sum())} cells publish a time and name no destination. Unlike a clear "
            "route flag, this is a contradiction rather than a silence: a published time is a time "
            "TO SOMEWHERE, so DEST_NONE beside status OK means the plane and the surface disagree "
            "about whether there is a journey")
    return out


def destination_plane_bytes(plane: np.ndarray) -> bytes:
    """The plane as it goes on the wire: little-endian `uint16`, C order.

    Written through an explicit dtype rather than `tobytes()` on whatever the caller had, because
    this machine's native order is little-endian and a `tobytes()` that happens to be right here
    would be wrong on the first big-endian builder.
    """
    return np.ascontiguousarray(plane, dtype=np.dtype("<u2")).tobytes()


def decode_destination_plane(data: bytes, shape) -> np.ndarray:
    """Read a wire destination plane back, little-endian regardless of the host."""
    out = np.frombuffer(data, dtype=np.dtype("<u2"))
    if out.size != int(np.prod(shape)):
        raise ValueError(
            f"the destination plane holds {out.size} ordinals and the layer has "
            f"{int(np.prod(shape))} cells; refusing to reshape a plane that does not fit")
    return out.reshape(shape)


def named_destination(dest_plane, outcomes) -> np.ndarray:
    """Where an **included** cell names a destination, the ordinal; `DEST_NONE` elsewhere.

    The counterpart of `disclosed_restricted`, and deliberately the same shape: the destination is
    read strictly where the outcome already passes, so it cannot participate in deciding the
    outcome. `outcome_planes` does not take this plane either.
    """
    if dest_plane is None:
        raise ValueError(
            "this layer carries no destination plane, so it names nothing; a caller must treat "
            "that as 'does not say' rather than as 'no destination'")
    plane = np.asarray(dest_plane)
    out = np.asarray(outcomes)
    if plane.shape != out.shape:
        raise ValueError(f"destination plane {plane.shape} against outcomes {out.shape}")
    return np.where(out == np.int8(Outcome.PASS), plane, DEST_NONE).astype(DEST_DTYPE)


def encode_route_flag(flagged, status: np.ndarray) -> np.ndarray:
    """A uint8 0/1 plane from a boolean route flag, checked against the status plane.

    **A flag may only be set where the status is `OK`.** Only then is there a published journey,
    and only a published journey has a route to describe. A set flag anywhere else would assert
    something about a route the format says does not exist, so this refuses rather than publishing
    it.

    **A zero means two different things and the status plane distinguishes them.** Where the status
    is `OK`, a zero asserts the route uses no restricted way. Where it is not, the cell discloses
    nothing — and a reader must not take the zero as a clean route. That is why the plane is
    optional at the manifest level: a layer that omits it discloses nothing *anywhere*, which is
    again different from a plane of zeros.
    """
    flag = np.asarray(flagged)
    status = np.asarray(status)
    if flag.shape != status.shape:
        raise ValueError(f"flag {flag.shape} and status {status.shape} planes must match")
    out = np.where(flag.astype(bool), ROUTE_RESTRICTED, ROUTE_CLEAR).astype(np.uint8)
    bad = (out == ROUTE_RESTRICTED) & (status != OK)
    if bad.any():
        raise ValueError(
            f"{int(bad.sum())} cells carry a route flag where the status is not OK. A cell with no "
            "published time has no route, so a flag there asserts something the format denies.")
    return out


def disclosed_restricted(flag_plane, outcomes) -> np.ndarray:
    """Which cells both **pass** a criterion and carry a restricted route.

    The flag is a disclosure and **never** an eligibility input: it is not consulted by
    `outcome_planes` or `combine_planes`, and adding it to a layer changes no verdict. This
    function is the only place the two meet, and it reads the flag strictly where the outcome is
    already a pass.
    """
    if flag_plane is None:
        raise ValueError("this layer carries no route-flag plane, so it discloses nothing; that "
                         "is not the same as no route being restricted")
    flag = np.asarray(flag_plane)
    out = np.asarray(outcomes)
    if flag.shape != out.shape:
        raise ValueError(f"flag {flag.shape} and outcome {out.shape} planes must match")
    return (flag == ROUTE_RESTRICTED) & (out == np.int8(Outcome.PASS))


def outcome_planes(value: np.ndarray, status: np.ndarray, *, threshold_min: int,
                   horizon_s: float) -> np.ndarray:
    """`status.Outcome` per cell, from the wire planes alone.

    This is `status.evaluate` rewritten against what a browser actually holds, and
    `tests/test_wire.py` asserts the two agree cell for cell on the published layer at every
    threshold a slider can produce. The JavaScript in `spikes/g3-render/worker.js` implements this
    same function, and `selftest.mjs` checks it against vectors generated here.
    """
    value = np.asarray(value)
    status = np.asarray(status)
    # The route flag is deliberately absent from this function's signature. A disclosure must not
    # be able to change an eligibility answer, and the cheapest way to guarantee that is for the
    # decoder never to see it.
    unknown_codes = np.isin(status, list(UNKNOWN_CODES))
    if not np.isin(status, list(STATUS_CODES)).all():
        raise ValueError("the status plane holds a code this decoder does not define")

    # Pass 43 F7: `int()` truncates, so a 10.5-minute threshold decided a 610-second OK cell
    # as FAIL where `evaluate` passes it, and turned a non-strict bound into an exclusion. The
    # minute planes simply cannot answer a fractional threshold exactly -- `ceil(x/60) > T` is
    # equivalent to `x > 60T` only for integer `T` -- so this refuses one rather than silently
    # manufacturing an exclusion. The slider cannot produce one; a caller outside it could.
    if float(threshold_min) != int(threshold_min):
        raise ValueError(
            f"threshold_min={threshold_min!r} is not a whole number of minutes. This format "
            "stores whole minutes, and its agreement with status.evaluate holds only at integer "
            "thresholds; answering a fractional one would mean inventing a verdict.")
    t = int(threshold_min)
    ok = status == OK
    out = np.full(status.shape, np.int8(Outcome.UNKNOWN), dtype=np.int8)
    out[ok & (value <= t)] = np.int8(Outcome.PASS)
    out[ok & (value > t)] = np.int8(Outcome.FAIL)

    # A known failure needs no route. `value` carries a lower bound for these three codes.
    out[(status == NO_PATH)] = np.int8(Outcome.FAIL)
    out[(status == OFF_NETWORK) & (value > t)] = np.int8(Outcome.FAIL)
    # BEYOND_HORIZON compares against the horizon itself, never the stored bound, so a malformed
    # bound cannot change an eligibility answer — status.py's pass-8 M2 rule, kept here.
    out[(status == BEYOND_HORIZON) & (horizon_s >= 60.0 * t)] = np.int8(Outcome.FAIL)
    out[unknown_codes] = np.int8(Outcome.UNKNOWN)
    return out


def combine_planes(outcomes) -> np.ndarray:
    """`status.Verdict` per cell. **One known failure beats any number of unknowns.**

    The browser's loop used to `break` on the first missing value, which is exactly this rule
    inverted: a cell unknown in one layer and excluded in another came out unknown.
    """
    stack = [np.asarray(o) for o in outcomes]
    if not stack:
        raise ValueError("combine_planes needs at least one outcome plane")
    arr = np.stack(stack)
    any_fail = (arr == int(Outcome.FAIL)).any(axis=0)
    any_unknown = (arr == int(Outcome.UNKNOWN)).any(axis=0)
    out = np.where(any_fail, np.int8(Verdict.EXCLUDED),
                   np.where(any_unknown, np.int8(Verdict.UNKNOWN), np.int8(Verdict.INCLUDED)))
    return out.astype(np.int8)


def opens_on(layer: dict) -> bool:
    """Whether the page starts with this criterion enabled.

    The rule is `card.js::layerOpensOn`, which asks `layer.default_on !== false`, and the `!==`
    is load bearing. An **absent** field opens on, because a bundle written before the field
    existed opened every layer it carried, and so does any other falsy value that is not `false`
    itself. A mirror written as `not layer["default_on"]` would disagree with the page on `null`,
    `0` and `""`, and the bundle this reads is written by Python.
    """
    return layer.get("default_on", True) is not False


#: The minute each mode's slider opens on when the layer publishes no default of its own.
#: `DEFAULT_THRESHOLD_MIN` in `card.js`, and the two are compared under node by
#: `tests/test_browser_conformance.py::test_the_python_opening_threshold_is_the_pages_opening_threshold`.
OPENING_THRESHOLD_MIN_BY_MODE = {"walk": 20, "bike": 15, "drive": 10}


def opening_threshold_min(layer: dict | None) -> int | float:
    """The minute this layer's slider opens on: the layer's own, else the mode's.

    The rule is `card.js::layerOpeningThreshold`, and two of its edges do not survive a careless
    translation:

    * **`0` is honoured.** It is a finite number, so the page opens the slider at zero minutes.
    * **`False` is not.** `typeof false === 'boolean'` in the page, so it falls back to the
      mode's default -- and `isinstance(False, int)` is True in Python, so a mirror that asks
      only "is it a number?" reads it as the minute 0 and disagrees with the slider a household
      is looking at. The same shape as `opens_on`'s `is not False`, in the opposite direction.

    An unknown mode falls back to walking, which is what the page does with a `||` over a lookup
    that came back `undefined`.
    """
    published = (layer or {}).get("default_threshold_min")
    if isinstance(published, bool):
        published = None
    if isinstance(published, (int, float)) and math.isfinite(published):
        return published
    mode = (layer or {}).get("mode")
    return OPENING_THRESHOLD_MIN_BY_MODE.get(mode, OPENING_THRESHOLD_MIN_BY_MODE["walk"])


def opening_slider_min(layer: dict | None, *, lo: float, hi: float,
                       step: float) -> int | float:
    """The minute the page's slider actually HOLDS, which is not always what the function returns.

    `card.js::layerOpeningThreshold` answers first, and then `app.js` assigns that answer to an
    `<input type="range">` with its own `min`, `max` and `step`. An HTML range input **sanitises**
    the value it is given, and `getState()` computes from `parseInt(slider.value)` -- so the
    sanitised number is the one a household sees and the one every verdict on screen is computed
    from. Measured in Chrome at `min=1 max=60 step=1`, five of eight published values diverge from
    the raw function: 0 and -5 arrive as 1, 12.5 as 13, 61 and 90 as 60.

    Review finding C3. `opening_threshold_min` is still the mirror of the function and is still
    compared against it under node; this is the mirror of the control, and a measurement of what
    the page shows has to use this one. Pass `lo`, `hi` and `step` from the page rather than
    defaulting them: a default here would be the fourth copy of a page constant in this module's
    history, and the first three all drifted.

    The sanitisation rule is HTML's: snap to the nearest step from `lo`, tie going up, then clamp
    into range -- which is what Chrome was observed to do with 12.5 at step 1.

    **What this is established for, and only for: `lo=1 hi=60 step=1`.** Both bounds sit on the
    step lattice there, so snapping and clamping COMMUTE and a control swapping their order
    cannot fail. With an off-lattice maximum they would differ, and nothing here has measured
    what a browser does then. If the page's slider ever gets such bounds, measure before
    trusting this function; `slider_bounds` raising on unfamiliar markup is the warning.
    """
    value = opening_threshold_min(layer)
    # SNAP first, then clamp -- the order HTML uses, and the order that reproduces all eight
    # measurements. An early `if value <= lo: return lo` and its upper twin were here and were
    # DEAD: the clamp below already covered both, so a control could not make either fail.
    # Removed rather than left as lines no mutation can reach.
    if step > 0:
        value = lo + math.floor((value - lo) / step + 0.5) * step
    value = min(max(value, lo), hi)
    return int(value) if float(value).is_integer() else value


#: Where the page's slider bounds are written, so they are READ and not restated. A regex over
#: `app.js` is a weak instrument and says so: if the markup moves, `slider_bounds` raises rather
#: than returning a default that would quietly be wrong.
SLIDER_PATTERN = (r'<input type="range" id="th-\$\{i\}"'
                  r'\s+min="([\d.]+)"\s+max="([\d.]+)"\s+step="([\d.]+)"')


def slider_bounds(app_js: str) -> dict[str, float]:
    """`min`, `max` and `step` of the per-criterion threshold slider, read from `app.js`.

    Raises when it cannot find exactly one. A caller that needs these numbers to be the page's
    must not be handed a guess.
    """
    found = re.findall(SLIDER_PATTERN, app_js)
    if len(found) != 1:
        raise ValueError(
            f"found {len(found)} threshold-slider declarations in app.js, expected exactly one. "
            "The markup has moved; read the new bounds rather than assuming the old ones, "
            "because the page sanitises every published default through them")
    lo, hi, step = (float(v) for v in found[0])
    return {"lo": lo, "hi": hi, "step": step}


def opening_layer(manifest: dict) -> dict:
    """The one layer a household meets before touching anything.

    A measurement that claims to describe what the page shows has to follow the page, and
    `default_on` is the page's own answer. Naming the stem in a constant instead is how
    `measure_drawn_pixel.py` came to measure `own_triangle_grocery_walk` after the default moved
    to `own_triangle_supermarket_walk`: nothing failed, and the artifact went on describing a
    layer no household sees unless they tick it.

    Raises rather than picking when the bundle does not open on exactly one layer. Neither case
    has a sensible single answer: with several open the page shows their **intersection**, which
    is no single layer's planes, and with none open it shows the empty intersection, which is
    every cell the bundle covers.
    """
    layers = manifest.get("layers", [])
    open_layers = [layer for layer in layers if opens_on(layer)]
    if len(open_layers) != 1:
        named = ", ".join(str(layer.get("id", "?")) for layer in open_layers) or "nothing"
        raise ValueError(
            f"the bundle opens on {len(open_layers)} layers ({named}) out of {len(layers)}; "
            "a measurement of what the page shows needs exactly one"
            if len(open_layers) > 1 else
            f"the bundle opens on no layer out of {len(layers)}; the page would open on the "
            "empty intersection, which shades every cell it covers"
        )
    return open_layers[0]
