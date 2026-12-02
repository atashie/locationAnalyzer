"""Print the suite's counts, so a figure quoted in a commit message is produced by a tool.

`pyproject.toml` carries `addopts = "-q"`, so the suite prints no totals line of its own and a
second `-q` on the command line makes it `-qq`, which prints no totals line at all. Every figure
this project has quoted therefore came out of a `--junitxml`, and the junitxml's root attribute
`tests` is **the number of cases with an outcome**, not the number that passed. Written beside
`skipped="24"`, it was copied into six commit messages as "N passed / 0 failed / 24 skipped" --
which counts the skips twice, once inside N and once beside it, and overstates the passes by the
number of tests that did not run. See [[feedback-verify-the-shape-of-the-risk]] instance 74.

So this script never prints a bare total. It counts the `<testcase>` elements one by one, because
the summary attributes are not a partition -- a test that skips and then errors in teardown is in
two of them at once, and subtracting both from the total can give a NEGATIVE pass count. It asks
for the collection count separately, because the junitxml holds only the cases that got an
outcome, which under `-x` is not the suite. It prints

    cases=1934 skipped=24 passed=1910 failed=0 errors=0 cases_pytest_counted=1934 collected=1934

and then the one sentence that is true, ready to paste.

It also refuses to read a file it did not just produce: the target is deleted first, the start
time is recorded, and an xml that is not newer than the run is a stale file from another day
([[reference-a-stale-junitxml-reports-another-day]], instance 67). It uses the venv interpreter
directly rather than `uv run`, which has resolved to an interpreter without pytest.

    v2/.venv/Scripts/python.exe scripts/suite_counts.py
    v2/.venv/Scripts/python.exe scripts/suite_counts.py tests/test_place_exclusions.py
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"


#: The outcome elements pytest nests inside a `<testcase>`. A case with none of them passed.
OUTCOMES = ("failure", "error", "skipped")


def counts(xml: pathlib.Path) -> dict[str, int]:
    """Every outcome, counted from the cases themselves rather than from the summary attributes.

    **The attributes are not a partition.** A test that calls `pytest.skip()` and whose yield
    fixture then raises at teardown is reported as both skipped and errored; pytest's own
    `junitxml.py` accounts for the overlap when it writes `tests`, so subtracting both again gives
    a pass count that is too low -- and for a one-test suite of exactly that shape, `-1`. Review
    2026-12-02, finding 3, measured.

    Counting `<testcase>` elements cannot have that defect: each case is passed or it is not, and
    the overlapping outcomes are reported alongside, where a reader can see they overlap.
    """
    root = ET.parse(xml).getroot()
    cases = list(root.iter("testcase"))
    got = {"cases": len(cases)}
    for name in OUTCOMES:
        got[name] = sum(1 for case in cases if case.find(name) is not None)
    got["passed"] = sum(
        1 for case in cases if not any(case.find(name) is not None for name in OUTCOMES))
    got["failed"] = got.pop("failure")
    got["errors"] = got.pop("error")
    # And what the summary attribute says, kept beside it: when the two disagree the difference
    # IS the overlap, and a reader should see both rather than be handed the better one.
    suites = [node for node in root.iter("testsuite") if "tests" in node.attrib]
    got["cases_pytest_counted"] = sum(int(node.attrib["tests"]) for node in suites)
    return got


def collect(target: list[str]) -> int | None:
    """How many cases pytest collects, asked SEPARATELY from the run.

    The junitxml holds the cases that got an outcome, which with `-x` is only those reached before
    the first failure -- so the file's own total is not the number collected and must not be
    printed as one (review 2026-12-02, finding 3). No `-q`: `addopts` already supplies one and a
    second suppresses the node ids this counts.
    """
    done = subprocess.run([str(PYTHON), "-m", "pytest", *target, "--collect-only"],
                          cwd=V2, capture_output=True, text=True, timeout=1800)
    named = sum(1 for line in done.stdout.splitlines() if "::" in line)
    return named or None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", nargs="*", default=None,
                    help="what to run; the whole suite by default")
    ap.add_argument("--xml", default=None,
                    help="where to write the junitxml (a dated temp file by default); it is "
                         "deleted before the run and never written inside the repository")
    args = ap.parse_args(argv)

    if not PYTHON.exists():
        print(f"no venv interpreter at {PYTHON}")
        return 2
    target = args.target or ["tests"]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    xml = pathlib.Path(args.xml) if args.xml else (
        pathlib.Path(tempfile.gettempdir()) / f"locfinder-suite-{stamp}.xml")
    xml.unlink(missing_ok=True)
    if xml.exists():
        print(f"{xml} could not be removed, so its contents cannot be trusted as this run's")
        return 2

    started = time.time()
    done = subprocess.run([str(PYTHON), "-m", "pytest", *target, f"--junitxml={xml}"],
                          cwd=V2, capture_output=True, text=True, timeout=3600)
    if not xml.exists():
        print("NO XML WRITTEN, so pytest did not run. Its output:")
        print((done.stdout or "")[-2000:])
        print((done.stderr or "")[-800:])
        return 2
    if xml.stat().st_mtime < started - 1.0:
        print(f"{xml} is older than the run that was supposed to write it: a stale file")
        return 2

    got = counts(xml)
    collected = collect(target)
    print(" ".join(f"{name}={value}" for name, value in got.items())
          + f" collected={collected if collected is not None else 'UNKNOWN'}")
    print(f"  exit={done.returncode}")
    print(f"  Suite {got['passed']:,} passed / {got['failed']} failed / {got['errors']} errors / "
          f"{got['skipped']} skipped, of {got['cases']:,} cases run.")
    if got["skipped"]:
        print(f"  {got['skipped']} tests DID NOT RUN. A skip reads like a pass; say which ones "
              "if the figure is going into a claim.")
    if got["cases"] != got["cases_pytest_counted"]:
        print(f"  pytest's own summary says {got['cases_pytest_counted']} cases and there are "
              f"{got['cases']} in the file; the difference is a test with two outcomes at once.")
    if collected is None:
        print("  THE COLLECTION COUNT IS UNKNOWN, so `cases run` cannot be told from "
              "`cases there are`.")
    elif collected != got["cases"]:
        print(f"  THE RUN STOPPED EARLY: {got['cases']:,} of {collected:,} collected cases have "
              "an outcome. Do not quote this as the suite.")
    return 0 if (got["failed"] == 0 and got["errors"] == 0 and done.returncode == 0
                 and collected == got["cases"]) else 1


if __name__ == "__main__":
    sys.exit(main())
