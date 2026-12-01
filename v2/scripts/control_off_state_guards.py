"""Prove the ask-24a guards can fail, by breaking the page on purpose.

A green assertion nobody has watched fail is not evidence, and the controls that established
these ones lived in a session scratchpad, one cleanup away from gone. `CLAUDE.md` already says
anything needed to rebuild an artifact is committed alongside it; a control is exactly that for a
claim. The review of the first repair made the point concretely: it could not check the mutations,
the isolation or the restoration, because none of it was in the repository.

Each mutation below edits `spikes/g3-render/styles.css` or `app.js`, runs the guard that is meant
to object, and restores the file. The originals are read once, up front, and written back in a
`finally`, so an interrupted run still leaves the tree clean -- but the run also verifies that
afterwards rather than trusting it.

Two guards, and the point of the table is that they are NOT interchangeable:

* `tests/test_browser_conformance.py` reads the files. Cheap, runs in the suite, and blind to
  anything that needs a browser to evaluate.
* `scripts/render_bundle_headless.py::check_panel` reads what Chrome computed. Authoritative,
  needs Chrome and about forty seconds.

A row expecting `file` means the text tripwire must object; `browser` means only the rendered
check can see it. **Both columns are asserted**, so a mutation that stops being caught by the
guard that used to catch it fails this script.

    v2/.venv/Scripts/python.exe scripts/control_off_state_guards.py
    v2/.venv/Scripts/python.exe scripts/control_off_state_guards.py --file-only
"""
from __future__ import annotations

import argparse
import dataclasses
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
SPIKE = V2 / "spikes" / "g3-render"
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"

#: The rule as it stands. Several mutations replace it; the rest are appended after it, which is
#: the more realistic attack: the readable declaration stays and satisfies a naive reader.
RULE = ".layer.off .name { color: var(--muted); }"
SYNC_CALL = "row.classList.toggle('off', !checkbox.checked);"
RESET_CALL = "$(`th-${i}`).closest('.layer').classList.toggle('off', !on);"


@dataclasses.dataclass(frozen=True)
class Mutation:
    what: str
    file: str
    find: str
    replace: str
    caught_by_file: bool
    caught_by_browser: bool
    note: str = ""


MUTATIONS = [
    # ---- the naive reintroductions, which the text tripwire exists for --------------------
    Mutation("the strikethrough put straight back", "styles.css", RULE,
             ".layer.off .name { color: var(--muted); text-decoration: line-through; }",
             True, True),
    Mutation("the row class called `disabled` again", "app.js", SYNC_CALL,
             "row.classList.toggle('disabled', !checkbox.checked);", True, True,
             "no CSS matches the new class, so every row renders as in use"),
    Mutation("a rename finished in the stylesheet only", "styles.css",
             ".layer.off .name", ".layer.unticked .name", True, True),
    Mutation("the label dimmed past readable", "styles.css", RULE,
             ".layer.off .name { color: #d8d8dc; }", True, True),
    Mutation("one call site deleted", "app.js", SYNC_CALL, "", True, True),
    # ---- the seven the review found. Six are now closed in the text guard as well, and the
    # ---- column records which, because "the browser would catch it" is not a reason to let a
    # ---- cheap check stay blind.
    Mutation("a brace hidden in a comment, then a strike", "styles.css", RULE,
             ".layer.off .name { color: var(--muted); /* } */ text-decoration: line-through; }",
             True, True, "closed by stripping comments before counting braces"),
    Mutation("a brace hidden in a string, then a strike", "styles.css", RULE,
             '.layer.off .name { content: "}"; text-decoration: line-through; }',
             True, True, "closed by stripping quoted strings too"),
    Mutation("an uppercase LINE-THROUGH", "styles.css", RULE,
             ".layer.off .name { color: var(--muted); text-decoration: LINE-THROUGH; }",
             True, True, "CSS keywords are case-insensitive; the check now is too"),
    Mutation("a second :root overriding --muted to white", "styles.css", RULE,
             RULE + "\n:root { --muted: #ffffff; }", True, True,
             "closed by letting the LAST declaration win, as the browser does"),
    Mutation("the label faded with opacity", "styles.css", RULE,
             RULE + "\n.layer.off .name { opacity: 0.1; }", False, True,
             "STILL text-blind on purpose: opacity is not a colour and only a rendered "
             "comparison can judge it"),
    Mutation("a three-digit hex white", "styles.css", RULE,
             RULE + "\n.layer.off .name { color: #fff; }", True, True,
             "closed by expanding #rgb"),
    Mutation("a named colour white", "styles.css", RULE,
             RULE + "\n.layer.off .name { color: white; }", True, True,
             "closed by refusing to skip a colour it cannot evaluate"),
    # ---- the two false failures the review found, which must stay allowed in the text guard
    Mutation("a harmless background-color on the label", "styles.css", RULE,
             RULE + "\n.layer.off .name { background-color: #ffffff; }", False, True,
             "the text guard must NOT object, `background-color` not being `color`; the "
             "rendered check must, because only the label colour may differ"),
    Mutation("a selector that only looks like the off one", "styles.css", RULE,
             RULE + "\n.layer.offstage .name { color: #ffffff; }", False, False,
             "`.layer.offstage` is not `.layer.off`; a substring test called it one"),
]


def run_file_guard() -> bool:
    """True when the pytest tripwire objects."""
    done = subprocess.run(
        [str(PYTHON), "-m", "pytest", "tests/test_browser_conformance.py",
         "-k", "criterion or readable", "-q"],
        cwd=V2, capture_output=True, text=True, timeout=600)
    return done.returncode != 0


def run_browser_guard() -> bool:
    """True when the rendered-panel check objects."""
    done = subprocess.run(
        [str(PYTHON), "scripts/render_bundle_headless.py", "--out", "files/renders"],
        cwd=V2, capture_output=True, text=True, timeout=900)
    return done.returncode != 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-only", action="store_true",
                    help="skip the browser guard, which needs Chrome and ports 8099 and 9222")
    args = ap.parse_args(argv)

    names = {m.file for m in MUTATIONS}
    originals = {name: (SPIKE / name).read_bytes() for name in names}
    for name, raw in originals.items():
        text = raw.decode("utf-8")
        for mutation in (m for m in MUTATIONS if m.file == name):
            if text.count(mutation.find) != 1:
                print(f"ANCHOR MISSING in {name}: {mutation.find[:60]!r} appears "
                      f"{text.count(mutation.find)} times. The page has moved on; update this "
                      f"control rather than deleting it.")
                return 2

    # The unmutated tree must be green, or every row below is meaningless.
    if run_file_guard():
        print("the tripwire objects to the CURRENT page; fix that before running controls")
        return 2
    print("  baseline: the file tripwire passes on the page as it stands")

    failures: list[str] = []
    try:
        for mutation in MUTATIONS:
            # EVERY file back to original first, not just the one this row touches. The first
            # version of this script restored only the mutated file, so an `app.js` mutation
            # stayed in place while the next row mutated `styles.css`, and every later row
            # reported "caught" on the leftover breakage instead of its own.
            for name, raw in originals.items():
                (SPIKE / name).write_bytes(raw)
            path = SPIKE / mutation.file
            text = originals[mutation.file].decode("utf-8")
            path.write_bytes(text.replace(mutation.find, mutation.replace, 1).encode("utf-8"))

            by_file = run_file_guard()
            by_browser = None if args.file_only else run_browser_guard()

            marks = []
            for who, got, want in (("file", by_file, mutation.caught_by_file),
                                   ("browser", by_browser, mutation.caught_by_browser)):
                if got is None:
                    marks.append(f"{who} skipped")
                    continue
                marks.append(f"{who} {'caught' if got else 'missed'}"
                             f"{'' if got == want else ' <- NOT AS RECORDED'}")
                if got != want:
                    failures.append(
                        f"{mutation.what}: the {who} guard "
                        f"{'caught' if got else 'missed'} it, recorded as "
                        f"{'caught' if want else 'missed'}")
            print(f"  {mutation.what:<44} {', '.join(marks)}")
    finally:
        for name, raw in originals.items():
            (SPIKE / name).write_bytes(raw)
        restored = all((SPIKE / name).read_bytes() == raw for name, raw in originals.items())
        print(f"  files restored: {restored}")
        if not restored:
            print("  THE TREE IS NOT CLEAN -- `git checkout` the spike before trusting it")
            return 2

    print()
    if failures:
        print("FAILED:")
        for line in failures:
            print("  -", line)
        print("\nA guard that no longer catches what it caught, or that now objects to something "
              "harmless, has changed meaning. Fix the guard or correct this table.")
        return 1
    print(f"all {len(MUTATIONS)} mutations behaved as recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
