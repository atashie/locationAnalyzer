"""Print the suite's counts, so a figure quoted in a commit message is produced by a tool.

`pyproject.toml` carries `addopts = "-q"`, so the suite prints no totals line of its own and a
second `-q` on the command line makes it `-qq`, which prints no totals line at all. Every figure
this project has quoted therefore came out of a `--junitxml`, and the junitxml's root attribute
`tests` is **the number collected**, not the number that passed. Written beside
`skipped="24"`, it was copied into four commit messages as "N passed / 0 failed / 24 skipped" --
which counts the skips twice, once inside N and once beside it, and overstates the passes by
exactly the number of tests that did not run. See
[[feedback-verify-the-shape-of-the-risk]] instance 74.

So this script never prints a bare total. It prints

    collected=1934 passed=1910 failed=0 errors=0 skipped=24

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


def counts(xml: pathlib.Path) -> dict[str, int]:
    """The four numbers pytest records, plus the passes, which it does not."""
    root = ET.parse(xml).getroot()
    attrib = root.attrib if "tests" in root.attrib else root[0].attrib
    collected = int(attrib["tests"])
    failed = int(attrib.get("failures", 0))
    errors = int(attrib.get("errors", 0))
    skipped = int(attrib.get("skipped", 0))
    return {"collected": collected, "passed": collected - failed - errors - skipped,
            "failed": failed, "errors": errors, "skipped": skipped}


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
    print(" ".join(f"{name}={value}" for name, value in got.items()))
    print(f"  exit={done.returncode}")
    print(f"  Suite {got['passed']:,} passed / {got['failed']} failed / {got['errors']} errors / "
          f"{got['skipped']} skipped, of {got['collected']:,} collected.")
    if got["skipped"]:
        print(f"  {got['skipped']} tests DID NOT RUN. A skip reads like a pass; say which ones "
              "if the figure is going into a claim.")
    return 0 if got["failed"] == 0 and got["errors"] == 0 and done.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
