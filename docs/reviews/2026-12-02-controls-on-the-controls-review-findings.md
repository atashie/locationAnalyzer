# The controls-on-the-controls review: what it found, and what I checked

**2026-12-02.** Review: [2026-12-02-controls-on-the-controls-codex-raw.md](2026-12-02-controls-on-the-controls-codex-raw.md).
Prompt: [2026-12-02-controls-on-the-controls-review-prompt.md](2026-12-02-controls-on-the-controls-review-prompt.md),
committed before the run as `ef5445d`.

**Committed before any repair.** Twelve findings, a per-control assessment table, a list of claims
it checked and accepts, and thirteen prose corrections. Eleven of the twelve findings are
confirmed. One is false, and I measured it rather than argued it.

The headline I did not want and should have found myself: **two of the six "real pointer" controls
never asked the browser anything. Their hit-test readings in the committed record were supplied by
Python.**

## The one that is false

**F1 — "the committed record fails its own verdict test" (claimed P1). NOT CONFIRMED.**
Codex read `_blank()` in `v2/tests/test_controls_under_a_real_pointer.py:36` as *"two ASCII
hyphens and no en dash"* and concluded that the record's `"–"` before-states must fail the
assertion, contradicting the clean suite.

The line is `return value in (None, "", "–", "-")`. The third element **is** U+2013. Measured:

```
v2/.venv/Scripts/python.exe -m pytest tests/test_controls_under_a_real_pointer.py -rs
4 passed in 0.02s
```

and the whole suite, by `scripts/suite_counts.py`:
`collected=1934 passed=1910 failed=0 errors=0 skipped=24`. The reviewer's own collection agreed
on 1,934. So the suite is green and the record passes; the finding came from a character its
reader did not resolve. Everything the finding then derives — that the 1,910 figure is
contradicted, that the arithmetic correction does not explain a failure — falls with it.

Experimental results above research above priors: this one took one command.

## Confirmed, and the measurement or line that confirms it

### P1

**F2 — two of the six controls fabricate their hit test.**
`v2/scripts/press_the_controls_with_a_real_pointer.py:356` and `:383`. The criterion checkbox and
the slider are recorded with a dict built in Python:
`{"disabled": False, "pointerEvents": "auto", "the_pointer_reaches_it": True,
"what_the_pointer_lands_on_instead": None}`. Neither calls `reachable()`, and neither reads
`elementFromPoint` for that input — `STATE_JS` computes the hit test for the four buttons only.
So `docs/experiments/s3-16-the-controls-under-a-real-pointer.json` lines 115–118 assert a browser
reading that no browser made, and
`docs/engineering-notes/project-phase1-s3-the-controls-under-a-real-pointer.md:28` — *"asking the
browser's own hit test what is at each control first"* — is false for two of the six. Worse, it
is false in the direction that matters: with `pointer-events: none` on a range input, the slider
would not move and the record would say the pointer reached it, which is the ask-25 defect
(ledger 71) back again inside the guard built to catch it.

**F3 — `suite_counts.py` can print a negative pass count.**
`v2/scripts/suite_counts.py:45`. Measured, against a synthetic report:

```xml
<testsuite tests="1" failures="0" errors="1" skipped="1"/>
→ {'collected': 1, 'passed': -1, 'failed': 0, 'errors': 1, 'skipped': 1}
```

A test that calls `pytest.skip()` and whose yield fixture raises at teardown produces exactly that
shape, and pytest's own `junitxml.py` already accounts for the overlap when it writes `tests`.
Subtracting both again double-counts it. The second half of the finding is as bad: with `-x`, the
XML holds only the cases reached before the first failure, so printing its `tests` as `collected`
is wrong whenever the run stopped early. **A tool written this morning to stop me misreporting a
count can itself misreport the count.**

### P2

**F4 — Reset can restore the wrong state and pass.** `:423`. The wait accepts any change from
`before`, and `before = opening` — which has been reassigned after each of the five earlier steps.
The only extra check rejects "everything checked". Make `resetAll` assign `checked = false` and the
run still passes: slider values change, so the wait succeeds, and not everything is checked. The
comment two lines down says *"Checked against the state this run started from"*, which is not what
the code does.

**F5 — a full samples window does not prove twenty changes.** `:404`, against `app.js:688`:
`if (state.window.length > 20) state.window.shift();`. From 6 of 20, **fourteen** further samples
fill it. Changing Auto-bench's loop bound from twenty to fourteen satisfies both the runner and
the record test. The runner also never requires `was < 20`, so an already-full window would
satisfy the wait instantly — the precise shape of ledger instance 73, which this file was repaired
for yesterday, surviving in the same file.

**F6 — the wiring tripwire never pairs the button with the handler.**
`v2/tests/test_browser_conformance.py:994` asserts `id="btn-clear"` in the markup,
`addEventListener('click', clearPolygon)` somewhere in `app.js`, and `function clearPolygon`
somewhere. Rewrite the listener as `el.btnReset.addEventListener('click', clearPolygon)` and all
three still hold while Clear has no handler at all.

**F7 — the runner tripwire matches its own explanation.** `:1009` asserts
`"Input.dispatchMouseEvent" in source` over the whole runner file, and the runner's docstring
(line 16) contains that token. Delete every dispatch call, keep the docstring, and the tripwire
passes. This is instance 72 exactly, in a tripwire written after instance 72 was recorded.
`v2/tests/test_controls_under_a_real_pointer.py:130` repeats it.

**F8 — the record tests do not require six controls.** `:47`. Reduce the record's
`the_controls` to the single criterion entry and all four tests still pass: the list is non-empty,
that entry's states differ, and nothing counts the controls or names the four buttons. Nothing
binds the record to the `app.js`, markup or stylesheet it was taken from either, so the module
docstring's claim that these tests prevent quoting a record after the thing it describes has
changed is unsupported.

**F9 — the admission control conflates existence with publication.**
`v2/tests/test_place_exclusions.py:1113`. The planted id is absent from the frame, so both the
"in a table and not in the data" and "admitted but not published" promises break at once; change
the rule's predicate from `pid not in selected` to `pid not in ids` and the control still finds
its expected diagnostic. The repair is to plant a record that exists and is excluded, so it
exists, is admitted, and is not selected.

**F10 — the ask-15 date check cannot fail.** `:653` requires `"ask 15, 2026-11-23" in why`
before `:657` asks whether `"2026-11-23" not in why`. The second can never be true. A reason with
a different date is skipped rather than reported. The twelve mutations cannot see it, because
replacing a whole function with `[]` says nothing about its constituent branches.

**F11 — the no-frame measurement returns success when pytest fails.**
`v2/scripts/run_the_exclusions_without_the_frame.py:92`: `run()` puts pytest's exit code in a
display string and `main()` returns `0 if restored else 2`. Make any exclusion test fail and the
script still exits 0. And `skipped: len(skipped)` counts pytest's summary LINES, not skipped
tests: `SKIPPED [6] ...` would count as one. The six happen to print six lines today; nothing
holds that.

### P3

**F12 — the mutator doubles every line ending while mutating.**
`v2/scripts/control_exclusion_rules.py:129`. Measured: the file has 1,286 CRLF endings, and the
mutated bytes hold **1,286 occurrences of CR CR LF**, because `text` keeps its `\r\n` and then
every `\n` is replaced by `\r\n`. Restoration writes the original bytes, so the tree ends clean
and the twelve mutations still behaved as recorded — but during each run the file on disk is not
the file the harness says it wrote. `control_off_state_guards.normalised()` already solves this
and was not used.

## Prose corrections, accepted

| Where | What it says | What is true |
|---|---|---|
| exclusion note:17 | "on any other machine they skip" | they skip wherever the frame is absent; the machine is not the variable |
| exclusion note:33 | "a two-record frame" | most controls build **one** record; the quiet control builds two |
| exclusion note:51 | "would pass all twelve positive controls" | ten of them. Two require silence and already reject indiscriminate noise |
| exclusion note:55–60 | "no monkeypatch could reach" | not reachable through `monkeypatch.setattr(exclusions, ...)`, the target the other controls use |
| exclusion note:67 | cites ledger 72 | 72 is about a text guard matching its own documentation. The unfalsifiable-line rule is a different idea and needs its own instance |
| pointer note:37 | "that criterion's slider" | the runner takes the first checked row, which need not be the one it just ticked |
| pointer note:39 | Reset restores the opening state | not checked — F4 |
| pointer note:49 | `REQUIRED_IDS` is every id the script reads | the dynamic `val-*` fields are read and not listed |
| pointer note:55–56 | Auto-bench made twenty changes | it filled a window that caps at twenty — F5 |
| pointer note:64, 72 | Clear's handler is pinned; the row is caught by the tripwire alone | the pairing is not checked, and that row fails both guards |
| ledger 74 | "N minus 24 every time" | three of the five figures were verified; 1,913 and 1,916 were not, which the entry says further down but the opening sentence does not |
| `suite_counts.py:7` | "four commit messages" | six |

## What the review checked and accepts

Recorded because a list of problems alone cannot be told from a list of things nobody looked at.

* **`lifted` as an argument is the right fix**, and no other table the six rules read has the same
  defect: `PROTECTED_WORDS` and the classifier tables are policy constants, not reads of the frame.
* **The synthetic frame is adequate** for every call path the rules take. No missing-field error
  path is standing in for a planted violation.
* **The deleted half of the admissions rule is implied** by `categories.py:156–161`, as claimed —
  with the qualification that *implied by the current filter* is not *unreachable by any mutation*,
  and that `test_categories.py:98` independently guards specialty-admission leakage.
* **All twelve exclusion mutations predict the intended failure** from source. One caveat worth
  keeping: `pytest_objects()` treats any non-zero exit as "caught", so a collection error would
  read as a caught mutation.
* **The data recovery in the no-frame script holds** for an exception, for either name already
  existing, and for an orphaned hidden file; a hard kill bypasses `finally`, as documented.
* **Dropping the doubled `-q` fixes the collection format**, and the new counters fail closed —
  though they would diagnose a collection error as "selects no test".
* **Deleting the junitxml before the run does prevent reading a stale report**, and `root[0]` is
  right for pytest's current single-suite wrapper.
* **71 collected with six data-dependent tests** is confirmed from collection and source; the 65
  passes without the frame remain my measurement, which the reviewer could not reproduce.
* Of the twelve exclusion controls, it judges seven exactly right, two correct with a narrower
  reach than claimed, and two (admission-absent, all-rules-quiet) as covering less than stated.

## Two things to notice about this pass

**Both of the ask-27 lessons recurred inside the work that recorded them.** Instance 72 — a text
guard fooled by its own documentation — is F7, in a tripwire written the day after. Instance 73 —
read the before, or the after proves nothing — is F5, in the same file that produced instance 73.
Writing the rule down did not stop me repeating it twelve hours later.

**And the fabricated hit test (F2) is the project's oldest failure shape**: a record that states a
reading nobody took. It survived because the four buttons around it do take the reading, so the
record looks uniform. Instance 63 is the general case; this is a new instance of it and the repair
has to be in the script, not in the note.
