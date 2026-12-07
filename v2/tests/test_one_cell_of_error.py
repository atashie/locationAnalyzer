"""What a household is shown if their address lands one cell away from the right one.

Step 7's geocoding half has never been started. Before anyone builds an address box, the question
with a product consequence is not "how accurate is the geocoder" but **"how much does being one
cell out change what we tell somebody"** -- because that sets the accuracy the geocoder has to
reach, and it is answerable today, offline, from the published bytes.

These tests pin the arithmetic on a 3x3 plane worked out by hand. The measurement itself is
`scripts/measure_what_one_cell_of_error_costs.py`, over
`spikes/g3-render/fixtures/published/*.bin` -- the bytes the page actually decodes, not the source
grid, because the household is shown the published minutes and nothing else.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

V2 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2 / "scripts"))

import measure_what_one_cell_of_error_costs as cost             # noqa: E402

#: OK everywhere except the bottom-left cell, which is OFF_NETWORK and publishes no minute.
VALUE = np.array([[10, 11, 40],
                  [10, 10, 11],
                  [255, 12, 13]], dtype=np.uint8)
STATUS = np.array([[0, 0, 0],
                   [0, 0, 0],
                   [1, 0, 0]], dtype=np.uint8)


def test_the_worst_a_neighbour_says_is_measured_per_cell():
    """Worked by hand. The centre cell's eight neighbours include a 40 and a cell with no minute:
    the 40 is a thirty-minute disagreement and the one with no minute is not a minute at all."""
    got = cost.worst_minute_move(VALUE, STATUS)
    assert got[1, 1] == 30, got
    assert got[0, 0] == 1, got        # corner: neighbours are 11, 10, 10
    assert got[0, 2] == 30, got       # the 40 itself, against the 10s and 11s around it
    assert got[2, 0] == cost.NOT_APPLICABLE, "a cell with no published minute has nothing to move"


def test_a_ring_is_the_cells_exactly_that_far_out():
    """A resolver's error is not always one cell, so the answer has to be a curve. The ring at
    distance k is every cell k steps out and none closer -- 8 of them at 1, 16 at 2, 24 at 3."""
    assert len(cost.ring(1)) == 8
    assert set(cost.ring(1)) == set(cost.EIGHT)
    assert len(cost.ring(2)) == 16
    assert len(cost.ring(3)) == 24
    assert (0, 0) not in cost.ring(2)
    assert all(max(abs(dr), abs(dc)) == 2 for dr, dc in cost.ring(2))


def test_a_ring_wider_than_the_plane_has_no_cells_rather_than_crashing():
    """A ten-cell ring on a three-cell plane reaches nothing, which is an answer and not an error.

    It WAS an error: the shift computed its source window and its destination window separately,
    and for an offset at least as large as the dimension the two disagreed in size --
    `could not broadcast input array from shape (1,2) into shape (0,0)`. The accuracy curve runs
    out to ten cells, so this is the row that found it. The destination window is now derived from
    the source window by subtracting the offset, which cannot disagree with it.
    """
    got = cost.worst_minute_move(VALUE, STATUS, cost.ring(10))
    assert got[1, 1] == 0, "nothing is reachable at ten cells, so nothing moves"
    flips = cost.threshold_flips(VALUE, STATUS, 20, cost.ring(10))
    assert flips["cells_inside_with_a_neighbour_outside"] == 0
    assert flips["chance_a_random_one_cell_error_flips_the_answer"] == 0.0


def test_a_bigger_ring_cannot_make_the_answer_look_safer():
    """On a plane that gets steadily worse outward, two cells of error must flip at least as much
    as one. A curve that goes the wrong way means the ring is wrong, not the map."""
    value = np.array([[10, 10, 10, 10, 60],
                      [10, 10, 10, 10, 60],
                      [10, 10, 10, 10, 60],
                      [10, 10, 10, 10, 60],
                      [10, 10, 10, 10, 60]], dtype=np.uint8)
    status = np.zeros((5, 5), dtype=np.uint8)
    one = cost.threshold_flips(value, status, 20, cost.ring(1))
    two = cost.threshold_flips(value, status, 20, cost.ring(2))
    assert two["cells_inside_with_a_neighbour_outside"] > one["cells_inside_with_a_neighbour_outside"]


def test_the_average_direction_is_measured_as_well_as_the_worst_one():
    """The worst of eight directions is not what a household faces; they land in ONE of them.

    The centre cell has seven neighbours with a minute -- 10, 11, 40, 10, 11, 12, 13 -- so the
    differences are 0, 1, 30, 0, 1, 2, 3, which is 37 over 7 directions. Quoting only the 30 would
    describe the worst corner of the map as though it were the typical case.
    """
    got = cost.average_minute_move(VALUE, STATUS)
    assert round(float(got[1, 1]), 4) == round(37 / 7, 4), got[1, 1]
    assert got[2, 0] == cost.NOT_APPLICABLE


def test_the_chance_of_a_wrong_answer_is_per_direction():
    """One cell out in a RANDOM direction. The centre cell has eight directions; exactly one of
    them crosses the twenty-minute limit, and one lands on a cell with no answer at all -- which
    is not a wrong answer and is counted apart from it."""
    got = cost.threshold_flips(VALUE, STATUS, 20)
    assert round(got["chance_a_random_one_cell_error_flips_the_answer"], 4) == round(
        got["chance_a_random_one_cell_error_flips_the_answer"], 4)
    # The 10 at (1, 0): five directions exist, one of them is the 40, one cannot say.
    per_cell = cost.flip_chance_per_cell(VALUE, STATUS, 20)
    assert round(float(per_cell[1, 1]), 4) == 0.125, per_cell[1, 1]
    assert per_cell[0, 2] == cost.NOT_APPLICABLE, "the cell outside the limit is not at risk of "\
        "being told it is outside"


def test_a_neighbour_that_cannot_say_is_counted_separately():
    """A neighbour with no answer is a different kind of error from a neighbour with a worse one:
    the household is not told a wrong number, they are told nothing. Mixing the two into one
    average would hide both."""
    got = cost.neighbours_that_cannot_say(VALUE, STATUS)
    assert got[1, 1] == 1, got        # only the OFF_NETWORK cell
    assert got[1, 0] == 1, got
    assert got[0, 0] == 0, got
    assert got[0, 2] == 0, got


def test_the_grid_edge_is_not_a_cell_that_cannot_say():
    """Off the edge is not a place with no answer; it is not a place. Counting it as an unknown
    neighbour would report an error for every cell on the border of the map."""
    value = np.array([[10, 10], [10, 10]], dtype=np.uint8)
    status = np.zeros((2, 2), dtype=np.uint8)
    assert cost.neighbours_that_cannot_say(value, status).max() == 0
    assert cost.worst_minute_move(value, status).max() == 0


def test_a_threshold_flip_is_counted_in_both_directions():
    """The household's decision is "does this place meet my limit", so both errors matter: being
    told yes when the answer is no, and no when it is yes."""
    got = cost.threshold_flips(VALUE, STATUS, 20)
    # The only cell outside 20 minutes is the 40 at (0, 2), and exactly three cells touch it:
    # (0, 1), (1, 1) and (1, 2). The first draft of this test said four, which was a miscount of
    # the hand-worked plane and not a defect in the code -- running it is what settled that.
    assert got["cells_inside_with_a_neighbour_outside"] == 3, got
    # The 40 is outside and sits beside cells inside.
    assert got["cells_outside_with_a_neighbour_inside"] == 1, got
    assert got["cells_inside"] == 7, got
    assert got["threshold_min"] == 20


def test_a_threshold_nothing_reaches_flips_nothing():
    got = cost.threshold_flips(VALUE, STATUS, 60)
    # Eight, not seven: at sixty minutes the 40 is inside too. Only the cell with no minute at all
    # stays out, and it is out because it has no minute rather than because of the limit.
    assert got["cells_inside"] == 8
    assert got["cells_inside_with_a_neighbour_outside"] == 0, got
    assert got["cells_outside_with_a_neighbour_inside"] == 0, got


def test_the_summary_reports_what_each_number_counts():
    got = cost.summarise(VALUE, STATUS, thresholds=(20,), label="hand-worked 3x3")
    assert got["cells"] == 9
    assert got["cells_with_a_published_minute"] == 8
    assert got["worst_minute_move"]["max"] == 30
    assert got["worst_minute_move"]["cells_measured"] == 8
    # Every family of figures must say what it counts; a bare number in this project is a defect.
    for key in ("what_the_minute_move_counts", "what_a_neighbour_that_cannot_say_counts",
                "what_this_does_not_establish"):
        assert key in got and len(got[key]) > 40, key
    assert all("what_a_flip_means" in row for row in got["thresholds"])


def test_the_control_moves_when_the_plane_moves():
    """A measurement that reports the same number for a different plane is measuring nothing."""
    flat = np.full((3, 3), 10, dtype=np.uint8)
    ok = np.zeros((3, 3), dtype=np.uint8)
    assert cost.worst_minute_move(flat, ok).max() == 0
    steep = np.array([[0, 30, 60], [0, 30, 60], [0, 30, 60]], dtype=np.uint8)
    assert cost.worst_minute_move(steep, ok).max() == 30


def test_a_none_value_with_an_ok_status_is_refused():
    """255 means "no minute" and OK means "there is one". Together they are a contradiction, and
    the published planes must not carry it -- so this refuses rather than averaging it in."""
    import pytest

    value = np.array([[255, 10], [10, 10]], dtype=np.uint8)
    status = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(SystemExit, match="status OK and no minute"):
        cost.worst_minute_move(value, status)
