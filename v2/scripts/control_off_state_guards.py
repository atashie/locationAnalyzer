"""Prove the off-state guards can fail, by breaking the pages on purpose. Asks 24a and 25.

A green assertion nobody has watched fail is not evidence, and the controls that established the
ask-24a ones lived in a session scratchpad, one cleanup away from gone. `CLAUDE.md` already says
anything needed to rebuild an artifact is committed alongside it; a control is exactly that for a
claim. The review of the first repair made the point concretely: it could not check the mutations,
the isolation or the restoration, because none of it was in the repository.

Each mutation below edits one file in one spike, runs the guards that are meant to object, and
restores the file. The originals are read once, up front, and written back in a `finally`, so an
interrupted run still leaves the tree clean -- but the run also verifies that afterwards rather
than trusting it.

Two kinds of guard per page, and the point of the table is that they are NOT interchangeable:

* `tests/test_browser_conformance.py` reads the files. Cheap, runs in the suite, and blind to
  anything that needs a browser to evaluate.
* a headless Chrome check reads what the browser computed. Authoritative, needs Chrome and about
  forty seconds: `render_bundle_headless.py::check_panel` for the criteria panel,
  `check_prototype_card_state.py` for the prototype cards.

A row expecting `file` means the text tripwire must object; `browser` means the rendered check
must. **Both columns are asserted**, so a mutation that stops being caught by the guard that used
to catch it fails this script, and so does one that starts objecting to something harmless.

    v2/.venv/Scripts/python.exe scripts/control_off_state_guards.py
    v2/.venv/Scripts/python.exe scripts/control_off_state_guards.py --file-only
    v2/.venv/Scripts/python.exe scripts/control_off_state_guards.py --guard cards
"""
from __future__ import annotations

import argparse
import dataclasses
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
SPIKES = V2 / "spikes"
PYTHON = V2 / ".venv" / "Scripts" / "python.exe"


@dataclasses.dataclass(frozen=True)
class Guard:
    """One page, and the two checks that answer for it.

    `tests` is a `-k` expression rather than a test list so a renamed test shows up here as a
    guard that stopped objecting, instead of as a selection that silently matches nothing -- the
    run asserts that the expression selects something before it trusts a single row.
    """
    key: str
    page: str
    spike: str
    tests: str
    browser: tuple[str, ...]


PANEL = Guard("panel", "the criteria panel", "g3-render", "criterion or readable",
              ("scripts/render_bundle_headless.py", "--out", "files/renders"))
CARDS = Guard("cards", "the G5a prototype cards", "g5a-protos", "muted_prototype_card",
              ("scripts/check_prototype_card_state.py",))
GUARDS = {g.key: g for g in (PANEL, CARDS)}

#: The criteria-panel rule as it stands. Several mutations replace it; the rest are appended
#: after it, which is the more realistic attack: the readable declaration stays and satisfies a
#: naive reader.
RULE = ".layer.off .name { color: var(--muted); }"
SYNC_CALL = "row.classList.toggle('off', !checkbox.checked);"
RESET_CALL = "$(`th-${i}`).closest('.layer').classList.toggle('off', !on);"

#: The prototype-card rule as it stands, after ask 25 removed the strikethrough from the title.
CARD_RULE = ".card.state-off { border-left-color: var(--off); color: var(--muted); }"
CARD_CLASS_BUILD = "'card state-' + st"


@dataclasses.dataclass(frozen=True)
class Mutation:
    what: str
    file: str
    find: str
    replace: str
    caught_by_file: bool
    caught_by_browser: bool
    note: str = ""
    guard: Guard = PANEL


MUTATIONS = [
    # ---- ask 24a: the naive reintroductions, which the text tripwire exists for -----------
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

    # ---- ask 25: the same signal in the G5a prototypes ------------------------------------
    Mutation("the title struck through again", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { text-decoration: line-through; }",
             True, True, guard=CARDS),
    Mutation("a brace in a comment, then a strike", "shared.css", CARD_RULE,
             ".card.state-off { border-left-color: var(--off); color: var(--muted); "
             "/* } */ text-decoration: line-through; }",
             True, True, "the payload that beat the first ask-24a guard, aimed at this page",
             guard=CARDS),
    Mutation("the card dimmed past readable", "shared.css", CARD_RULE,
             ".card.state-off { border-left-color: var(--off); color: #d8d8dc; }",
             True, True, "un-muting starts with reading the card", guard=CARDS),
    Mutation("the muted text colour dropped", "shared.css", CARD_RULE,
             ".card.state-off { border-left-color: var(--off); }", True, False,
             "the rendered check does NOT object: the border, the badge and the pressed button "
             "still differ, so it is the text guard that insists the state be visible in more "
             "than one way", guard=CARDS),
    Mutation("the left border left as applied", "shared.css", CARD_RULE,
             ".card.state-off { border-left-color: var(--ok); color: var(--muted); }",
             True, False, "likewise: the muted text still differs, so only the text guard "
             "notices that the green stripe meaning `applied` is back", guard=CARDS),
    Mutation("white on the title, one level down", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { color: white; }", False, True,
             "THE LAYERING ARGUMENT IN ONE ROW: the text guard reads declarations on the card "
             "itself and cannot follow a descendant override, and the browser reads the title "
             "and sees white on white", guard=CARDS),
    Mutation("the state class renamed in the script only", "shared.js", CARD_CLASS_BUILD,
             "'card muted-' + st", True, True,
             "nothing styles `muted-off`, so every card renders as applied", guard=CARDS),
    Mutation("a selector that only looks like the muted one", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-offstage .card-title { text-decoration: line-through; }",
             False, False, "`.card.state-offstage` is not `.card.state-off`; a substring test "
             "would call it one", guard=CARDS),

    # ---- the nine the ask-25/26 review handed me. ALL NINE PASSED BOTH GUARDS before the
    # ---- repair, because the browser check collected these properties and then accepted
    # ---- whatever they said. Review finding R2, and C4 for the contrast bypass.
    Mutation("the title hidden rather than dimmed", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { visibility: hidden; }",
             False, True, "the text guard has no business judging `visibility`; the rendered "
             "one must, and did not until MUST_HOLD was added", guard=CARDS),
    Mutation("the title filtered to nothing", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { filter: opacity(0); }",
             False, True, guard=CARDS),
    Mutation("the title faded with opacity", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { opacity: 0; }", False, True,
             "effectiveOpacity was computed from the CARD upward, so a faded TITLE was invisible "
             "to it; it is now computed per element from that element upward", guard=CARDS),
    Mutation("the title clipped away", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { clip-path: inset(50%); }",
             False, True, guard=CARDS),
    Mutation("the way back made unclickable", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off [data-action=toggle] { pointer-events: none; }",
             False, True,
             "THE SHARPEST OF THE NINE: `MUTE_JS` presses the button with `btn.click()`, which "
             "ignores pointer-events, so every scripted transition kept working while a "
             "household could not press it", guard=CARDS),
    Mutation("a line drawn with a gradient instead", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-title { background-image: linear-gradient("
             "transparent 45%, currentColor 45%, currentColor 55%, transparent 55%); }",
             False, True, "a visible line through the title with no text-decoration anywhere",
             guard=CARDS),
    Mutation("the title put on its own identical grey", "shared.css", CARD_RULE,
             CARD_RULE + "\n.card.state-off .card-head { background-color: var(--muted); }",
             False, True,
             "the contrast bypass, finding C4: the title's own background is transparent, and "
             "the check fell back to the CARD's white rather than to the nearest PAINTED "
             "ancestor, so it read 6:1 for grey on identical grey", guard=CARDS),
    Mutation("a strikethrough only below 800 pixels", "shared.css", CARD_RULE,
             CARD_RULE + "\n:root { --strike: line-through; }\n"
             "@media (max-width: 800px) { .card.state-off .card-title "
             "{ text-decoration: var(--strike); } }",
             False, True,
             "no literal keyword in a state-off declaration, and invisible to a run at one wide "
             "viewport. Caught by the narrow pass, which exists for this", guard=CARDS),
    Mutation("un-muting deletes the card instead", "shared.js", "      c.off = !c.off;",
             "      if (c.off) { S.cards = S.cards.filter(function (x) { return x.id !== c.id; })"
             "; } else { c.off = true; }",
             False, True,
             "finding R3: the check asked only for two cards and no state-off, and the rail "
             "still had two valid-looking cards afterwards. Caught now by comparing ids, titles "
             "and aria-pressed against the pre-mute snapshot", guard=CARDS),
]


def run_file_guard(guard: Guard) -> bool:
    """True when the pytest tripwire for this page objects."""
    done = subprocess.run(
        [str(PYTHON), "-m", "pytest", "tests/test_browser_conformance.py",
         "-k", guard.tests, "-q"],
        cwd=V2, capture_output=True, text=True, timeout=600)
    return done.returncode != 0


def selected_tests(guard: Guard) -> int:
    """How many tests this guard's `-k` expression actually selects.

    A renamed test would otherwise turn every row for that page into "missed", and a reader
    would look for the hole in the guard rather than in the selection.
    """
    done = subprocess.run(
        [str(PYTHON), "-m", "pytest", "tests/test_browser_conformance.py",
         "-k", guard.tests, "--collect-only"],
        cwd=V2, capture_output=True, text=True, timeout=600)
    # No `-q` here. `pyproject.toml` already sets `addopts = "-q"`, so passing it again makes it
    # `-qq`, and `-qq --collect-only` prints a `path: N` tally instead of one node id per line.
    # An earlier version passed `-q`, counted node ids, read zero, and condemned a guard that was
    # fine; the fallback that rescued it blamed "some pytest versions", which was never true. The
    # doubled flag is the only cause. See [[reference-a-stale-junitxml-reports-another-day]].
    return sum(1 for line in done.stdout.splitlines() if "::test_" in line)


def run_browser_guard(guard: Guard) -> bool:
    """True when this page's rendered check objects."""
    done = subprocess.run([str(PYTHON), *guard.browser],
                          cwd=V2, capture_output=True, text=True, timeout=900)
    return done.returncode != 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-only", action="store_true",
                    help="skip the browser guards, which need Chrome and ports 8099/9222 "
                         "(the panel) and 8101/9224 (the cards)")
    ap.add_argument("--guard", choices=sorted(GUARDS), default=None,
                    help="run only the rows for one page")
    args = ap.parse_args(argv)

    rows = [m for m in MUTATIONS if args.guard is None or m.guard.key == args.guard]
    if not rows:
        print("no mutations selected")
        return 2
    return run_controls(rows, file_only=args.file_only)


def normalised(raw: bytes) -> tuple[str, bool]:
    """A file's text with LF line endings, and whether the file itself is pure CRLF.

    Every file here is read as bytes and written back as bytes, so a mutation cannot change a
    file's line endings -- `CLAUDE.md` asks for each file's own to be preserved. Multi-line
    anchors are matched against the LF form, because a control row written in a Python string
    has LF endings whatever the file has: a `#map-credit { ... }` anchor in a CRLF stylesheet
    reported ANCHOR MISSING and the page had not moved at all.
    """
    crlf = raw.count(b"\r\n")
    text = raw.decode("utf-8")
    pure = crlf > 0 and (raw.count(b"\n") - crlf) == 0
    return (text.replace("\r\n", "\n") if pure else text), pure


def run_controls(rows: list[Mutation], *, file_only: bool) -> int:
    """Run one table of mutations: break, ask both guards, restore, and verify the tree.

    Shared with `control_credit_strip.py`, which has its own table and its own guards. Everything
    that makes a control trustworthy rather than decorative lives here -- the anchor check, the
    unmutated baseline, restoring EVERY file before each row, and checking the restoration -- so
    there is one of each rather than one per table.
    """
    # Keyed by (spike, file): two spikes now, and `shared.css` and `styles.css` are different
    # files with the same job.
    targets = {(m.guard.spike, m.file) for m in rows}
    originals = {key: (SPIKES / key[0] / key[1]).read_bytes() for key in targets}
    for key, raw in originals.items():
        text = normalised(raw)[0]
        for mutation in (m for m in rows if (m.guard.spike, m.file) == key):
            if text.count(mutation.find) != 1:
                print(f"ANCHOR MISSING in {key[0]}/{key[1]}: {mutation.find[:60]!r} appears "
                      f"{text.count(mutation.find)} times. The page has moved on; update this "
                      f"control rather than deleting it.")
                return 2

    # The unmutated tree must be green, and each guard's selection must select something, or
    # every row below is meaningless.
    for guard in {m.guard.key: m.guard for m in rows}.values():
        count = selected_tests(guard)
        if count == 0:
            print(f"`-k {guard.tests}` selects no test, so every row for {guard.page} would "
                  "report `missed` for the wrong reason")
            return 2
        if run_file_guard(guard):
            print(f"the tripwire objects to {guard.page} AS IT STANDS; fix that before "
                  "running controls")
            return 2
        print(f"  baseline: {count} test(s) guard {guard.page}, and they pass unmutated")

    failures: list[str] = []
    try:
        for mutation in rows:
            # EVERY file back to original first, not just the one this row touches. The first
            # version of this script restored only the mutated file, so an `app.js` mutation
            # stayed in place while the next row mutated `styles.css`, and every later row
            # reported "caught" on the leftover breakage instead of its own.
            for key, raw in originals.items():
                (SPIKES / key[0] / key[1]).write_bytes(raw)
            key = (mutation.guard.spike, mutation.file)
            path = SPIKES / key[0] / key[1]
            text, crlf = normalised(originals[key])
            broken = text.replace(mutation.find, mutation.replace, 1)
            path.write_bytes((broken.replace("\n", "\r\n") if crlf else broken).encode("utf-8"))

            by_file = run_file_guard(mutation.guard)
            by_browser = None if file_only else run_browser_guard(mutation.guard)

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
                        f"[{mutation.guard.key}] {mutation.what}: the {who} guard "
                        f"{'caught' if got else 'missed'} it, recorded as "
                        f"{'caught' if want else 'missed'}")
            print(f"  {mutation.guard.key:<6} {mutation.what:<44} {', '.join(marks)}")
    finally:
        for key, raw in originals.items():
            (SPIKES / key[0] / key[1]).write_bytes(raw)
        restored = all((SPIKES / key[0] / key[1]).read_bytes() == raw
                       for key, raw in originals.items())
        print(f"  files restored: {restored}")
        if not restored:
            print("  THE TREE IS NOT CLEAN -- `git checkout` the spikes before trusting it")
            return 2

    print()
    if failures:
        print("FAILED:")
        for line in failures:
            print("  -", line)
        print("\nA guard that no longer catches what it caught, or that now objects to something "
              "harmless, has changed meaning. Fix the guard or correct this table.")
        return 1
    print(f"all {len(rows)} mutations behaved as recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
