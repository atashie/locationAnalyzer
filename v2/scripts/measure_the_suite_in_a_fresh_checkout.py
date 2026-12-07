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
    # `files/` is NOT here, and the reason is a finding this guard produced on its first run.
    # `.gitignore` lists `files/`, so I listed it as a gitignored input -- and `git check-ignore`
    # said no, because **three parquet files under it are TRACKED**, 14 MB of `osmfinder` output
    # committed before the ignore rule existed. An ignore rule does not untrack what is already
    # tracked. A fresh checkout therefore HAS that directory, so holding it aside would measure
    # deleting committed files rather than cloning. Ask 31 asks whether to untrack them; until
    # then they are part of a fresh checkout and this measurement treats them as such.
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


def run_the_suite(label: str, target: tuple[str, ...] = ("tests",)) -> dict:
    """One full run, counted from the cases themselves, with the skip reasons grouped.

    `target` narrows it to named node ids, which is how the five tests that FAIL rather than skip
    in a fresh checkout were diagnosed: the hold-aside and the restore stay in one place instead
    of being copied into a throwaway script, which is how two implementations of one rule start.
    """
    stamp = time.strftime("%Y%m%d-%H%M%S")
    xml = pathlib.Path(tempfile.gettempdir()) / f"locfinder-fresh-{label}-{stamp}.xml"
    xml.unlink(missing_ok=True)
    started = time.time()
    done = subprocess.run([str(PYTHON), "-m", "pytest", *target, f"--junitxml={xml}"],
                          cwd=V2, capture_output=True, text=True, timeout=3600)
    if not xml.exists():
        raise SystemExit(f"[{label}] no junitxml written, so pytest did not run:\n"
                         f"{(done.stdout or '')[-2000:]}\n{(done.stderr or '')[-800:]}")
    # A collection error is one `<testcase>` with an `<error>` and it is the ANSWER, not a
    # failure of the measurement: a suite that cannot be collected in a fresh clone does not run
    # at all there. So the reason is kept rather than summarised away.
    collection_error = ""
    for case in ET.parse(xml).getroot().iter("testcase"):
        node = case.find("error")
        if node is not None and (node.get("message") or "").strip():
            collection_error = (node.get("message") or "").strip()[:400]
            break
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
        "the_first_error": collection_error,
        "the_last_of_what_pytest_printed": (done.stdout or "")[-1200:],
        "exit": done.returncode,
    }


def modules_that_cannot_even_be_imported() -> dict:
    """Every test module that fails at COLLECTION, not at a test.

    A module that reads a file at import time takes the whole suite down with it: pytest reports
    `Interrupted: 1 error during collection` and runs nothing at all. The default run therefore
    stops at the first such module and cannot say how many there are, so this asks again with
    `--continue-on-collection-errors`, which is the only way to see the rest of the list.
    """
    done = subprocess.run([str(PYTHON), "-m", "pytest", "tests", "--collect-only",
                           "--continue-on-collection-errors"],
                          cwd=V2, capture_output=True, text=True, timeout=1800)
    offenders: dict[str, str] = {}
    for line in (done.stdout or "").splitlines():
        if line.startswith("ERROR ") and " - " in line:
            name, _sep, why = line[len("ERROR "):].partition(" - ")
            offenders[name.strip()] = why.strip()[:200]
    return {
        "count": len(offenders),
        "modules": offenders,
        "why_it_matters": (
            "a collection error is not a skipped test. pytest aborts the whole run, so the number "
            "of tests that execute in a fresh clone is ZERO, not the number that do not depend on "
            "the missing file"),
    }


def restore(moved: list[tuple[pathlib.Path, pathlib.Path]]) -> None:
    """Put every held-aside directory back, and raise if one could not be put back.

    **What happened on the first run.** The suite recreated `data/layers` and `data/triangle`
    while the real directory was held aside -- something does `mkdir(parents=True, exist_ok=True)`
    -- so the rename back found the name taken and refused, leaving 3 GB under the aside name and
    two empty directories in its place. An empty tree is now removed and the restore proceeds,
    because that case is this script's own doing and nothing can be lost by it: a directory
    holding no FILE at any depth is removed bottom-up, and anything else still refuses and says
    the one command that undoes it.

    No `return` anywhere in here, and the failure RAISES: a restoration that cannot finish must
    not be swallowed by a successful-looking exit.
    `run_the_exclusions_without_the_frame.py` learned the first half of that.
    """
    for path, aside in reversed(moved):
        if path.exists() and not any(p.is_file() for p in path.rglob("*")):
            for stale in sorted(path.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                stale.rmdir()
            path.rmdir()
            print(f"removed the empty {path.name} the suite recreated while it was held aside")
        if path.exists():
            print(f"CANNOT RESTORE {path}: something has taken its place, and it holds files. "
                  f"Nothing has been deleted. Put it back by hand:\n    mv '{aside}' '{path}'")
            continue
        aside.rename(path)
    still = [str(a) for _p, a in moved if a.exists()]
    if still:
        raise SystemExit("these were NOT put back, and that is the only thing that matters now: "
                         + ", ".join(still))
    if moved:
        print("everything put back")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path,
                    default=V2.parent / "docs" / "experiments"
                    / "s3-18-the-suite-in-a-fresh-checkout.json")
    ap.add_argument("--only", nargs="*", default=None,
                    help="run just these node ids with the inputs held aside, print what pytest "
                         "said, and write no record. For diagnosing one failure")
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

    if args.only:
        moved: list[tuple[pathlib.Path, pathlib.Path]] = []
        try:
            for path in held:
                aside = path.with_name(path.name + HELD_SUFFIX)
                path.rename(aside)
                moved.append((path, aside))
                print(f"held aside: {path.relative_to(V2).as_posix()}")
            got = run_the_suite("only", tuple(args.only))
            print(got["the_last_of_what_pytest_printed"])
        finally:
            restore(moved)
        return 0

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
        uncollectable = modules_that_cannot_even_be_imported()
        print(f"  {uncollectable['count']} module(s) cannot be imported at all: "
              f"{', '.join(sorted(uncollectable['modules'])) or 'none'}")
    finally:
        restore(moved)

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
        "modules_that_cannot_even_be_imported": uncollectable,
        # A subtraction of skip counts is meaningless when the second run collected nothing: the
        # first version of this record printed MINUS 24 tests stopped running, which is the sort
        # of figure that gets quoted. So the headline is what happened, not an arithmetic.
        "what_happens_in_a_fresh_checkout": (
            "the suite does not run at all: collection aborts"
            if fresh["errors"] and fresh["passed"] == 0 else
            f"{present['passed'] - fresh['passed']:,} fewer tests pass and "
            f"{fresh['skipped'] - present['skipped']:,} more skip"),
        "tests_that_run_here": present["passed"] + present["skipped"],
        "tests_that_run_in_a_fresh_checkout": fresh["passed"] + fresh["skipped"],
        "what_this_does_not_establish": (
            "that a fresh clone can REBUILD these inputs. Holding them aside measures what the "
            "suite does without them; it says nothing about how long the generators take, "
            "whether they need the network, or whether an Overture release the project pinned is "
            "still downloadable"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")
    print(f"here: {record['tests_that_run_here']:,} tests run. In a fresh checkout: "
          f"{record['tests_that_run_in_a_fresh_checkout']:,}. "
          f"{record['what_happens_in_a_fresh_checkout']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
