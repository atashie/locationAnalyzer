# Review prompt: the controls that check the controls

**Written and committed before the review ran.** 2026-12-02. Scope: `cf25b29..eda2566`, the two
commits nothing has reviewed yet.

* `3594cd1` — the four buttons, a criterion tick and a slider drag, pressed with
  `Input.dispatchMouseEvent` instead of `element.click()`.
* `eda2566` — the six exclusion rules, which skip when the Overture frame is absent, given
  controls that run with no data at all.

Both commits are about the same thing: **whether a check that reported green was checking
anything.** So the review should be about that too. The previous two passes each found more
defects in the guards written that day than in the code they guarded
([2026-12-01-wrong-layer-and-real-pointer-review-findings.md](2026-12-01-wrong-layer-and-real-pointer-review-findings.md),
[2026-12-01-credit-below-the-map-review-findings.md](2026-12-01-credit-below-the-map-review-findings.md)).
Assume the same rate here, and assume the author's own description of what a control proves is the
least reliable part of the commit.

## Part 1 — the exclusion controls (`eda2566`)

### What was wrong

Six tests in `v2/tests/test_place_exclusions.py` carry
`skipif(not ACCEPTED_PLACES_PARQUET.exists())`. `v2/data/triangle/` is gitignored — the accepted
Overture extract is a build output — so on the author's machine those six run and anywhere else
they skip while the suite still reports green. They carry every claim about the published
selection: that every id in every table exists in the data and lands where the table says, that
the three counts are 539 / 265 / 26, that no owner admission is missing from the default layer,
that nothing published as a grocery is a record our own classifier refuses, that every ask-15
removal is gone with its evidence, and that no tienda, tortilleria or ethnic market was removed.

### What was done

Each rule is now a module-level function in the test file, called twice: by the real-data test,
and by a control that builds a two-record synthetic frame breaking it on purpose. The six:

| function | the claim |
|---|---|
| `missing_or_misplaced_table_ids(places, *, lifted=None)` | five promises at once: id exists; admission reaches `grocery`; exclusion is gone; held bay still published; lifted bay's parent published |
| `count_mismatches(places, expected)` | the three counts are the recorded ones |
| `admissions_missing_from_the_default_layer(places)` | no hand admission missing from `supermarket` |
| `published_records_our_classifier_refuses(places)` | nothing published that `classify_grocery` refuses |
| `ask_fifteen_entries_without_their_evidence(places)` | every ask-15 reason carries what it answered, whether it orphans the site, and field evidence |
| `protected_records_removed_by_ask_fifteen(places)` | no protected-word record removed |

Twelve controls, none carrying a `skipif`: five for the table contract's five promises, one each
for counts, admissions, classifier and ask-15 evidence, one for the protected words, and **two
that require silence** — an ordinary removal that must not be flagged, and
`test_every_rule_is_quiet_on_a_frame_that_breaks_none_of_them`, which feeds all six a frame
breaking none of them.

`v2/scripts/control_exclusion_rules.py` then mutates the rules: each redefined to return `[]`
(its own control must go red), each redefined to return one invented violation (the quiet control
must go red). The mutation is a redefinition appended to the module, which shadows the original by
name; the original bytes are written back in a `finally` and the restoration is verified.

### The claims to attack

1. **65 of the 71 tests pass with the frame absent, and exactly those six skip.** Measured by
   `v2/scripts/run_the_exclusions_without_the_frame.py`, which renames
   `v2/data/triangle/overture_places_accepted.parquet` aside, runs the module, and renames it
   back. It **moves real local data**, which is the sort of thing a review should object to: say
   whether the recovery path holds (kill between the renames, a pre-existing hidden file, an
   exception inside the `try`), and whether the measurement could have been made without touching
   the file at all. Note that an env-var override of the frame's path was considered and rejected,
   because it would also be a way to silence the six tests on the machine that can run them.
2. **All twelve mutations behaved as recorded.** `inert` caught by the rule's own control, `noisy`
   caught by the quiet control, both directions for all six.
3. **A control that passes on the wrong cause is not a control.** Some controls assert
   `bad == [exact string]` and others assert `any(substring in line for line in bad)`. Decide,
   per control, whether the weaker form can pass for a reason other than the planted violation —
   in particular `test_the_table_contract_objects_to_an_admission_that_does_not_reach_the_layer`,
   whose comment admits both promises break at once.
4. **`lifted` as an argument was the right fix.** The bug: `LIFTED_BAY_PARENTS` lives in the test
   module, not in `locfinder.places.exclusions`, so `monkeypatch.setattr(exclusions, ...)` never
   replaced it and the rule kept checking seven real bays against a synthetic frame. Ask whether
   any *other* name the rules read has the same defect — a table the control cannot reach, so the
   control silently measures production data.
5. **The deleted half of the admissions rule could not fail.** It asserted that every admitted
   record *in* the default layer classifies as `supermarket`; `supermarket` carries
   `grocery_classes: {"supermarket"}` and `select_overture` applies that filter with `&` after the
   inclusions. Verify that in `v2/src/locfinder/places/*.py` rather than taking the claim, and say
   whether deleting it lost a real guard against a future change to `grocery_classes`.
6. **The synthetic frame is shaped like the real one.** `_places()` fills `id`, `taxonomy`,
   `names.primary`, `brand`, `confidence` and a `Point` geometry. If a rule reads a field
   `_places` does not provide, the control exercises an error path rather than the rule.
7. **The mutation harness leaves the tree clean.** Attack the `finally`, the CRLF preservation,
   the `selected()` collect-only fallback regex, and what happens when the baseline run already
   fails.

## Part 2 — the controls under a real pointer (`3594cd1`)

### What was done

`v2/scripts/press_the_controls_with_a_real_pointer.py` drives the render spike in headless
Chrome over CDP. For each of six controls it asks `document.elementFromPoint` what is at the
control's centre, records the page's state, presses with `Input.dispatchMouseEvent`
(`mousePressed`/`mouseReleased`, and a move sequence for the drag), waits for a stated condition,
and records the state again. Record:
`docs/experiments/s3-16-the-controls-under-a-real-pointer.json`. Test:
`v2/tests/test_controls_under_a_real_pointer.py`, which recomputes each verdict from the saved
before and after. Mutations: `v2/scripts/control_real_pointer_presses.py`, six rows.

### The claims to attack

8. **All six controls did what they are for** — Polygonize, Clear polygon, Auto-bench, Reset, a
   criterion tick, a slider drag.
9. **The before state is recorded, not only the after.** Ledger instance 73 came from exactly this
   file: Auto-bench first "passed" because the medians were already non-blank before it was
   pressed, so the wait condition was satisfied on arrival and the press proved nothing. The fix
   waits for the samples window to reach 20 of 20. Check every other wait condition in the file
   for the same shape, and check that each verdict is computed from a difference rather than from
   the after alone.
10. **A press that missed is distinguishable from a control that did nothing.** `REQUIRED_IDS` is
    a pre-flight: the first version read `st-repaint` and `st-worker`, which do not exist, so the
    reads came back `null`, rendered blank, and the run reported "Auto-bench DID NOTHING". Ask
    whether the hit test is actually consulted before every press, and what the script does when
    the element at the point is not the control.
11. **The six mutation rows behave as recorded**, and each one breaks the thing its row names.
12. **The two new tripwires in `v2/tests/test_browser_conformance.py` pin `WIRED_CONTROLS`.** The
    ask-27 pass found a tripwire that matched its own explanatory comment. Try that again here.

## Part 3 — across both

13. **The notes claim more than the evidence.** Read
    `docs/engineering-notes/project-phase1-s3-the-exclusion-rules-had-no-control.md` and
    `docs/engineering-notes/project-phase1-s3-the-controls-under-a-real-pointer.md` against the
    code and the record, and flag every sentence that overstates. Five of the eight findings in
    the first 2026-12-01 pass were in prose, not code; that is the author's dominant failure mode.
14. **What still reads like a pass and is not.** The six real-data tests still skip on any machine
    without the frame, and they remain the only statement about the published 539 / 265 / 26.
    Is there a check that would make the *absence* of the frame visible, rather than silent?

## Part 4 — what I found in my own figures while writing this prompt

Found before the review rather than by it, repaired in the same commit, and listed here because
the repairs are the newest code in the tree and deserve the same attack as everything else.

15. **`addopts = "-q"` in `pyproject.toml` means an explicit `-q` makes it `-qq`.** Under `-qq`
    pytest prints no totals line at all, and `--collect-only` prints a `path: N` tally instead of
    one node id per line. Two consequences, both fixed: the first version of
    `run_the_exclusions_without_the_frame.py` reported four skip reasons where the counts should
    have been, and `selected()` / `selected_tests()` in the two control harnesses carried a tally
    fallback whose comment blamed "some pytest versions" — on this machine the fallback was the
    only branch that ever ran. Both now omit `-q` and count node ids. Check that the counters
    still cannot read zero for the wrong reason.
16. **Every "Suite N passed / 0 failed / 24 skipped" line in the last six commit messages quotes
    the number COLLECTED.** The figures came from a junitxml, whose root attribute `tests` is the
    collection total, and the 24 skips are already inside it. Measured now:
    `collected=1934 passed=1910 failed=0 errors=0 skipped=24`. `eda2566` says 1,934 passed and
    `3594cd1` says 1,922; both are collection totals, verified two ways (ledger instance 74).
    The repair is `v2/scripts/suite_counts.py`, which never prints a bare total. Attack its stale
    junitxml check, its `root[0]` fallback for a `<testsuites>` wrapper, its arithmetic when a
    test is both skipped and errored at teardown, and its exit code.
17. **Ledger instance 74 claims the error is systematic across six commits** and verifies two of
    the four figures by measurement, one by a test-count delta, and leaves 1,913 and 1,916
    unverified while saying so. Check that the entry does not overstate what was measured.

## Ground rules

* Every finding must name the file and line and say what breaks, with the input or state that
  breaks it. A finding I cannot reproduce from your text is not actionable.
* Rank P1 (a claim in the repository that is false) above P2 (a guard that cannot fail) above P3
  (prose, naming, style).
* If a claim above is **correct**, say so explicitly and briefly. A review that only lists
  problems leaves me unable to tell checked-and-fine from not-looked-at.
* Do not change any file. This is a read-only pass; the findings get committed before anything is
  repaired.
