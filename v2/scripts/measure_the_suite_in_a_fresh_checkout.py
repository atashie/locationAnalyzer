"""What does this suite do for somebody who has just cloned the repository?

**Ask-27 finding F9, recorded and never measured.** The claim "everything needed is committed" is
qualified by `.gitignore`: `v2/data/` and `v2/spikes/g3-render/fixtures/published/` are build
outputs, the page and several tests read them, and the generators being tracked is not the same as
the inputs being present. The `.gitignore` comment makes the argument -- the generator is what the
repository has to carry -- and the argument is sound. What nobody had was the number.

The number matters because **a skip reads like a pass** (ledger instance 74). A suite that reports
2,244 passed here and silently skips a hundred tests in a fresh clone is not the suite a reviewer
or a second machine is running, and the difference is invisible unless somebody counts it.

So this holds the gitignored inputs aside, runs the suite, counts the cases one by one and groups
the skips by their own reason. Then it puts everything back, and checks that it did.

**It does not delete anything.** Each directory is RENAMED beside itself, in the same parent, and
renamed back in a `finally` with no `return` inside it. If a previous run was killed between the
two, this refuses to start and prints the one command that undoes it, rather than renaming a
directory on top of a directory.

    v2/.venv/Scripts/python.exe scripts/measure_the_suite_in_a_fresh_checkout.py
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
sys.path.insert(0, str(HERE))

from suite_counts import collect, counts                        # noqa: E402

PYTHON = V2 / ".venv" / "Scripts" / "python.exe"
HELD_SUFFIX = ".held-aside-by-the-fresh-checkout-measurement"

#: The gitignored inputs a fresh clone would not have. Each one is PROVED ignored by
#: `git check-ignore` rather than assumed, because a path that is actually tracked would be held
#: aside here and the measurement would be of something else entirely.
CANDIDATES = (
    pathlib.Path("data"),
    pathlib.Path("spikes/g3-render/fixtures/published"),
    pathlib.Path("files"),
)


def ignored(path: pathlib.Path) -> bool:
    done = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=V2, capture_output=True)
    return done.returncode == 0


def to_hold() -> list[pathlib.Path]:
    """The candidates that exist AND are ignored, as absolute paths."""
    found = []
    for rel in CANDIDATES:
        path = V2 / rel
        if not path.exists():
            continue
        if not ignored(rel):
            raise SystemExit(
                f"{rel.as_posix()} is TRACKED, so holding it aside would not simulate a fresh "
                "checkout -- it would simulate deleting committed files. Take it out of "
                "CANDIDATES or fix .gitignore")
        found.append(path)
    return found


def run_the_suite(label: str) -> dict:
    """One full run, counted from the cases themselves, with the skip reasons grouped."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    xml = pathlib.Path(tempfile.gettempdir()) / f"locfinder-fresh-{label}-{stamp}.xml"
    xml.unlink(missing_ok=True)
    started = time.time()
    done = subprocess.run([str(PYTHON), "-m", "pytest", "tests", f"--junitxml={xml}"],
                          cwd=V2, capture_output=True, text=True, timeout=3600)
    if not xml.exists():
        raise SystemExit(f"[{label}] no junitxml written, so pytest did not run:\n"
                         f"{(done.stdout or '')[-2000:]}\n{(done.stderr or '')[-800:]}")
    if xml.stat().st_mtime < started - 1.0:
        raise SystemExit(f"[{label}] {xml} is older than the run that wrote it: a stale file")

    got = counts(xml)
    root = ET.parse(xml).getroot()
    reasons: collections.Counter[str] = collections.Counter()
    for case in root.iter("testcase"):
        node = case.find("skipped")
        if node is not None:
            reasons[(node.get("message") or "").strip()[:160] or "(no reason given)"] += 1
    broke = [f"{case.get('classname')}::{case.get('name')}"
             for case in root.iter("testcase")
             if case.find("failure") is not None or case.find("error") is not None]
    xml.unlink(missing_ok=True)
    return {
        "cases": got["cases"], "passed": got["passed"], "skipped": got["skipped"],
        "failed": got["failed"], "errors": got["errors"],
        "seconds": round(time.time() - started, 1),
        "skip_reasons": dict(reasons.most_common()),
        "the_tests_that_did_not_pass": broke[:40],
        "exit": done.returncode,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path,
                    default=V2.parent / "docs" / "experiments"
                    / "s3-18-the-suite-in-a-fresh-checkout.json")
    args = ap.parse_args(argv)

    if not PYTHON.exists():
        raise SystemExit(f"no venv interpreter at {PYTHON}")

    held = to_hold()
    for path in held:
        aside = path.with_name(path.name + HELD_SUFFIX)
        if aside.exists():
            raise SystemExit(
                f"{aside} already exists, so a previous run was interrupted before it put things "
                f"back. Restore it first, by hand, and nothing else:\n"
                f"    mv '{aside}' '{path}'")

    print("the suite as the repository stands ...")
    collected = collect(["tests"])
    present = run_the_suite("present")
    print(f"  {present['passed']:,} passed, {present['skipped']} skipped, "
          f"{present['failed']} failed, {present['errors']} errors, of {present['cases']:,} cases")

    moved: list[tuple[pathlib.Path, pathlib.Path]] = []
    try:
        for path in held:
            aside = path.with_name(path.name + HELD_SUFFIX)
            path.rename(aside)
            moved.append((path, aside))
            print(f"held aside: {path.relative_to(V2).as_posix()}")
        print("the suite as a fresh checkout ...")
        fresh = run_the_suite("fresh")
        print(f"  {fresh['passed']:,} passed, {fresh['skipped']} skipped, "
              f"{fresh['failed']} failed, {fresh['errors']} errors, of {fresh['cases']:,} cases")
    finally:
        # No `return` in here: a restoration that cannot finish must raise, not be swallowed by a
        # successful-looking exit. `run_the_exclusions_without_the_frame.py` learned this one.
        for path, aside in reversed(moved):
            if path.exists():
                print(f"CANNOT RESTORE {path}: something has taken its place. {aside} is yours.")
                continue
            aside.rename(path)
        still = [str(a) for _p, a in moved if a.exists()]
        if still:
            raise SystemExit("these were NOT put back, and that is the only thing that matters "
                             "now: " + ", ".join(still))
        print("everything put back")

    record = {
        "what_this_measures": (
            "how much of this suite actually runs for somebody who has just cloned the "
            "repository, with the gitignored build outputs absent"),
        "measured": time.strftime("%Y-%m-%d"),
        "held_aside": [p.relative_to(V2).as_posix() for p in held],
        "why_they_are_ignored": (
            "they are build outputs: .gitignore's own comment says the generator is what the "
            "repository has to carry. That argument is sound and is not what this measures -- "
            "this measures the consequence, because a skip reads like a pass"),
        "collected": collected,
        "as_the_repository_stands": present,
        "as_a_fresh_checkout": fresh,
        "tests_that_stop_running": fresh["skipped"] - present["skipped"],
        "tests_that_break_rather_than_skip": fresh["failed"] + fresh["errors"],
        "what_this_does_not_establish": (
            "that a fresh clone can REBUILD these inputs. Holding them aside measures what the "
            "suite does without them; it says nothing about how long the generators take, "
            "whether they need the network, or whether an Overture release the project pinned is "
            "still downloadable"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")
    print(f"{record['tests_that_stop_running']} tests stop running in a fresh checkout, and "
          f"{record['tests_that_break_rather_than_skip']} break rather than skip")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
