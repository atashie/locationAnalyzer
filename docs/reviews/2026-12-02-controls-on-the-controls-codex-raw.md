**Adversarial review: the controls that check the controls -- 2026-12-02.** Codex v0.167.0, model `gpt-6.1-sol`, reasoning effort high, `--sandbox read-only`, session `01a237b1-43d7-7603-89b3-c63073a8fa24`, 122,216 tokens. Prompt: [2026-12-02-controls-on-the-controls-review-prompt.md](2026-12-02-controls-on-the-controls-review-prompt.md), committed before the run as `ef5445d`. Reviewed `cf25b29..eda2566` plus `625558e`, `3fd9279` and `ef5445d`. No files were changed. Verbatim; my triage of each finding is in [2026-12-02-controls-on-the-controls-review-findings.md](2026-12-02-controls-on-the-controls-review-findings.md).

---

The changes need correction. The committed record test contradicts the claimed green suite, two reported hit tests are fabricated, and the new suite counter can print negative passes.

I reviewed `cf25b29..eda2566` and the relevant later changes through `ef5445d`. I changed no files and ran no tests or browser work. Read-only collection succeeded: **1,934 tests overall**, including **71 exclusion tests** and **92 tests across the three affected modules**. Browser mutation outcomes below are source-derived predictions, not fresh measurements.

1. **P1 — The committed record fails its own verdict test.**  
   [`v2/tests/test_controls_under_a_real_pointer.py:37`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_controls_under_a_real_pointer.py:37)

   `_blank()` contains two ASCII hyphens and no en dash. The committed JSON stores `"\u2013"` for Polygonize’s before-state `area` and `total` (`docs/experiments/s3-16-the-controls-under-a-real-pointer.json:30`). Consequently, the assertion at test line 75 fails on the repository’s existing record. Clear’s after-state has the same problem.

   This is a deterministic contradiction of the claimed clean suite, including the subsequently “measured” `1910 passed / 0 failed` figure in `docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md:2180`. Fixing collection-versus-pass arithmetic does not explain this failure.

2. **P1 — The checkbox and slider hit-test evidence is invented.**  
   [`v2/scripts/press_the_controls_with_a_real_pointer.py:356`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/press_the_controls_with_a_real_pointer.py:356)

   The checkbox record hard-codes `disabled=False`, `pointerEvents="auto"`, `the_pointer_reaches_it=True`, and no obstruction. The slider does the same at line 383. Neither calls `reachable()` nor measures `elementFromPoint()` for that input.

   With `#layers input[type=range] { pointer-events: none; }`, the slider can correctly fail to move while its record falsely says the pointer reached it with `pointer_events: auto`. An overlay produces the same misleading diagnosis. Thus these controls cannot distinguish “missed” from “reached but did nothing.”

   The saved readings at JSON lines 115–118 are conclusions supplied by Python, not browser measurements. The note’s “hit test … at each control” claim at `docs/engineering-notes/project-phase1-s3-the-controls-under-a-real-pointer.md:28` is false.

3. **P1 — `suite_counts.py` can print negative passes and mislabels XML cases as collected tests.**  
   [`v2/scripts/suite_counts.py:45`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/suite_counts.py:45)

   Supply this report to `counts()`:

   ```xml
   <testsuites>
     <testsuite tests="1" failures="0" errors="1" skipped="1"/>
   </testsuites>
   ```

   It returns `passed=-1`. This is a real pytest outcome: a test calls `pytest.skip()` and its yield fixture raises during teardown. The installed pytest’s `junitxml.py:641` accounts for the overlapping reports when calculating `tests`; this script subtracts both outcomes again.

   Separately, `suite_counts.py -- tests -x` can collect the entire suite but write XML for only the tests reached before the first failure. Printing that XML’s `tests` as `collected` is incorrect. Obtain collection and outcome counts independently rather than treating XML outcome counters as a disjoint partition.

4. **P2 — Reset can restore any wrong state and pass.**  
   [`v2/scripts/press_the_controls_with_a_real_pointer.py:423`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/press_the_controls_with_a_real_pointer.py:423)

   The runner accepts any change to checkboxes or values, then rejects only “everything checked.” It never compares against the initial state; `opening` has already been overwritten repeatedly. The record test repeats the same weak checks at `v2/tests/test_controls_under_a_real_pointer.py:100`.

   For example, change Reset’s checkbox assignment to `checked = false`. It still changes slider values, so the wait succeeds; not every checkbox is checked, so the runner accepts it. The Reset branch of the record test also accepts the resulting all-off state. The mutation table tests only all-on, leaving this counterexample uncovered.

   Preserve the initial checked/value arrays and require equality with them.

5. **P2 — A full sample window does not prove twenty Auto-bench changes completed.**  
   [`v2/scripts/press_the_controls_with_a_real_pointer.py:404`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/press_the_controls_with_a_real_pointer.py:404)

   The saved window goes from 6 to 20. Because `app.js:689` caps it at twenty, **fourteen additional samples suffice**. Changing Auto-bench’s loop bound from twenty to fourteen can satisfy both the runner and the record test’s `now >= 20 > was` assertion.

   The wait can also finish during a healthy twenty-change run: once fourteen changes fill the window, line 413 treats the still-disabled button as a defect instead of waiting for completion. Slower recomputes make this race more likely.

   Finally, the runner never requires `was < 20`; an already-full window can satisfy its wait immediately. The saved-record test rejects that case, but the mutation harness does not run that test against `files/control-run.json`.

   Polygonize and Clear also use after-only waits at lines 323 and 337. Their committed-record checks do require appropriate before-states, but the runner itself can accept an already-satisfied condition.

6. **P2 — The wiring tripwire does not check the button/handler pair.**  
   [`v2/tests/test_browser_conformance.py:994`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:994)

   Replace:

   ```javascript
   el.btnClear.addEventListener('click', clearPolygon);
   ```

   with:

   ```javascript
   el.btnReset.addEventListener('click', clearPolygon);
   ```

   The tripwire still finds Clear’s markup, the listener substring, and the function definition. Clear has no handler, but the purported pair check passes.

   Whole-line and block comments are stripped correctly. However, leaving the original listener as a trailing `//` comment after another statement also passes, because `_js_code_lines()` explicitly retains trailing comments.

7. **P2 — The runner tripwire matches its own explanation.**  
   [`v2/tests/test_browser_conformance.py:1009`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:1009)

   Remove the operational `Input.dispatchMouseEvent` calls while retaining the runner’s module docstring. This assertion still passes because runner line 16 explains those calls using the same token. `test_the_runner_is_committed_and_still_moves_a_real_pointer` repeats the defect at `v2/tests/test_controls_under_a_real_pointer.py:130`.

   This reproduces the explanatory-comment failure the brief specifically asks the review to try. The `elementFromPoint` token currently occurs in operational code; the dispatch token already has a self-satisfying explanation.

8. **P2 — The record tests do not require six controls or bind the record to the reviewed implementation.**  
   [`v2/tests/test_controls_under_a_real_pointer.py:47`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_controls_under_a_real_pointer.py:47)

   Replace `the_controls` with only the existing criterion entry, leaving the other JSON fields intact. All four tests in this module can pass: the list is nonempty, that entry has valid state changes, and nothing requires the four buttons plus criterion and slider.

   The fixture at line 31 also skips when the evidence file is absent. Nor does any check bind the record to the current `app.js`, stylesheet, markup, or runner. Changing button CSS while retaining the old record leaves these historical assertions unchanged.

   Therefore the module docstring’s claim that these tests prevent quotation “after the thing it describes has changed” is unsupported.

9. **P2 — The admission publication control also passes an existence-only implementation.**  
   [`v2/tests/test_place_exclusions.py:1113`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_place_exclusions.py:1113)

   The admitted ID is absent from the frame. Change the admission-publication predicate at line 578 from `pid not in selected` to `pid not in ids`. This control still finds exactly its expected diagnostic, and the quiet control has no admissions to expose the substitution.

   The weakened rule would miss an admitted record that exists but is omitted by the selector. Naming the diagnostic does not isolate its cause. Include the admitted record and separately arrange for selection to omit it.

10. **P2 — The ask-15 date check cannot fail.**  
    [`v2/tests/test_place_exclusions.py:657`](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_place_exclusions.py:657)

    Execution reaches this check only after line 653 has required `"ask 15, 2026-11-23"` in the same string. Therefore `"2026-11-23" not in why` is always false.

    Removing or changing the date makes the rule skip the entry instead of reporting a missing date. The real-data test’s separate eleven-entry count may then fail, but that count skips without the frame. None of the new controls exercises this impossible branch; replacing the entire function with `[]` cannot establish that every constituent check works.

11. **P2 — The no-frame measurement returns success even when pytest fails.**  
    [`v2/scripts/run_the_exclusions_without_the_frame.py:92`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/run_the_exclusions_without_the_frame.py:92)

    Make any exclusion test fail. `run()` embeds pytest’s nonzero status in a display string, but `main()` returns zero whenever restoration succeeds. Missing count lines and unexpected skip sets likewise do not affect its status.

    Additionally, `skipped: len(skipped)` counts pytest summary lines, not skipped tests: a line beginning `SKIPPED [6]` counts as one. The six current locations may produce six lines, but the parser does not establish that invariant.

    Return structured results, propagate unsuccessful runs, and validate the expected count and identities of skipped tests.

12. **P3 — The exclusion mutator doubles carriage returns during mutations.**  
    [`v2/scripts/control_exclusion_rules.py:129`](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/control_exclusion_rules.py:129)

    The current file has 1,286 CRLF endings. `text` retains those endings, and replacing every `\n` with `\r\n` changes each existing ending to `\r\r\n`. Restoration writes the original bytes correctly, but the mutated file does not preserve its original line endings.

    Normalize CRLF before constructing the mutation, as `control_off_state_guards.normalised()` already does.

The individual exclusion controls have these narrower merits and limits:

| Control | Assessment |
|---|---|
| Missing table ID | Correct: its substring requires both the missing-ID diagnostic and planted ID. Extra complaints are tolerated. |
| Admission absent from grocery | Diagnostic is specific, but existence and publication are conflated; finding 9. |
| Exclusion still published | Correct: the diagnostic and planted ID distinguish it from other table complaints. |
| Held bay omitted | Correct: exact assertion isolates the omission. |
| Lifted parent omitted | Correct: exact assertion isolates parent absence. |
| Counts | Establishes three complaints and grocery’s actual count; does not independently check the other two messages or values. |
| Admission missing from default | Correctly exercises the outcome rule. Its historical-mechanism explanation is misleading: the synthetic Walmart has no Walmart **brand**, so its synthetic ID classifies as `unclassified` even with inheritance working. |
| Classifier refusal | Correct: the named synthetic record is published and has a refused brand. |
| Ask-15 evidence | Correctly requires three distinct missing-evidence diagnostics. Does not control the date or still-published branches. |
| Protected removal | Correct: exact protected-name assertion. |
| Ordinary removal, quiet | Correct: rejects indiscriminate protected-word complaints. |
| All rules, quiet | Rejects the six constant-noise mutations. Admissions are empty, so it does not establish acceptance of a valid admission. |

Several claims are correct, with the following qualifications:

- **71 collected, six data-dependent tests:** confirmed by collection and source. Twelve new controls have no `skipif`. The reported **65 passes** without data remains an execution claim I did not reproduce.
- **`lifted` injection:** correct. The rules read exclusion tables through the module, and the selector’s imported functions resolve those module globals. I found no equivalent unreachable data table in the six rules. `PROTECTED_WORDS` and classifier tables remain production policy constants, not reads of the local frame.
- **Synthetic schema:** correct for the current call paths. The rules, selector, and classifier receive the fields they read; no missing-field error path substitutes for the planted violations.
- **Deleted classifier assertion:** currently implied by `categories.py:156–161`, exactly as claimed. Calling it unreachable by *any mutation* overstates that argument: changing the filter can invalidate the implication. Existing `test_categories.py:98` independently guards specialty-admission leakage.
- **Twelve exclusion mutations:** source predicts the intended assertion failures for all twelve. Baseline failure stops before mutation, and ordinary exceptions inside the mutation loop restore original bytes. However, `pytest_objects()` treats every nonzero exit—including collection and usage errors—as “caught,” so its output alone does not prove the named control asserted.
- **Data recovery:** an exception inside the protected run invokes restoration; both existing names cause refusal; an orphan hidden file is recovered on the next invocation. A hard kill bypasses `finally`, as documented, and there is a small unprotected interval immediately after the first rename. This measurement could use an isolated checkout containing tracked files but no data, avoiding disturbance of the real frame without adding an environment override.
- **Quiet flags:** omitting the extra `-q` fixes the repository’s normal collection format. The new counters still return zero for collection errors or an additional `PYTEST_ADDOPTS=-q`; callers fail closed, but incorrectly diagnose these as selecting no tests.
- **Suite XML freshness and exit:** deletion prevents reuse of an ordinary pre-existing report, and nonzero pytest status prevents successful exit. `root[0]` is correct for pytest’s current single-suite wrapper; it ignores additional suites in a general wrapper. Timestamp freshness is not provenance under concurrent runs sharing the same `--xml` or second-resolution default filename.
- **Pointer mutation rows:** source predicts browser rejection of the five defects and acceptance of label rewording. Clear-handler removal is expected to fail **both** guards, matching the table—not “tripwire alone.” The transparent-overlay row covers the action groups, not just one button.
- **Frame absence:** remains unchecked by a failing suite requirement. Skips are visible in aggregate, and `-rs` explains them, but neither establishes published counts. A publication-verification target should fail explicitly when the accepted frame is unavailable.

The prose also needs these precise corrections:

| Location | Overstatement |
|---|---|
| `docs/engineering-notes/project-phase1-s3-the-exclusion-rules-had-no-control.md:17` | “On any other [machine] they skip” should depend on frame availability, not machine identity. |
| Same file, line 33 | Positive controls generally build **one-record** frames; the combined quiet control builds two. |
| Same file, line 51 | “All twelve positive controls” is false: two of the twelve require silence and already reject indiscriminate complaints. |
| Same file, lines 55–60 | The mapping was unreachable through the chosen `exclusions` monkeypatch target, not through monkeypatching generally. |
| Same file, line 67 | Ledger instance 72 concerns comment-matching guards, not an unfalsifiable classifier assertion. |
| Pointer note, line 37 | “That criterion’s slider” is not guaranteed: the runner selects the first checked row. |
| Pointer note, line 39 | Opening-state restoration is not checked; finding 4. |
| Pointer note, line 49 | `REQUIRED_IDS` omits dynamic `val-*` fields that the script reads. |
| Pointer note, lines 55–56 | Window filling does not establish twenty new changes; finding 5. |
| Pointer note, lines 64 and 72 | Button/handler pairing is not checked, and Clear removal is recorded as caught by both guards. |
| `docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md:2169` | One `-q` does not suppress totals generally; the no-frame script’s repair relies on that distinction. |
| Same file, lines 2166–2194 | Historical measurements and count-delta inference are distinguished honestly, and the unverified intermediate figures are disclosed. But “N minus 24 every time” exceeds that evidence, and the current clean-pass measurement conflicts with finding 1. |
| `v2/scripts/suite_counts.py:7` | Says four commit messages while the correction identifies six. |

The collection-total correction is supported. The claimed pass totals, complete hit-test coverage, Reset verification, and twenty-change Auto-bench evidence are not.
