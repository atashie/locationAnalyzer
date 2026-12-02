"""Prove the real-pointer control pass can fail, by making the controls unpressable on purpose.

`press_the_controls_with_a_real_pointer.py` says six controls answer a real pointer and do what
they are for. A green run nobody has watched fail is not evidence, and this is the table that
makes it one. Two checks answer for the controls and they are not interchangeable:

* `tests/test_browser_conformance.py -k "wired or real_pointer_pass"` reads the markup and
  `app.js`. It sees a handler that has gone and nothing else.
* `scripts/press_the_controls_with_a_real_pointer.py` presses each control with
  `Input.dispatchMouseEvent` and reads the page afterwards. It is the only one that can see
  `pointer-events: none`, something drawn over a button, or a control that changes the wrong
  thing.

The sharpest rows are the ones only the browser catches, and they are the reason this pass exists
at all: a scripted `btn.click()` goes straight to the node and keeps passing while a household
cannot press the control (ledger 71, found on a prototype's Unmute button).

    v2/.venv/Scripts/python.exe scripts/control_real_pointer_presses.py
    v2/.venv/Scripts/python.exe scripts/control_real_pointer_presses.py --file-only
"""
from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from control_off_state_guards import Guard, Mutation, run_controls      # noqa: E402

TESTS = "wired or real_pointer_pass"

PRESSES = Guard("presses", "the render spike's controls", "g3-render", TESTS,
                ("scripts/press_the_controls_with_a_real_pointer.py",
                 "--out", "files/control-run.json",
                 "--png", "files/control-run.png"))
GUARDS = {PRESSES.key: PRESSES}

#: The page as it stands. Rows that APPEND leave these in place, which is the more realistic
#: attack: everything a reader checks first is still there.
BUTTON_RULE = """button {
  font: inherit;
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fafafa;
  color: var(--ink);
  cursor: pointer;
}"""
CLEAR_WIRING = "el.btnClear.addEventListener('click', clearPolygon);"
RESET_CHECKBOX = "$(`en-${i}`).checked = on;"
POLYGONIZE_LABEL = '<button id="btn-polygonize" class="primary" disabled>Polygonize</button>'

MUTATIONS = [
    # ---- only the browser can see these ---------------------------------------------------
    Mutation("every button made unpressable", "styles.css", BUTTON_RULE,
             BUTTON_RULE + "\nbutton { pointer-events: none; }", False, True,
             "LEDGER 71 ON THIS PAGE: `btn.click()` presses straight through this, so every "
             "scripted run in this project would keep passing while a household could not press "
             "a single control", guard=PRESSES),
    Mutation("one button covered by something transparent", "styles.css", BUTTON_RULE,
             BUTTON_RULE + "\n.actions { position: relative; }\n"
             ".actions::after { content: \"\"; position: absolute; inset: 0; }", False, True,
             "nothing about the buttons changes; something is simply drawn over them. The hit "
             "test is the only check that can tell", guard=PRESSES),
    Mutation("the slider made unpressable", "styles.css", BUTTON_RULE,
             BUTTON_RULE + "\n#layers input[type=range] { pointer-events: none; }", False, True,
             "a drag then moves nothing, while assigning `slider.value` -- which is how every "
             "earlier run changed a criterion -- goes on working", guard=PRESSES),
    Mutation("Reset turning every criterion on", "app.js", RESET_CHECKBOX,
             "$(`en-${i}`).checked = true;", False, True,
             "the defect `resetAll`'s own comment records: with seven criteria, everything on is "
             "the intersection of all of them, which is the blank map `layerOpensOn` prevents. "
             "The run presses Reset and reads what the panel holds afterwards", guard=PRESSES),

    # ---- and the one the text tripwire exists for ------------------------------------------
    Mutation("Clear polygon left with no handler", "app.js", CLEAR_WIRING, "", True, True,
             "a button in the markup with nothing listening. The tripwire reads the pair in a "
             "second; the browser pass presses it and watches the panel not go back to its dash",
             guard=PRESSES),

    # ---- and one that must be caught by neither --------------------------------------------
    Mutation("a button's label reworded", "index.html", POLYGONIZE_LABEL,
             POLYGONIZE_LABEL.replace(">Polygonize<", ">Draw the outline<"), False, False,
             "what a control is CALLED is a product decision, not a defect. Neither check may "
             "object, and a table where every row is caught cannot tell a guard from an alarm",
             guard=PRESSES),
]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-only", action="store_true",
                    help="skip the browser pass, which needs Chrome and port 8121/9244")
    args = ap.parse_args(argv)
    return run_controls(MUTATIONS, file_only=args.file_only)


if __name__ == "__main__":
    sys.exit(main())
