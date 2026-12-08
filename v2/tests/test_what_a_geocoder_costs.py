"""Turning a geocoder's measured error into a rate of wrong answers.

`docs/experiments/geocoding.md` recorded, on 2026-11-03, how far each provider's answer fell from
the truth for 40 Triangle addresses: Census median 81 m, Nominatim median 0 m against an OSM truth
that favours it. Today's accuracy curve says what an error of a given size costs. Putting the two
together answers step 7's actual question -- **how often does a household get the wrong yes or no**
-- and that is a sampling job over the real planes rather than an arithmetic.

These tests pin the sampler on constructions where the answer is known by hand, including the two
controls that make it an instrument rather than a number generator: zero error must cost nothing,
and an error large enough to land anywhere must approach the rate two unrelated cells disagree at.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

V2 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2 / "scripts"))

import measure_what_a_geocoder_costs as geo                     # noqa: E402

#: A plane split down the middle: the left half is inside a 20-minute limit and the right half is
#: not, so a big enough error in a random direction flips the answer about half the time at the
#: boundary and never in the interior.
WIDE = 40
VALUE = np.concatenate([np.full((WIDE, WIDE // 2), 10, dtype=np.uint8),
                        np.full((WIDE, WIDE // 2), 40, dtype=np.uint8)], axis=1)
STATUS = np.zeros((WIDE, WIDE), dtype=np.uint8)
#: One degree of latitude and longitude, so a cell is about 2.78 km and the arithmetic is easy to
#: follow in a failure message.
BOUNDS = (-79.0, 35.0, -78.0, 36.0)


def test_no_error_costs_nothing():
    """The first control. A geocoder that is never wrong cannot give a wrong answer, so a sampler
    that reports any disagreement at zero displacement is measuring its own arithmetic."""
    got = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([0.0]), threshold_min=20,
                     weights=None, samples=20_000, seed=11)
    assert got["wrong_answers"] == 0, got
    assert got["became_no_answer"] == 0, got
    assert got["samples"] == 20_000


def test_an_error_that_lands_anywhere_approaches_the_base_rate():
    """The second control, and the one that catches a sampler that always stays put.

    An error of 50 km on a 111 km plane puts the displaced point somewhere unrelated, so among the
    points that are STILL ON THE GRID the verdict is close to independent of the true one: half the
    plane is inside the limit, so the rate approaches a half. A sampler reporting a few per cent
    would be one that quietly clamps the displacement.

    **The first version of this control used 300 km and asserted the wrong thing.** At 300 km on a
    111 km plane every point lands off the grid, so there is nothing left to be wrong about and the
    rate is 0 with `off_the_grid_rate` at 1.0 -- which is the correct answer to a question I did
    not mean to ask. Running it is what settled that, and it is why the sampler now reports the
    rate among the points that stay on the grid: a big error must not look SAFER because more of
    it leaves the map.
    """
    got = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([50_000.0]), threshold_min=20,
                     weights=None, samples=20_000, seed=12)
    assert got["off_the_grid_rate"] > 0.2, got
    assert 0.35 < got["wrong_answer_rate_among_those_still_on_the_grid"] < 0.65, got


def test_the_interior_is_safe_and_the_boundary_is_not():
    """A one-cell error flips only at the seam. 40 columns, one seam, so about 2 of 40 columns are
    at risk and the rate is far below the base rate but not zero."""
    got = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([2_800.0]), threshold_min=20,
                     weights=None, samples=40_000, seed=13)
    assert 0.005 < got["wrong_answer_rate"] < 0.09, got


def test_a_cell_with_no_answer_is_counted_apart_from_a_wrong_one():
    """Being told "we cannot say" is not being told the wrong thing, and the two must not be
    added together."""
    status = STATUS.copy()
    status[:, WIDE // 2:] = 1                       # the right half publishes nothing
    value = VALUE.copy()
    value[:, WIDE // 2:] = 255
    got = geo.sample(value, status, BOUNDS, errors_m=np.array([2_800.0]), threshold_min=20,
                     weights=None, samples=40_000, seed=14)
    assert got["became_no_answer"] > 0, got
    assert got["wrong_answers"] == 0, (
        "nothing on this plane can be wrong: everything with an answer is inside the limit")


def test_the_weights_move_the_answer():
    """Structure weights are the difference between a measurement of the map and one about
    households, so a sampler that ignores them is answering a different question."""
    weights = np.zeros(VALUE.shape, dtype=np.float64)
    weights[:, WIDE // 2 - 1] = 1.0                 # everybody lives on the seam
    seam = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([2_800.0]), threshold_min=20,
                      weights=weights, samples=20_000, seed=15)
    flat = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([2_800.0]), threshold_min=20,
                      weights=None, samples=20_000, seed=15)
    assert seam["wrong_answer_rate"] > 5 * flat["wrong_answer_rate"], (seam, flat)


def test_the_error_distribution_is_read_from_the_bench_record():
    """Only matched rows carry an error, and a provider that did not match an address says
    nothing about it rather than zero."""
    record = {"census": [{"q": "a", "ok": True, "err_m": 81.0},
                         {"q": "b", "ok": False, "err_m": None},
                         {"q": "c", "ok": True, "err_m": 210.0}]}
    got = geo.errors_from_bench(record)
    assert got["census"]["matched"] == 2
    assert got["census"]["asked"] == 3
    assert list(got["census"]["errors_m"]) == [81.0, 210.0]
    assert got["census"]["median_m"] == 145.5


def test_two_halves_of_one_sample_agree():
    """A rate quoted from a sample needs a convergence check, or the last digits are noise."""
    got = geo.sample(VALUE, STATUS, BOUNDS, errors_m=np.array([2_800.0]), threshold_min=20,
                     weights=None, samples=40_000, seed=16)
    first, second = got["rate_in_each_half"]
    assert abs(first - second) < 0.02, got
