"""Press this page's controls with real browser input events, and watch what they do.

Why this exists
---------------
Every state change this project has recorded was made by script. `render_bundle_headless.py`
drives the criteria panel with `checkbox.click()` and by assigning `slider.value`;
`run_placement_probe_headless.py` moved a real pointer but only to hover. The records say so
plainly: *"THIS SPOT, Polygonize and Auto-bench are not touched by this run."*

That gap has a measured shape. The ask-25 review found an `Unmute` button that a scripted
`btn.click()` kept pressing happily while `pointer-events: none` meant a household could not press
it at all (ledger 71), and the ask-27 review found a licence link whose click was cancelled while
every geometric measurement said it was reachable. A control that answers to a script and not to a
person is a control nobody has tested.

So this presses each control the way a household does: `Input.dispatchMouseEvent` over the
DevTools Protocol, at the control's own centre, after asking the browser's hit test what is
actually there -- and then asserts the thing the control is FOR, from what the page shows
afterwards.

    v2/.venv/Scripts/python.exe scripts/press_the_controls_with_a_real_pointer.py

What it does not do
-------------------
Judge the numbers. Whether Polygonize takes 40ms or 400ms is `g3-rendering.md`'s question; this
asks whether pressing it does anything at all, and whether a person could.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from render_bundle_headless import (                                        # noqa: E402
    WS, attach, find_chrome, js, screenshot, serve, wait_ready,
)

V2 = HERE.parent
SPIKE = V2 / "spikes" / "g3-render"
DOCS = V2.parent / "docs"
ARTIFACT = DOCS / "experiments" / "s3-16-the-controls-under-a-real-pointer.json"

#: How long to wait for a control's effect. Auto-bench runs twenty recomputes and awaits a repaint
#: between each, so it is the slow one; the rest answer in well under a second.
SETTLE_MS = 45_000

#: What the page shows, read in one call. Every assertion below is about one of these fields
#: rather than about the page's internals, because what a household gets is the page's surface.
STATE_JS = r"""
  (() => {
    const text = (id) => {
      const el = document.getElementById(id);
      return el ? (el.textContent || '').trim() : null;
    };
    // **What a pointer at the middle of one element actually hits.** `el.click()` ignores every
    // one of the reasons this can be something else. Used for every control, not only the
    // buttons: the first version of this script built this dict IN PYTHON for the checkbox and
    // the slider -- `the_pointer_reaches_it: true` with nothing having asked -- so the record
    // asserted a browser reading no browser had made, and a slider under `pointer-events: none`
    // would have been recorded as reached and inert. Review 2026-12-02, finding 2.
    const hit = (el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      const s = window.getComputedStyle(el);
      const cx = r.left + r.width / 2;
      const cy = r.top + r.height / 2;
      const at = r.width > 0 && r.height > 0 ? document.elementFromPoint(cx, cy) : null;
      return {
        label: (el.textContent || '').trim(),
        disabled: !!el.disabled,
        box: { left: +r.left.toFixed(1), top: +r.top.toFixed(1),
               width: +r.width.toFixed(1), height: +r.height.toFixed(1) },
        pointerEvents: s.pointerEvents,
        the_pointer_reaches_it: !!at && (at === el || el.contains(at)),
        what_the_pointer_lands_on_instead: at && !(at === el || el.contains(at))
          ? at.tagName.toLowerCase() + (at.id ? '#' + at.id : '')
            + (at.className ? '.' + String(at.className).split(' ')[0] : '')
          : null,
      };
    };
    const button = (id) => hit(document.getElementById(id));
    const rows = [...document.querySelectorAll('#layers .layer')].map((row, i) => {
      const box = row.querySelector('input[type=checkbox]');
      const slider = row.querySelector('input[type=range]');
      const srect = slider ? slider.getBoundingClientRect() : null;
      const brect = box ? box.getBoundingClientRect() : null;
      return {
        index: i,
        label: ((row.querySelector('.name') || {}).textContent || '').trim(),
        checked: !!(box && box.checked),
        off_class: row.classList.contains('off'),
        value: slider ? Number(slider.value) : null,
        shown: ((document.getElementById('val-' + i) || {}).textContent || '').trim(),
        // The browser's own hit test for this row's two controls, on the same footing as the
        // buttons'. `checkbox_box` and `slider_box` are kept because the press targets them.
        checkbox_hit: hit(box),
        slider_hit: hit(slider),
        checkbox_box: brect ? { left: +brect.left.toFixed(1), top: +brect.top.toFixed(1),
                                width: +brect.width.toFixed(1),
                                height: +brect.height.toFixed(1) } : null,
        slider_box: srect ? { left: +srect.left.toFixed(1), top: +srect.top.toFixed(1),
                              width: +srect.width.toFixed(1),
                              height: +srect.height.toFixed(1) } : null,
        slider_bounds: slider ? { lo: Number(slider.min), hi: Number(slider.max),
                                  step: Number(slider.step) } : null,
      };
    });
    return {
      buttons: {
        polygonize: button('btn-polygonize'),
        clear: button('btn-clear'),
        bench: button('btn-bench'),
        reset: button('btn-reset'),
      },
      rows,
      card: text('card'),
      card_cell: text('card-cell'),
      // The polygon timings, which are `-` until Polygonize has run and `-` again after Clear.
      polygon: {
        mask: text('pl-mask'), contour: text('pl-contour'), transform: text('pl-transform'),
        render: text('pl-render'), total: text('pl-total'), topology: text('pl-topology'),
        area: text('pl-area'), valid: text('pl-valid'),
      },
      // And the median panel, which only fills once changes have been timed. **The ids are the
      // page's, checked against the page before anything is pressed.** The first version read
      // `st-repaint` and `st-worker`, which do not exist: `text()` returned null, null read as
      // empty, and empty read as `Auto-bench did nothing`. A field that is absent and a field
      // that is blank are not the same reading, and only one of them is about the control.
      timings: {
        total: text('st-total'), compute: text('st-compute'), transfer: text('st-transfer'),
        samples: text('st-samples'),
      },
      error_banner: (() => {
        const el = document.getElementById('banner-error');
        return el && !el.hidden ? (el.textContent || '').trim() : null;
      })(),
    };
  })()
"""


#: Every element id this script reads, checked against the page before a single control is
#: pressed. **This is the instrument check**, and it exists because the first version of this
#: script read `st-repaint` and `st-worker`, which the page has never had: the lookups returned
#: null, null read as blank, and blank read as `Auto-bench did nothing`. A run that reports a
#: control as inert because the field it was watching is gone is worse than no run at all.
IDS_JS = r"""
  ((ids) => ids.filter((id) => !document.getElementById(id)))(__IDS__)
"""

REQUIRED_IDS = [
    "btn-polygonize", "btn-clear", "btn-bench", "btn-reset",
    "card", "card-cell", "layers", "banner-error",
    "pl-mask", "pl-contour", "pl-transform", "pl-render", "pl-total", "pl-topology",
    "pl-area", "pl-valid",
    "st-total", "st-compute", "st-transfer", "st-samples",
]

#: The per-row ids, which are built from the manifest and so are not a fixed list. `STATE_JS`
#: reads `val-<i>` for every row, and the list above claimed to be every id this script reads
#: while leaving them out (review 2026-12-02, prose correction). Checked against the rows the
#: page actually built, which is also a check that it built any.
ROW_IDS_JS = r"""
  (() => {
    const rows = document.querySelectorAll('#layers .layer').length;
    const missing = [];
    for (let i = 0; i < rows; i += 1) {
      for (const id of ['en-' + i, 'th-' + i, 'val-' + i]) {
        if (!document.getElementById(id)) { missing.push(id); }
      }
    }
    return {rows: rows, missing: missing};
  })()
"""


#: The files that make up the page. A record of what this page did is worthless for a different
#: page, so the digest of each goes in the record and the test module recomputes it.
PAGE_FILES = ("index.html", "app.js", "styles.css", "card.js", "worker.js")


def page_digest() -> dict[str, str]:
    """Twelve hex characters of SHA-256 per page file, with line endings normalised.

    Normalised because a checkout can turn `\\r\\n` into `\\n` without changing anything the page
    does, and a digest that moves with the checkout fires for the wrong reason.
    """
    got = {}
    for name in PAGE_FILES:
        path = SPIKE / name
        if path.exists():
            raw = path.read_bytes().replace(b"\r\n", b"\n")
            got[name] = hashlib.sha256(raw).hexdigest()[:12]
    return got


def press(ws: WS, box: dict, *, dx: float = 0.0, dy: float = 0.0) -> tuple[float, float]:
    """A real mouse press and release at a control's centre, offset if asked.

    Not `el.click()`: that dispatches straight to the node and skips hit testing, so it presses
    controls a pointer cannot reach. The move comes first, because a page can reasonably decide
    that a press with no preceding movement is not a person.
    """
    x = box["left"] + box["width"] / 2 + dx
    y = box["top"] + box["height"] / 2 + dy
    ws.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y,
                                         "button": "none", "buttons": 0})
    ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y,
                                         "button": "left", "buttons": 1, "clickCount": 1})
    ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y,
                                         "button": "left", "buttons": 0, "clickCount": 1})
    return x, y


def drag(ws: WS, box: dict, *, to_fraction: float) -> None:
    """Drag a slider's thumb along its track with real input events."""
    y = box["top"] + box["height"] / 2
    start = box["left"] + box["width"] / 2
    end = box["left"] + box["width"] * to_fraction
    ws.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": start, "y": y,
                                         "button": "none", "buttons": 0})
    ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": start, "y": y,
                                         "button": "left", "buttons": 1, "clickCount": 1})
    steps = 6
    for i in range(1, steps + 1):
        ws.call("Input.dispatchMouseEvent",
                {"type": "mouseMoved", "x": start + (end - start) * i / steps, "y": y,
                 "button": "left", "buttons": 1})
    ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": end, "y": y,
                                         "button": "left", "buttons": 0, "clickCount": 1})


def wait_until(ws: WS, test, *, settle_ms: int = SETTLE_MS, poll: float = 0.2):
    """Poll the page's own surface until `test(state)` holds, and return the last state read."""
    deadline = time.time() + settle_ms / 1000
    state = js(ws, STATE_JS)
    while time.time() < deadline:
        if test(state):
            return state, True
        time.sleep(poll)
        state = js(ws, STATE_JS)
    return state, test(state)


def samples_in_window(shown: str | None) -> int:
    """`6 / 20` -> 6. The page writes `state.window.length / 20` into `st-samples`.

    Parsed rather than compared as a string, because what Auto-bench is for is twenty timed
    changes and the window filling is the only reading that says they happened.
    """
    if not shown:
        return 0
    head = shown.split("/", 1)[0].strip()
    try:
        return int(head)
    except ValueError:
        return 0


def blank(value) -> bool:
    """`-` in the page's own dash, which is an en dash, or nothing at all."""
    return value in (None, "", "–", "-")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path, default=ARTIFACT)
    ap.add_argument("--png", type=pathlib.Path,
                    default=DOCS / "experiments" / "s3-16" / "after-the-controls-were-pressed.png")
    ap.add_argument("--port", type=int, default=8121)
    ap.add_argument("--debug-port", type=int, default=9244)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--window", default="1600,1000")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g3-controls-")
    url = f"http://127.0.0.1:{args.port}/index.html"
    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={profile}",
         f"--remote-debugging-port={args.debug_port}", f"--window-size={args.window}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    failures: list[str] = []
    pressed: list[dict] = []
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")
        version = ws.call("Browser.getVersion")
        if not wait_ready(ws):
            raise SystemExit("the page never reported G3Probe.ready()")
        time.sleep(1.0)

        # ---- the instrument, before anything it says is believed ---------------------------
        missing = js(ws, IDS_JS.replace("__IDS__", json.dumps(REQUIRED_IDS)))
        if missing:
            raise SystemExit(
                f"this script reads {missing}, and the page has no such element(s). Every "
                "assertion below would read them as blank, and blank reads as `the control did "
                "nothing` -- which is how the first run of this script reported Auto-bench as "
                "inert. Fix the ids before trusting a single line of its output.")
        rows_check = js(ws, ROW_IDS_JS)
        if rows_check["rows"] == 0:
            raise SystemExit("the page built no criterion rows, so there are no criteria to "
                             "press and every row assertion below would be vacuous")
        if rows_check["missing"]:
            raise SystemExit(
                f"the page built {rows_check['rows']} criterion rows and these per-row elements "
                f"are missing: {rows_check['missing']}. `STATE_JS` reads all three per row.")

        #: The state the page opened in, read once, before anything is pressed. Reset is checked
        #: against THIS and not against a name that later steps reassign.
        at_rest = js(ws, STATE_JS)
        opening = at_rest

        def record(what: str, control: dict, before: dict, after: dict, ok: bool,
                   expected: str) -> None:
            pressed.append({
                "control": what,
                "label": control["label"],
                "its_box": control["box"],
                "the_pointer_reaches_it": control["the_pointer_reaches_it"],
                "what_the_pointer_lands_on_instead": control["what_the_pointer_lands_on_instead"],
                "pointer_events": control["pointerEvents"],
                "disabled_before": control["disabled"],
                "what_was_expected": expected,
                "did_it_happen": ok,
                "before": before,
                "after": after,
            })
            print(f"  {what:<22} {'did what it is for' if ok else 'DID NOTHING'}")
            if not ok:
                failures.append(f"{what}: pressed with a real pointer and {expected} did not "
                                "happen")

        def reachable(what: str, control: dict) -> bool:
            if control is None:
                failures.append(f"{what}: the control is not on the page at all")
                return False
            if control["disabled"]:
                failures.append(
                    f"{what}: disabled when this run reached it, so a press proves nothing. The "
                    "overlay paints before any of this and enables these controls; a disabled "
                    "one here means the page never got that far")
                return False
            if not control["the_pointer_reaches_it"]:
                failures.append(
                    f"{what}: a pointer at its centre lands on "
                    f"{control['what_the_pointer_lands_on_instead']} rather than the control "
                    f"(pointer-events: {control['pointerEvents']}). A script would press it "
                    "anyway, which is how this kind of defect survives")
                return False
            return True

        print("pressing the controls with a real pointer")

        # ---- 1. Polygonize -----------------------------------------------------------------
        if reachable("Polygonize", opening["buttons"]["polygonize"]):
            before = opening
            press(ws, before["buttons"]["polygonize"]["box"])
            after, ok = wait_until(
                ws, lambda s: not blank(s["polygon"]["area"]) and not blank(s["polygon"]["total"]))
            record("Polygonize", before["buttons"]["polygonize"],
                   before["polygon"], after["polygon"], ok,
                   "the polygon's area and total time appear in the panel")
            if ok and after["buttons"]["clear"]["disabled"]:
                failures.append("Polygonize ran and `Clear polygon` is still disabled, so there "
                                "is no way back from it")
            opening = after

        # ---- 2. Clear polygon --------------------------------------------------------------
        if reachable("Clear polygon", opening["buttons"]["clear"]):
            before = opening
            press(ws, before["buttons"]["clear"]["box"])
            after, ok = wait_until(
                ws, lambda s: blank(s["polygon"]["area"]) and blank(s["polygon"]["total"]),
                settle_ms=8000)
            record("Clear polygon", before["buttons"]["clear"],
                   before["polygon"], after["polygon"], ok,
                   "the polygon's figures go back to their dash")
            if ok and not after["buttons"]["clear"]["disabled"]:
                failures.append("the polygon was cleared and `Clear polygon` is still enabled")
            opening = after

        # ---- 3. a criterion, ticked with a real pointer ------------------------------------
        ticked = None            # which row was ticked, so the slider step can use the same one
        off_rows = [r for r in opening["rows"] if not r["checked"]]
        if not off_rows:
            failures.append("every criterion is already on, so there is nothing to tick")
        else:
            row = off_rows[0]
            ticked = row["index"]
            if reachable(f"criterion {row['label']!r}", row["checkbox_hit"]):
                before = opening
                press(ws, row["checkbox_box"])
                after, ok = wait_until(
                    ws, lambda s: s["rows"][ticked]["checked"], settle_ms=8000)
                record(f"criterion {row['label']!r}", row["checkbox_hit"],
                       {"checked": row["checked"], "off_class": row["off_class"]},
                       {"checked": after["rows"][ticked]["checked"],
                        "off_class": after["rows"][ticked]["off_class"]},
                       ok, "the criterion is ticked")
                if ok and after["rows"][ticked]["off_class"]:
                    failures.append(
                        f"{row['label']!r} is ticked and its row still carries the `off` class, "
                        "so the panel shows a criterion in use as one that is not")
                opening = after

        # ---- 4. a slider, dragged with a real pointer --------------------------------------
        # **The slider of the criterion just ticked**, when there was one. The first version took
        # the first checked row, which need not be that one, while the note said otherwise:
        # review 2026-12-02, prose correction on `project-phase1-s3-the-controls-under-a-real-
        # pointer.md:37`. Which row it was is recorded, so the record answers for itself.
        row = next((r for r in opening["rows"]
                    if r["index"] == ticked and r["checked"] and r["slider_box"]), None)
        if row is None:
            row = next((r for r in opening["rows"] if r["checked"] and r["slider_box"]), None)
        if row is None:
            failures.append("no enabled criterion has a slider to drag")
        elif reachable(f"the {row['label']!r} slider", row["slider_hit"]):
            before = opening
            # Toward the far end, so the value must change whatever it started at.
            fraction = 0.9 if row["value"] < (row["slider_bounds"]["hi"] * 0.6) else 0.1
            drag(ws, row["slider_box"], to_fraction=fraction)
            after, ok = wait_until(
                ws, lambda s: s["rows"][row["index"]]["value"] != row["value"], settle_ms=8000)
            moved = after["rows"][row["index"]]
            record(f"the {row['label']!r} slider", row["slider_hit"],
                   {"value": row["value"], "shown": row["shown"],
                    "row": row["index"], "was_the_row_just_ticked": row["index"] == ticked},
                   {"value": moved["value"], "shown": moved["shown"]}, ok,
                   "the minute changes")
            if ok and f"{moved['value']} min" not in (moved["shown"] or ""):
                failures.append(
                    f"the slider holds {moved['value']} and the panel reads {moved['shown']!r}, "
                    "so a household is told a different number from the one being computed")
            opening = after

        # ---- 5. Auto-bench, the slowest ----------------------------------------------------
        if reachable("Auto-bench", opening["buttons"]["bench"]):
            before = opening
            # **The condition has to be about THIS press.** The first version waited for the
            # median timings to stop being blank -- and they had stopped being blank three steps
            # earlier, when ticking a criterion and dragging a slider each caused a recompute. So
            # it was satisfied before the button was pressed, and Auto-bench was recorded as
            # working without having done anything. The button runs twenty changes and the
            # samples window holds twenty, so what it is FOR is a full window.
            #
            # **A FULL WINDOW IS NOT TWENTY CHANGES**, and this waited only for a full window.
            # `app.js` keeps the window at twenty by shifting the oldest out, so from six it takes
            # fourteen more -- and a loop bound of fourteen would have satisfied this and the
            # record test both (review 2026-12-02, finding 5). What the button is for is twenty
            # changes, and what the page shows of that is the button going disabled while it runs
            # and enabled again at the end. So the condition now has three parts: the window
            # must start UNFULL or there is nothing to watch fill, the run must finish (the
            # button comes back), and the window must be full when it does.
            was = samples_in_window(before["timings"]["samples"])
            if was >= 20:
                failures.append(
                    f"the samples window already holds {was} of 20 before Auto-bench was "
                    "pressed, so a full window afterwards would say nothing about this press. "
                    "Something earlier in this run filled it; the order of the steps is wrong")
            else:
                press(ws, before["buttons"]["bench"]["box"])
                # It must first go BUSY, or `enabled again` is just its resting state.
                busy, started = wait_until(
                    ws, lambda s: s["buttons"]["bench"]["disabled"], settle_ms=8000)
                after, ok = wait_until(
                    ws, lambda s: not s["buttons"]["bench"]["disabled"]
                    and samples_in_window(s["timings"]["samples"]) >= 20
                    and not blank(s["timings"]["total"]) and not blank(s["timings"]["compute"]))
                record("Auto-bench", before["buttons"]["bench"],
                       {**before["timings"], "samples_in_window": was,
                        "button_disabled": before["buttons"]["bench"]["disabled"]},
                       {**after["timings"],
                        "samples_in_window": samples_in_window(after["timings"]["samples"]),
                        "button_disabled": after["buttons"]["bench"]["disabled"],
                        "went_busy_while_running": started},
                       ok and started,
                       f"the button goes disabled while it runs, comes back enabled, and the "
                       f"samples window is full at the end -- from {was} of 20")
                if ok and not started:
                    failures.append(
                        "Auto-bench never showed as running: its button stayed enabled "
                        "throughout, so a full window at the end could have come from anything "
                        "else that recomputes")
                opening = after

        # ---- 6. Reset, which must restore the OPENING state --------------------------------
        #
        # **AGAINST THE STATE THE PAGE OPENED IN**, which is `at_rest`, captured before anything
        # was pressed. The first version compared against `opening`, a name reassigned after each
        # of the five steps above, and accepted ANY change plus "not everything checked" -- so
        # `resetAll` assigning `checked = false` would have passed, while a comment here claimed
        # the opposite (review 2026-12-02, finding 4).
        if reachable("Reset", opening["buttons"]["reset"]):
            before = opening
            wanted = {"checked": [r["checked"] for r in at_rest["rows"]],
                      "values": [r["value"] for r in at_rest["rows"]],
                      "shown": [r["shown"] for r in at_rest["rows"]]}
            moved_away = (wanted["checked"] != [r["checked"] for r in before["rows"]]
                          or wanted["values"] != [r["value"] for r in before["rows"]])
            if not moved_away:
                failures.append(
                    "the criteria are already in their opening state before Reset was pressed, "
                    "so restoring them proves nothing. The steps above are supposed to have "
                    "moved them")
            press(ws, before["buttons"]["reset"]["box"])
            after, ok = wait_until(
                ws, lambda s: [r["checked"] for r in s["rows"]] == wanted["checked"]
                and [r["value"] for r in s["rows"]] == wanted["values"]
                and [r["shown"] for r in s["rows"]] == wanted["shown"],
                settle_ms=15000)
            record("Reset", before["buttons"]["reset"],
                   {"checked": [r["checked"] for r in before["rows"]],
                    "values": [r["value"] for r in before["rows"]],
                    "had_moved_away_from_the_opening_state": moved_away},
                   {"checked": [r["checked"] for r in after["rows"]],
                    "values": [r["value"] for r in after["rows"]],
                    "the_opening_state": wanted},
                   ok, "every criterion and every minute is back to the value the page opened "
                       "with, element by element")
            # "Everything on" is the specific wrong answer `resetAll` gave once, and it is worth
            # naming even though the equality above already excludes it.
            if ok and all(r["checked"] for r in after["rows"]):
                failures.append(
                    "Reset turned every criterion on, AND that is apparently the opening state, "
                    "which is the intersection of all of them -- the blank map `layerOpensOn` "
                    "exists to prevent")

        state = js(ws, STATE_JS)
        if state["error_banner"]:
            failures.append(f"the page is showing an error banner: {state['error_banner']!r}")

        args.png.parent.mkdir(parents=True, exist_ok=True)
        screenshot(ws, args.png)
        try:
            shot = str(args.png.resolve().relative_to(V2.parent)).replace("\\", "/")
        except ValueError:
            shot = str(args.png.resolve())

        report = {
            "what_this_is": (
                "every control on the G3 render spike pressed with REAL browser input events over "
                "the DevTools Protocol, with the browser's own hit test asked first what is at "
                "each control, and the page's own surface read afterwards to see whether the "
                "control did the thing it is for"),
            "when": datetime.date.today().isoformat(),
            "where": {
                "browser": f"{version.get('product')}, headless=new, window {args.window}, "
                           "devicePixelRatio 1",
                "driven_by": "scripts/press_the_controls_with_a_real_pointer.py over the DevTools "
                             "Protocol; the page is served from loopback by the same script",
                # **Which page this was**, so the record cannot be quoted for a page that has
                # since changed. Nothing bound the two before: altering a button's CSS left
                # every historical assertion in the test module untouched (review 2026-12-02,
                # finding 8; also R10/R16 of the ask-27 review, which asked for exactly this).
                "the_page_as_it_was": page_digest(),
            },
            "why_this_run_exists": (
                "every state change this project had recorded was made by script. "
                "`render_bundle_headless.py` ticks criteria with `checkbox.click()` and assigns "
                "`slider.value`; the placement runs moved a real pointer but only to hover. Both "
                "records say `THIS SPOT, Polygonize and Auto-bench are not touched by this run`. "
                "The ask-25 review found an Unmute button that `btn.click()` pressed happily "
                "while `pointer-events: none` stopped a household pressing it at all, and the "
                "ask-27 review found a licence link whose click was cancelled while every "
                "measurement said it was reachable. A control that answers to a script and not to "
                "a person is a control nobody has tested"),
            "the_controls": pressed,
            "the_state_it_ended_in": state,
            "the_screenshot": shot,
            "the_runs_own_verdict": {
                "clean": not failures,
                "problems": list(failures),
            },
            "what_this_establishes": (
                f"that {len(pressed)} controls on this page respond to a real pointer, and that "
                "each one did what it is for, read from the page's own surface rather than from "
                "its internals"
                if not failures else
                "NOTHING YET: this run reported problems, listed in `the_runs_own_verdict`"),
            "what_this_does_not_establish": [
                "anything about how long any of it takes. Whether Polygonize costs 40ms or 400ms "
                "is the question docs/experiments/g3-rendering.md answers; this one asks whether "
                "pressing it does anything at all.",
                "anything about a phone, or about touch. One desktop Chrome, mouse events, "
                "devicePixelRatio 1.",
                "that the polygon is CORRECT. The area and the validity flag are read as evidence "
                "that polygonizing ran, not checked against the mask.",
                "anything about keyboard operation, which is a separate question with its own "
                "answer and has not been asked here.",
            ],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.out.name} and {args.png.name}")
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
        print(f"FAILED: {len(failures)} problem(s)")
        for line in failures:
            print("  -", line)
        return 1
    print(f"all {len(pressed)} controls answered a real pointer and did what they are for")
    return 0


if __name__ == "__main__":
    sys.exit(main())
