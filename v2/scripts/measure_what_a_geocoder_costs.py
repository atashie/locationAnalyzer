"""How often does a real geocoder give a household the wrong yes or no?

**Step 7's geocoding half, closed from both ends.** This morning measured what an error of a given
size costs (`measure_what_one_cell_of_error_costs.py`): the chance that being N cells out changes
the answer to the household's own threshold question. What was missing was how far out a real
resolver actually is.

That was measured on 2026-11-03 and is sitting in `v2/data/geocode_bench.json`: 40 OSM address
points from the Phase-0 slice, put through the US Census geocoder and public Nominatim, with the
distance from each answer to the truth. `docs/experiments/geocoding.md` reports Census matching 33
of 40 with a median error of 81 m and Nominatim 36 of 40 with a median of 0 m -- **and says in its
own first line that the truth is the OSM point itself, which favours Nominatim.** That caveat is
load-bearing here and is carried into the record rather than dropped.

Putting the two together is a sampling job over the real planes, not an arithmetic:

1. Draw a cell, weighted by structures per cell, from the cells that publish a minute.
2. Draw a uniform position inside it -- a household is somewhere in the cell, not at its centre.
3. Draw an error distance from the provider's OWN measured distribution, and a uniform direction.
4. Find the cell that lands in, and compare the published verdict there with the verdict at the
   cell the household is really in.

The verdict at the true cell is taken as the truth. That is the honest frame: this measures the
product contradicting ITSELF because it was handed the wrong cell, not whether its minutes are
right.

Run from `v2/`:
    .venv/Scripts/python.exe scripts/measure_what_a_geocoder_costs.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
sys.path.insert(0, str(HERE))

from measure_what_one_cell_of_error_costs import (OK, PUBLISHED, VALUE_NONE,   # noqa: E402
                                                  read_plane,
                                                  structures_on_the_published_grid)

BENCH = V2 / "data" / "geocode_bench.json"
#: Metres per degree of latitude. Longitude is scaled by the cosine of the sample's own latitude,
#: because a cell is 98.1 m wide at 35.9 degrees and would be 121 m at the equator.
M_PER_DEG = 111_320.0

#: "Inside the limit", "outside it", "no answer". A household is told one of three things, and the
#: three are not interchangeable: being told nothing is not being told no.
INSIDE, OUTSIDE, NO_ANSWER = 0, 1, 2


def verdicts(value: np.ndarray, status: np.ndarray, threshold_min: int) -> np.ndarray:
    """What the page tells a household about each cell, as one of three codes."""
    out = np.full(value.shape, NO_ANSWER, dtype=np.int8)
    answered = status == OK
    out[answered & (value.astype(np.int16) <= threshold_min)] = INSIDE
    out[answered & (value.astype(np.int16) > threshold_min)] = OUTSIDE
    return out


def errors_from_bench(record: dict) -> dict:
    """Each provider's measured error distances, from the rows it actually matched.

    A provider that did not match an address says NOTHING about it, so the unmatched rows are
    counted and excluded rather than treated as zero -- which would reward a geocoder for refusing
    to answer. The match rate is reported beside the error, because an address box that resolves
    four fifths of what people type has a second problem this measurement cannot see.
    """
    out: dict[str, dict] = {}
    for provider, rows in record.items():
        errors = [float(r["err_m"]) for r in rows
                  if r.get("ok") and r.get("err_m") is not None]
        out[provider] = {
            "asked": len(rows),
            "matched": len(errors),
            "errors_m": np.array(sorted(errors), dtype=np.float64),
            "median_m": round(statistics.median(errors), 1) if errors else None,
            "p90_m": round(float(np.percentile(errors, 90)), 1) if errors else None,
            "max_m": round(max(errors), 1) if errors else None,
            "what_the_error_is_measured_against": (
                "the OSM address point the query was built from, which the bench's own first line "
                "says favours Nominatim -- Nominatim IS built on OSM, so its median error of 0 m "
                "is partly a statement about the truth set"),
        }
    return out


def sample(value: np.ndarray, status: np.ndarray, bounds, *, errors_m: np.ndarray,
           threshold_min: int, weights: np.ndarray | None, samples: int, seed: int) -> dict:
    """Draw households, displace them by the provider's own errors, and count what changes."""
    west, south, east, north = bounds
    nrows, ncols = value.shape
    lat_step = (north - south) / nrows
    lon_step = (east - west) / ncols
    told = verdicts(value, status, threshold_min)

    answered = np.flatnonzero((status == OK).ravel())
    if answered.size == 0:
        raise SystemExit("no cell publishes a minute, so there is no answer to get wrong")
    rng = np.random.default_rng(seed)
    if weights is None:
        picked = rng.choice(answered, size=samples)
    else:
        w = weights.ravel()[answered].astype(np.float64)
        if w.sum() <= 0:
            raise SystemExit("every cell that publishes a minute has zero weight, so a weighted "
                             "draw would be a draw from nothing")
        picked = rng.choice(answered, size=samples, p=w / w.sum())

    rows, cols = np.divmod(picked, ncols)
    # A household is somewhere IN the cell, not at its centre: a centre-only draw understates the
    # risk for small errors, since the centre is the furthest point from every boundary.
    lat = north - (rows + rng.random(samples)) * lat_step
    lon = west + (cols + rng.random(samples)) * lon_step

    distance = rng.choice(errors_m, size=samples) if errors_m.size else np.zeros(samples)
    angle = rng.random(samples) * 2 * np.pi
    north_m = distance * np.cos(angle)
    east_m = distance * np.sin(angle)
    lat2 = lat + north_m / M_PER_DEG
    lon2 = lon + east_m / (M_PER_DEG * np.cos(np.deg2rad(lat)))

    rows2 = np.floor((north - lat2) / lat_step).astype(np.int64)
    cols2 = np.floor((lon2 - west) / lon_step).astype(np.int64)
    off = (rows2 < 0) | (rows2 >= nrows) | (cols2 < 0) | (cols2 >= ncols)
    rows2 = np.clip(rows2, 0, nrows - 1)
    cols2 = np.clip(cols2, 0, ncols - 1)

    truth = told[rows, cols]
    given = np.where(off, NO_ANSWER, told[rows2, cols2])
    # Three outcomes, kept apart. A cell off the edge of the grid is not an answer either, and it
    # is counted separately again because it means the address is outside the published area.
    wrong = ((truth == INSIDE) & (given == OUTSIDE)) | ((truth == OUTSIDE) & (given == INSIDE))
    lost = (truth != NO_ANSWER) & (given == NO_ANSWER) & ~off
    halves = [float(wrong[:samples // 2].mean()), float(wrong[samples // 2:].mean())]
    # Among the displaced points that are still on the grid. A point that lands outside the
    # published area is a different failure -- the household is told nothing rather than something
    # false -- and mixing the two makes a large error look SAFER as more of it leaves the map.
    on_grid = ~off
    among = float(wrong[on_grid].mean()) if on_grid.any() else float("nan")
    return {
        "samples": samples,
        "seed": seed,
        "threshold_min": int(threshold_min),
        "wrong_answers": int(wrong.sum()),
        "wrong_answer_rate": round(float(wrong.mean()), 5),
        "became_no_answer": int(lost.sum()),
        "became_no_answer_rate": round(float(lost.mean()), 5),
        "off_the_grid": int(off.sum()),
        "off_the_grid_rate": round(float(off.mean()), 5),
        "wrong_answer_rate_among_those_still_on_the_grid": (
            None if np.isnan(among) else round(among, 5)),
        "rate_in_each_half": [round(h, 5) for h in halves],
        "what_a_wrong_answer_is": (
            "the page says inside the limit for the cell the geocoder returned and outside it for "
            "the cell the household is really in, or the reverse. The verdict at the true cell is "
            "taken as the truth, so this measures the product contradicting ITSELF because it was "
            "handed the wrong cell -- not whether its minutes are right"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--layer", default="own_triangle_grocery_walk")
    ap.add_argument("--thresholds", type=int, nargs="*", default=[10, 20, 30])
    ap.add_argument("--samples", type=int, default=200_000)
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--out", type=pathlib.Path,
                    default=V2.parent / "docs" / "experiments"
                    / "s3-20-what-a-geocoder-costs.json")
    args = ap.parse_args(argv)

    manifest_path = PUBLISHED / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit(f"{manifest_path} is absent; rebuild it with "
                         "scripts/export_published_layers.py")
    if not BENCH.exists():
        raise SystemExit(f"{BENCH} is absent; it is the 2026-11-03 provider benchmark and is a "
                         "gitignored build output. Re-run spikes/geocode_bench.py, which makes "
                         "network requests at one per second")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shape = (int(manifest["nrows"]), int(manifest["ncols"]))
    bounds = manifest["bounds_wgs84"]
    value = read_plane(args.layer, "value", shape)
    status = read_plane(args.layer, "status", shape)
    weights, weights_note = structures_on_the_published_grid(
        V2 / "data" / "layers" / "own_triangle_buildings_per_cell.npy", manifest, shape)

    providers = errors_from_bench(json.loads(BENCH.read_text(encoding="utf-8")))
    rows = []
    for name, stats in providers.items():
        if stats["matched"] == 0:
            continue
        for threshold in args.thresholds:
            got = sample(value, status, bounds, errors_m=stats["errors_m"],
                         threshold_min=threshold, weights=weights,
                         samples=args.samples, seed=args.seed + threshold)
            rows.append({"provider": name, "median_error_m": stats["median_m"], **got})
            print(f"{name:>10} at {threshold:>2} min: wrong answer "
                  f"{got['wrong_answer_rate']:.2%}, no answer "
                  f"{got['became_no_answer_rate']:.2%}, off the grid "
                  f"{got['off_the_grid_rate']:.2%}")
    # A control in the record itself: a perfect geocoder must cost nothing.
    perfect = sample(value, status, bounds, errors_m=np.array([0.0]), threshold_min=20,
                     weights=weights, samples=args.samples // 10, seed=args.seed)
    print(f"{'perfect':>10} at 20 min: wrong answer {perfect['wrong_answer_rate']:.2%} "
          "(the control: it must be zero)")

    record = {
        "what_this_measures": (
            "how often a household is given the wrong yes or no to their own threshold question, "
            "using each provider's OWN measured error distribution over the published planes"),
        "layer": args.layer,
        "measured": "2026-12-07",
        "the_error_distributions": {
            name: {k: v for k, v in stats.items() if k != "errors_m"}
            for name, stats in providers.items()},
        "the_bench_is_from": "2026-11-03, 40 OSM address points in the Phase-0 slice",
        "weights": weights_note,
        "results": rows,
        "the_control_a_perfect_geocoder": perfect,
        "what_this_does_not_establish": (
            "that either provider would behave this way on what households actually type. The "
            "bench used 40 addresses built FROM OSM points and scored against those same points, "
            "which flatters Nominatim and says nothing about a misspelling, an apartment number, "
            "a new subdivision or a rural route. Match RATE is reported but not modelled: an "
            "address the provider cannot resolve at all is a different failure, and 7 of 40 for "
            "Census is a large one"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
