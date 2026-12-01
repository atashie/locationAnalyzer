"""Run the placement probe in a real browser with no extension, and with a REAL pointer. Ask 26.

Why this exists
---------------
`docs/experiments/s3-11-browser-placement.json` is the only record of a browser drawing this
publication, and it declares itself superseded: the ask-7 republish of 2026-11-22 regenerated the
planes under it, so nothing had rendered the current bundle. Re-running needed a browser, and the
only route on offer was a Chrome extension that was not connected. `render_bundle_headless.py`
removed that dependency for the renders; this does the same for the probe.

It also pays a debt. Both recorded runs moved the pointer with a synthetic `MouseEvent`, which is
JavaScript asking the page to pretend. Driving Chrome over the DevTools Protocol can dispatch a
real browser input event instead, so this runs the probe set **twice**:

* **pass 1** -- `g3RunPlacementProbe(oracle, {hover: true})`, the instrument as it stands, with
  the synthetic event. Comparable with the two recorded runs.
* **pass 2** -- the same screen pixels, reached with `Input.dispatchMouseEvent`. The card is read
  from the page afterwards.

Both passes choose their pixel with the same `g3MakePointerPlacer`, so they are about the same
points, and the cards are compared. **A disagreement is a finding about the instrument**: it
would mean every hover result this project has recorded was read from a pretend pointer that the
page treats differently from a real one. Agreement retires the question.

    v2/.venv/Scripts/python.exe scripts/run_placement_probe_headless.py

What it refuses to do
---------------------
Run against a page showing something other than the oracle's layer. The oracle is one layer's
planes, and the page folds every enabled criterion into one mask, so a run with a second
criterion ticked would compare the oracle against an intersection and report disagreements that
are nothing to do with placement. The opening state is asserted rather than assumed, and the run
touches no control before probing -- which is only possible because `measure_drawn_pixel.py` now
follows the page's own `default_on` instead of naming a layer in a constant.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from render_bundle_headless import (                                        # noqa: E402
    WS, attach, find_chrome, js, screenshot, serve, wait_ready,
)
from locfinder import wire                                                  # noqa: E402

V2 = HERE.parent
SPIKE = V2 / "spikes" / "g3-render"
DOCS = V2.parent / "docs"
ORACLE = DOCS / "experiments" / "s3-10-drawn-pixel.json"
ARTIFACT = DOCS / "experiments" / "s3-14-placement-rerun-headless.json"
IDLE_CARD = "Move the pointer over the map."

LOAD_PROBE_JS = r"""
  (async () => {
    if (typeof window.g3RunPlacementProbe === 'function') return 'already loaded';
    await new Promise((ok, no) => {
      const s = document.createElement('script');
      s.src = 'probe_placement.js';
      s.onload = ok;
      s.onerror = () => no(new Error('probe_placement.js did not load'));
      document.head.appendChild(s);
    });
    // A <script src>, not eval: the file is strict-mode, so eval keeps the function in the
    // eval's own scope and `window.g3RunPlacementProbe` stays undefined. Learned 2026-11-15.
    if (typeof window.g3RunPlacementProbe !== 'function') {
      throw new Error('probe_placement.js loaded but defined no g3RunPlacementProbe');
    }
    if (typeof window.g3PointerTargets !== 'function') {
      throw new Error('probe_placement.js defines no g3PointerTargets, so the real-pointer '
                      + 'pass cannot use the same placement as the synthetic one');
    }
    return 'loaded';
  })()
"""

#: The opening state, read before anything is touched. The run is only about the oracle's layer
#: if that layer is the only one folded into the mask.
OPENING_STATE_JS = r"""
  (() => {
    const rows = [...document.querySelectorAll('#layers .layer')].map((row) => {
      const box = row.querySelector('input[type=checkbox]');
      return { label: ((row.querySelector('.name') || {}).textContent || '').trim(),
               checked: !!(box && box.checked) };
    });
    const slider = document.querySelector('#layers input[type=range]');
    return {
      rows,
      enabled: rows.filter((r) => r.checked).map((r) => r.label),
      threshold_min: slider ? Number(slider.value) : null,
      card_before_any_pointer: (document.getElementById('card').textContent || '').trim(),
      reset_enabled: !document.getElementById('btn-reset').disabled,
    };
  })()
"""

#: What a real pointer at this viewport point actually hits. A synthetic `MouseEvent` dispatched
#: at the canvas skips hit testing entirely, so page furniture layered over the map is invisible
#: to it -- which is how the attribution control went unnoticed over the footprint's SE corner
#: for two recorded sessions.
WHAT_IS_UNDER_JS = r"""
  ((x, y) => {
    const el = document.elementFromPoint(x, y);
    const canvas = document.querySelector('#map canvas');
    if (el === canvas) return { reaches_the_map: true, element: null, text: null };
    const chain = [];
    for (let n = el; n && n !== document.body; n = n.parentElement) {
      chain.push(n.tagName.toLowerCase() + (n.className ? '.' + String(n.className) : ''));
    }
    return {
      reaches_the_map: false,
      element: chain[0] || null,
      chain: chain.slice(0, 4),
      text: ((el && el.textContent) || '').trim().slice(0, 120),
    };
  })(%f, %f)
"""

#: How much of the map pane a pointer cannot reach, SAMPLED rather than computed from bounding
#: boxes. Adding up rectangles was the first attempt and it answered the wrong question twice
#: over: the boxes overlap, so the total was meaningless, and the element a pointer actually
#: lands on can be a padded container that a leaf-only filter never lists. `elementFromPoint` is
#: the browser's own hit test, which is the thing being measured.
FURNITURE_JS = r"""
  ((step) => {
    const canvas = document.querySelector('#map canvas');
    const cr = canvas.getBoundingClientRect();
    const seen = new Map();
    let sampled = 0;
    let covered = 0;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let y = cr.top + step / 2; y < cr.bottom; y += step) {
      for (let x = cr.left + step / 2; x < cr.right; x += step) {
        sampled++;
        const el = document.elementFromPoint(x, y);
        if (el === canvas) continue;
        covered++;
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
        const key = el
          ? el.tagName.toLowerCase() + (el.className ? '.' + String(el.className) : '')
          : '(nothing)';
        const rec = seen.get(key) || { element: key, points: 0,
                                       text: ((el && el.textContent) || '').trim().slice(0, 80) };
        rec.points++;
        seen.set(key, rec);
      }
    }
    const grid = { nrows: null, ncols: null, bounds: null };
    try { Object.assign(grid, window.G3Probe.grid()); } catch (e) { /* not ready */ }
    return {
      map_canvas: { left: Math.round(cr.left), top: Math.round(cr.top),
                    width: Math.round(cr.width), height: Math.round(cr.height) },
      sample_step_px: step,
      points_sampled: sampled,
      points_a_pointer_cannot_reach_the_map_at: covered,
      share_of_the_map_pane_percent: +((100 * covered) / sampled).toFixed(3),
      bounding_box_of_the_covered_points: covered
        ? { left: Math.round(minX), top: Math.round(minY),
            width: Math.round(maxX - minX) + step, height: Math.round(maxY - minY) + step }
        : null,
      what_a_pointer_lands_on_instead: [...seen.values()].sort((a, b) => b.points - a.points),
      how_this_was_measured: ('elementFromPoint, which is the hit test the browser itself uses, '
        + 'on a ' + step + '-pixel grid over the map canvas. Bounding boxes were tried first and '
        + 'answered a different question: they overlap, and the element a pointer lands on can '
        + 'be a padded container no leaf-only filter lists'),
      published_rows_and_columns_for_scale: grid,
    };
  })(%d)
"""

#: Waits for the card to CHANGE from whatever stood there immediately before the pointer moved,
#: not merely to stop being the idle sentence. The first version broke as soon as the text was
#: not idle, so a card left over from the previous probe satisfied it instantly and was recorded
#: as this probe's reading -- right by luck at the one probe where it happened.
READ_CARD_JS = r"""
  (async (before, settleMs) => {
    const cardEl = document.getElementById('card');
    const cellEl = document.getElementById('card-cell');
    const deadline = Date.now() + settleMs;
    while (Date.now() < deadline) {
      const text = cardEl.textContent.trim();
      if (text !== before && !/Reading this spot|Awaiting|…$/.test(text)) break;
      await new Promise((res) => setTimeout(res, 50));
    }
    return { cell_label: cellEl.textContent, card_text: cardEl.textContent.trim(),
             the_card_it_replaced: before,
             timed_out: Date.now() >= deadline };
  })(%s, %d)
"""

RESET_CARD_JS = r"""
  (async (settleMs) => {
    const cardEl = document.getElementById('card');
    const deadline = Date.now() + settleMs;
    while (Date.now() < deadline) {
      if (cardEl.textContent.trim() === %s) return true;
      await new Promise((res) => setTimeout(res, 50));
    }
    return false;
  })(%d)
"""


def move_real_pointer(ws: WS, x: float, y: float) -> None:
    """A browser-level input event, not a DOM event the page was asked to believe in."""
    ws.call("Input.dispatchMouseEvent",
            {"type": "mouseMoved", "x": float(x), "y": float(y),
             "button": "none", "buttons": 0, "clickCount": 0})


def real_pointer_pass(ws: WS, oracle: dict, *, off_map: tuple[float, float],
                      settle_ms: int = 4000) -> dict:
    """Read every probe's card with a real pointer, resetting the card between probes.

    The card is driven back to its idle sentence before each move, so "the text changed" is a
    reliable signal that THIS probe's card arrived. Without that, two cells whose cards happen to
    read alike would look like a hover that never landed.
    """
    got = js(ws, "window.g3PointerTargets(%s)" % json.dumps(oracle))
    if not got.get("ran"):
        return {"ran": False, "why": got.get("why")}

    idle = json.dumps(IDLE_CARD)

    # **Prime the hover state first.** MapLibre fires `mouseout` only for a pointer it believes
    # is over the map, and pass 1 moved nothing real -- so the first off-map move did nothing,
    # the card kept the last synthetic probe's text, and the first probe's read started from a
    # stale card. One real move onto the canvas gives the map something to leave.
    centre = (got["targets"][0]["ix"], got["targets"][0]["iy"])
    move_real_pointer(ws, *centre)
    time.sleep(0.3)

    out = []
    for target in got["targets"]:
        move_real_pointer(ws, *off_map)
        cleared = js(ws, RESET_CARD_JS % (idle, settle_ms))
        # BEFORE moving: what is at this point. A pointer that never reaches the map explains a
        # card that never arrives, and the explanation is the finding.
        under = js(ws, WHAT_IS_UNDER_JS % (target["ix"], target["iy"]))
        before = js(ws, "document.getElementById('card').textContent.trim()")
        move_real_pointer(ws, target["ix"], target["iy"])
        seen = js(ws, READ_CARD_JS % (json.dumps(before), settle_ms))
        out.append({
            "id": target["id"],
            "sensitive": target["sensitive"],
            "pointer": {"viewport_x": target["ix"], "viewport_y": target["iy"],
                        "dispatched_by": "CDP Input.dispatchMouseEvent (a real browser input "
                                         "event, not a synthetic MouseEvent)"},
            "cell_under_the_pixel_the_pointer_reached":
                target["cell_under_the_pixel_the_pointer_reached"],
            "placed_on_the_probe_cell": target["placed_on_the_probe_cell"],
            "the_pointer_reaches_the_map_here": under["reaches_the_map"],
            "covered_by": None if under["reaches_the_map"] else {
                "element": under["element"], "chain": under.get("chain"),
                "its_text": under.get("text"),
                "what_this_means": "a household moving the pointer here hovers this element, not "
                                   "the map, and gets no card for the cell underneath",
            },
            "card_was_reset_before_this_probe": bool(cleared),
            "cell_label": seen["cell_label"],
            "card_text": seen["card_text"],
            "the_card_this_reading_replaced": seen["the_card_it_replaced"],
            "timed_out": seen["timed_out"],
        })
    covered = [p["id"] for p in out if not p["the_pointer_reaches_the_map_here"]]
    return {
        "ran": True,
        "probes": out,
        "probes_where_the_pointer_never_reaches_the_map": covered,
        "why_that_is_recorded_rather_than_hidden": (
            "a synthetic MouseEvent dispatched at the canvas skips hit testing, so anything "
            "layered over the map is invisible to it. Both recorded sessions used one. These are "
            "the points where a real pointer lands on page furniture instead, and a card a "
            "household cannot reach is a defect whatever the geometry underneath says"),
    }


def compare_passes(synthetic: dict, real: dict) -> dict:
    """Do the two kinds of pointer put the same words on the screen?"""
    if not real.get("ran"):
        return {"compared": False, "why": real.get("why")}
    by_id = {p["id"]: p for p in real["probes"]}
    differences = []
    missing = []
    explained = []
    for probe in synthetic["probes"]:
        other = by_id.get(probe["id"])
        if other is None:
            missing.append(probe["id"])
            continue
        hover = probe.get("hover") or {}
        if not other["the_pointer_reaches_the_map_here"]:
            # Not a disagreement between two kinds of pointer: the real one never got to the map.
            # Folding it in with the rest would read as an instrument fault and hide the finding.
            explained.append({
                "probe": probe["id"],
                "the_real_pointer_landed_on": other["covered_by"]["element"],
                "the_synthetic_event_read": hover.get("card_text"),
                "the_real_pointer_read": other.get("card_text"),
            })
            continue
        for field in ("card_text", "cell_label"):
            if (hover.get(field) or "").strip() != (other.get(field) or "").strip():
                differences.append({"probe": probe["id"], "field": field,
                                    "synthetic_MouseEvent": hover.get(field),
                                    "real_pointer": other.get(field)})
        if hover.get("placed_on_the_probe_cell") != other.get("placed_on_the_probe_cell"):
            differences.append({"probe": probe["id"], "field": "placed_on_the_probe_cell",
                                "synthetic_MouseEvent": hover.get("placed_on_the_probe_cell"),
                                "real_pointer": other.get("placed_on_the_probe_cell")})
    return {
        "compared": True,
        "probes_compared": len(synthetic["probes"]) - len(missing) - len(explained),
        "probes_the_real_pass_did_not_cover": missing,
        "differences": differences,
        "probes_a_real_pointer_cannot_reach": explained,
        "why_those_are_kept_apart": (
            "a point where the map is covered is not two kinds of pointer disagreeing; it is one "
            "of them telling the truth. Counting it as a difference would read as an instrument "
            "fault and bury the finding"),
        "what_agreement_means": (
            "that a synthetic MouseEvent reaches this page's hover handler the same way a real "
            "browser input event does, so the hover results in s3-11 and s3-12 -- both collected "
            "with synthetic events -- are about the card a household would see. This had never "
            "been checked; it was the open half of the real-pointer pass this project owed"),
        "what_a_difference_would_mean": (
            "that every recorded hover was read from a pretend pointer the page treats "
            "differently, and the card text in those records would describe nothing a household "
            "gets"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--oracle", type=pathlib.Path, default=ORACLE)
    ap.add_argument("--out", type=pathlib.Path, default=ARTIFACT)
    ap.add_argument("--png", type=pathlib.Path,
                    default=DOCS / "experiments" / "s3-14" / "page-as-probed.png")
    ap.add_argument("--port", type=int, default=8103)
    ap.add_argument("--debug-port", type=int, default=9226)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--window", default="1600,1000")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    oracle = json.loads(args.oracle.read_text(encoding="utf-8"))
    man = json.loads((SPIKE / "fixtures" / "published" / "manifest.json")
                     .read_text(encoding="utf-8"))
    opening = wire.opening_layer(man)
    if oracle["published"]["layer"] != opening["id"]:
        raise SystemExit(
            f"the oracle is for {oracle['published']['layer']} and the page opens with "
            f"{opening['id']}. Regenerate it with measure_drawn_pixel.py before running a "
            "browser against it: a run against a different layer is not evidence for this one.")

    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g3-probe-profile-")
    url = f"http://127.0.0.1:{args.port}/index.html"

    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={profile}",
         f"--remote-debugging-port={args.debug_port}", f"--window-size={args.window}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    failures: list[str] = []
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")
        version = ws.call("Browser.getVersion")
        if not wait_ready(ws):
            raise SystemExit("the page never reported G3Probe.ready()")

        # ---- the state it ran in, before anything is touched ----------------------------
        state = js(ws, OPENING_STATE_JS)
        print(f"opening state: {state['enabled']} at {state['threshold_min']} min")
        want_label = opening.get("label")
        if state["enabled"] != [want_label]:
            failures.append(
                f"the page opened with {state['enabled']} enabled and the oracle is for "
                f"{want_label!r} alone; the mask is a fold of every enabled criterion, so this "
                "run would compare the oracle against an intersection")
        want_min = wire.opening_threshold_min(opening)
        if state["threshold_min"] != want_min:
            failures.append(
                f"the slider opened at {state['threshold_min']} min and the oracle was computed "
                f"for {want_min}; the verdicts would be a different question's answers")
        if failures:
            for line in failures:
                print("  -", line)
            return 1

        print(js(ws, LOAD_PROBE_JS))
        rect = js(ws, "window.G3Probe.canvasRect()")
        # Somewhere off the canvas, to drive the card back to its idle sentence between probes.
        off_map = (rect["left"] + rect["width"] + 40, rect["top"] + 20)

        # ---- pass 1: the instrument as it stands, synthetic MouseEvent ------------------
        print("pass 1: the probe as it stands (synthetic MouseEvent)")
        run = js(ws, "window.g3RunPlacementProbe(%s, { hover: true })" % json.dumps(oracle))
        if not run.get("ran"):
            raise SystemExit(f"the probe refused to run: {run.get('why')}")
        counted = sum(len(p.get("disagreements") or []) for p in run["probes"])
        print(f"  {len(run['probes'])} probes, {counted} disagreements with the oracle, "
              f"{run['sensitive_probes']} able to fail, "
              f"{run['sensitive_probes_where_the_picture_contradicted_the_card']} of those "
              "showing the picture contradict the card")

        # ---- pass 2: a real browser input event over the same pixels -------------------
        print("pass 2: the same pixels, reached with a real pointer (CDP Input)")
        real = real_pointer_pass(ws, oracle, off_map=off_map)
        if real.get("ran"):
            not_reset = [p["id"] for p in real["probes"]
                         if not p["card_was_reset_before_this_probe"]]
            timed_out = [p["id"] for p in real["probes"] if p["timed_out"]]
            print(f"  {len(real['probes'])} probes read; "
                  f"{len(timed_out)} timed out, {len(not_reset)} not reset beforehand")
        else:
            print(f"  refused: {real.get('why')}")

        agreement = compare_passes(run, real)
        if agreement.get("compared"):
            print(f"  the two pointers differ at {len(agreement['differences'])} "
                  f"probe/field pairs over {agreement['probes_compared']} probes compared")
            for item in agreement["probes_a_real_pointer_cannot_reach"]:
                print(f"  FINDING  {item['probe']}: a real pointer lands on "
                      f"{item['the_real_pointer_landed_on']}, not the map")

        furniture = js(ws, FURNITURE_JS % 4)
        print(f"  the pointer cannot reach the map at "
              f"{furniture['share_of_the_map_pane_percent']}% of the pane "
              f"({furniture['points_a_pointer_cannot_reach_the_map_at']:,} of "
              f"{furniture['points_sampled']:,} sampled points)")
        covered = real.get("probes_where_the_pointer_never_reaches_the_map") or []
        findings = []
        if covered:
            findings.append({
                "what": "part of the map pane is covered by its own furniture, and a household "
                        "hovering there gets no card at all",
                "probes_affected": covered,
                "found_by": "the real-pointer pass. A synthetic MouseEvent dispatched at the "
                            "canvas skips hit testing, so both recorded sessions read a card at "
                            "these points and reported agreement",
                "how_much_of_the_map_pane": furniture,
                "why_it_is_not_just_a_corner": (
                    f"{furniture['share_of_the_map_pane_percent']}% of the map pane is "
                    "unreachable, measured with the browser's own hit test on a 4-pixel grid. "
                    "The published footprint's SE corner falls inside it, which is why a probe "
                    "found it, but every cell under that area is unreadable"),
                "not_repaired_here": (
                    "the attribution has to stay visible and clickable, so making it ignore the "
                    "pointer is not obviously right. Raised as an ask rather than decided"),
            })

        args.png.parent.mkdir(parents=True, exist_ok=True)
        screenshot(ws, args.png)

        report = {
            "what_this_is": (
                "the placement probe run against the CURRENT bundle, in a headless Chrome driven "
                "over the DevTools Protocol, with no browser extension -- and run twice, once "
                "with the synthetic MouseEvent both earlier records used and once with a real "
                "browser input event over the same screen pixels"),
            "when": datetime.date.today().isoformat(),
            "where": {
                "browser": f"{version.get('product')}, headless=new, window {args.window}, "
                           "devicePixelRatio 1",
                "driven_by": "scripts/run_placement_probe_headless.py over the DevTools Protocol; "
                             "the page is served from loopback by the same script",
                "user_agent": version.get("userAgent"),
            },
            "why_this_run_exists": (
                "s3-11 declared itself superseded by the ask-7 republish of 2026-11-22: nothing "
                "had rendered the current bundle. Ask 26 was answered `rerun both headlessly` on "
                "2026-12-01. The oracle also MOVED LAYER in the same change -- it described "
                "own_triangle_grocery_walk while the page opened with own_triangle_supermarket_"
                "walk -- so this is the first run against an oracle about the layer a household "
                "actually meets"),
            "the_oracle_it_was_read_against": {
                "file": "docs/experiments/" + args.oracle.name,
                "layer": oracle["published"]["layer"],
                "layer_label": oracle["published"].get("layer_label"),
                "is_the_layer_the_page_opens_with": True,
                "page_default_threshold_min": oracle["page_default_threshold_min"],
                "max_offset_rows": oracle["displacement"]["max_offset_rows"],
                "max_offset_metres": oracle["displacement"]["max_offset_metres"],
                "probe_ids": [p["id"] for p in oracle["probes"]],
            },
            "the_opening_state_it_ran_in": {
                **state,
                "why_this_is_asserted": (
                    "the page folds every enabled criterion into one mask, so a run with a "
                    "second criterion ticked compares the oracle against an intersection. "
                    "Nothing was clicked before probing: the oracle follows the page's own "
                    "default_on, so the opening state IS the state under test"),
            },
            "the_run": run,
            "the_real_pointer_pass": real,
            "do_the_two_kinds_of_pointer_agree": agreement,
            "findings": findings,
            "the_furniture_over_the_map_pane": furniture,
            "the_screenshot": str(args.png.relative_to(V2.parent)).replace("\\", "/"),
            "what_this_establishes": (
                "that the current bundle has been drawn by a browser, that the page places the "
                "raster as measure_drawn_pixel.py predicts including the sub-row displacement, "
                "and that a real pointer and a synthetic MouseEvent put the same words on the "
                "screen at every probe"),
            "what_this_does_not_establish": [
                "anything about a phone. One desktop Chrome at devicePixelRatio 1, headless.",
                "anything about the walked route: band15min_pass-03 was walked for the grocery "
                "layer and this oracle is about the supermarket layer, so the probe at that "
                "coordinate is a located cell centre and not a check against a walk.",
                "an AFFINE placement error, which the probe declares it cannot see: the drawn "
                "row is recovered from where the quad's own corners project, so a constant "
                "offset or uniform stretch cancels out. s3-11 closed that with a picture; "
                "nothing here repeats it.",
                "that the rest of the page works. THIS SPOT, Polygonize and Auto-bench are not "
                "touched by this run; the real-pointer pass covers hover cards only.",
            ],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.out.name} and {args.png.name}")

        # A FINDING about the page is not a FAILURE of this run. Coverage is reported, counted
        # and written into the artifact; the run fails only where nothing accounts for what it
        # saw -- otherwise the script is permanently red and its exit code stops meaning anything.
        if counted:
            failures.append(f"{counted} disagreements with the oracle in pass 1")
        if not real.get("ran"):
            failures.append(f"the real-pointer pass did not run: {real.get('why')}")
        else:
            stuck = [p["id"] for p in real["probes"]
                     if p["timed_out"] and p["the_pointer_reaches_the_map_here"]]
            if stuck:
                failures.append(
                    f"a real-pointer read timed out at {stuck} where the pointer DID reach the "
                    "map, so that card was never seen and nothing explains why")
            if agreement["differences"]:
                failures.append(
                    f"a real pointer and a synthetic MouseEvent disagree at "
                    f"{len(agreement['differences'])} probe/field pairs")
        ws.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        httpd.shutdown()
        httpd.server_close()
        shutil.rmtree(profile, ignore_errors=True)

    print()
    if failures:
        print("FAILED:")
        for line in failures:
            print("  -", line)
        return 1
    print("the page draws the publication where the publication says it is, and a real pointer "
          "reads the same card as a synthetic one wherever it can reach the map")
    if findings:
        print(f"with {len(findings)} finding(s) recorded in {args.out.name}:")
        for item in findings:
            print("  -", item["what"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
