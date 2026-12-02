"""Prove the ask-27 guards can fail, by putting the credit back over the map on purpose.

A green assertion nobody has watched fail is not evidence. Ask 27 moved the OpenStreetMap credit
out of the map pane and into a strip below it, and two checks are meant to keep it there:

* `tests/test_browser_conformance.py -k "credit or strip"` reads the three files -- markup, map
  script, stylesheet. Cheap, runs in the suite, and blind to everything that needs a browser.
* `scripts/check_credit_outside_the_map.py` drives headless Chrome over all three pages with a
  map, hit-tests the pane on a 4-pixel lattice, and measures the credit's box, contrast and
  clickability. Authoritative, needs Chrome, about two minutes.

Each row below edits one file, runs the guards that are meant to object, and restores the file.
**Both columns are asserted**: a mutation that stops being caught by the guard that used to catch
it fails this script, and so does one that starts objecting to something harmless. The harness is
`control_off_state_guards.run_controls`, so there is one implementation of what a control is.

The interesting rows are the ones only the browser catches. The credit can be put straight back
over the map with three lines of CSS and no change to the markup or the script -- which is the
whole argument for a guard that asks the browser where things ended up rather than asking the
files where they were sent.

    v2/.venv/Scripts/python.exe scripts/control_credit_strip.py
    v2/.venv/Scripts/python.exe scripts/control_credit_strip.py --file-only
    v2/.venv/Scripts/python.exe scripts/control_credit_strip.py --guard g3
"""
from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from control_off_state_guards import Guard, Mutation, run_controls      # noqa: E402

#: The `-k` expression is the same for both pages: the tripwires walk a table of every page with a
#: map, so one of them objects whichever page is broken. `run_controls` refuses to trust a row
#: whose expression selects no test.
TESTS = "credit or strip"

G3 = Guard("g3", "the render spike's map", "g3-render", TESTS,
           ("scripts/check_credit_outside_the_map.py", "--page", "g3"))
PROTO = Guard("proto", "the G5a prototype map", "g5a-protos", TESTS,
              ("scripts/check_credit_outside_the_map.py", "--page", "address-first"))
GUARDS = {g.key: g for g in (G3, PROTO)}

#: The render spike, as it stands after the repair.
OFF = "attributionControl: false,"
MOUNT = "document.getElementById('map-credit').appendChild(credit.onAdd(map));"
STRIP_DIV = '<div id="map-credit"></div>'
STRIP_RULE = """#map-credit {
  flex: 0 0 auto;
  padding: 2px 8px;
  border-top: 1px solid var(--line);
  background: var(--panel);
  color: var(--muted);
  font-size: 11px;
  line-height: 1.6;
  text-align: right;
}"""

#: The prototypes, where the same change is written in the prototypes' own idiom.
PROTO_OFF = "attributionControl: false"
PROTO_MOUNT = ("creditStrip.appendChild(new root.maplibregl.AttributionControl"
               "({ compact: false }).onAdd(map));")

MUTATIONS = [
    # ---- the defect itself, put back the way it was -------------------------------------
    Mutation("MapLibre asked to draw it in the pane again", "app.js", OFF,
             "attributionControl: true,", True, True,
             "the page then has two credits: MapLibre's in the corner of the pane, over the map, "
             "and ours in the strip. The lattice finds the first one", guard=G3),
    Mutation("the mount deleted, so there is no credit at all", "app.js", MOUNT, "", True, True,
             "a map with no OpenStreetMap credit is not a lesser version of ask 27; it is a "
             "licence breach", guard=G3),
    Mutation("the strip taken out of the markup", "index.html", STRIP_DIV, "", True, True,
             "`app.js` does NOT guard the missing element: it throws inside `initMap`, the map "
             "never resolves and the page stops at `Loading manifest`. Loud is right -- the "
             "alternative is a page that silently has no credit", guard=G3),

    # ---- CSS alone, with the markup and the script left exactly as the repair left them.
    # ---- These are the rows the text tripwire cannot see, and the reason the browser guard
    # ---- exists at all.
    Mutation("the strip positioned back over the map", "styles.css", STRIP_RULE,
             STRIP_RULE.replace("  flex: 0 0 auto;",
                                "  position: absolute; right: 0; bottom: 0; width: auto;"),
             False, True,
             "THE SHARPEST ROW: `attributionControl` is still false, the control is still "
             "mounted into `#map-credit`, and three lines of CSS put the whole strip back on top "
             "of the map. Nothing in the files says so", guard=G3),
    Mutation("the strip hidden", "styles.css", STRIP_RULE,
             STRIP_RULE.replace("  flex: 0 0 auto;", "  display: none;"), False, True,
             "the credit is mounted, styled, in the right place in the DOM and invisible",
             guard=G3),
    Mutation("the credit made unclickable", "styles.css", "#map-credit a { color: inherit;",
             "#map-credit a { pointer-events: none; color: inherit;", False, True,
             "`a.click()` would still fire, exactly as `btn.click()` does through "
             "`pointer-events: none`; the hit test is what answers for a household's pointer "
             "(the ask-25 review's sharpest finding, one page over)", guard=G3),
    Mutation("the credit dimmed past readable", "styles.css", STRIP_RULE,
             STRIP_RULE.replace("  color: var(--muted);", "  color: #e8e8ec;"), False, True,
             "1.17:1 on white. A credit nobody can read is not a credit", guard=G3),
    Mutation("the credit asked for compact mode", "app.js",
             "new maplibregl.AttributionControl({ compact: false })",
             "new maplibregl.AttributionControl({ compact: true })", True, False,
             "RECORDED AS THE BROWSER MISSING IT, and that is correct. I predicted a credit "
             "collapsed to a 24px button; measured, MapLibre adds `maplibregl-compact-show` and "
             "leaves the `details` open, so the text still renders in full (1153x18) and only "
             "gains a redundant 24x24 `i` button. Nothing about the credit's visibility, "
             "contrast or clickability changes, so the rendered guard has nothing to object to "
             "and the text guard is what keeps the button out", guard=G3),
    Mutation("a harmless change to how the strip is aligned", "styles.css", STRIP_RULE,
             STRIP_RULE.replace("  text-align: right;", "  text-align: left;"), False, False,
             "neither guard may object: where the text sits inside the strip is a choice, not a "
             "defect", guard=G3),

    # ---- the same mutations in the prototypes, which is where later work copies from -------
    Mutation("MapLibre asked to draw it in the pane again", "shared.js", PROTO_OFF,
             "attributionControl: true", True, True,
             "at a wide window the prototype's pane is 2,402px tall, so an in-pane credit is "
             "BELOW THE FOLD and the lattice cannot see it; the narrow pass is what catches this",
             guard=PROTO),
    Mutation("the mount deleted, so there is no credit at all", "shared.js", PROTO_MOUNT, "",
             True, True, guard=PROTO),
    Mutation("the strip taken out of one prototype page", "address-first.html", STRIP_DIV, "",
             True, True,
             "`shared.js` guards this one (`if (creditStrip)`), because the two prototype pages "
             "share it and a missing strip on one must not break the other. The result is a page "
             "with no credit, which the browser guard reports", guard=PROTO),
    Mutation("the credit made unclickable", "shared.css", "#map-credit a { color: inherit;",
             "#map-credit a { pointer-events: none; color: inherit;", False, True, guard=PROTO),
]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-only", action="store_true",
                    help="skip the browser guards, which need Chrome and port 8111/9234")
    ap.add_argument("--guard", choices=sorted(GUARDS), default=None,
                    help="run only the rows for one page")
    args = ap.parse_args(argv)

    rows = [m for m in MUTATIONS if args.guard is None or m.guard.key == args.guard]
    if not rows:
        print("no mutations selected")
        return 2
    return run_controls(rows, file_only=args.file_only)


if __name__ == "__main__":
    sys.exit(main())
