"""Step 8 — which published answers depend on a restricted way, and what the owner owes about it.

**The commitment this discharges.** The owner's 2026-11-10 decision kept the restricted-walk
penalty at 120 s rather than raising it, on the condition that the gap is **disclosed rather than
priced away**. `docs/engineering-notes/project-phase1-s3-soft-way-dependence.md` recorded the
disclosure as *specified and manual*: `explain_journey.py` can say whether one journey's route uses
a restricted edge, "but no per-cell flag is recorded in the layer bundle, no aggregation is
defined, and nothing computes the statistic". This is the aggregation.

**Why the edge count is not the answer.** There are 126,197 restricted walk edges in the Triangle
extract, so "the graph contains restricted ways" is true everywhere and tells a household nothing.
The question is whether **the route behind this cell's number** uses one, which depends on the
cost-optimal path and so has to be propagated, not inferred. `arrival_with_route_flag` carries it
along the same predecessor forest that carries the reported time.

**What this cannot do.** It cannot say the estimate is wrong. The one walked journey found ~25
minutes against a published 13.5 because a private track won on cost, so the direction of the known
bias is **optimistic** — but one journey is existence evidence, not a rate, and nothing here
measures the error. The statistic the owner's decision owes is the **signed error on
restricted-route journeys**, and it needs walked journeys: this script computes the denominator and
leaves the numerator empty, which is the honest shape.

Outputs `docs/experiments/s3-8-restricted-routes.json` and prints the one-page report's numbers.

    python scripts/flag_restricted_routes.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import geopandas as gpd
import numpy as np
import osmnx as ox

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "spikes"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from _common import ACCEPTED_PLACES, METRO, METRO_DIR, load_roads_graph, stamp  # noqa: E402
from locfinder import wire                                        # noqa: E402
from locfinder.measure.frames import structure_population          # noqa: E402
from locfinder.places.categories import WEDGE_CATEGORIES, select_overture            # noqa: E402
from locfinder.status import (CATEGORY_COST_SELECTED, ENGINES,      # noqa: E402
                              Criterion, Surface, Verdict, evaluate, node_reasons)
from locfinder.traveltime.arrival import (arrival_seconds,          # noqa: E402
                                          arrival_with_route_flag)
from locfinder.traveltime.components import largest_component       # noqa: E402
from locfinder.traveltime.csr import graph_to_cost_time_flag_csr    # noqa: E402
from locfinder.traveltime.snap import (EdgeIndex,                 # noqa: E402
                                       cell_arrival_with_provenance,
                                       cell_route_flag)
from locfinder.traveltime.speeds import (GRAPH_MODES,                 # noqa: E402
                                         add_travel_times,
                                         symmetrise_for_mode)

#: DEFAULTS. `main` overwrites the first two from its arguments, and everything that reads
#: them does so inside `main`, after that assignment.
MODE = "walk"
CATEGORY = "grocery"
POI_SNAP_MAX_M = 300.0
MAX_ACCESS_M = 200.0
HORIZON_S = 7200.0
THRESHOLDS_MIN = (10, 15, 25, 45)
#: The published layer this flag belongs to. The raster is written beside its surface triple,
#: because that bundle is what "published in the layer bundle" means and what the graph-free
#: exporter reads.
STEM = "own_triangle_grocery_walk"


def write_flag_plane(path, grid_flag, *, stored_seconds, stored_reason, recomputed,
                     base_meta: dict, label: str) -> dict:
    """Validate the binding, THEN write the raster and its metadata. Returns the metadata.

    **2026-11-30 review, F1.** The first repair of this writer earned the fingerprint correctly
    and still called `np.save` before doing it, so a refused build replaced the published flag
    plane and the OLD `_build.json` survived -- carrying a digest that still matched the unchanged
    surface, which is exactly what the exporter checks. A rejected build therefore published flags
    nothing had validated, and a previously restricted cell could come back clear.

    That is the SAME SHAPE as the 2026-11-23 finding that the exporter refused after overwriting
    the bundle. The lesson there was written into `files_outside_these_layers`: a check that needs
    the finished artifact can only run once the artifact has been written, which was the defect.
    Seven days later the same mistake went into a different writer, so the rule is now a function
    boundary rather than a comment -- there is no order left for a caller to get wrong, because
    the caller no longer owns the order.

    Both files are written together for the same reason: a raster without its metadata, or beside
    the previous build's metadata, is the pairing the exporter trusts.
    """
    if recomputed is None:
        raise SystemExit(
            "there are no recomputed grid seconds to compare against the stored surface, so this "
            "flag plane cannot earn its fingerprint and nothing has been written. `secs_grid` is "
            "filled from the `grid_cells` population; if that population was renamed, reordered "
            "or filtered out, restore it rather than stamping a digest nothing checked")
    fingerprint, binding = wire.earned_surface_fingerprint(
        stored_seconds, stored_reason, recomputed, label=label)
    flags = np.asarray(grid_flag, dtype=np.uint8)
    meta = dict(base_meta)
    meta["surface_fingerprint"] = fingerprint
    # What was compared to earn that fingerprint, so a reader of this record can see the binding
    # was established rather than assumed.
    meta["surface_binding"] = binding
    meta["cells"] = int(flags.size)
    meta["flagged"] = int(flags.sum())
    np.save(path, flags)
    pathlib.Path(str(path).replace(".npy", "_build.json")).write_text(
        json.dumps(meta, indent=2, default=str), encoding="utf-8")
    return meta


def layer_stem(category: str, mode: str) -> str:
    """The stem of the surface triple this flag belongs beside. One expression, so a flag
    cannot be written next to a surface it was not computed against."""
    return f"own_triangle_{category}_{mode}"


#: Where the surface triple and the flag raster live together.
LAYERS_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "layers"

V2 = pathlib.Path(__file__).resolve().parents[1]
ARTIFACT = V2.parent / "docs" / "experiments" / "s3-8-restricted-routes.json"


def main(argv: list[str] | None = None) -> int:
    # Declared before the parser, because `--mode` and `--category` take their DEFAULTS from
    # these names and Python refuses a `global` that follows a use in the same function.
    global MODE, CATEGORY, STEM
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=None,
                    help="where to write the run report. Defaults to the s3-8 artifact for "
                         "the grocery walk and to a per-layer file otherwise, so a second "
                         "layer cannot overwrite the first layer's record")
    ap.add_argument("--category", default=CATEGORY,
                    help="the wedge category to measure to (default: %(default)s)")
    ap.add_argument("--mode", default=MODE, choices=sorted(GRAPH_MODES),
                    help="travel mode (default: %(default)s)")
    ap.add_argument("--write-raster", action="store_true",
                    help="persist the per-cell flag beside the layer's surface triple, which is "
                         "what 'published in the layer bundle' means. The exporter is graph-free "
                         "and reads it from there")
    args = ap.parse_args(argv)

    MODE, CATEGORY = args.mode, args.category
    STEM = layer_stem(CATEGORY, MODE)
    if CATEGORY not in WEDGE_CATEGORIES:
        raise SystemExit(f"unknown category {CATEGORY!r}: "
                         f"expected one of {sorted(WEDGE_CATEGORIES)}")
    surface = LAYERS_DIR / f"{STEM}.npy"
    if not surface.exists():
        raise SystemExit(
            f"{surface} is not on disk, so there is no surface for this flag to describe. "
            f"Build it first with: uv run python "
            f"spikes/s2_building_weighted_coverage.py {CATEGORY} {MODE}")
    if args.out is None:
        args.out = (ARTIFACT if (CATEGORY, MODE) == ("grocery", "walk")
                    else ARTIFACT.with_name(
                        f"{ARTIFACT.stem}-{CATEGORY}-{MODE}{ARTIFACT.suffix}"))

    grid = METRO.grid()
    t0 = time.perf_counter()
    G = load_roads_graph()
    G = ox.project_graph(G, to_crs=grid.crs)
    G = add_travel_times(G, mode=MODE)
    # Walk only: see `symmetrise_for_mode`. This call was unconditional and correct only
    # because MODE above read "walk".
    G = symmetrise_for_mode(G, MODE)
    G.remove_nodes_from([n for n, d in G.degree() if d == 0])
    G, _comp = largest_component(G)
    restricted_edges = sum(1 for _u, _v, d in G.edges(data=True) if d.get("access_restricted"))
    cost_csr, time_csr, flag_csr, index = graph_to_cost_time_flag_csr(G)
    print(f"graph ready in {time.perf_counter() - t0:.0f}s: {G.number_of_edges():,} edges, "
          f"{restricted_edges:,} restricted", flush=True)

    places = gpd.read_parquet(ACCEPTED_PLACES).to_crs(grid.crs)
    sel = select_overture(places, CATEGORY)
    cen = sel.geometry.centroid
    nodes, dists = ox.nearest_nodes(G, cen.x.to_numpy(), cen.y.to_numpy(), return_dist=True)
    keep = np.asarray(dists, dtype=float) <= POI_SNAP_MAX_M
    dest_idx = sorted({index[n] for n, k in zip(nodes, keep) if k})

    seconds_n, selected_n, flagged_n = arrival_with_route_flag(
        cost_csr, time_csr, flag_csr, dest_idx=dest_idx)
    node_cost = arrival_seconds(cost_csr, dest_idx=dest_idx)
    reasons = node_reasons(seconds_n, ENGINES["own-graph"], search_bounded=False)
    idx = EdgeIndex.from_graph(G, index)

    report = {
        "what_this_is": ("step 8's disclosure aggregation: which published answers depend on a "
                         "restricted way. The owner's 2026-11-10 decision to keep the 120 s "
                         "penalty was conditional on disclosing this gap rather than pricing it "
                         "away"),
        "built": stamp(), "mode": MODE, "category": CATEGORY,
        "graph": {"edges": G.number_of_edges(), "restricted_edges": restricted_edges,
                  "destination_nodes": len(dest_idx)},
        "nodes": {"reachable": int(np.isfinite(seconds_n).sum()),
                  "reachable_with_a_restricted_route": int(flagged_n.sum())},
        "units": {},
        "which_unit_a_disclosure_figure_may_use": (
            "structures_at_their_published_cell. The product answers for a cell, so that is what a "
            "household is told; the coordinate figures are model sensitivity. Pass 46 F2 found the "
            "first version's headline built on the coordinate unit -- 8,033 of 78,627 at T=10 -- "
            "where the published cell gives 7,271 of 80,067, and 23,330 structures carry a "
            "different flag between the two"),
        "what_is_still_not_the_shipped_answer": (
            "even the published-cell figure is the SOURCE grid's. The browser receives a WGS84 "
            "re-tiling and MapLibre places it in Mercator, each of which moves the lookup again "
            "(see s3-5-browser-path). A flag plane IS now shipped in the layer bundle "
            "(published-v3, 2026-11-13), so these counts are no longer candidates for want "
            "of a format. They remain candidates for want of a reprojection: the browser's "
            "count is taken on the re-tiled plane, not this one, and no interface SHOWS a "
            "flagged answer yet -- the per-criterion card is unbuilt, so the decoder counts "
            "the disclosure and nothing displays it"),
        "the_statistic_this_does_not_compute": (
            "the SIGNED ERROR on restricted-route journeys. That needs walked journeys: this "
            "computes the denominator -- which answers are in the class -- and leaves the "
            "numerator empty. One walked journey found about 25 minutes against a published 13.5, "
            "so the known direction of the bias is OPTIMISTIC, but one journey is existence "
            "evidence and not a rate"),
    }

    # THREE populations, because they answer three different questions, and pass 46 F2 found the
    # headline answering the wrong one. `structures_at_their_own_coordinate` is model sensitivity;
    # `structures_at_their_published_cell` is what the product actually tells that household, and
    # is the only one a disclosure figure may be built on. Passes 44, 45 and 46 each found a claim
    # resting on the coordinate unit where the published unit was meant, so both are now always
    # computed and the published one leads.
    xs, ys = grid.cell_centers_xy()
    populations = {"grid_cells": (xs.ravel(), ys.ravel(), None)}
    ids, pts, _total = structure_population(
        METRO_DIR / "overture_buildings_accepted.parquet", grid)
    populations["structures_at_their_own_coordinate"] = (pts[:, 0], pts[:, 1], len(pts))
    col = np.clip(np.floor((pts[:, 0] - grid.x_min) / grid.cell_m), 0, grid.ncols - 1)
    row = np.clip(np.floor((grid.y_max - pts[:, 1]) / grid.cell_m), 0, grid.nrows - 1)
    populations["structures_at_their_published_cell"] = (
        grid.x_min + (col + 0.5) * grid.cell_m,
        grid.y_max - (row + 0.5) * grid.cell_m,
        len(pts))

    secs_grid = None
    for name, (px, py, count) in populations.items():
        secs, reason, lower = cell_arrival_with_provenance(
            idx, seconds_n, px, py, mode=MODE, max_access_m=MAX_ACCESS_M, horizon_s=HORIZON_S,
            node_reason=reasons, node_cost=node_cost)
        # The published journey's flag, resolved through the same branch choice the seconds came
        # from -- matched edge and network path both -- rather than from the nearest node.
        att_flag = cell_route_flag(
            idx, seconds_n, px, py, mode=MODE, max_access_m=MAX_ACCESS_M,
            # The SAME horizon the surface applies. With `cutoff_s=None` a cell past the
            # horizon kept a flag while its reason became BEYOND_HORIZON, so the disclosure
            # described a journey the layer does not publish -- 5,145 cells, caught by
            # `wire.encode_route_flag`'s invariant rather than by inspection.
            node_flag=flagged_n, node_cost=node_cost, cutoff_s=HORIZON_S)
        surf = Surface(mode=MODE, engine="own-graph", target=CATEGORY,
                       aggregation=CATEGORY_COST_SELECTED, horizon_s=HORIZON_S,
                       seconds=secs, reason=reason, min_possible_s=lower).validate()
        entry = {"population": int(count or len(px)), "thresholds": {}}
        for t_min in THRESHOLDS_MIN:
            v = evaluate(Criterion(label=f"g{t_min}", mode=MODE, target=CATEGORY,
                                   kind="category", threshold_s=float(t_min) * 60.0), surf)
            included = v == int(Verdict.INCLUDED)
            entry["thresholds"][str(t_min)] = {
                "included": int(included.sum()),
                "included_on_a_restricted_route": int((included & att_flag).sum()),
                "share_of_included": (float((included & att_flag).sum()) / float(included.sum())
                                      if included.sum() else None),
            }
        if name == "grid_cells":
            secs_grid = secs
        entry["answered_at_all"] = int(np.isfinite(secs).sum())
        entry["answered_on_a_restricted_route"] = int((np.isfinite(secs) & att_flag).sum())
        report["units"][name] = entry

    if args.write_raster:
        grid_flag = cell_route_flag(
            idx, seconds_n, xs.ravel(), ys.ravel(), mode=MODE, max_access_m=MAX_ACCESS_M,
            node_flag=flagged_n, node_cost=node_cost, cutoff_s=HORIZON_S
        ).reshape(grid.nrows, grid.ncols)
        path = V2 / "data" / "layers" / f"{STEM}_restricted_route.npy"
        # Nothing is written until the binding is earned; `write_flag_plane` owns that order.
        base_meta = {
            "built": stamp(), "mode": MODE, "category": CATEGORY,
            # Pass 48: the 5,145-cell defect WAS a horizon disagreement between this raster
            # and the surface it describes, and nothing recorded which horizon either used.
            # `export_published_layers.load_route_flag` now refuses a mismatch.
            "horizon_s": float(HORIZON_S),
            "answered": int(np.isfinite(secs_grid).sum()) if secs_grid is not None else None,
            "what_it_means": ("1 where the cost-optimal route behind this cell's published answer "
                              "uses an access-restricted way, counting both the matched edge the "
                              "point walks along and the network path beyond it. 0 where it does "
                              "not, AND where the cell has no published answer at all -- a zero "
                              "is not an assertion that a route is unrestricted, only that this "
                              "cell discloses nothing"),
            "restricted_edges_in_the_graph": restricted_edges,
            # Pass 48: these two counts were literals beside the variables holding them, so
            # a graph rebuild would have left the prose asserting the old numbers.
            "why_the_edge_count_is_not_this": (
                f"{restricted_edges:,} of {G.number_of_edges():,} walk edges are restricted, "
                "so an "
                "edge count is true everywhere and discloses nothing about any particular "
                "answer"),
        }
        # Pass 48 F3 is why a fingerprint is recorded at all: a flag plane cannot be validated
        # from its own contents, because a CLEAR flag asserts nothing. So the exporter checks
        # provenance instead and refuses a flag computed against different arrays.
        meta = write_flag_plane(
            path, grid_flag,
            stored_seconds=np.load(LAYERS_DIR / f"{STEM}.npy"),
            stored_reason=np.load(LAYERS_DIR / f"{STEM}_reason.npy"),
            recomputed=(np.asarray(secs_grid).reshape(grid.nrows, grid.ncols)
                        if secs_grid is not None else None),
            base_meta=base_meta, label=f"{STEM}.npy")
        print(f"\nwrote {path.name}: {meta['flagged']:,} of {meta['cells']:,} cells flagged")

    args.out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print_summary(report)
    print(f"\nwrote {args.out}")
    return 0


def print_summary(report: dict) -> None:
    g = report["graph"]
    print(f"\n{g['restricted_edges']:,} of {g['edges']:,} walk edges are restricted, which is why "
          f"an edge count discloses nothing")
    n = report["nodes"]
    print(f"nodes: {n['reachable']:,} reachable, "
          f"{n['reachable_with_a_restricted_route']:,} whose cost-optimal route uses a restricted "
          f"way ({n['reachable_with_a_restricted_route'] / max(n['reachable'], 1):.1%})")
    for name, entry in report["units"].items():
        print(f"\n{name}: {entry['population']:,} in the population, "
              f"{entry['answered_at_all']:,} answered, "
              f"{entry['answered_on_a_restricted_route']:,} of those on a restricted route")
        for t_min, row in entry["thresholds"].items():
            share = row["share_of_included"]
            print(f"  T={t_min:>2} min: {row['included']:>7,} included, "
                  f"{row['included_on_a_restricted_route']:>7,} of them on a restricted route"
                  + (f" ({share:.1%})" if share is not None else ""))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
