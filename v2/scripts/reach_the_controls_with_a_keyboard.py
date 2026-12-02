"""Drive this page with nothing but a keyboard, and record what a keyboard can and cannot do.

Why this exists
---------------
`press_the_controls_with_a_real_pointer.py` answered "can a person press this?" with a real
pointer, after the ask-25 review found an `Unmute` button that answered to `btn.click()` while
`pointer-events: none` meant nobody could press it (ledger 71). It left the other half of the
question untouched: **nothing on this project has ever pressed Tab.** A household who cannot use
a mouse -- a tremor, a trackpad they cannot aim, a screen reader -- gets a different page from the
one every measurement so far has been of, and no record said which page that is.

So this walks the whole tab order from a clean load, names every stop, and then operates each
control with the key its role implies: Space on a checkbox, Enter on a button, the arrow keys on
a slider and on the map. It arrives at every control BY TABBING, never by `el.focus()`, because
arriving is half of what is being tested.

Three things it asks that a pointer run cannot
----------------------------------------------
1. **Is the control in the tab order at all?** A control reachable only by mouse is not a control
   for the people this product names in its first line.
2. **Does the stop say what it is?** A range input with no label announces "slider, 20" -- no
   name, no unit, no idea which criterion. Measured as the accessible name the browser would use.
3. **Can you see where you are?** Measured in pixels: the focused control is screenshotted, focus
   is dropped, the same box is screenshotted again, and the two are compared. A control whose
   appearance does not change when focused tells a keyboard user nothing about where they are.
   Each box is captured twice unfocused first, and a box that differs from itself means the page
   was repainting and that stop's verdict is withheld rather than invented.

    v2/.venv/Scripts/python.exe scripts/reach_the_controls_with_a_keyboard.py

What it does not do
-------------------
Run a screen reader. The accessible NAME is what the browser computes and is checkable; whether
NVDA or VoiceOver reads the row sensibly is a reading test, not a measurement. It also does not
judge the tab ORDER against the visual order beyond recording both, because "surprising" is not a
measurement either.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from render_bundle_headless import (                                        # noqa: E402
    WS, attach, find_chrome, js, serve, wait_ready,
)
from press_the_controls_with_a_real_pointer import (                        # noqa: E402
    IDS_JS, REQUIRED_IDS, ROW_IDS_JS, STATE_JS, blank, page_digest, samples_in_window,
)

V2 = HERE.parent
SPIKE = V2 / "spikes" / "g3-render"
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-17-the-controls-under-a-keyboard.json"

#: How many Tab presses before the walk gives up. The page has thirty stops; sixty is room for a
#: regression that adds some, and a bound so a focus trap ends the run instead of hanging it.
MAX_TABS = 60

#: A focus indicator has to paint SOMETHING, and what it paints is a RING: its pixel count grows
#: with the control's perimeter, not with its area. So the floor is a fraction of the perimeter --
#: half of it, which is half of a one-pixel ring.
#:
#: **It was a fraction of the AREA, and the first run of this script failed the map on it.** The
#: canvas's focus ring painted 4,026 pixels, which is a complete one-pixel ring around a 1184x825
#: box (perimeter 4,018) and 0.4% of its 992,936-pixel area -- under an 0.5% area floor that a
#: small control clears easily. The threshold encoded "an indicator is a filled area", which no
#: focus indicator is.
MIN_FOCUS_RING = 0.5

#: Two pixels count as different when any channel differs by more than this. Chrome's PNG output
#: for an unchanged box is byte-identical, so the tolerance only guards against resampling.
CHANNEL_TOLERANCE = 8

#: Every key this script presses, with the fields Chrome needs to treat it as real input.
KEYS = {
    "Tab": {"key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9, "nativeVirtualKeyCode": 9},
    "Enter": {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13,
              "nativeVirtualKeyCode": 13, "text": "\r"},
    "Space": {"key": " ", "code": "Space", "windowsVirtualKeyCode": 32,
              "nativeVirtualKeyCode": 32, "text": " "},
    "ArrowRight": {"key": "ArrowRight", "code": "ArrowRight", "windowsVirtualKeyCode": 39,
                   "nativeVirtualKeyCode": 39},
    "ArrowLeft": {"key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37,
                  "nativeVirtualKeyCode": 37},
}

#: What has focus, and what a browser would announce it as. The accessible name is computed the
#: way the HTML-AAM says to for these element types: `aria-label`, then `aria-labelledby`, then
#: the associated `<label>`, then the element's own text, then `title`. A range input with none of
#: those has NO name, which is the finding this script was written to catch.
FOCUS_JS = r"""
  (() => {
    const el = document.activeElement;
    const body = !el || el === document.body || el === document.documentElement;
    const rows = [...document.querySelectorAll('#layers .layer')];
    const row = el && el.closest ? el.closest('.layer') : null;
    const r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null;
    const labelled = (() => {
      if (!el || body || !el.getAttribute) return null;
      const ids = (el.getAttribute('aria-labelledby') || '').trim();
      if (!ids) return null;
      const parts = ids.split(/\s+/).map((id) => {
        const t = document.getElementById(id);
        return t ? (t.textContent || '').trim() : '';
      }).filter(Boolean);
      return parts.length ? parts.join(' ') : null;
    })();
    const name = (() => {
      if (!el || body) return null;
      const aria = el.getAttribute ? (el.getAttribute('aria-label') || '').trim() : '';
      if (aria) return aria;
      if (labelled) return labelled;
      if (el.labels && el.labels.length) {
        const t = [...el.labels].map((l) => (l.textContent || '').trim()).filter(Boolean);
        if (t.length) return t.join(' ');
      }
      // An input's own text content is never its name, whatever it contains.
      const own = el.tagName === 'INPUT' ? '' : (el.textContent || '').trim();
      if (own) return own.slice(0, 80);
      const title = el.getAttribute ? (el.getAttribute('title') || '').trim() : '';
      return title || null;
    })();
    return {
      body: body,
      tag: el ? el.tagName.toLowerCase() : null,
      id: el && el.id ? el.id : null,
      type: el && el.type ? el.type : null,
      cls: el && el.className ? String(el.className).split(' ')[0] : null,
      name: name,
      value_text: el && el.getAttribute ? el.getAttribute('aria-valuetext') : null,
      value: el && el.value !== undefined ? String(el.value) : null,
      role: el && el.getAttribute ? el.getAttribute('role') : null,
      row_index: row ? rows.indexOf(row) : null,
      in_the_map: !!(el && el.closest && el.closest('#map')),
      in_the_credit: !!(el && el.closest && el.closest('#map-credit')),
      href: el && el.href ? String(el.href).slice(0, 120) : null,
      box: r ? {left: +r.left.toFixed(1), top: +r.top.toFixed(1),
                width: +r.width.toFixed(1), height: +r.height.toFixed(1)} : null,
      scroll: {x: Math.round(window.scrollX), y: Math.round(window.scrollY)},
    };
  })()
"""

#: Drop focus without moving the page, so the resting appearance of a control can be captured.
BLUR_JS = r"""
  (() => {
    const el = document.activeElement;
    if (el && el.blur) { el.blur(); }
    return document.activeElement === document.body
        || document.activeElement === document.documentElement;
  })()
"""

#: Mark the focused element so it can be focused again after a blur, and the walk carries on from
#: where it was instead of restarting. Removed again immediately.
MARK_JS = r"""
  (() => {
    const el = document.activeElement;
    if (!el || el === document.body) return false;
    el.setAttribute('data-kbd-stop', '1');
    return true;
  })()
"""

REFOCUS_JS = r"""
  (() => {
    const el = document.querySelector('[data-kbd-stop]');
    if (!el) return false;
    el.removeAttribute('data-kbd-stop');
    if (el.focus) { el.focus(); }
    return document.activeElement === el;
  })()
"""

#: The map's centre, without a handle on the map: `unproject` at the middle of the canvas. The
#: page exposes no map object on `G3Probe`, and it does not need to -- the centre is a projection.
CENTRE_JS = r"""
  (() => {
    if (!window.G3Probe || !G3Probe.canvasRect) return null;
    const r = G3Probe.canvasRect();
    const c = G3Probe.unproject(r.width / 2, r.height / 2);
    return {lon: +c.lon.toFixed(6), lat: +c.lat.toFixed(6),
            width: Math.round(r.width), height: Math.round(r.height)};
  })()
"""

#: Count the pixels that differ between two captures of the same box. Done in the page because
#: that is where a canvas is, and because it needs no image library on this machine.
DIFF_JS = r"""
  (async (a, b, tolerance) => {
    const load = (src) => new Promise((ok, no) => {
      const img = new Image();
      img.onload = () => ok(img);
      img.onerror = () => no(new Error('could not decode a capture'));
      img.src = src;
    });
    const [ia, ib] = await Promise.all([load(a), load(b)]);
    if (ia.width !== ib.width || ia.height !== ib.height) {
      return {error: `captures differ in size: ${ia.width}x${ia.height} vs `
                     + `${ib.width}x${ib.height}`};
    }
    const grab = (img) => {
      const c = document.createElement('canvas');
      c.width = img.width; c.height = img.height;
      const ctx = c.getContext('2d', {willReadFrequently: true});
      ctx.drawImage(img, 0, 0);
      return ctx.getImageData(0, 0, img.width, img.height).data;
    };
    const da = grab(ia), db = grab(ib);
    let changed = 0;
    for (let i = 0; i < da.length; i += 4) {
      if (Math.abs(da[i] - db[i]) > tolerance
          || Math.abs(da[i + 1] - db[i + 1]) > tolerance
          || Math.abs(da[i + 2] - db[i + 2]) > tolerance
          || Math.abs(da[i + 3] - db[i + 3]) > tolerance) { changed += 1; }
    }
    const pixels = (da.length / 4) | 0;
    return {pixels: pixels, changed: changed,
            fraction: pixels ? +(changed / pixels).toFixed(5) : 0};
  })(__A__, __B__, __TOL__)
"""


def key(ws: WS, name: str, *, shift: bool = False) -> None:
    """One keystroke, down and up, the way a keyboard sends it."""
    spec = dict(KEYS[name])
    text = spec.pop("text", None)
    mods = 8 if shift else 0
    down = {"type": "keyDown", "modifiers": mods, **spec}
    if text is not None:
        down["text"] = text
    ws.call("Input.dispatchKeyEvent", down)
    ws.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": mods, **spec})
    time.sleep(0.07)


def stop_key(focus: dict) -> str:
    """A name for one tab stop that is unique to its element.

    Keyed on the tag alone, the page's three `<summary>` elements read as one and the walk
    reported a cycle at stop 28 that was not there. The box is in the key for anything with no id.
    """
    if focus["body"]:
        return "BODY (focus left the document)"
    if focus["id"]:
        return f"{focus['tag']}#{focus['id']}"
    base = f"{focus['tag']}.{focus['cls']}" if focus["cls"] else str(focus["tag"])
    box = focus["box"] or {}
    return f"{base}@{box.get('left')},{box.get('top')}"


def clip_of(focus: dict, *, pad: int = 4) -> dict:
    """The control's own box in DOCUMENT coordinates, which is what `clip` wants."""
    box = focus["box"]
    return {
        "x": max(0.0, box["left"] + focus["scroll"]["x"] - pad),
        "y": max(0.0, box["top"] + focus["scroll"]["y"] - pad),
        "width": box["width"] + 2 * pad,
        "height": box["height"] + 2 * pad,
        "scale": 1,
    }


def capture(ws: WS, clip: dict) -> str:
    """One PNG of one box, as a data URL, so the page itself can compare two of them."""
    data = ws.call("Page.captureScreenshot",
                   {"format": "png", "clip": clip, "captureBeyondViewport": False})["data"]
    return "data:image/png;base64," + data


def diff(ws: WS, a: str, b: str) -> dict:
    expr = (DIFF_JS.replace("__A__", json.dumps(a)).replace("__B__", json.dumps(b))
            .replace("__TOL__", str(CHANNEL_TOLERANCE)))
    return js(ws, expr) or {"error": "the diff returned nothing"}


def tab_to(ws: WS, target: str, *, limit: int = MAX_TABS) -> tuple[bool, int, dict]:
    """Tab until the element with this id has focus. Arriving is the claim, so no `el.focus()`."""
    seen = None
    for i in range(limit):
        key(ws, "Tab")
        seen = js(ws, FOCUS_JS)
        if seen.get("id") == target:
            return True, i + 1, seen
    return False, limit, seen or {}


def wait_for(ws: WS, test, *, timeout: float = 60.0):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = js(ws, STATE_JS)
        if test(last):
            return last, True
        time.sleep(0.25)
    return last, False


def walk_the_tab_order(ws: WS) -> tuple[list[dict], list[str]]:
    """Every stop Tab reaches, in order, with whether focus is visible at each.

    The visibility measurement is taken at the stop, while the focus arrived at by keyboard is
    still live: `:focus-visible` is a heuristic about how focus was given, so capturing it after a
    scripted `el.focus()` would measure a different state than a person sees.
    """
    stops: list[dict] = []
    problems: list[str] = []
    keys: list[str] = []
    for i in range(MAX_TABS):
        key(ws, "Tab")
        focus = js(ws, FOCUS_JS)
        this = stop_key(focus)
        stop = {
            "stop": i + 1,
            "key": this,
            "tag": focus["tag"],
            "id": focus["id"],
            "type": focus["type"],
            "accessible_name": focus["name"],
            "has_a_name": bool(focus["name"]),
            "aria_valuetext": focus["value_text"],
            "value": focus["value"],
            "row_index": focus["row_index"],
            "in_the_map": focus["in_the_map"],
            "in_the_credit": focus["in_the_credit"],
            "href": focus["href"],
            "box": focus["box"],
            "scroll": focus["scroll"],
        }
        if not focus["body"] and focus["box"] and focus["box"]["width"] > 0:
            stop.update(focus_visibility(ws, focus))
        stops.append(stop)
        if this in keys:
            stop["cycles_back_to_stop"] = keys.index(this) + 1
            break
        keys.append(this)
    else:
        problems.append(
            f"the tab order did not come back to its first stop within {MAX_TABS} presses, so "
            "either the page has more stops than this script allows or focus is trapped")
    return stops, problems


def focus_visibility(ws: WS, focus: dict) -> dict:
    """Does this control look different when it has focus? Measured in pixels.

    The resting appearance is captured TWICE before anything is compared. If a box differs from
    itself the page was repainting -- the map's worker does that -- and this stop gets no verdict
    rather than a made-up one.
    """
    clip = clip_of(focus)
    focused = capture(ws, clip)
    if not js(ws, BLUR_JS):
        return {"focus_visible": None,
                "focus_visible_withheld": "focus could not be dropped, so there is no resting "
                                          "appearance to compare against"}
    resting_a = capture(ws, clip)
    resting_b = capture(ws, clip)
    stable = diff(ws, resting_a, resting_b)
    js(ws, REFOCUS_JS)
    if stable.get("error"):
        return {"focus_visible": None, "focus_visible_withheld": stable["error"]}
    if stable.get("changed", 0) > 0:
        return {
            "focus_visible": None,
            "focus_visible_withheld": f"the page repainted between two captures of the resting "
                                      f"state ({stable['changed']} of {stable['pixels']} pixels "
                                      "differ), so a focus ring cannot be told from a repaint",
        }
    got = diff(ws, focused, resting_a)
    if got.get("error"):
        return {"focus_visible": None, "focus_visible_withheld": got["error"]}
    box = focus["box"]
    perimeter = 2 * (box["width"] + box["height"])
    ring = got["changed"] / perimeter if perimeter else 0.0
    return {
        "focus_visible": ring >= MIN_FOCUS_RING,
        "focus_pixels_changed": got["changed"],
        "focus_pixels_in_the_box": got["pixels"],
        "focus_fraction_of_the_box": got["fraction"],
        "the_controls_perimeter": round(perimeter),
        "focus_rings_painted": round(ring, 3),
        "focus_rings_floor": MIN_FOCUS_RING,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path, default=ARTIFACT)
    ap.add_argument("--port", type=int, default=8141)
    ap.add_argument("--debug-port", type=int, default=9261)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--window", default="1600,1000")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g3-keyboard-")
    url = f"http://127.0.0.1:{args.port}/index.html"
    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={profile}",
         f"--remote-debugging-port={args.debug_port}", f"--window-size={args.window}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    failures: list[str] = []
    operated: list[dict] = []
    negatives: list[dict] = []
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")
        ws.call("Page.bringToFront")
        version = ws.call("Browser.getVersion")
        if not wait_ready(ws):
            raise SystemExit("the page never reported G3Probe.ready()")
        time.sleep(1.0)

        missing = js(ws, IDS_JS.replace("__IDS__", json.dumps(REQUIRED_IDS)))
        if missing:
            raise SystemExit(
                f"this script reads {missing}, and the page has no such element(s). Every "
                "reading below would be of a field that is absent, which reads as blank, which "
                "reads as a control that did nothing.")
        rows_check = js(ws, ROW_IDS_JS)
        if rows_check["rows"] == 0 or rows_check["missing"]:
            raise SystemExit(
                f"the page built {rows_check['rows']} criterion rows and these per-row elements "
                f"are missing: {rows_check['missing']}. With no rows there is no checkbox and no "
                "slider to operate, and every row assertion below would be vacuous.")

        arrival = js(ws, FOCUS_JS)
        print(f"on arrival, focus is on {stop_key(arrival)}")

        print(f"walking the tab order (at most {MAX_TABS} presses)")
        stops, problems = walk_the_tab_order(ws)
        failures.extend(problems)
        reached = [s for s in stops if not s["key"].startswith("BODY")]
        unnamed = [s for s in reached if not s["has_a_name"]]
        invisible = [s for s in reached if s.get("focus_visible") is False]
        withheld = [s for s in reached if s.get("focus_visible") is None]
        print(f"  {len(stops)} stops, {len(unnamed)} with no accessible name, "
              f"{len(invisible)} with no visible focus, {len(withheld)} withheld")
        for s in unnamed:
            print(f"    no name: stop {s['stop']}, {s['key']}")
        if unnamed:
            failures.append(
                f"{len(unnamed)} of the {len(reached)} tab stops have no accessible name: "
                + ", ".join(f"{s['key']}" for s in unnamed)
                + ". A keyboard user lands on each of these and the browser has nothing to "
                  "announce but the element's type and value")
        # **A slider's value needs its unit.** `20` is not `20 minutes`, and the only place the
        # unit appears is a `<span>` beside the input. `aria-valuetext` is what a reader speaks
        # instead of the raw number, so a slider without one announces a bare figure even when
        # it has a perfectly good name.
        mute = [s for s in reached if s["type"] == "range" and not s["aria_valuetext"]]
        if mute:
            failures.append(
                f"{len(mute)} slider(s) carry no `aria-valuetext`, so the value is announced as "
                "a bare number with no unit: "
                + ", ".join(f"{s['key']} (value {s['value']})" for s in mute))
        for s in invisible:
            failures.append(
                f"stop {s['stop']}, {s['key']}: focus paints {s['focus_pixels_changed']} pixels, "
                f"{s['focus_rings_painted']} of a one-pixel ring around a control whose "
                f"perimeter is {s['the_controls_perimeter']}, below the {MIN_FOCUS_RING} floor, "
                "so there is no telling by eye where the keyboard is")

        # ---- then operate each control, arriving at it by Tab -------------------------------
        def operate(what: str, target: str, press: str, expect: str, test,
                    *, timeout: float = 60.0) -> dict | None:
            before = js(ws, STATE_JS)
            got, taps, focus = tab_to(ws, target)
            if not got:
                failures.append(
                    f"{what}: {MAX_TABS} presses of Tab never reached #{target}, so it cannot be "
                    "operated from a keyboard at all")
                operated.append({"control": what, "id": target, "reached_by_tab": False,
                                 "taps": None, "key": press, "what_was_expected": expect,
                                 "did_it_happen": False})
                return None
            key(ws, press)
            after, ok = wait_for(ws, test, timeout=timeout)
            row = {
                "control": what, "id": target, "reached_by_tab": True, "taps": taps,
                "accessible_name": focus["name"], "key": press,
                "what_was_expected": expect, "did_it_happen": ok,
                "before": before, "after": after,
            }
            operated.append(row)
            print(f"  {what:<28} {press:<11} {'did what it is for' if ok else 'DID NOTHING'} "
                  f"({taps} taps)")
            if not ok:
                failures.append(f"{what}: reached by Tab in {taps} presses, {press} pressed, and "
                                f"{expect} did not happen")
            return after

        print("operating each control from the keyboard")
        opening = js(ws, STATE_JS)
        was = opening["rows"][1]["checked"]
        operate("a criterion's checkbox", "en-1", "Space",
                "the criterion turns on and its row stops being greyed",
                lambda s: s["rows"][1]["checked"] != was)
        value_was = opening["rows"][1]["value"]
        operate("a criterion's threshold", "th-1", "ArrowRight",
                "the threshold moves by one minute and the figure beside it follows",
                lambda s: s["rows"][1]["value"] != value_was
                and s["rows"][1]["shown"] != opening["rows"][1]["shown"])
        operate("Polygonize", "btn-polygonize", "Enter",
                "the polygon's area and total time appear",
                lambda s: not blank(s["polygon"]["area"]) and not blank(s["polygon"]["total"]))
        operate("Clear polygon", "btn-clear", "Space",
                "the polygon's figures go back to blank",
                lambda s: blank(s["polygon"]["area"]))
        operate("Auto-bench", "btn-bench", "Enter",
                "the samples window fills to 20 of 20",
                lambda s: samples_in_window(s["timings"]["samples"]) >= 20, timeout=180.0)
        before_reset = js(ws, STATE_JS)
        operate("Reset", "btn-reset", "Enter",
                "every criterion goes back to how the bundle opens",
                lambda s: s["rows"][1]["checked"] != before_reset["rows"][1]["checked"])

        # ---- the map, which is a control even though it is not a widget --------------------
        centre_before = js(ws, CENTRE_JS)
        canvas = None
        for _ in range(MAX_TABS):
            key(ws, "Tab")
            seen = js(ws, FOCUS_JS)
            if seen["tag"] == "canvas":
                canvas = seen
                break
        if canvas is None:
            failures.append("the map canvas is not in the tab order, so a keyboard user cannot "
                            "pan or zoom the map at all")
        else:
            for _ in range(4):
                key(ws, "ArrowRight")
            time.sleep(1.5)
            centre_after = js(ws, CENTRE_JS)
            moved = bool(centre_before and centre_after and centre_after != centre_before)
            operated.append({
                "control": "the map", "id": None, "reached_by_tab": True,
                "accessible_name": canvas["name"], "key": "ArrowRight x4",
                "what_was_expected": "the map pans east", "did_it_happen": moved,
                "before": centre_before, "after": centre_after,
            })
            print(f"  {'the map':<28} {'ArrowRight':<11} "
                  f"{'panned' if moved else 'DID NOT MOVE'}")
            if not moved:
                failures.append("the map canvas takes focus and four presses of ArrowRight did "
                                "not pan it")
            else:
                # The negative control: a key with no meaning here must do nothing, or a pan
                # could be credited to any key at all.
                held = js(ws, CENTRE_JS)
                key(ws, "Enter")
                time.sleep(0.8)
                still = js(ws, CENTRE_JS)
                negatives.append({
                    "control": "the map", "key": "Enter",
                    "what_was_expected": "nothing moves",
                    "did_it_happen": still == held, "before": held, "after": still,
                })
                print(f"  {'the map (negative control)':<28} {'Enter':<11} "
                      f"{'nothing moved' if still == held else 'MOVED, WHICH IT SHOULD NOT'}")
                if still != held:
                    failures.append("Enter on the focused map moved it, so this run cannot tell "
                                    "which key panned the map")

        # ---- and one more negative control, on a widget ------------------------------------
        before = js(ws, STATE_JS)
        got, taps, _ = tab_to(ws, "btn-reset")
        if got:
            key(ws, "ArrowRight")
            time.sleep(0.6)
            after = js(ws, STATE_JS)
            same = [a["checked"] for a in after["rows"]] == [b["checked"] for b in before["rows"]]
            negatives.append({
                "control": "Reset", "key": "ArrowRight",
                "what_was_expected": "nothing happens, because a button is not a slider",
                "did_it_happen": same,
                "before": [b["checked"] for b in before["rows"]],
                "after": [a["checked"] for a in after["rows"]],
            })
            print(f"  {'Reset (negative control)':<28} {'ArrowRight':<11} "
                  f"{'nothing happened' if same else 'SOMETHING HAPPENED'}")
            if not same:
                failures.append("ArrowRight on the focused Reset button changed the criteria, so "
                                "this run cannot tell which key did what")

        record = {
            "record": "s3-17-the-controls-under-a-keyboard",
            "written": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "page": "v2/spikes/g3-render/index.html",
            # Which page this was, so the record cannot be quoted for a page that has changed
            # since. The pointer record gained this in the same pass, from review finding 8.
            "the_page_as_it_was": page_digest(),
            "chrome": version.get("product"),
            "window": args.window,
            "method": (
                "Tab, Space, Enter and the arrow keys dispatched over the DevTools Protocol with "
                "Input.dispatchKeyEvent. Every control is arrived at BY TABBING, never by "
                "el.focus(). Focus visibility is measured in pixels: the focused control is "
                "screenshotted, focus is dropped, the box is screenshotted twice more, and a box "
                "that differs from itself withholds that stop's verdict instead of guessing."
            ),
            "limits": [
                "No screen reader was run. The accessible name is the one the browser computes; "
                "whether a reader says something sensible is a reading test.",
                "One viewport, 1600x1000. The panel is beside the map here and below it on a "
                "narrow window, which may change the tab order.",
                "The tab order is recorded, not judged against the visual order.",
            ],
            "arrival": {"key": stop_key(arrival), "tag": arrival["tag"]},
            "stops": stops,
            "stop_count": len(stops),
            "stops_without_a_name": [s["key"] for s in unnamed],
            "sliders_without_a_spoken_value": [s["key"] for s in mute],
            "stops_without_visible_focus": [s["key"] for s in invisible],
            "stops_with_a_withheld_verdict": [
                {"key": s["key"], "why": s["focus_visible_withheld"]} for s in withheld
            ],
            "operated": operated,
            "negative_controls": negatives,
            "findings": failures,
            "verdict": "every control answers to a keyboard" if not failures else "see findings",
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
        if failures:
            print(f"{len(failures)} finding(s):")
            for line in failures:
                print("  -", line)
            return 1
        print("every control was reached by Tab, named, visibly focused, and operated by key")
        return 0
    finally:
        proc.terminate()
        httpd.shutdown()


if __name__ == "__main__":
    sys.exit(main())
