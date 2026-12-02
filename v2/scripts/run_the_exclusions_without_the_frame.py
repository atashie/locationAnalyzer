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
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
FRAME = V2 / "data" / "triangle" / "overture_places_accepted.parquet"
HIDDEN = FRAME.with_name(FRAME.name + ".hidden-by-a-control")
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"
MODULE = "tests/test_place_exclusions.py"


def run() -> str:
    """Run the module and return its exit code, its own count line, and which tests skipped.

    The count line is picked by name rather than by position: with `-rs` the skip reasons are
    printed around it, and an earlier version of this script took the last four lines and showed
    four skip reasons with no counts at all -- which is the figure the whole measurement is for.

    **`-q` is NOT passed here.** `pyproject.toml` already carries `addopts = "-q"`, so passing it
    again makes it `-qq`, and `-qq` prints no count line at all -- the run then ends on the
    progress bar and any script reading the counts gets nothing. That is how the version above
    came to show four skip reasons: there was no count line to find.
    """
    done = subprocess.run([str(PYTHON), "-m", "pytest", MODULE, "-rs"],
                          cwd=V2, capture_output=True, text=True, timeout=900)
    lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    counts = [line for line in lines
              if ("passed" in line or "failed" in line or "error" in line) and " in " in line]
    skipped = [line for line in lines if line.startswith("SKIPPED")]
    shown = [f"exit={done.returncode}", f"counts: {counts[-1] if counts else 'NO COUNT LINE'}",
             f"skipped: {len(skipped)}"]
    return "\n  ".join(shown + [f"  {line}" for line in skipped])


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

    print("WITH the frame:")
    print("  " + run())
    FRAME.rename(HIDDEN)
    restored = False
    try:
        print("WITHOUT the frame:")
        print("  " + run())
    finally:
        # No `return` in here: it would discard an exception raised by the run above, and that is
        # the one thing that must reach the caller unchanged.
        HIDDEN.rename(FRAME)
        restored = FRAME.exists()
        if restored:
            print(f"  frame restored: {FRAME.stat().st_size:,} bytes")
        else:
            print(f"  THE FRAME IS NOT BACK -- look for {HIDDEN.name} in {FRAME.parent}")
    return 0 if restored else 2


if __name__ == "__main__":
    sys.exit(main())
