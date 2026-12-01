"""Prove the ask-26 guards can fail, by breaking the rules and the record on purpose.

Four control groups, all of them written during the ask-25/26 review repair and **all of them
living in a session temp directory until now**, which is precisely what the review faulted about
the first ask-24a controls: a control that cannot be re-run is an anecdote. `CLAUDE.md` says
anything needed to rebuild an artifact is committed alongside it, and a control is exactly that
for a claim.

    v2/.venv/Scripts/python.exe scripts/control_opening_rules.py
    v2/.venv/Scripts/python.exe scripts/control_opening_rules.py --group slider

* **threshold-mirror** -- `wire.opening_threshold_min` against `card.js::layerOpeningThreshold`,
  run under node. Three careless translations.
* **slider** -- `wire.opening_slider_min` against eight values measured in a real range input.
  Five careless translations of HTML's sanitisation.
* **record** -- `tests/test_placement_rerun.py` against four edits to the committed browser
  record. **Two of these passed before the review**: a fabricated card text and a truncated probe
  list, which is pass 55's F7 a second time.
* **probe-set** -- the shared-node probe removed from `measure_drawn_pixel.py`, the oracle
  regenerated, and `probe_placement_selftest.mjs` must object. Slowest group, because it rebuilds
  the oracle.

Every group restores what it touched in a `finally` and then verifies the restoration. A row
recorded as MISSED is a mutation that is not a behaviour change; there are none, because a
control that cannot fail does not belong in a table whose point is that every row can. One was
removed for that reason and the reason is in `wire.opening_slider_min`'s docstring: swapping the
snap and the clamp is unobservable while both bounds sit on the step lattice.
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
WIRE = V2 / "locfinder" / "wire.py"
SCRIPT = HERE / "measure_drawn_pixel.py"
RECORD = V2.parent / "docs" / "experiments" / "s3-14-placement-rerun-headless.json"
ORACLE = V2.parent / "docs" / "experiments" / "s3-10-drawn-pixel.json"
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"


def pytest_objects(*args: str) -> bool:
    done = subprocess.run([str(PYTHON), "-m", "pytest", *args, "-q"],
                          cwd=V2, capture_output=True, text=True, timeout=900)
    return done.returncode != 0


def node_selftest_objects() -> bool:
    done = subprocess.run(["node", "spikes/g3-render/probe_placement_selftest.mjs"],
                          cwd=V2, capture_output=True, text=True, timeout=900)
    return done.returncode != 0


def regenerate_oracle() -> None:
    done = subprocess.run([str(PYTHON), "scripts/measure_drawn_pixel.py"],
                          cwd=V2, capture_output=True, text=True, timeout=1800)
    assert done.returncode == 0, done.stdout + done.stderr


@dataclasses.dataclass(frozen=True)
class TextRow:
    """A mutation expressed as one exact replacement in one file."""
    what: str
    find: str
    replace: str


THRESHOLD_MIRROR = [
    TextRow("the bool exclusion dropped",
            "    if isinstance(published, bool):\n        published = None\n", ""),
    TextRow("an unknown mode falling back to nothing",
            '    return OPENING_THRESHOLD_MIN_BY_MODE.get(mode, '
            'OPENING_THRESHOLD_MIN_BY_MODE["walk"])',
            "    return OPENING_THRESHOLD_MIN_BY_MODE.get(mode, 0)"),
    TextRow("walking changed to 25 minutes",
            '"walk": 20, "bike": 15, "drive": 10',
            '"walk": 25, "bike": 15, "drive": 10'),
]

SLIDER = [
    TextRow("truncation instead of rounding",
            "        value = lo + math.floor((value - lo) / step + 0.5) * step",
            "        value = lo + math.floor((value - lo) / step) * step"),
    TextRow("the clamp dropped", "    value = min(max(value, lo), hi)\n", ""),
    TextRow("the step ignored altogether", "    if step > 0:", "    if False:"),
    TextRow("the raw published value returned",
            "    return int(value) if float(value).is_integer() else value",
            "    return opening_threshold_min(layer)"),
    TextRow("the bounds read from nowhere",
            "    found = re.findall(SLIDER_PATTERN, app_js)",
            '    found = [("1", "60", "1")] if app_js else []'),
]

PROBE_SET = [
    TextRow("the shared-node probe removed",
            "    found = shared_node_probe(dest, dest_records, outcome, nrows, ncols)",
            "    found = None  # control"),
]


def record_fabricate(doc: dict) -> dict:
    """The review's own construction: rewrite one real card_text, leave the summary alone."""
    doc["the_real_pointer_pass"]["probes"][0]["card_text"] = "Fabricated disagreement"
    return doc


def record_truncate(doc: dict) -> dict:
    """And its second: keep one real probe while the summary still claims eleven compared."""
    doc["the_real_pointer_pass"]["probes"] = doc["the_real_pointer_pass"]["probes"][:1]
    return doc


def record_cover_everything(doc: dict) -> dict:
    """Nothing comparable, so nothing to disagree -- finding R4, inside the record."""
    for probe in doc["the_real_pointer_pass"]["probes"]:
        probe["the_pointer_reaches_the_map_here"] = False
        probe["covered_by"] = {"element": "div.invented", "chain": [], "its_text": "",
                               "what_this_means": "invented"}
    return doc


def record_lie_in_summary(doc: dict) -> dict:
    """The other direction: the probes agree and the summary disagrees with them."""
    doc["do_the_two_kinds_of_pointer_agree"]["probes_compared"] = 99
    return doc


RECORD_ROWS = [
    ("one real card_text fabricated", record_fabricate),
    ("the real list truncated to one probe", record_truncate),
    ("every probe declared covered", record_cover_everything),
    ("the summary contradicting its own probes", record_lie_in_summary),
]


def run_text_group(name: str, path: pathlib.Path, rows, guard) -> list[str]:
    """Mutate one source file row by row, restoring the whole file each time."""
    original = path.read_bytes()
    # Line endings are per-file in this repository; the rows are written with \n and matched
    # against a normalised copy, then written back in the file's own endings.
    crlf = original.count(b"\r\n")
    pure_crlf = crlf > 0 and (original.count(b"\n") - crlf) == 0
    text = original.decode("utf-8")
    norm = text.replace("\r\n", "\n") if pure_crlf else text

    for row in rows:
        if norm.count(row.find) != 1:
            print(f"ANCHOR MISSING in {path.name}: {row.find[:60]!r} appears "
                  f"{norm.count(row.find)} times. Update this control rather than deleting it.")
            return ["anchor missing"]
    if guard():
        print(f"  [{name}] the guard already objects unmutated; nothing below means anything")
        return ["baseline red"]
    print(f"  [{name}] baseline: the guard passes unmutated")

    bad: list[str] = []
    try:
        for row in rows:
            mutated = norm.replace(row.find, row.replace, 1)
            out = mutated.replace("\n", "\r\n") if pure_crlf else mutated
            path.write_bytes(out.encode("utf-8"))
            caught = guard()
            print(f"    {row.what:<44} {'caught' if caught else 'MISSED'}")
            if not caught:
                bad.append(f"[{name}] {row.what}")
    finally:
        path.write_bytes(original)
        if path.read_bytes() != original:
            print(f"  [{name}] THE TREE IS NOT CLEAN -- git checkout {path.name}")
            return ["not restored"]
        print(f"  [{name}] restored: True")
    return bad


def run_record_group() -> list[str]:
    """Mutate the committed browser record, which is what a careless edit would do."""
    if not RECORD.exists():
        print("  [record] s3-14-placement-rerun-headless.json is absent; skipped")
        return []
    original = RECORD.read_bytes()
    doc = json.loads(original.decode("utf-8"))

    def guard() -> bool:
        return pytest_objects("tests/test_placement_rerun.py")

    if guard():
        print("  [record] the tests already object to the record as committed")
        return ["baseline red"]
    print("  [record] baseline: the record as committed passes")
    bad: list[str] = []
    try:
        for what, mutate in RECORD_ROWS:
            RECORD.write_bytes(
                (json.dumps(mutate(copy.deepcopy(doc)), indent=2) + "\n").encode("utf-8"))
            caught = guard()
            print(f"    {what:<44} {'caught' if caught else 'MISSED'}")
            if not caught:
                bad.append(f"[record] {what}")
    finally:
        RECORD.write_bytes(original)
        if RECORD.read_bytes() != original:
            print("  [record] THE TREE IS NOT CLEAN -- git checkout the record")
            return ["not restored"]
        print("  [record] restored: True")
    return bad


def run_probe_set_group() -> list[str]:
    """Remove the shared-node probe, regenerate the oracle, and the selftest must object.

    Slower than the rest because it rebuilds the oracle twice. It is here because the assertion
    it guards replaced a hardcoded shop name, and a replacement nobody has watched fail is the
    same trap one level along.
    """
    original_script = SCRIPT.read_bytes()
    original_oracle = ORACLE.read_bytes() if ORACLE.exists() else None
    if original_oracle is None:
        print("  [probe-set] s3-10-drawn-pixel.json is absent; skipped")
        return []
    text = original_script.decode("utf-8")
    norm = text.replace("\r\n", "\n")
    for row in PROBE_SET:
        if norm.count(row.find) != 1:
            print(f"ANCHOR MISSING in {SCRIPT.name}: {row.find[:60]!r}")
            return ["anchor missing"]
    if node_selftest_objects():
        print("  [probe-set] the selftest already objects; nothing below means anything")
        return ["baseline red"]
    print("  [probe-set] baseline: the selftest passes against the oracle as it stands")
    bad: list[str] = []
    try:
        for row in PROBE_SET:
            mutated = norm.replace(row.find, row.replace, 1).replace("\n", "\r\n")
            SCRIPT.write_bytes(mutated.encode("utf-8"))
            regenerate_oracle()
            caught = node_selftest_objects()
            print(f"    {row.what:<44} {'caught' if caught else 'MISSED'}")
            if not caught:
                bad.append(f"[probe-set] {row.what}")
    finally:
        SCRIPT.write_bytes(original_script)
        ORACLE.write_bytes(original_oracle)
        ok = (SCRIPT.read_bytes() == original_script
              and ORACLE.read_bytes() == original_oracle)
        print(f"  [probe-set] restored: {ok}")
        if not ok:
            return ["not restored"]
    return bad


GROUPS = {
    "threshold-mirror": lambda: run_text_group(
        "threshold-mirror", WIRE, THRESHOLD_MIRROR,
        lambda: pytest_objects("tests/test_browser_conformance.py", "-k", "opening_threshold")),
    "slider": lambda: run_text_group(
        "slider", WIRE, SLIDER,
        lambda: pytest_objects("tests/test_wire.py", "-k", "slider")),
    "record": run_record_group,
    "probe-set": run_probe_set_group,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--group", choices=sorted(GROUPS), default=None,
                    help="run only one group; the default runs all four")
    args = ap.parse_args(argv)

    chosen = [args.group] if args.group else list(GROUPS)
    bad: list[str] = []
    rows = 0
    for name in chosen:
        bad.extend(GROUPS[name]())
        rows += {"threshold-mirror": len(THRESHOLD_MIRROR), "slider": len(SLIDER),
                 "record": len(RECORD_ROWS), "probe-set": len(PROBE_SET)}[name]

    print()
    if bad:
        print("FAILED:")
        for line in bad:
            print("  -", line)
        print("\nA guard that no longer catches what it caught has changed meaning. Fix the "
              "guard, or remove the row and say in the rule's docstring why it cannot fail.")
        return 1
    print(f"all {rows} mutations across {len(chosen)} group(s) behaved as recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
