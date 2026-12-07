"""If a household's address lands one cell out, how wrong is what we show them?

**Step 7's geocoding half, approached from the impact side.** The step is "grocery and geocoding
truth audit"; the grocery half has taken weeks and the geocoding half has never been started. The
product question is: a household types their address, we resolve it to a cell, and we show them
that cell's minutes. If the resolution is one cell out, what changes?

That is answerable **today, offline, with no geocoder and no network**, and the answer is what
sets the accuracy an address box has to reach. A geocoder good to 50 m is pointless if a one-cell
error is worth half a minute, and nowhere near good enough if it flips a household's decision.
This is the project's own prevalence-and-impact order: measure the impact of the error before
building the thing that makes it.

**It measures the PUBLISHED bytes**, `spikes/g3-render/fixtures/published/*.bin`, not the source
raster. A household sees the published plane: whole minutes, `uint8`, reprojected to a lon/lat
grid with NEAREST and quantised to one minute. Measuring the source grid would answer a question
nobody is asked.

One published cell is about **98 m** on this grid: the bounds are 0.45 degrees of latitude over
514 rows and 0.7 of longitude over 643 columns, at latitude 35.9.

Three different errors are counted separately, because averaging them together would hide all
three:

* **The worst a neighbour says.** The largest difference in published minutes between a cell and
  any neighbour that also has a minute. This is "we told you 12 and the truth was 34".
* **A neighbour that cannot say.** A neighbour with no published minute at all -- off the network,
  beyond the horizon. This is "we told you 12 and the truth is that we do not know", which is a
  different failure and a less harmful one.
* **A threshold flip.** The household's decision is "does this place meet my limit", so the
  numbers that matter are the cells inside the limit with a neighbour outside it, and the reverse.

Run from `v2/`:
    .venv/Scripts/python.exe scripts/measure_what_one_cell_of_error_costs.py
"""
from __future__ import annotations

import argparse
import json
import pathlib

import numpy as np

V2 = pathlib.Path(__file__).resolve().parents[1]
PUBLISHED = V2 / "spikes" / "g3-render" / "fixtures" / "published"

#: The published planes' own codes, from `manifest.json`. `OK` is the only status with a minute.
OK = 0
VALUE_NONE = 255

#: Returned for a cell that has no published minute, so "no answer" is never mistaken for zero.
NOT_APPLICABLE = -1

#: Eight neighbours, because a geocoding error has no preferred direction. The four-neighbour
#: figure is reported too, since a diagonal error is a longer one -- 139 m against 98.
EIGHT = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
FOUR = ((-1, 0), (0, -1), (0, 1), (1, 0))


def ring(cells: int) -> tuple[tuple[int, int], ...]:
    """Every offset exactly `cells` steps out, and none closer.

    **A resolver's error is not always one cell, so the answer has to be a curve rather than a
    number.** A rooftop geocode is metres, a street-interpolated one is tens to a few hundred, and
    a postcode centroid is kilometres -- which on this grid is one cell, two or three, and twenty.
    The ring is the set of places an error of that size can put you, so the flip chance over the
    ring is the chance of a wrong answer for an error of that size in a direction nobody chose.
    """
    if cells < 1:
        raise SystemExit("a ring at distance 0 is the cell itself, which cannot be an error")
    return tuple((dr, dc)
                 for dr in range(-cells, cells + 1)
                 for dc in range(-cells, cells + 1)
                 if max(abs(dr), abs(dc)) == cells)


def _check(value: np.ndarray, status: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    value = np.asarray(value)
    status = np.asarray(status)
    if value.shape != status.shape:
        raise SystemExit(
            f"the value plane is {value.shape} and the status plane is {status.shape}, so they are "
            "not two planes of one layer")
    contradiction = (status == OK) & (value == VALUE_NONE)
    if contradiction.any():
        raise SystemExit(
            f"{int(contradiction.sum()):,} cells carry status OK and no minute, which the "
            "published encoding does not permit: OK means there is a published time and 255 means "
            "there is none. Refusing to measure a plane that contradicts itself")
    return value, status


def _neighbour_views(arr: np.ndarray, offsets=EIGHT):
    """Each neighbour as a (view_of_neighbour, mask_of_cells_that_have_one) pair.

    Rolling would wrap the map onto itself and make the east edge a neighbour of the west one, so
    the shift is done by slicing and the cells that fall off the edge are marked as having no
    neighbour in that direction. **Off the edge is not a place with no answer; it is not a place.**
    """
    nrows, ncols = arr.shape
    for dr, dc in offsets:
        out = np.zeros_like(arr)
        have = np.zeros(arr.shape, dtype=bool)
        # The SOURCE window, clamped so an offset at least as wide as the plane leaves it empty.
        r0 = max(0, dr)
        r1 = max(r0, min(nrows, nrows + dr))
        c0 = max(0, dc)
        c1 = max(c0, min(ncols, ncols + dc))
        # And the destination window DERIVED from it, rather than computed again. Computing both
        # independently is what broke the ten-cell ring on a three-cell plane: the two windows
        # disagreed in size and numpy refused the assignment.
        out[r0 - dr:r1 - dr, c0 - dc:c1 - dc] = arr[r0:r1, c0:c1]
        have[r0 - dr:r1 - dr, c0 - dc:c1 - dc] = True
        yield out, have


def worst_minute_move(value: np.ndarray, status: np.ndarray, offsets=EIGHT) -> np.ndarray:
    """Per cell, the largest difference in published minutes against a neighbour that has one.

    `NOT_APPLICABLE` where the cell itself has no minute, and 0 where it has one and no neighbour
    with one -- those are different states and a reader must be able to tell them apart.
    """
    value, status = _check(value, status)
    mine = status == OK
    minutes = value.astype(np.int16)
    worst = np.zeros(value.shape, dtype=np.int16)
    for (theirs, have), (their_status, _h2) in zip(_neighbour_views(minutes, offsets),
                                                   _neighbour_views(status, offsets)):
        usable = have & mine & (their_status == OK)
        diff = np.abs(minutes - theirs)
        worst = np.where(usable & (diff > worst), diff, worst)
    return np.where(mine, worst, NOT_APPLICABLE).astype(np.int16)


def average_minute_move(value: np.ndarray, status: np.ndarray, offsets=EIGHT) -> np.ndarray:
    """Per cell, the AVERAGE difference against its neighbours, not the worst one.

    A household lands in one direction, not in the worst of eight. The maximum is the right figure
    for "how bad can this get" and the wrong one for "how bad is this usually", and a single
    number offered for both would be read as the second while being computed as the first.
    """
    value, status = _check(value, status)
    mine = status == OK
    minutes = value.astype(np.float64)
    total = np.zeros(value.shape, dtype=np.float64)
    seen = np.zeros(value.shape, dtype=np.float64)
    for (theirs, have), (their_status, _h) in zip(_neighbour_views(minutes, offsets),
                                                  _neighbour_views(status, offsets)):
        usable = have & mine & (their_status == OK)
        total += np.where(usable, np.abs(minutes - theirs), 0.0)
        seen += usable
    out = np.divide(total, seen, out=np.zeros_like(total), where=seen > 0)
    return np.where(mine, out, float(NOT_APPLICABLE))


def flip_chance_per_cell(value: np.ndarray, status: np.ndarray, threshold_min: int,
                         offsets=EIGHT) -> np.ndarray:
    """For a cell INSIDE the limit, the share of its directions that cross it.

    This is the chance of being told the wrong answer to the household's own question if their
    address lands one cell out in a direction nobody chose. A neighbour with no published minute
    is counted in the denominator -- landing there is a possible outcome -- and not in the
    numerator, because "we cannot say" is not a wrong answer. `NOT_APPLICABLE` for a cell that is
    not inside the limit.
    """
    value, status = _check(value, status)
    mine = status == OK
    inside = mine & (value.astype(np.int16) <= threshold_min)
    outside = mine & ~inside
    directions = np.zeros(value.shape, dtype=np.float64)
    crossing = np.zeros(value.shape, dtype=np.float64)
    for their_out, have in _neighbour_views(outside.astype(np.uint8), offsets):
        directions += have
        crossing += have & their_out.astype(bool)
    out = np.divide(crossing, directions, out=np.zeros_like(crossing), where=directions > 0)
    return np.where(inside, out, float(NOT_APPLICABLE))


def neighbours_that_cannot_say(value: np.ndarray, status: np.ndarray,
                               offsets=EIGHT) -> np.ndarray:
    """Per cell with a minute, how many of its neighbours publish none."""
    value, status = _check(value, status)
    mine = status == OK
    count = np.zeros(value.shape, dtype=np.int16)
    for their_status, have in _neighbour_views(status, offsets):
        count += (have & mine & (their_status != OK)).astype(np.int16)
    return count


def threshold_flips(value: np.ndarray, status: np.ndarray, threshold_min: int,
                    offsets=EIGHT, weights: np.ndarray | None = None) -> dict:
    """The household's decision, one cell out: inside the limit beside outside it, and the reverse.

    Only cells with a published minute take part on either side. A neighbour that cannot say is
    counted by `neighbours_that_cannot_say`, because "we cannot say" is not the answer "no".
    """
    value, status = _check(value, status)
    mine = status == OK
    inside = mine & (value.astype(np.int16) <= threshold_min)
    outside = mine & ~inside
    chance = flip_chance_per_cell(value, status, threshold_min, offsets)
    inside_beside_outside = np.zeros(value.shape, dtype=bool)
    outside_beside_inside = np.zeros(value.shape, dtype=bool)
    for (their_in, have), (their_out, _h) in zip(_neighbour_views(inside.astype(np.uint8), offsets),
                                                _neighbour_views(outside.astype(np.uint8),
                                                                 offsets)):
        inside_beside_outside |= inside & have & their_out.astype(bool)
        outside_beside_inside |= outside & have & their_in.astype(bool)
    return {
        "threshold_min": int(threshold_min),
        "cells_inside": int(inside.sum()),
        "cells_outside": int(outside.sum()),
        "cells_inside_with_a_neighbour_outside": int(inside_beside_outside.sum()),
        "cells_outside_with_a_neighbour_inside": int(outside_beside_inside.sum()),
        "share_of_cells_inside_that_sit_beside_outside": round(
            float(inside_beside_outside.sum()) / float(inside.sum()), 4) if inside.any() else None,
        # The figure for a household rather than for the map: one cell out in a direction nobody
        # chose. `sit_beside_outside` above is the chance that ANY direction is wrong, which is an
        # upper bound on this and reads like it if quoted alone.
        "chance_a_random_one_cell_error_flips_the_answer": round(float(
            chance[inside].mean()), 4) if inside.any() else None,
        "chance_weighted_by_structures": None if weights is None or not inside.any() else round(
            float((chance[inside] * weights[inside]).sum() / weights[inside].sum()), 4),
        "structures_inside_with_a_neighbour_outside": weighted(
            inside_beside_outside, weights, inside,
            within_is=f"cells inside {int(threshold_min)} minutes, the same base as the cell "
                      "share beside it"),
        "what_a_flip_means": (
            "one cell of error here changes the answer to the household's actual question -- "
            "whether this place meets their limit -- and not merely the number they are shown"),
    }


def summarise(value: np.ndarray, status: np.ndarray, *, thresholds=(10, 20, 30),
              label: str, weights: np.ndarray | None = None) -> dict:
    """Every figure, with what it counts, for one layer."""
    value, status = _check(value, status)
    worst = worst_minute_move(value, status)
    worst_four = worst_minute_move(value, status, FOUR)
    average = average_minute_move(value, status)
    measured = worst[worst != NOT_APPLICABLE]
    cannot = neighbours_that_cannot_say(value, status)
    with_a_minute = int((status == OK).sum())

    def spread(arr: np.ndarray) -> dict:
        if arr.size == 0:
            return {"cells_measured": 0}
        return {
            "cells_measured": int(arr.size),
            "median": float(np.median(arr)),
            "mean": round(float(arr.mean()), 3),
            "p90": float(np.percentile(arr, 90)),
            "p99": float(np.percentile(arr, 99)),
            "max": int(arr.max()),
            "cells_over_5_min": int((arr > 5).sum()),
            "cells_over_10_min": int((arr > 10).sum()),
        }

    return {
        "layer": label,
        "cells": int(value.size),
        "cells_with_a_published_minute": with_a_minute,
        "worst_minute_move": spread(measured),
        "worst_minute_move_four_neighbours": spread(
            worst_four[worst_four != NOT_APPLICABLE]),
        "average_minute_move": spread(average[average != NOT_APPLICABLE]),
        "why_both_the_worst_and_the_average": (
            "the worst of eight directions answers 'how bad can this get' and the average answers "
            "'how bad is this usually'. A household lands in ONE direction, so the average is the "
            "figure that describes them and the maximum is the figure that describes the map"),
        "what_the_minute_move_counts": (
            "the largest difference in PUBLISHED minutes between a cell and any of its eight "
            "neighbours that also publishes one. Published minutes are whole numbers, so a "
            "difference of 1 can be a quantisation boundary rather than a real disagreement; "
            "2 and above cannot"),
        "structures_where_one_cell_moves_the_figure_over_5_min": weighted(
            worst > 5, weights, status == OK, within_is="cells with a published minute"),
        "neighbours_that_cannot_say": {
            "cells_with_at_least_one": int((cannot > 0).sum()),
            "structures": weighted(cannot > 0, weights, status == OK,
                                   within_is="cells with a published minute"),
            "cells_with_at_least_one_share": round(
                float((cannot > 0).sum()) / with_a_minute, 4) if with_a_minute else None,
            "cells_surrounded_by_them": int((cannot == 8).sum()),
        },
        "what_a_neighbour_that_cannot_say_counts": (
            "a neighbouring cell with no published minute at all. One cell of error there turns a "
            "number into no answer, which is a less harmful failure than a wrong number and a "
            "more visible one: the page shades it and says so"),
        "thresholds": [threshold_flips(value, status, t, weights=weights) for t in thresholds],
        "the_accuracy_curve": [
            {
                "error_cells": k,
                "error_about_m": round(k * 98.0),
                **{f"flip_chance_at_{t}_min": threshold_flips(
                    value, status, t, ring(k), weights=weights
                )["chance_weighted_by_structures"] for t in thresholds},
            }
            for k in (1, 2, 3, 5, 10)
        ],
        "what_the_accuracy_curve_is_for": (
            "an address box does not exist yet, and this is the budget it has to fit inside. Each "
            "row is the chance that an error of that size, in a direction nobody chose, gives a "
            "household the wrong answer to their own threshold question -- weighted by structures. "
            "A rooftop geocode is metres, a street-interpolated one tens to a few hundred, a "
            "postcode centroid kilometres"),
        "what_this_does_not_establish": (
            "anything about a geocoder. No address was resolved: this is the cost of being one "
            "cell out, whatever puts you there, which is the budget a resolver has to fit inside. "
            "It also says nothing about whether the minutes themselves are right -- two "
            "neighbouring cells can agree and both be wrong"),
    }


def weighted(flag: np.ndarray, weights: np.ndarray | None, within: np.ndarray,
             *, within_is: str) -> dict:
    """The same count, weighted by structures per cell. **Cells are not households.**

    A cell count treats an empty field and a street of houses as one vote each, and the cells
    where the published minutes jump are exactly the thin, badly connected ones -- across a
    motorway, the far side of a creek -- which are the cells least likely to have anybody in them.
    A share of cells could therefore be several times a share of households, in either direction,
    and reporting only the cell figure would be a measurement of the map rather than of the
    product.

    `own_triangle_buildings_per_cell.npy` is the nearest thing on disk to a population: 512,633
    building footprints over 134,477 of the 330,502 source cells. It counts every structure, sheds
    and warehouses included, so it is a PROXY and the record says so.
    """
    if weights is None:
        return {"weights": "not supplied"}
    if flag.shape != within.shape or flag.shape != weights.shape:
        raise SystemExit("the flag, the denominator and the weights are not the same shape")
    if (flag & ~within).any():
        raise SystemExit(
            f"{int((flag & ~within).sum()):,} of the cells counted are outside the denominator "
            f"({within_is}), so the share would exceed 1 and the two bases are not the same "
            "question. Pass the denominator the numerator was drawn from")
    total = float(weights[within].sum())
    return {
        "structures_in_the_cells_counted": float(weights[flag].sum()),
        "structures_in_the_denominator": total,
        "the_denominator_is": within_is,
        "share_of_structures": round(float(weights[flag].sum()) / total, 4) if total else None,
        "what_the_weights_are": (
            "building footprints per cell, nearest-resampled onto the published grid, as a proxy "
            "for where households are. It counts every structure, so a warehouse district weighs "
            "like a neighbourhood"),
    }


def structures_on_the_published_grid(path: pathlib.Path, manifest: dict,
                                     shape: tuple[int, int]) -> tuple[np.ndarray, dict]:
    """The buildings raster, moved onto the published grid by the exporter's own function.

    It is imported rather than reimplemented, because a second copy of a reprojection is a second
    chance to use different parameters and then compare two grids that are not the same grid.

    **NEAREST does not conserve a count.** The exporter resamples nearest for every plane on
    purpose -- a status code is a name and a minute is a decision input -- and that reasoning does
    not transfer to a count, where nearest duplicates some cells and drops others. So the total
    before and after is reported, and a weight is a proxy either way; it is not treated as a
    census.
    """
    import sys as _sys
    _sys.path.insert(0, str(V2 / "scripts"))
    from export_published_layers import reproject_plane, source_transform   # noqa: E402

    source = np.load(path)
    # An empty build record, so the transform comes from the metro grid itself -- which is what
    # this raster is on, and the function refuses it if the shapes disagree.
    transform, crs = source_transform({}, source.shape)
    moved = reproject_plane(source.astype(np.float64), transform, crs,
                            src_fill=0, dst_fill=0, bounds=manifest["bounds_wgs84"],
                            nrows=shape[0], ncols=shape[1], dtype=np.float64)
    return moved, {
        "supplied": True,
        "from": path.name,
        "structures_on_the_source_grid": float(source.sum()),
        "structures_after_reprojection": float(moved.sum()),
        "cells_with_a_structure_source": int((source > 0).sum()),
        "cells_with_a_structure_published": int((moved > 0).sum()),
        "why_the_total_moves": (
            "NEAREST resampling, which the exporter uses for every plane because a status code is "
            "a name and a minute is a decision input. It does not conserve a COUNT: some source "
            "cells are read twice and some not at all. The two totals are printed so the "
            "distortion is visible rather than assumed away"),
    }


def read_plane(stem: str, kind: str, shape: tuple[int, int]) -> np.ndarray:
    path = PUBLISHED / f"{stem}.{kind}.bin"
    raw = np.fromfile(path, dtype=np.uint8)
    if raw.size != shape[0] * shape[1]:
        raise SystemExit(f"{path.name} holds {raw.size:,} bytes and the manifest says "
                         f"{shape[0] * shape[1]:,} cells")
    return raw.reshape(shape)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path,
                    default=V2.parent / "docs" / "experiments"
                    / "s3-19-what-one-cell-of-error-costs.json")
    ap.add_argument("--layers", nargs="*", default=None,
                    help="published layer ids; every layer in the manifest by default")
    ap.add_argument("--weights", type=pathlib.Path,
                    default=V2 / "data" / "layers" / "own_triangle_buildings_per_cell.npy",
                    help="structures per cell on the SOURCE grid, as a proxy for where "
                         "households are; reprojected onto the published grid here")
    ap.add_argument("--no-weights", action="store_true",
                    help="cell counts only, which answers a question about the map rather than "
                         "about households")
    args = ap.parse_args(argv)

    manifest_path = PUBLISHED / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit(
            f"{manifest_path} is absent. It is a gitignored build output; rebuild it with "
            "scripts/export_published_layers.py")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shape = (int(manifest["nrows"]), int(manifest["ncols"]))
    west, south, east, north = manifest["bounds_wgs84"]
    lat_m = (north - south) / shape[0] * 111_320.0
    mid = np.deg2rad((north + south) / 2)
    lon_m = (east - west) / shape[1] * 111_320.0 * float(np.cos(mid))

    weights = None
    weights_note: dict = {"supplied": False}
    if not args.no_weights:
        if not args.weights.exists():
            raise SystemExit(
                f"{args.weights} is absent, so the figures can only be counts of CELLS. Pass "
                "--no-weights to say that deliberately rather than producing an unweighted "
                "number that reads like a household one")
        weights, weights_note = structures_on_the_published_grid(args.weights, manifest, shape)

    ids = args.layers or [row["id"] for row in manifest["transfer_bytes"]]
    rows = []
    for stem in ids:
        value = read_plane(stem, "value", shape)
        status = read_plane(stem, "status", shape)
        rows.append(summarise(value, status, label=stem, weights=weights))
        worst = rows[-1]["worst_minute_move"]
        flips = rows[-1]["thresholds"][1]
        print(f"{stem}: worst move median {worst['median']:g}, p99 {worst['p99']:g}, "
              f"max {worst['max']}; {worst['cells_over_5_min']:,} cells over 5 min; "
              f"{flips['cells_inside_with_a_neighbour_outside']:,} of "
              f"{flips['cells_inside']:,} inside {flips['threshold_min']} min sit beside outside")

    record = {
        "what_this_measures": (
            "what a household is shown if their address resolves one cell away from the right "
            "cell, measured on the published planes the page decodes"),
        "one_cell_is_about": {
            "north_south_m": round(lat_m, 1), "east_west_m": round(lon_m, 1),
            "diagonal_m": round(float(np.hypot(lat_m, lon_m)), 1),
            "why_it_matters": (
                "it is the distance a resolver has to beat. A rooftop geocode and a "
                "street-interpolated one differ by tens of metres, which is a fraction of a cell "
                "here, while a centroid-of-postcode answer is kilometres and is several cells"),
        },
        "grid": {"nrows": shape[0], "ncols": shape[1], "bounds_wgs84": [west, south, east, north]},
        "layers": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
