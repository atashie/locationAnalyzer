"""Measure what `tests/test_place_exclusions.py` still checks when the Overture frame is absent.

Six tests in that module carry `skipif(not ACCEPTED_PLACES_PARQUET.exists())`, because
`data/triangle/` is gitignored: the accepted extract is a 19,745,620-byte build output, not a
repository file. On this machine those six run; on a fresh checkout they skip and the suite still
reports green. **A skip reads like a pass.** The repair was to make each of the six rules a
function and give it a control that runs with no data at all -- and the claim that the controls
run without the frame is the claim the whole repair rests on, so it is measured here rather than
argued.

The measurement renames the frame aside, runs the module, and renames it back in a `finally`,
then verifies the restoration and prints the restored size. Two things to know before running it:

* **It moves real local data.** The rename is within one directory on one filesystem, so it is
  instant and atomic, and the file is a build output that `scripts/build_places.py` can produce
  again. Nothing is deleted and nothing is written.
* **If the process is killed between the two renames, the frame is left under the hidden name.**
  Running this again puts it back, which it says when it does; so does
  `git status` on nothing, because the file is gitignored either way. The hidden name is
  deliberately not a `.parquet`, so a stray read fails loudly instead of finding half a dataset.

Expected, 2026-12-02: with the frame, 71 passed; without it, 65 passed and 6 skipped, exit 0
both times.

    v2/.venv/Scripts/python.exe scripts/run_the_exclusions_without_the_frame.py
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
FRAME = V2 / "data" / "triangle" / "overture_places_accepted.parquet"
HIDDEN = FRAME.with_name(FRAME.name + ".hidden-by-a-control")
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"
MODULE = "tests/test_place_exclusions.py"


#: `SKIPPED [6] tests\...py:685: the reason` -- the number in brackets is how many tests that one
#: line stands for. Counting the LINES read that as one skip (review 2026-12-02, finding 11).
SKIP_LINE = re.compile(r"^SKIPPED \[(\d+)\]\s*(\S+?):(\d+)?:?\s*(.*)$")


def run() -> dict:
    """Run the module and return what it reported, as data rather than as a display string.

    The count line is picked by name rather than by position: with `-rs` the skip reasons are
    printed around it, and an earlier version took the last four lines and showed four skip
    reasons with no counts at all -- which is the figure the whole measurement is for.

    **`-q` is NOT passed here.** `pyproject.toml` already carries `addopts = "-q"`, so passing it
    again makes it `-qq`, and `-qq` prints no count line at all -- the run then ends on the
    progress bar and any script reading the counts gets nothing.
    """
    done = subprocess.run([str(PYTHON), "-m", "pytest", MODULE, "-rs"],
                          cwd=V2, capture_output=True, text=True, timeout=900)
    lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    counts = [line for line in lines
              if ("passed" in line or "failed" in line or "error" in line) and " in " in line]
    skips = [SKIP_LINE.match(line) for line in lines if line.startswith("SKIPPED")]
    return {
        "exit": done.returncode,
        "counts": counts[-1] if counts else None,
        "skipped": sum(int(m.group(1)) for m in skips if m),
        "where": [f"{m.group(2)}:{m.group(3)}" for m in skips if m],
        "reasons": sorted({m.group(4) for m in skips if m}),
        "unparsed": [line for line in lines
                     if line.startswith("SKIPPED") and not SKIP_LINE.match(line)],
    }


def show(got: dict) -> None:
    print(f"  exit={got['exit']}")
    print(f"  counts: {got['counts'] or 'NO COUNT LINE'}")
    print(f"  skipped: {got['skipped']} test(s) in {len(got['where'])} line(s)")
    for where, reason in zip(got["where"], got["reasons"] * len(got["where"])):
        print(f"    {where}: {reason}")
    for line in got["unparsed"]:
        print(f"    UNPARSED: {line}")


def tests_that_need_the_frame() -> int:
    """How many tests carry the skip, counted from the test file rather than assumed.

    So "six skipped" is checked against the six that are supposed to skip, and a seventh skip
    appearing for some other reason is a finding rather than a coincidence.

    **Counted from the DECORATOR, not from the text.** The first version counted
    `"skipif(not ACCEPTED_PLACES_PARQUET.exists()"` anywhere in the file and found seven, because
    the comment above those tests quotes the decorator while explaining it -- so the measurement
    reported a shortfall of one against a comment. That is ledger instance 72 for the third time
    in one day, in the check written to make this measurement falsifiable.
    """
    source = (V2 / MODULE).read_text(encoding="utf-8")
    return sum(1 for line in source.splitlines()
               if line.lstrip().startswith("@pytest.mark.skipif(")
               and "ACCEPTED_PLACES_PARQUET.exists()" in line)


def main() -> int:
    if HIDDEN.exists() and not FRAME.exists():
        HIDDEN.rename(FRAME)
        print("a previous run had left the frame renamed; put back")
    if not FRAME.exists():
        print(f"no frame at {FRAME}, so there is nothing to hide: this measurement needs the "
              "machine that has the data. Build it with scripts/build_places.py.")
        return 2
    if HIDDEN.exists():
        print(f"{HIDDEN.name} already exists beside the frame; refusing to overwrite it")
        return 2

    expected = tests_that_need_the_frame()
    print(f"{expected} test(s) in {MODULE} carry the frame's `skipif`")

    print("WITH the frame:")
    with_it = run()
    show(with_it)
    FRAME.rename(HIDDEN)
    restored = False
    without = None
    try:
        print("WITHOUT the frame:")
        without = run()
        show(without)
    finally:
        # No `return` in here: it would discard an exception raised by the run above, and that is
        # the one thing that must reach the caller unchanged.
        HIDDEN.rename(FRAME)
        restored = FRAME.exists()
        if restored:
            print(f"  frame restored: {FRAME.stat().st_size:,} bytes")
        else:
            print(f"  THE FRAME IS NOT BACK -- look for {HIDDEN.name} in {FRAME.parent}")

    # **The measurement has to be able to fail.** The first version put pytest's exit code in a
    # display string and then returned 0 whenever the rename came back, so any failing exclusion
    # test still left this reporting success (review 2026-12-02, finding 11).
    problems = []
    if not restored:
        problems.append("the frame was not restored")
    for label, got, want_skipped in (("with the frame", with_it, 0),
                                     ("without the frame", without, expected)):
        if got is None:
            problems.append(f"{label}: the run did not happen")
            continue
        if got["exit"] != 0:
            problems.append(f"{label}: pytest exited {got['exit']}")
        if got["counts"] is None:
            problems.append(f"{label}: no count line, so nothing was measured")
        if got["skipped"] != want_skipped:
            problems.append(f"{label}: {got['skipped']} test(s) skipped, expected "
                            f"{want_skipped}")
        if got["unparsed"]:
            problems.append(f"{label}: {len(got['unparsed'])} skip line(s) could not be read, "
                            "so the count is not trustworthy")
    if without is not None and not any(MODULE.split("/")[-1] in where
                                       for where in without["where"]) and expected:
        problems.append("the skips without the frame are not in the module under measurement")
    if problems:
        print("\nTHIS MEASUREMENT DID NOT HOLD:")
        for line in problems:
            print("  -", line)
        return 1
    print(f"\n{with_it['counts']} with the frame; {without['counts']} without it. The "
          f"{expected} tests that need the data are the only ones that skip.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
