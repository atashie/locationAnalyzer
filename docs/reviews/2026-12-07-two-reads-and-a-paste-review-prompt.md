# Adversarial review: two reads, and a paste that deleted a judgement

**Committed before the run.** Written 2026-12-07, against `1f71ddd..450f516` on `v2-rethink`:
two commits, `57b7bc6` (the destination writer's two reads) and `450f516` (the `--emit` paste).

You are reviewing work done today by a session that was told to work autonomously. **Assume the
author is motivated to believe the repairs worked.** Your job is not to agree. Every claim below
is one the author made in a commit message, a docstring, a note or a test name, and each one is
offered to you as a target. Where a claim is wrong, say so and say how you know; where it is
unfalsifiable as stated, say that instead, because an unfalsifiable claim in this project is a
defect in its own right.

**Ground rules.**

* Read-only. Change no files. Run nothing that writes.
* Prefer evidence from the repository over reasoning about it. If you predict a test outcome
  rather than observing one, say which.
* `v2/.venv/Scripts/python.exe -m pytest` is the suite runner. `pytest.ini`/`pyproject` sets
  `addopts = "-q"`, so an explicit `-q` gives `-qq` and prints **no totals line at all**, and
  `--collect-only` under `-qq` prints a `path: N` tally rather than node ids. Do not add `-q`.
* `v2/scripts/suite_counts.py` is the counter. The junitxml `tests` attribute is the **collected**
  total, not the pass count, and the summary attributes are not a partition.
* A finding that the author already states in the file is not a finding. Say so and move on.
* Rank each finding P1/P2/P3 and name the file and line.

## Part A -- the destination writer, `57b7bc6`

The defect: `persist_selected_destination.py` read `own_triangle_grocery_walk.npy` once at line 343
to CHECK the destination plane against the surface, and once again at line 402 to STAMP
`surface_fingerprint` on the build record. Recorded on 2026-11-30 by inspection with "no race
reproduced" beside it.

1. **There is no longer any path in that writer to a digest that skips the comparison.**
   `check_plane_describes_the_surface` returns `(fingerprint, report)` from
   `wire.earned_surface_fingerprint`, and the writer passes a recomputation it computed itself.
   Is there a reachable path -- any argument, any flag, any early return -- that produces a
   stamped digest with no comparison behind it?
2. **The control is faithful.** `scripts/control_destination_fingerprint_reads.py`'s
   `the_shape_this_writer_had` calls the repaired gate, discards its digest and takes its own from
   a second read. The author claims this is what the old writer did "on the point at issue". Check
   that against the parent commit's actual code. If the reconstruction differs in a way that
   matters, the control proves less than it says.
3. **The swap is invisible to the journey mask**, so the control exercises the case a mask-only
   check cannot see. Verify, including the `the_swap_is_invisible_to_the_journey_mask` field.
4. **The reason-plane shape check cannot fire spuriously.** A new refusal was added for a reason
   plane whose shape differs from the surface's. Can it reject a legitimate build? Does it change
   the order in which the gate's refusals resolve, and does that break
   `test_the_destination_gate_reports_the_mask_failure_first_when_both_fail`?
5. **Behaviour-preserving on the published artifacts.** The author ran the repaired gate over the
   real planes and reports it returns `f4d0e8a2e3f0b956032967e43a889284`, the digest already in
   `own_triangle_grocery_walk_selected_destination_build.json`. That run passed
   `seconds.astype(np.float64)` as the recomputation, which `earned_surface_fingerprint`'s own
   docstring says satisfies it trivially. Does the author's note state that limit honestly, and is
   the conclusion drawn from it narrower than the evidence?
6. **The exporter's single parse is equivalent to the two it replaced**, for every input including
   a missing metadata file. `export_published_layers.load_route_flag`.

## Part B -- the guard, `tests/test_arrays_are_read_once.py`

7. **The rule catches the shape that occurred and is read as code, not as text.** Can you
   construct a double read in `scripts/` or `locfinder/` that the rule misses and that a reader
   would call the same defect? The author names three such holes in the file; a fourth is a
   finding.
8. **The measurement is right**: `np.load` of a syntactically identical path twice inside one
   function occurs in exactly ONE place across `scripts/` and `locfinder/` before the repair, and
   the equivalent scan over `read_text`/`read_bytes` finds eleven, all of them deliberate.
   Recount it. If the author's scan missed a case -- a nested function, a comprehension, a
   different numpy entry point such as `np.loadtxt`, `np.fromfile` or `pd.read_parquet` -- the
   rule's scope claim is wrong.
9. **The exemption cannot go stale silently.** The allowlisted control's branch asserts the
   control still contains a double read. Is that assertion actually reached, and does it fail if
   the control is rewritten?
10. **The parametrised search cannot pass over an empty list**, and
    `test_the_search_finds_the_files_it_is_supposed_to` is an adequate control for that.

## Part C -- the paste, `450f516`

The defect: `--emit` printed the raw derivation, so the hand-added **DOUBT** paragraph on the ALDI
entry was absent from the block, and the documented workflow -- run `--emit`, paste the block --
deleted a judgement.

11. **No merge path loses or silently overwrites a hand-added judgement.** Walk every branch of
    `table_block`. Is there an input -- an id present twice in different case, a whitespace-only
    difference, an empty string, a `None` -- where the module's text does not win?
12. **The emitted block for an unchanged derivation equals the committed block byte for byte.**
    `test_the_emitted_block_is_the_block_the_module_already_has` slices `grocery.py` between the
    declaration and the first `\n}`. Is that slice the right one, and would it still be right if
    another dict were declared above or a `}` appeared inside a value?
13. **The emitted block is always valid Python for anything the table can hold.** The author
    switched to `json.dumps(..., ensure_ascii=False)`. Is there a string for which the JSON
    literal is not a valid Python string literal, or not the same value when Python parses it?
14. **The report's four categories do not mislead.** `carried_over` counts every id the module
    holds, including ids the derivation no longer proposes, while the printed line says "carried
    over from the module verbatim ... Nothing a person wrote is in the block from this run". Is
    that sentence true, and is it the sentence a reader needs?
15. **The new ask is a real decision and nothing was admitted by the run.** The author reports
    that today's run accepts 8 ids, that the eighth,
    `e88cf882-7a31-42ee-b672-e7460dc20846` (`Save-A-Lot`), is new and corroborated by a 5,621 m2
    host building, and that a second `Save A Lot` was refuted by the footprint screen. Confirm
    from `docs/experiments/audit/grocery-name-recovery.csv` and the code that no table in
    `locfinder/` gained a member in this commit.
16. **The corrected claims are now true.** Two were rewritten: that a judgement in
    `NAME_CONFIRMED_SUPERMARKETS` or `OSM_CONFIRMED_SUPERMARKETS` "is erased the next time
    `recover_brandless_by_name.py` or `prefill_from_osm.py` runs", and that the script "accepts
    eight ids; the table holds seven". Check both replacements, including the claim that
    `prefill_from_osm.py` prints no pasteable table at all.
17. **The dated figures are right.** 34 of 272 on 2026-11-18, 29 candidates and 8 accepted on
    2026-12-07, 7 entries in `NAME_CONFIRMED_SUPERMARKETS`. The author explicitly did NOT
    attribute the difference between 34 and 29 row by row. Is leaving that unattributed hiding
    anything a reader would want -- a record that stopped being examined at all?

## Part D -- the claims around the work

18. **The suite figure.** 2,244 passed / 0 failed / 0 errors / 24 skipped, of 2,268 collected.
    Recount with `suite_counts.py`, and say what the 24 skips are and whether anything in this
    work added one.
19. **Ledger instance 76 and the note do not overclaim.**
    `docs/engineering-notes/project-phase1-s3-two-reads-and-a-lost-judgement.md` and
    `feedback-verify-the-shape-of-the-risk.md`. The rule offered is "between two steps, only what
    is passed survives". Is that the rule these two defects actually support, or a wider one the
    author would like them to support?
20. **Anything in either commit message that the repository does not support.** Both are long and
    both make numeric claims. The author has twice shipped a wrong figure in a commit message, so
    treat these as suspect rather than as background.
