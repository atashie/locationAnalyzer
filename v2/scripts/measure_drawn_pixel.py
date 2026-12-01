"""What the page **draws**, against what the publication **says** — queue item 3, first half.

Codex pass 54 asked for this comparison in two steps rather than one: compare the **drawn** pixel
with the **published** pixel first, and only then trace that pixel back to the source grid.
Comparing the page straight against `GridSpec.cell_for_lonlat` folds the WGS84 re-tiling and
MapLibre's placement into one number, and `s3-5-export-regrid.json` has already measured the
re-tiling. So this script holds both grids fixed and changes only one thing: **which published row
is painted at a given latitude.**

The published raster's rows are linear in latitude. MapLibre draws a `canvas` source as a textured
quad whose four corners are placed in Web Mercator, so the texture row it samples is linear in
Mercator *y*. `measure_shipped_disclosure.mercator_rows` is the rule that produced the published
"131,571 structures shift by one row" figure, and this script imports that same function rather
than restating it, so what is tested here is the claim that was published.

**The displacement is sub-pixel, and that is why a naive probe would have found nothing.** At every
one of the 514 row *centres* the two rules agree exactly, so a browser probe aimed at cell centres
could not have failed — it would have reported agreement and established nothing. The disagreement
lives near row *boundaries*: the drawn texture is offset by up to 0.3656 of a row, about 36 m,
zero at the north and south edges of the footprint and largest in the middle.

**The household figure is not the row-index movement.** A row that moves is only visible if the
colour moves with it, so this reports, for each threshold, how many structures stand where the map
paints one verdict and the card states another — and reports the two directions separately,
because they are different harms:

* **painted excluded, card included** — a *false exclusion in the picture*. This is the one Codex
  pass 54 named as unexamined: a household discards a neighbourhood because it is outside the
  coloured area, and never opens a card there, so no explanation ever gets the chance to correct
  the colour.
* **painted included, card excluded** — a household is drawn in and then told out, which is
  visible to anyone who opens the card and so cannot silently remove a candidate.

Two controls, because a count like this must be able to come out zero and must be able to come out
large. The **null** control replaces the drawn rule with the published rule and must report zero
contradictions at every threshold; the **one-row** control shifts by a whole row and must report
many more than the real rule. A measurement that cannot do both is not measuring the displacement.

What this cannot establish: that MapLibre really places the quad this way. That is one browser
session, and the `probes` section is its predeclared oracle — written here, before any browser ran,
with the sensitive probes marked, because a probe at a cell centre is inert by construction.

    v2/.venv/Scripts/python.exe scripts/measure_drawn_pixel.py
    v2/.venv/Scripts/python.exe scripts/measure_drawn_pixel.py --layer own_triangle_grocery_walk \
        --out /tmp/grocery-drawn-pixel.json

**Which layer.** The layer the page OPENS with, from the bundle's own `default_on`, never a
constant: this script named `own_triangle_grocery_walk` in a string for nine days after the
default moved to `own_triangle_supermarket_walk` on 2026-11-22, and went on reporting household
exposure for a layer nobody sees unless they tick it. `--layer` makes the other layers measurable
on TODAY's planes; it does not reproduce a figure published from an earlier bundle.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
from pyproj import Transformer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from measure_shipped_disclosure import mercator_rows                     # noqa: E402
from locfinder import wire                                               # noqa: E402
from locfinder.measure.frames import structure_population                # noqa: E402
from locfinder.metros import get_metro                                   # noqa: E402
from locfinder.status import Outcome                                     # noqa: E402

V2 = pathlib.Path(__file__).resolve().parents[1]
LAYERS = V2 / "data" / "layers"
PUBLISHED = V2 / "spikes" / "g3-render" / "fixtures" / "published"
METRO = get_metro()
ARTIFACT = V2.parent / "docs" / "experiments" / "s3-10-drawn-pixel.json"


def manifest() -> dict:
    return json.loads((PUBLISHED / "manifest.json").read_text(encoding="utf-8"))


def measured_layer(man: dict, layer_id: str | None = None) -> dict:
    """The layer this measurement is about: the one the page opens with, or a named one.

    **This was a constant, and the constant drifted.** It read `own_triangle_grocery_walk` from
    the day the bundle carried one layer. The ask-7 republish of 2026-11-22 moved the default to
    `own_triangle_supermarket_walk`; nothing compared the two, so a measurement whose entire
    subject is the picture a household gets went on describing a layer nobody sees unless they
    tick it. `wire.opening_layer` is the page's own rule, checked against `card.js` under node.

    `layer_id` is here so the earlier figures stay reproducible: a published number should not
    become unrecomputable because the default moved.
    """
    if layer_id is None:
        return wire.opening_layer(man)
    found = next((l for l in man["layers"] if l["id"] == layer_id), None)
    if found is None:
        raise SystemExit(f"no layer {layer_id!r} in the manifest; it carries "
                         + ", ".join(l["id"] for l in man["layers"]))
    return found


def thresholds_for(default_min: int | float) -> tuple[int | float, ...]:
    """The sweep, with the slider's opening minute first.

    It leads because it is the number a household meets before touching anything, and the rest
    are the published sweep. Deduplicated: when the opening minute is already one of them, a
    repeat would report the same column twice and read as two agreeing measurements.
    """
    rest = [t for t in (10, 15, 25, 45) if t != default_min]
    return (default_min, *rest)
#: The QUERY coordinate of `band15min_pass-03` in
#: `docs/experiments/audit/triangle-grocery-walk-chapelhill.csv`: `query_lon`/`query_lat`, which
#: is the centre of the UTM cell the journey was computed for. **Not its row/col columns**, which
#: index the UTM `GridSpec` and not this raster.
#:
#: **It is not a door** -- Codex pass 55, F4. This was called `WALKED_DOOR` for a day. That row's
#: `start_lon` and `start_lat` are blank: no door has ever been recorded for this journey, and
#: recording one is the entire point of the re-walk. Calling a query point a door would have let
#: the next walk claim a provenance it does not have.
WALKED_QUERY_LON, WALKED_QUERY_LAT = -79.062476, 35.902334

#: The layer the recorded walk belongs to. `band15min_pass-03` was computed and walked for the
#: GROCERY layer, so on any other layer the card at that coordinate is about a different journey
#: and the probe there is a located cell centre rather than a check against a walk.
WALKED_LAYER = "own_triangle_grocery_walk"

#: What `worker.js` paints for each outcome: included is translucent blue, unknown is a uniform
#: grey tint, excluded is fully transparent and shows the basemap. The names are the words a report
#: may use; the bytes are in `worker.js` (`PX_IN`, `PX_NODATA`, `PX_OUT`).
PAINT = {int(Outcome.PASS): "blue (included)",
         int(Outcome.FAIL): "transparent (excluded)",
         int(Outcome.UNKNOWN): "grey tint (unknown)"}

OUTCOME_NAME = {int(Outcome.PASS): "PASS", int(Outcome.FAIL): "FAIL",
                int(Outcome.UNKNOWN): "UNKNOWN"}

STATUS_NAME = {wire.OK: "OK", wire.OFF_NETWORK: "OFF_NETWORK",
               wire.BEYOND_HORIZON: "BEYOND_HORIZON", wire.NO_PATH: "NO_PATH",
               wire.LAYER_UNKNOWN: "LAYER_UNKNOWN", wire.OUTSIDE: "OUTSIDE",
               wire.UNKNOWN_CAUSE: "UNKNOWN_CAUSE"}

#: `worker.js`'s three pixels. One per outcome, and nothing depends on where the cell is.
PX_IN = [24, 119, 242, 150]
PX_NODATA = [60, 60, 60, 64]
PX_OUT = [0, 0, 0, 0]


def paint_rgba(code: int) -> list[int]:
    """The exact RGBA `worker.js` writes for one cell, so the probe compares bytes and not words.

    **This took `(row, col)` until 2026-11-16, and dropping them is the point.** An unknown cell
    used to be hatched by cell index — `((row + col) & 7) < 2` carried the grey and the rest was
    left transparent — so three quarters of the unknown cells were painted the same bytes as an
    excluded one, and the expectation could only be computed with the phase. `worker.js` now paints
    every unknown cell alike, so the pixel is a function of the outcome and of nothing else.

    That makes the three outcomes **pairwise distinct in the drawn bytes** for the first time,
    which is what the `the_outcome_contradicts_the_card` / `the_colour_contradicts_the_card`
    equality below now rests on.
    """
    if code == int(Outcome.PASS):
        return list(PX_IN)
    if code == int(Outcome.FAIL):
        return list(PX_OUT)
    return list(PX_NODATA)


def mercator_y(lat: np.ndarray) -> np.ndarray:
    """Web Mercator *y*, up to the affine scaling the quad's corners cancel out."""
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def published_rows(lat: np.ndarray, north: float, south: float, nrows: int) -> np.ndarray:
    """The row the publication assigns, and the row the card names.

    This is `cellForLonLat` in `card.js` restated independently from the format's own definition —
    rows linear in latitude over `bounds_wgs84` — so that the browser's answer is compared against
    the specification rather than against itself.
    """
    return np.floor((north - lat) / (north - south) * nrows).astype(np.int64)


def displacement(north: float, south: float, nrows: int, samples: int = 200_001) -> dict:
    """The sub-row offset profile, and the check that the rule under test is the published one."""
    lat = np.linspace(south, north, samples)
    yn, ys = mercator_y(np.array([north]))[0], mercator_y(np.array([south]))[0]
    cont_drawn = (yn - mercator_y(lat)) / (yn - ys) * nrows
    cont_pub = (north - lat) / (north - south) * nrows
    offset = cont_drawn - cont_pub

    # The rule under test must be the one the published figure used, not a restatement of it.
    inner = lat[1:-1]
    mine = np.floor((yn - mercator_y(inner)) / (yn - ys) * nrows).astype(np.int64)
    theirs = mercator_rows(inner, north, south, nrows)
    if not np.array_equal(mine, theirs):
        raise SystemExit("the local Mercator row rule disagrees with "
                         "measure_shipped_disclosure.mercator_rows, so this script would be "
                         "testing a different claim from the one that was published")

    row_centres = np.arange(nrows)
    lat_centres = north - (row_centres + 0.5) * (north - south) / nrows
    centre_drawn = mercator_rows(lat_centres, north, south, nrows)
    worst = int(np.argmax(np.abs(offset)))
    row_m = (north - south) / nrows * 111_320.0
    return {
        "what_moves": ("which published ROW is painted at a latitude. Columns do not move at all: "
                       "Mercator x is linear in longitude, so the column the page draws and the "
                       "column it names are the same column"),
        "max_offset_rows": round(float(abs(offset[worst])), 4),
        "max_offset_metres": round(float(abs(offset[worst])) * row_m, 2),
        "at_latitude": round(float(lat[worst]), 6),
        "sign": ("positive offset means the colour painted at a latitude belongs to a cell FURTHER "
                 "SOUTH than the one the card names, so the coloured picture sits north of where "
                 "the publication puts it"),
        "offset_at_latitude": {f"{v:.3f}": round(float(offset[np.argmin(abs(lat - v))]), 4)
                               for v in (35.70, 35.75, 35.80, 35.85, 35.925, 36.00, 36.05,
                                         36.10, 36.15)},
        "share_of_the_latitude_span_over_quarter_row": round(float((abs(offset) > 0.25).mean()), 4),
        "row_centres_where_the_two_rules_disagree": int((centre_drawn != row_centres).sum()),
        "why_that_is_zero_and_matters": (
            "at every row centre the two rules name the same row, so a browser probe aimed at cell "
            "centres cannot fail. It would report agreement at all 514 rows and establish nothing. "
            "The probes below are placed near row boundaries for exactly this reason"),
        "one_row_in_metres": round(float(row_m), 2),
    }


def exposure(outcomes: dict[int, np.ndarray], value: np.ndarray, rows_pub: np.ndarray,
             rows_drawn: np.ndarray, col: np.ndarray) -> dict:
    """Per threshold: how often the colour drawn under a structure contradicts its own card."""
    out: dict[str, dict] = {}
    for t_min, outcome in outcomes.items():
        card = outcome[rows_pub, col]
        seen = outcome[rows_drawn, col]
        pair = {}
        for a, an in OUTCOME_NAME.items():
            for b, bn in OUTCOME_NAME.items():
                if a == b:
                    continue
                n = int(((seen == a) & (card == b)).sum())
                if n:
                    pair[f"painted_{an}_card_{bn}"] = n
        out[str(t_min)] = {
            "structures_compared": int(len(rows_pub)),
            "rows_that_move": int((rows_drawn != rows_pub).sum()),
            # This counts OUTCOME disagreement. Codex pass 55, F8, found the two names below
            # described different quantities while holding the same number: an UNKNOWN cell off
            # the hatch stripe was painted exactly like a FAIL, so some pairs were the same pixel
            # and shifting the hatch could change a pixel without changing an outcome. It reported
            # 127 of the 5,801 with identical source RGBA, 134 same-outcome-but-different-pixel,
            # and 5,808 with any RGBA difference -- cited, not reproduced, because my own attempt
            # compared a row against itself and returned zeros.
            #
            # **That gap closed on 2026-11-16 when the hatch became a uniform tint.** Every
            # outcome now paints a distinct pixel, so outcome disagreement and colour disagreement
            # are the same set rather than two sets with one count. The two field names below are
            # finally synonyms rather than a known inaccuracy kept for compatibility. The 2,771
            # PASS-to-FAIL figure was never affected: those two always painted differently.
            "the_outcome_contradicts_the_card": int((seen != card).sum()),
            "the_colour_contradicts_the_card": int((seen != card).sum()),
            "why_both_names": "the second is the old name, kept so a reader of an earlier "
                              "quotation finds the same number. It was never a colour count",
            "painted_excluded_card_included": int(((seen == int(Outcome.FAIL))
                                                   & (card == int(Outcome.PASS))).sum()),
            "painted_included_card_excluded": int(((seen == int(Outcome.PASS))
                                                   & (card == int(Outcome.FAIL))).sum()),
            "every_direction": pair,
            "and_the_minute_differs": int((value[rows_drawn, col]
                                           != value[rows_pub, col]).sum()),
        }
    return out


def sensitive_probe(row: int, outcome: np.ndarray, north: float, south: float, nrows: int,
                    ncols: int, margin: int = 50) -> tuple[float, int] | None:
    """A latitude inside published `row` whose drawn row is `row + 1`, and a column where that
    changes the verdict. Returns `(lat, col)`, or None if this row offers no such column.

    The latitude sits a tenth of a row above `row`'s southern edge, which is inside `row` by the
    published rule and inside `row + 1` by the drawn rule wherever the offset exceeds 0.1 rows.
    """
    row_h = (north - south) / nrows
    lat = north - (row + 1) * row_h + 0.1 * row_h
    if int(published_rows(np.array([lat]), north, south, nrows)[0]) != row:
        return None
    if int(mercator_rows(np.array([lat]), north, south, nrows)[0]) != row + 1:
        return None
    here, below = outcome[row], outcome[row + 1]
    inner = slice(margin, ncols - margin)
    cols = np.where(here[inner] != below[inner])[0] + margin
    if not len(cols):
        return None
    # **Prefer the included/excluded edge.** Any disagreement between the two rows would prove the
    # displacement, but blue against transparent is the edge a household reads as "this
    # neighbourhood is in or out", and tint against transparent is not. (Before 2026-11-16 the
    # unknown side of such an edge was often not drawn at all.) Taking the first
    # disagreeing column instead put all three probes in the off-network fringe at the western
    # edge, where the contradiction is real and the decision is not.
    pf = {int(Outcome.PASS), int(Outcome.FAIL)}
    best = [c for c in cols if {int(here[c]), int(below[c])} == pf]
    return float(lat), int((best or list(cols))[0])


def inert_probe(outcome: np.ndarray, nrows: int, ncols: int) -> tuple[int, int] | None:
    """A cell whose neighbours above and below agree with it, so the probe must find agreement."""
    agree = ((outcome[1:-1] == outcome[:-2]) & (outcome[1:-1] == outcome[2:])
             & (outcome[1:-1] == int(Outcome.PASS)))
    rows, cols = np.where(agree[200:300, 100:ncols - 100])
    if not len(rows):
        return None
    return int(rows[0]) + 201, int(cols[0]) + 100


def shared_node_probe(dest: np.ndarray, records: list, outcome: np.ndarray, nrows: int,
                      ncols: int, margin: int = 50) -> tuple[int, int] | None:
    """A cell whose destination is a node carrying MORE THAN ONE place.

    `destinationText` in `card.js` names every place on the node when there is more than one, and
    that sentence has to be read in a browser at least once or it is prose nobody has seen. On
    the grocery layer a boundary probe happened to land on such a node; on the supermarket layer
    none did, and a selftest that pinned the shop's name failed rather than the gap being noticed.

    Prefers a PASS, because a household reading "2 places at this junction" on a spot the map
    paints them INTO is the case the sentence was written for, and takes the lowest minute among
    those so the cell is comfortably inside rather than on a verdict edge.
    """
    shared = {i for i, rec in enumerate(records) if (rec.get("place_count") or 0) > 1}
    if not shared:
        return None
    inner = (slice(margin, nrows - margin), slice(margin, ncols - margin))
    rows, cols = np.where(np.isin(dest[inner], sorted(shared)))
    if not len(rows):
        return None
    rows, cols = rows + margin, cols + margin
    passing = outcome[rows, cols] == int(Outcome.PASS)
    if passing.any():
        rows, cols = rows[passing], cols[passing]
    return int(rows[0]), int(cols[0])


def destination_record(records: list, di: int) -> dict | None:
    """What the card has to name, straight from the side table the plane indexes.

    A destination is a node and not a shop: `destinationText` in `card.js` names every place on
    the node when there is more than one, so the oracle predeclares the list and the count rather
    than a single name it would have had to choose.
    """
    if di == 65535 or di >= len(records):
        return None
    rec = records[di]
    return {"ordinal": rec.get("ordinal"), "place_count": rec.get("place_count"),
            "place_names": [p.get("name") for p in rec.get("places", []) if p.get("name")]}


def build_probes(man: dict, layer: dict, value: np.ndarray, status: np.ndarray,
                 flag: np.ndarray, dest: np.ndarray, dest_records: list,
                 outcome: np.ndarray) -> list[dict]:
    """The predeclared oracle for the browser session, written before any browser ran.

    `layer` is here for one probe only: whether the cell with a recorded walk behind it is a
    check against that walk depends on which layer is being measured, and overstating that is
    the mistake this probe has already made once.
    """
    nrows, ncols = man["nrows"], man["ncols"]
    west, south, east, north = man["bounds_wgs84"]
    row_h, col_w = (north - south) / nrows, (east - west) / ncols
    probes: list[dict] = []

    def add(pid: str, why: str, lon: float, lat: float, sensitive: bool) -> None:
        rec: dict = {"id": pid, "why": why, "lon": round(lon, 7), "lat": round(lat, 7),
                     "sensitive": sensitive}
        inside = (west <= lon < east) and (south < lat <= north)
        if not inside:
            rec["expected_card"] = {"outside": True}
            rec["expected_published_cell"] = None
            probes.append(rec)
            return
        r = int(published_rows(np.array([lat]), north, south, nrows)[0])
        c = int(np.floor((lon - west) / (east - west) * ncols))
        d = int(np.clip(mercator_rows(np.array([lat]), north, south, nrows), 0, nrows - 1)[0])
        di = int(dest[r, c])
        rec["expected_published_cell"] = {"row": r, "col": c}
        rec["expected_drawn_row"] = d
        rec["expected_drawn_minus_published"] = d - r
        rec["expected_card"] = {
            "value_byte": int(value[r, c]),
            "status_byte": int(status[r, c]),
            "status_name": STATUS_NAME.get(int(status[r, c]), "?"),
            "route_flag_byte": int(flag[r, c]),
            "destination_index": None if di == 65535 else di,
            "destination": destination_record(dest_records, di),
            "outcome": OUTCOME_NAME[int(outcome[r, c])],
            "paint_of_the_cell_the_card_names": PAINT[int(outcome[r, c])],
            "rgba_of_the_cell_the_card_names": paint_rgba(int(outcome[r, c])),
        }
        rec["expected_paint_under_the_pointer"] = PAINT[int(outcome[d, c])]
        rec["expected_rgba_under_the_pointer"] = paint_rgba(int(outcome[d, c]))
        rec["expected_outcome_under_the_pointer"] = OUTCOME_NAME[int(outcome[d, c])]
        rec["the_picture_contradicts_the_card_here"] = bool(outcome[d, c] != outcome[r, c])
        probes.append(rec)

    # Corners, half a cell inside, because a relative invariant cannot see an absence and the
    # corners are where an off-by-one placement is cheapest to see.
    for pid, lon, lat in (("corner_nw", west + col_w / 2, north - row_h / 2),
                          ("corner_ne", east - col_w / 2, north - row_h / 2),
                          ("corner_sw", west + col_w / 2, south + row_h / 2),
                          ("corner_se", east - col_w / 2, south + row_h / 2)):
        add(pid, "a footprint corner, half a cell inside; the offset is near zero at the north and "
                 "south edges, so these probes test the placement of the quad and not the stretch",
            lon, lat, sensitive=False)

    # The one cell with a real-world observation behind it.
    #
    # **This read `west + (129 + 0.5) * col_w, north - (286 + 0.5) * row_h` until 2026-11-16, and
    # that is a different place.** The audit sheet's (286, 129) indexes the UTM `GridSpec` the
    # pipeline computes on. The published raster is a WGS84 lon/lat grid with its own indexing and
    # happens to have a cell (286, 129) too, about 400 m away, and the sheet's own lon/lat columns
    # were sitting right there unused.
    #
    # The two cells say different things, which is why this mattered: published (286, 129) is
    # 24 minutes, FAIL at every threshold the page offers, no restricted route, "Seal The
    # Seasons". The walked cell is 14 minutes, PASS at 15, route flag set, "Hill's Family Asian
    # Markets" -- which is the sheet's own recorded destination. So the probe's card was a card
    # about somewhere else, while its own text called it "the one a person can check against a
    # walk". Found by reading the page before the re-walk, which is what that reading was for.
    walked_row = int(published_rows(np.array([WALKED_QUERY_LAT]), north, south, nrows)[0])
    walked_col = int(np.floor((WALKED_QUERY_LON - west) / (east - west) * ncols))
    this_is_the_walked_layer = layer["id"] == WALKED_LAYER
    provenance = (
        "present because its card is the one a person can check against a walk"
        if this_is_the_walked_layer else
        f"**the recorded walk is NOT about this layer.** band15min_pass-03 was computed and "
        f"walked for {WALKED_LAYER}, and this measurement is of {layer['id']}, so the card here "
        f"names a different journey to a different kind of shop and nothing about it has been "
        f"checked on foot. The probe stays as a LOCATED cell centre -- a second inert control, "
        f"at a coordinate this project knows the ground truth of for one layer")
    add("the_walked_cell_location",
        f"the centre of published cell ({walked_row}, {walked_col}), which is the cell containing "
        f"the QUERY COORDINATE of band15min_pass-03 ({WALKED_QUERY_LON}, {WALKED_QUERY_LAT}) -- "
        f"the centre of the UTM cell that journey was computed for, not a recorded door: that "
        f"row's start_lon and start_lat are blank. A cell centre, so it is inert for the "
        f"displacement. {provenance}. NOT published cell (286, 129): that index pair is the UTM "
        f"grid's, this probe read it as this raster's until 2026-11-16, and they are about 400 m "
        f"apart. **Called `the_walked_cell` until 2026-12-01**, which was a name that claimed a "
        f"provenance on every layer while the walk belongs to one",
        west + (walked_col + 0.5) * col_w, north - (walked_row + 0.5) * row_h, sensitive=False)

    # The probes that can actually fail.
    for label, row in (("north", 100), ("mid", 257), ("south", 420)):
        found = sensitive_probe(row, outcome, north, south, nrows, ncols)
        if found is None:
            continue
        lat, c = found
        add(f"boundary_{label}",
            f"a tenth of a row above the southern edge of published row {row}, at a column where "
            f"rows {row} and {row + 1} differ in verdict. The card must name row {row} while the "
            f"pixel under the pointer is painted from row {row + 1}: this is the probe that can "
            f"fail, and it is where a household could be shown the wrong colour",
            west + (c + 0.5) * col_w, lat, sensitive=True)

    found = shared_node_probe(dest, dest_records, outcome, nrows, ncols)
    if found is not None:
        r, c = found
        rec = dest_records[int(dest[r, c])]
        names = [p.get("name") for p in rec.get("places", []) if p.get("name")]
        add("shared_destination_node",
            f"the centre of published cell ({r}, {c}), whose nearest destination is ONE node "
            f"carrying {rec.get('place_count')} places ({', '.join(names)}). A cell centre, so "
            f"it is inert for the displacement; it is here for the sentence rather than the "
            f"geometry. `destinationText` in card.js names every place on a shared node, and on "
            f"this layer no other probe lands on one -- 15 of the destination records carry more "
            f"than one place and the probe set missed all of them until 2026-12-01, so that "
            f"sentence had never been read in a browser on the layer households open",
            west + (c + 0.5) * col_w, north - (r + 0.5) * row_h, sensitive=False)

    found = inert_probe(outcome, nrows, ncols)
    if found is not None:
        r, c = found
        add("inert_interior",
            "a cell centre whose rows above and below agree with it, so this probe MUST report "
            "agreement. It is the control on the sensitive ones: if it also disagrees, the "
            "comparison is broken rather than the placement",
            west + (c + 0.5) * col_w, north - (r + 0.5) * row_h, sensitive=False)

    add("outside_west", "a longitude west of the footprint; the card must say the pointer is "
                        "outside the published area and must not name a cell",
        west - col_w, north - row_h * 100, sensitive=False)
    add("outside_north", "a latitude north of the footprint, which is the half-open edge the "
                         "published rule includes and excludes differently from the southern one",
        west + col_w * 100, north + row_h, sensitive=False)
    return probes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=ARTIFACT)
    ap.add_argument("--layer", default=None,
                    help="measure this layer instead of the one the page opens with; the earlier "
                         "figures were for own_triangle_grocery_walk")
    args = ap.parse_args(argv)

    man = manifest()
    nrows, ncols = man["nrows"], man["ncols"]
    west, south, east, north = man["bounds_wgs84"]
    entry = measured_layer(man, args.layer)
    stem = entry["id"]
    opening = wire.opening_layer(man)
    # **What the page HOLDS, not what the function returns.** `card.js::layerOpeningThreshold`
    # answers, and then `app.js` puts the answer in a range input that sanitises it, and every
    # verdict on screen is computed from the sanitised value. Review finding C3: five of eight
    # published values diverge, so measuring at the function's answer would measure a minute the
    # page cannot show. The bounds come out of `app.js` rather than being restated here.
    bounds = wire.slider_bounds(
        (PUBLISHED.parents[1] / "app.js").read_text(encoding="utf-8"))
    declared_min = wire.opening_threshold_min(entry)
    page_default_min = wire.opening_slider_min(entry, **bounds)
    thresholds_min = thresholds_for(page_default_min)

    def plane(key: str, dtype=np.uint8) -> np.ndarray:
        return np.frombuffer((PUBLISHED / entry[key]).read_bytes(),
                             dtype=dtype).reshape(nrows, ncols)

    value, status, flag = plane("value_file"), plane("status_file"), plane("flag_file")
    dest = plane("dest_file", np.dtype("<u2"))
    table = json.loads((PUBLISHED / entry["dest_table"]).read_text(encoding="utf-8"))
    records = table["destinations"] if isinstance(table, dict) else table

    outcomes = {t: np.asarray(wire.outcome_planes(value, status, threshold_min=t,
                                                  horizon_s=entry["horizon_s"]))
                for t in thresholds_min}

    grid = METRO.grid()
    _ids, pts, _total = structure_population(
        LAYERS.parent / METRO.name / "overture_buildings_accepted.parquet", grid)
    lon, lat = Transformer.from_crs(grid.crs, "EPSG:4326", always_xy=True).transform(
        pts[:, 0], pts[:, 1])
    col = np.floor((lon - west) / (east - west) * ncols).astype(np.int64)
    r_pub = published_rows(lat, north, south, nrows)
    inside = (col >= 0) & (col < ncols) & (r_pub >= 0) & (r_pub < nrows)
    col, r_pub, lat_in = col[inside], r_pub[inside], lat[inside]
    r_drawn = np.clip(mercator_rows(lat_in, north, south, nrows), 0, nrows - 1)

    report = {
        "what_this_is": ("the DRAWN pixel against the PUBLISHED pixel, which is the first of the "
                         "two steps Codex pass 54 asked be kept apart. Both grids are the shipped "
                         "514 x 643 raster; the only thing that changes is which row MapLibre "
                         "paints at a latitude"),
        "published": {"encoding": man["encoding"], "nrows": nrows, "ncols": ncols,
                      "bounds_wgs84": man["bounds_wgs84"], "layer": stem,
                      "layer_label": entry.get("label")},
        "which_layer_and_why": {
            "measured": stem,
            "the_page_opens_with": opening["id"],
            "is_the_layer_a_household_meets_first": stem == opening["id"],
            "how_that_is_decided": ("`wire.opening_layer`, which is `card.js::layerOpensOn` -- "
                                    "`default_on !== false` -- and the two are compared under "
                                    "node by tests/test_browser_conformance.py"),
            "why_it_matters": ("this file was pinned to own_triangle_grocery_walk by a string "
                               "constant. The ask-7 republish of 2026-11-22 moved the page's "
                               "default to own_triangle_supermarket_walk and nothing compared "
                               "the two, so every figure below described a layer no household "
                               "sees unless they tick it. Ask 26, answered `rerun both "
                               "headlessly` on 2026-12-01"),
        },
        "page_default_threshold_min": page_default_min,
        "where_that_threshold_comes_from": {
            "the_rule": ("`wire.opening_slider_min`: `card.js::layerOpeningThreshold` answers "
                         "first -- this layer's own `default_threshold_min` when it publishes a "
                         "finite number, else the mode's default -- and then `app.js` assigns "
                         "that to a range input which SANITISES it, and every verdict on screen "
                         "is computed from the sanitised value"),
            "what_the_function_returns": declared_min,
            "what_the_slider_holds": page_default_min,
            "the_sliders_bounds_read_from_app_js": bounds,
            "why_two_numbers": ("they differ for five of eight published values -- 0 and -5 "
                                "arrive as 1, 12.5 as 13, 61 and 90 as 60, measured in Chrome. "
                                "Measuring at the function's answer would measure a minute the "
                                "page cannot show. Review finding C3; this was the literal 20 "
                                "until ask 26, a second constant that drifted the way the layer "
                                "did, and then the function's answer for half a day"),
        },
        "displacement": displacement(north, south, nrows),
        "structures": {"total": int(len(pts)), "inside_the_published_bounds": int(inside.sum()),
                       "omitted": int((~inside).sum())},
        "exposure": exposure(outcomes, value, r_pub, r_drawn, col),
        "controls": {
            "null": {
                "what_it_proves": ("that the contradictions are produced by the displacement and "
                                   "not by the comparison. The drawn rule is replaced by the "
                                   "published rule, so every count must be zero"),
                "result": exposure(outcomes, value, r_pub, r_pub, col),
            },
            "one_row": {
                "what_it_proves": ("that the comparison can report a large number, so a small one "
                                   "is a finding rather than an inert check. The drawn rule is "
                                   "shifted by a whole row"),
                "result": exposure(outcomes, value, r_pub,
                                   np.clip(r_pub + 1, 0, nrows - 1), col),
            },
        },
        "probes": build_probes(man, entry, value, status, flag, dest, records,
                              outcomes[page_default_min]),
        "what_this_establishes": (
            "that the picture the page draws is displaced from the publication it draws, by up to "
            "0.37 of a row, and how many structures stand where that displacement puts a colour "
            "that contradicts their own card"),
        "what_this_does_not_establish": (
            "that MapLibre places the quad this way. The rule is read off the canvas-source "
            "contract and matches the one behind the published 131,571 figure, and no browser had "
            "confirmed it when this was written. One did on 2026-11-15 -- eleven probes, "
            "zero disagreements, s3-11-browser-placement.json. The `probes` section is that session's oracle, and the sensitive probes "
            "are the ones that can fail. It also says nothing about the source grid: that step is "
            "s3-5-export-regrid.json, and pass 54's point is that folding the two together would "
            "hand a correct measurement the wrong interpretation. And one further step is left "
            "out on purpose: the raster is drawn at SCREEN resolution with nearest resampling, so "
            "which texel a screen pixel takes depends on the zoom -- at the opening fit the "
            "footprint is about 620 pixels tall for 514 rows, so a screen pixel spans more than a "
            "row and adds a quantisation of its own. The figures here are the zoom-independent "
            "part: the colour the placement assigns at a structure's exact latitude. Rolling the "
            "zoom in would be the same conflation in a smaller form"),
    }

    null = report["controls"]["null"]["result"]
    for t, rec in null.items():
        if rec["the_colour_contradicts_the_card"]:
            raise SystemExit(f"the null control reports {rec['the_colour_contradicts_the_card']} "
                             f"contradictions at {t} minutes, so the comparison is broken")
    for t in map(str, thresholds_min):
        real = report["exposure"][t]["the_colour_contradicts_the_card"]
        shifted = report["controls"]["one_row"]["result"][t]["the_colour_contradicts_the_card"]
        if shifted <= real:
            raise SystemExit(f"the one-row control reports {shifted} against the real rule's "
                             f"{real} at {t} minutes, so this comparison is not sensitive to the "
                             f"displacement it claims to measure")
    if not any(p.get("sensitive") for p in report["probes"]):
        raise SystemExit("no sensitive probe was found, so the browser session would have nothing "
                         "that could fail")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    d = report["displacement"]
    print(f"wrote {args.out.name}")
    print(f"  layer: {stem} ({entry.get('label')}), "
          f"{'the one the page opens with' if stem == opening['id'] else 'NOT the opening layer'}"
          f"; slider opens at {page_default_min} min")
    print(f"  displacement: up to {d['max_offset_rows']} rows "
          f"({d['max_offset_metres']} m) at lat {d['at_latitude']}; "
          f"{d['row_centres_where_the_two_rules_disagree']} of {nrows} row centres disagree")
    for t in map(str, thresholds_min):
        e = report["exposure"][t]
        print(f"  {t:>2} min: {e['rows_that_move']:,} structures read a moved row; "
              f"{e['the_colour_contradicts_the_card']:,} see a colour that contradicts the card "
              f"({e['painted_excluded_card_included']:,} painted out but included, "
              f"{e['painted_included_card_excluded']:,} painted in but excluded)")
    print(f"  probes: {len(report['probes'])}, "
          f"{sum(1 for p in report['probes'] if p.get('sensitive'))} of them able to fail")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
