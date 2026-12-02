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
* **record** -- `tests/test_placement_rerun.py` against twelve edits to the two committed
  browser records. **Two of these passed before the ask-25/26 review**: a fabricated card text and
  a truncated probe list, which is pass 55's F7 a second time. **Six more passed before the ask-27
  review**, which is that finding a third time, one level down: the tests had stopped trusting the
  run summary and started trusting each probe's own summary. Those six are marked F2 below. The
  last two mutate the BEFORE record, where the only thing asserted is the defect ask 27 repaired.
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
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
WIRE = V2 / "locfinder" / "wire.py"
SCRIPT = HERE / "measure_drawn_pixel.py"
#: The record `tests/test_placement_rerun.py` is about, and the one it keeps as the before.
RECORD = V2.parent / "docs" / "experiments" / "s3-15-placement-after-the-credit-moved.json"
BEFORE_RECORD = V2.parent / "docs" / "experiments" / "s3-14-placement-rerun-headless.json"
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



def indent_of(raw: str) -> int:
    """The indent a JSON artifact was written with, so a mutation round-trip cannot reformat it.

    s3-11 was written at 1 and s3-12 at 2; rewriting one at the other's indent turns a four-field
    change into a 1,300-line diff. The controls restore the original bytes either way, but a
    mutation that reformats the file makes every failure message in between unreadable.
    """
    match = re.search(r"\n(\s+)\"", raw)
    return len(match.group(1)) if match else 2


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


def record_synthetic_timeout(doc: dict) -> dict:
    """F2.1: a synthetic hover that never read its card, with every summary left alone."""
    doc["the_run"]["probes"][0]["hover"]["timed_out"] = True
    return doc


def record_colours_agree_but_flag_says_not(doc: dict) -> dict:
    """F2.2: the two saved colours agree while the contradiction flag says they do not.

    The sharpest of the six. `drawn_cell.row` goes to 999 and the colour under the pointer is
    zeroed, and the record keeps `the_picture_contradicts_the_card_here: true` and an empty
    disagreements list. Nothing read either field.
    """
    for probe in doc["the_run"]["probes"]:
        if probe["id"] == "boundary_north":
            probe["drawn_cell"] = {"row": 999, "col": probe["drawn_cell"]["col"]}
            probe["rgba_under_the_pointer"] = probe["rgba_of_the_cell_the_card_names"]
            return doc
    raise AssertionError("boundary_north is gone from the record")


def record_matching_false_labels(doc: dict) -> dict:
    """F2.3: both passes given the same fabricated card and the same fabricated cell label."""
    doc["the_run"]["probes"][0]["hover"]["card_text"] = "Fabricated agreement"
    doc["the_run"]["probes"][0]["hover"]["cell_label"] = "(row 999, col 999)"
    real = doc["the_real_pointer_pass"]["probes"][0]
    real["card_text"] = "Fabricated agreement"
    real["cell_label"] = "(row 999, col 999)"
    return doc


def record_placed_false_in_both(doc: dict) -> dict:
    """F2.4: `placed_on_the_probe_cell` false in BOTH passes -- equality held, truth did not."""
    doc["the_run"]["probes"][0]["hover"]["placed_on_the_probe_cell"] = False
    doc["the_real_pointer_pass"]["probes"][0]["placed_on_the_probe_cell"] = False
    return doc


def record_finding_with_a_clean_verdict(doc: dict) -> dict:
    """F2.5: a finding in the CURRENT record, which no test read; only the before's were read."""
    doc["findings"].append({"what": "something covered the map and nobody noticed",
                            "probes_affected": ["corner_se"]})
    return doc


def record_sample_count_moved(doc: dict) -> dict:
    """F2.6: 60,976 sampled points become 50,001, over the same rectangle at the same step."""
    doc["the_furniture_over_the_map_pane"]["points_sampled"] = 50_001
    return doc


RECORD_ROWS = [
    ("one real card_text fabricated", record_fabricate),
    ("the real list truncated to one probe", record_truncate),
    ("every probe declared covered", record_cover_everything),
    ("the summary contradicting its own probes", record_lie_in_summary),
    ("F2.1 a synthetic hover that timed out", record_synthetic_timeout),
    ("F2.2 colours that agree under a flag that says not", record_colours_agree_but_flag_says_not),
    ("F2.3 the same fabricated label in both passes", record_matching_false_labels),
    ("F2.4 placed_on_the_probe_cell false in both", record_placed_false_in_both),
    ("F2.5 a finding beside a clean verdict", record_finding_with_a_clean_verdict),
    ("F2.6 the sample count moved under the same pane", record_sample_count_moved),
]


def before_drop_the_finding(doc: dict) -> dict:
    """The before record is the only evidence the defect was real; losing it must be caught."""
    doc["findings"] = []
    return doc


def before_move_the_measured_share(doc: dict) -> dict:
    """And its measurement must stay the measurement, counts and share together."""
    doc["findings"][0]["how_much_of_the_map_pane"]["share_of_the_map_pane_percent"] = 0.1
    return doc


BEFORE_ROWS = [
    ("the before record's finding deleted", before_drop_the_finding),
    ("the before record's measured share moved", before_move_the_measured_share),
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
    """Mutate the committed browser records, which is what a careless edit would do."""
    for path in (RECORD, BEFORE_RECORD):
        if not path.exists():
            print(f"  [record] {path.name} is absent; skipped")
            return []
    originals = {path: path.read_bytes() for path in (RECORD, BEFORE_RECORD)}
    docs = {path: json.loads(raw.decode("utf-8")) for path, raw in originals.items()}

    def guard() -> bool:
        return pytest_objects("tests/test_placement_rerun.py")

    if guard():
        print("  [record] the tests already object to the records as committed")
        return ["baseline red"]
    print("  [record] baseline: both records as committed pass")
    bad: list[str] = []
    try:
        for path, rows in ((RECORD, RECORD_ROWS), (BEFORE_RECORD, BEFORE_ROWS)):
            indent = indent_of(originals[path].decode("utf-8"))
            for what, mutate in rows:
                # Every file back to original first: a leftover mutation in the other record
                # would have the next row reporting `caught` on somebody else's breakage.
                for other, raw in originals.items():
                    other.write_bytes(raw)
                path.write_bytes(
                    (json.dumps(mutate(copy.deepcopy(docs[path])), indent=indent) + "\n")
                    .encode("utf-8"))
                caught = guard()
                print(f"    {what:<48} {'caught' if caught else 'MISSED'}")
                if not caught:
                    bad.append(f"[record] {what}")
    finally:
        for path, raw in originals.items():
            path.write_bytes(raw)
        if any(path.read_bytes() != raw for path, raw in originals.items()):
            print("  [record] THE TREE IS NOT CLEAN -- git checkout the records")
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
        # The record group mutates BOTH records, so its count is both lists. It read
        # `len(RECORD_ROWS)` and reported ten rows for a run of twelve -- a tally that does not
        # match what ran is the first thing a reader stops believing.
        rows += {"threshold-mirror": len(THRESHOLD_MIRROR), "slider": len(SLIDER),
                 "record": len(RECORD_ROWS) + len(BEFORE_ROWS),
                 "probe-set": len(PROBE_SET)}[name]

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
