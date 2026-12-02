"""Prove the keyboard pass can fail, by breaking the page for a keyboard on purpose.

`reach_the_controls_with_a_keyboard.py` says every control is reachable by Tab, named, visibly
focused, and operable by key. A green run nobody has watched fail is not evidence. Two checks
answer for this and they are NOT interchangeable:

* `tests/test_browser_conformance.py -k "slider_is_named"` reads `app.js`. It sees an attribute
  that has gone and nothing else.
* `scripts/reach_the_controls_with_a_keyboard.py` walks the tab order in a browser, asks it for
  each stop's accessible name, measures the focus ring in pixels, and presses keys. It is the
  only one that can see a `tabindex` that removes a control from the order, an `outline: none`
  that hides where the keyboard is, or a MapLibre handler that has been turned off.

**The sharpest rows are the two that must be caught by exactly one of the two guards**, and the
pair that separates this pass from the pointer pass: `pointer-events: none` is invisible to a
keyboard, and `tabindex="-1"` is invisible to a pointer. A table in which every row is caught by
everything cannot tell a guard from an alarm.

    v2/.venv/Scripts/python.exe scripts/control_keyboard_reach.py
    v2/.venv/Scripts/python.exe scripts/control_keyboard_reach.py --file-only
"""
from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from control_off_state_guards import Guard, Mutation, run_controls          # noqa: E402

TESTS = "slider_is_named"

KEYBOARD = Guard("keyboard", "the render spike under a keyboard", "g3-render", TESTS,
                 ("scripts/reach_the_controls_with_a_keyboard.py",
                  "--out", "files/control-run-keyboard.json",
                  "--port", "8151", "--debug-port", "9271"))
GUARDS = {KEYBOARD.key: KEYBOARD}

#: The page as it stands. Rows that APPEND leave these in place, which is the more realistic
#: attack: everything a reader checks first is still there.
SLIDER = ('<input type="range" id="th-${i}" min="1" max="60" step="1"\n'
          '               aria-labelledby="name-${i}" aria-describedby="val-${i}">')
VALUETEXT = "slider.setAttribute('aria-valuetext', `${slider.value} minutes or less`);"
ROW_LABEL = '<label class="name" id="name-${i}" for="en-${i}">${layer.label}</label>'
SLIDER_RULE = """.layer input[type="range"] {
  width: 100%;
  margin: 4px 0 0;
  touch-action: pan-y;
}"""
POLYGONIZE = '<button id="btn-polygonize" class="primary" disabled>Polygonize</button>'
MAP_BUILD = "      const map = new maplibregl.Map({"

MUTATIONS = [
    # ---- only the browser walking the tab order can see these -----------------------------
    Mutation("Polygonize taken out of the tab order", "index.html", POLYGONIZE,
             POLYGONIZE.replace("<button ", '<button tabindex="-1" '), False, True,
             "THE PAIR THAT SEPARATES THIS PASS FROM THE POINTER PASS: a pointer presses this "
             "button exactly as before and every mouse measurement stays green, while a keyboard "
             "can never reach it. The markup still shows a button with a handler",
             guard=KEYBOARD),
    Mutation("the focus ring hidden on the sliders", "styles.css", SLIDER_RULE,
             SLIDER_RULE + "\n.layer input[type=\"range\"]:focus-visible { outline: none; }",
             False, True,
             "the sliders stay reachable and operable; a keyboard user simply cannot see where "
             "they are. Only a pixel measurement of the focused box against the resting one can "
             "tell, which is why that measurement is not read off a stylesheet", guard=KEYBOARD),
    Mutation("the map's keyboard handler turned off", "app.js", MAP_BUILD,
             MAP_BUILD.replace("new maplibregl.Map({", "new maplibregl.Map({\n      keyboard: false,"),
             False, True,
             "the canvas still takes focus and still has the name `Map`, and the arrow keys do "
             "nothing. A household who cannot use a mouse then cannot move the map at all",
             guard=KEYBOARD),

    # ---- caught by both, which is what a cheap tripwire is for -----------------------------
    Mutation("the sliders' name removed", "app.js", SLIDER,
             SLIDER.replace(' aria-labelledby="name-${i}"', ""), True, True,
             "the defect this whole pass found: ten sliders announcing `slider, 20` with no "
             "criterion and no unit. The tripwire reads the attribute in a second; the browser "
             "asks for the accessible name the way a reader would compute it", guard=KEYBOARD),
    Mutation("the sliders' spoken value removed", "app.js", VALUETEXT, "", True, True,
             "the name comes back and the VALUE goes mute: `20`, where the only place the unit "
             "appears is a span nothing points at", guard=KEYBOARD),
    Mutation("the label's id removed, so the name points at nothing", "app.js", ROW_LABEL,
             ROW_LABEL.replace(' id="name-${i}"', ""), True, True,
             "`aria-labelledby` still names an element -- one that no longer exists, which is the "
             "same as having no name and reads as perfectly correct markup", guard=KEYBOARD),

    # ---- and one that must be caught by neither --------------------------------------------
    Mutation("a criterion's label reworded", "app.js", ROW_LABEL,
             ROW_LABEL.replace("${layer.label}</label>", "${layer.label} limit</label>"),
             False, False,
             "what a control is CALLED is a product decision. The name is still present, still "
             "attached, and still describes the control, so neither check may object",
             guard=KEYBOARD),
]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-only", action="store_true",
                    help="skip the browser pass, which needs Chrome and ports 8151/9271")
    args = ap.parse_args(argv)
    return run_controls(MUTATIONS, file_only=args.file_only)


if __name__ == "__main__":
    sys.exit(main())
