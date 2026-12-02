"""Prove the exclusion-rule controls can fail, by making each rule inert on purpose.

Six rules in `tests/test_place_exclusions.py` are claims about the published Overture selection,
and every test of them carries
`skipif(not ACCEPTED_PLACES_PARQUET.exists())` -- `data/triangle/` is gitignored, so on any
machine but this one all six skip and the suite still reports green. **A skip reads like a pass.**

The repair was to give each rule a positive control that builds a tiny frame breaking it on
purpose, plus one quiet control that feeds every rule a frame breaking none of them. This script
is what makes those controls evidence rather than decoration:

* **inert** -- each rule is redefined to return no violations, and its own control must go red.
  A rule that cannot object is a rule whose silence means nothing, which is the state the whole
  repair was about.
* **noisy** -- each rule is redefined to object to everything, and the QUIET control must go red.
  Without that half, a rule that flagged every record would pass all twelve positive controls.

The mutation is a redefinition appended to the module, which shadows the original by name. That
is uniform across the six rules, needs no parsing of function bodies, and is reversed by writing
the original bytes back -- which this script then verifies.

    v2/.venv/Scripts/python.exe scripts/control_exclusion_rules.py
"""
from __future__ import annotations

import argparse
import dataclasses
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from control_off_state_guards import normalised                             # noqa: E402

V2 = HERE.parent
TEST = V2 / "tests" / "test_place_exclusions.py"
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"

#: The control that answers for every rule at once: it must go red when a rule starts objecting to
#: a frame that breaks nothing.
QUIET = "is_quiet_on_a_frame"


@dataclasses.dataclass(frozen=True)
class Rule:
    """One rule, its controls, and what each of them is for."""
    name: str
    controls: str
    what: str


RULES = [
    Rule("missing_or_misplaced_table_ids", "table_contract",
         "every id in a table exists in the data, and lands where the table says it does"),
    Rule("count_mismatches", "counts_rule",
         "the three published counts are the numbers the notes record"),
    Rule("admissions_missing_from_the_default_layer", "admissions_rule",
         "no record the owner admitted by hand is missing from the default layer"),
    Rule("published_records_our_classifier_refuses", "classifier_rule",
         "nothing published as a grocery is a record our own classifier refuses"),
    Rule("ask_fifteen_entries_without_their_evidence", "ask_fifteen_rule",
         "every ask-15 removal is gone and carries its evidence"),
    Rule("protected_records_removed_by_ask_fifteen", "protected_words_rule",
         "no tienda, tortilleria or ethnic market was removed"),
]

INERT = "def {name}(*args, **kwargs):\n    return []\n"
NOISY = "def {name}(*args, **kwargs):\n    return ['an invented violation']\n"


def pytest_objects(expression: str) -> bool:
    """True when pytest reports a failure for this selection."""
    done = subprocess.run(
        [str(PYTHON), "-m", "pytest", "tests/test_place_exclusions.py", "-k", expression, "-q"],
        cwd=V2, capture_output=True, text=True, timeout=900)
    return done.returncode != 0


def selected(expression: str) -> int:
    """How many tests an expression selects, so a renamed control is not read as a hole.

    No `-q` here. `pyproject.toml` already sets `addopts = "-q"`, so passing it again makes it
    `-qq`, and `-qq --collect-only` prints a `path: N` tally rather than one node id per line.
    This function used to pass `-q` and count node ids with a tally fallback behind it; on this
    machine the fallback was the only branch that ever ran, which is a line of code pretending to
    be a safety net. See [[reference-a-stale-junitxml-reports-another-day]].
    """
    done = subprocess.run(
        [str(PYTHON), "-m", "pytest", "tests/test_place_exclusions.py", "-k", expression,
         "--collect-only"],
        cwd=V2, capture_output=True, text=True, timeout=900)
    return sum(1 for line in done.stdout.splitlines() if "::test_" in line)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rule", choices=[r.name for r in RULES], default=None,
                    help="run only the rows for one rule")
    args = ap.parse_args(argv)

    rules = [r for r in RULES if args.rule is None or r.name == args.rule]
    original = TEST.read_bytes()
    # **The endings have to be NORMALISED before a mutation is built**, not only re-expanded
    # after. This read the bytes, kept their `\r\n`, and then replaced every `\n` with `\r\n`:
    # measured at 1,286 occurrences of CR CR LF in the file on disk during each mutation. The
    # original bytes were written back, so the tree ended clean and all twelve rows behaved -- but
    # the file the harness said it wrote is not the file it wrote. Review 2026-12-02, finding 12;
    # `control_off_state_guards.normalised()` already solved this and was not used.
    text, pure = normalised(original)

    for rule in rules:
        if f"def {rule.name}(" not in text:
            print(f"ANCHOR MISSING: {TEST.name} defines no `{rule.name}`. The rule has moved; "
                  "update this control rather than deleting it.")
            return 2
        count = selected(rule.controls)
        if count == 0:
            print(f"`-k {rule.controls}` selects no test, so every row for {rule.name} would "
                  "report `missed` for the wrong reason")
            return 2
    if selected(QUIET) == 0:
        print(f"`-k {QUIET}` selects no test, so the noisy rows cannot be judged")
        return 2
    if pytest_objects("test_"):
        print("the exclusion tests already object AS THEY STAND; fix that before running controls")
        return 2
    print(f"  baseline: the module passes, and each rule's controls are selected")

    failures: list[str] = []
    try:
        for rule in rules:
            for kind, template, judged_by in (("inert", INERT, rule.controls),
                                              ("noisy", NOISY, QUIET)):
                body = text.rstrip("\n") + "\n\n\n" + template.format(name=rule.name)
                TEST.write_bytes((body.replace("\n", "\r\n") if pure else body).encode("utf-8"))
                caught = pytest_objects(judged_by)
                print(f"  {rule.name:<46} {kind:<6} {'caught' if caught else 'MISSED'}")
                if not caught:
                    failures.append(
                        f"{rule.name} made {kind} and `-k {judged_by}` still passes, so that "
                        f"control does not answer for: {rule.what}")
    finally:
        TEST.write_bytes(original)
        if TEST.read_bytes() != original:
            print("  THE TREE IS NOT CLEAN -- restore tests/test_place_exclusions.py")
            return 2
        print("  restored: True")

    print()
    if failures:
        print("FAILED:")
        for line in failures:
            print("  -", line)
        print("\nA control that passes while its rule is inert is not a control. Fix the control, "
              "or delete the rule and say in the note why it cannot fail.")
        return 1
    print(f"all {2 * len(rules)} mutations behaved as recorded: every rule's silence is checked, "
          "and so is its noise")
    return 0


if __name__ == "__main__":
    sys.exit(main())
