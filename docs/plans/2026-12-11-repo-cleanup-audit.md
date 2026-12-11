---
title: Repository cleanup audit
date: 2026-12-11
status: awaiting owner approval -- nothing in this report has been carried out. Repaired once after review (see the end).
---

# Repository cleanup audit, 2026-12-11

**What this is.** A read-only audit of the whole repository at `v2-rethink` @ `021fd89`, asked for
by the owner on 2026-12-11: clean up, simplify code and structure, make the documentation
consistent, and give the major projects a clean logical structure. **No file was changed to
produce it.** It lists proposed changes, grouped into units of work. The owner approves or strikes
items by ID; I then carry out each approved unit, commit it, and send it to the review session
under [[reference-review-session-protocol]].

**Decisions the owner already took (2026-12-11), which shape every proposal below:**

* V1 moves into a `v1/` folder, so the top level reads as V2.
* Evidence is **archived, not deleted.** Anything a note, record, test or document cites stays
  reachable; superseded material moves into clearly named archive folders.
* Audit first, then approved units, each reviewed once.
* In scope beyond the branch: the loose top-level folders, the two side branches, and a plan for
  merging into `master`.

**Standing instructions this plan works inside.**

* **"Deployment: do not."** Resume note, 2026-11-17: *"forget about deployment - nobody is using
  our app, and we will completely redevelop it in the future anyway."* No unit here deploys,
  prepares a deploy, or treats a V1 defect as a release blocker.
* **The V1 backend is paused by the owner's choice.** 2026-12-11: *"The railway subscription has
  been put on hiatus for the time being."* So the health address returning
  `404 {"message":"Application not found"}` is expected, not an outage. The Vercel page still loads
  and its searches fail; ask 32 is about that page.

**How it was done.** Five read-only reviewers, one per area: the V1 app and root files; the V2
library `v2/locfinder/`; V2 scripts, spikes and tests; the documents; git hygiene and branches.
I re-checked their main claims before writing them here. The plan was then reviewed by Codex and
Antigravity through the review session; its findings, R1 to R15, are in
`docs/reviews/2026-12-11-repo-cleanup-audit-review-findings.md`, and every item they changed says
so with its R number. Items marked **unchecked** rest on a reviewer's run, not mine.

---

## 1. Owner asks

Numbered on from the resume note, whose next ask is 32. Asks 29, 30 and 31 are still open from
2026-12-07. Ask 31 is restated below, because its text overstates what it saves (R12).

**31, restated.** Three `osmfinder` parquet files under `v2/files/` (14 MB) are tracked, although
`.gitignore` lists `files/`, and nothing in the repository names them. Untracking them with
`git rm --cached` removes them from every future checkout; **it does not shrink a clone**, because
they stay in history and a clone downloads history. If left, they stay in every checkout and the
ignore rule stays untrue. **Recommendation:** untrack them, and in the same commit give the three
scripts that would silently re-use them as a cache an explicit cache folder (G-4).

**32. Leave the V1 Vercel page as it is while the backend is paused?** The page still loads, but
every search fails, because the backend it calls is on hiatus. Changing the page, even to add an
"offline" line, is a deploy, which the standing instruction rules out. If left, a visitor who finds
the old address gets a page that cannot search. **Recommendation:** leave it, since nobody uses
the app; revisit only if you revive V1 (section 4).

**33. What does Vercel build from, and does it build on every push to `master`?** Nothing in the
repository records the branch or folder, and the two documents that try contradict each other.
This matters only for the merge in U11: if Vercel rebuilds `master` automatically, merging after
V1 has moved into `v1/` starts a build that fails (Vercel keeps the last good page, but it is
still a deploy). Railway's settings matter only on revival, and may not be readable while the
plan is paused. **Recommendation:** read the Vercel project's "Production Branch" and "Root
Directory" and send them to me before U11; nothing else waits on this.

**34. Merge the `skills` branch into `v2-rethink` first, then delete it?** The local `skills`
branch has 12 commits that `v2-rethink` lacks: 5 are already on GitHub's `master`, **7 exist only
on this machine, never pushed.** They add four engineering notes and the route-stops skill's
updated example, and change `CLAUDE.md`, the notes index and `reference-codex-runtime-quirks.md`.
If left, those 7 commits have one copy, and every documentation unit below would be merged into
twice. **Recommendation:** yes, and do it **before any other unit** (R11), in this order (R4):
push `skills`; merge into `v2-rethink` and resolve the three document conflicts; push
`v2-rethink`; check every `skills` commit is reachable from `origin/v2-rethink`; list everything in
the second working folder `../distancefinder-skills`, including ignored files, and keep anything
not in git; only then remove that folder and delete the branch, locally and on GitHub.

**35. Where should the trip work live?** The Gainesville-to-Chapel Hill trip is in three places.
`docs/trips/carolina-pitstop/` on this branch holds the published two-tab page and its data. The
`oneoff/gnv-chapelhill-trip` branch holds an **earlier, hand-written planner** (`planner.html`),
its research, 16 images, and six component scripts that build its map, roads, daylight and image
data (8 commits of its own; its other 5 are duplicates already here). **None of them builds the
published page's background tab**, so `docs/trips/carolina-pitstop/README.md:7` ("Its own
generator was never committed") is correct and stays (R1). An ignored local folder holds the
scripts' build cache (61 MB, rebuildable) and two inputs no script writes: `image_overrides.json`
(hand-entered) and `states_raw.json` (read by `build_map.py:123`, written by nothing). A third,
unrelated trip page is the route-stops skill's own example under
`skills/planning-route-stops/examples/` and stays with its skill (R15). If left, the earlier
planner and its two inputs live only on a side branch and one machine. **Recommendation:** one
top-level `oneoff/carolina-pitstop/` for personal, non-product work: the `docs/trips` content,
the branch's folder as `earlier-planner/`, and the two inputs, in that order (R4): add a narrow
ignore rule for the build cache first; commit and push; check the branch's 8 commits' files are
reachable; then delete the branch and the cache.

**36. Run the data-free tests automatically on GitHub?** Nothing runs the 2,299 V2 tests
automatically; every run is by hand on this machine, and many tests need 3 GB of local data. If
left, a broken commit is caught only when someone remembers to run the suite, which is how a fresh
clone ran zero tests for eleven days. **Recommendation:** yes: one job that runs the tests that need
no local data, plus the card self-test, and reports the skip count. Both reviewers put it in the
first tranche.

**37. One store question that fell out of the ask list.** The resume note says (line 121) that
whether record `a2a12800` should also leave the switchable `grocery` layer "is undecided and is in
the owner asks". It is not in the ask list. The record was refused as a supermarket on 2026-11-30
(ask 22) but still answers 236 cells in the `grocery` layer. If left, the question is lost.
**Recommendation:** I record it as an open ask in the resume note with the detail from
`project-phase1-s3-ask22-a-duplicate-is-not-a-new-store.md`; no data change in this cleanup. I have
not studied the record itself.

Not asked, because it is a product decision rather than cleanup: the grocery name matcher misses
"Trader Joes" without an apostrophe (P-12). No published number is wrong today.

---

## 2. Proposed work

Each unit is one commit or a short series, sent to the review session once finished. Effort is
S (under an hour), M (an afternoon), L (more). **Approve or strike by ID** -- for example
"approve U0, U1, U4; strike P-9; defer U5".

**Rules that apply to every unit.**

1. **No published number moves** unless the item says so and the owner approved it. A unit that
   changes code feeding the published layers proves the layers byte-identical before and after.
2. **Committed evidence is never rewritten.** That means everything in `docs/reviews/`, the
   experiment records in `docs/experiments/`, and the research and review-pass records in
   `docs/research/`. Their stale paths and links are left as they are; corrections go in a live
   index beside them.
3. **Preserve before removing** (R4). Commit and push what is kept; check it is reachable from the
   kept branch; add a narrow ignore rule before removing a broad one; list a folder's ignored
   files before deleting it; delete last.
4. **Every gate must be able to fail.** Each gate names an input that would make it fail, or the
   item is not ready.
5. **The three commits nobody has reviewed** (`bc1a739`, `8e36260`, `dc714e3`) are reviewed by the
   review of whichever unit touches them (R13): `dc714e3` by U1; `bc1a739` by U4 (S-4) and U5;
   `8e36260` by U5.

### U0. Merge `skills` (S, waits on ask 34)

| ID | What |
|---|---|
| G-5 | Ask 34, in the order given there. First, because the documentation units edit the same files (R11). |

### U1. Correct the wrong facts in live documents, and split the resume note (M, documents only)

D-1 and D-11 are one unit, so no line is corrected and then moved (R11).

| ID | What is wrong | Fix |
|---|---|---|
| D-1 | The resume note (`project-phase1-s3-progress.md`) contradicts itself in its live block: next ask "24" (:90) and "32" (:364); `EXCLUDED_PLACE_IDS` "27" and "30" in one paragraph (:108, :112); "TWO ASKS ARE OPEN" above a list of three (:366); risk ledger (the running list of checks that could not fail the way the change could) "76 instances" (:358) while 77 exist; queue item 5 "Not started" (:2453) while item 8 says "MEASURED"; "seen by no household" (:33) while :198 records the reading test; header dated 2026-11-18. Ask 31's text says untracking "takes 14 MB out of every future clone", which is not so (R12). | Correct each in place, dated. Record ask 37. |
| D-11 | The note is 2,468 lines, most of it superseded. | Split as in appendix A: one live note, one verbatim archive. |
| D-2 | `docs/s3-decision-report.md:175` says the geocoding audit "is unstarted", and :197 that no household has seen the card. | Dated correction, in the style the report already uses. |
| D-3 | The review protocol is linked from nowhere, and two documents still say "run Codex after every major plan and every result set" (resume note :1495, `feedback-codex-adversarial-review.md`), which the protocol replaces. | Point both at the protocol; "superseded 2026-12-11" banner on the feedback note. |
| D-4 | Three notes exist only in this machine's memory store, and one is cited from git (`feedback-fix-the-claim-not-the-defect`, from `...the-measurement-was-of-the-wrong-layer.md:204`). | Copy `feedback-fix-the-claim-not-the-defect`, `feedback-a-radius-is-not-an-address` and `feedback-reply-style` into `docs/engineering-notes/`. |
| D-5 | The engineering-notes index lists 39 of 69 notes (73 after U0), and four descriptions are wrong (e.g. "eight times now" for a ledger at 77; "never push" where the note says "push freely"; two notes both called the place to resume). | Add the missing notes; fix the four lines. |
| D-6 | `v2/README.md` says "Phase 0" and `uv run pytest`; the resume note says never use `uv run` for the suite. | Current phase, the right test command, a link to the resume note. |
| D-7 | Test counts disagree: the resume note says 2,268 collected, a record from the same day 2,289, and collection today gives 2,299. | One figure, in the resume note, with its date and command. |

### U2. Make link and index rules checkable (S-M, adds tests)

| ID | What | Why |
|---|---|---|
| D-8 | A link-checker test over **live** documents: every relative link and every `[[note]]` must resolve. The rule goes in the notes README: `[[name]]` is a note in `docs/engineering-notes/`; anything else is a relative path. Exempt: the committed evidence of rule 2, and `[[...]]` inside code spans (22 such tokens, e.g. `[[:space:]]`). Rewrite the failing links in live documents only (R3). | 32 of 339 `[[...]]` links fail the rule today, 9 of them inside committed reviews, which stay as they are. A rule alone has already failed to hold. |
| D-9 | An index test: every note appears in the engineering-notes index. | The index drifted 30 notes behind. |
| D-10 | Frontmatter normalised to `name`, `description`, `type`, `date`, dropping memory-store fields. *Both reviewers: defer.* | Only worth it if D-9 generates the index from it. |

### U3. Archive superseded documentation (M, documents only, nothing deleted)

| ID | What |
|---|---|
| D-12 | The 2,374-line ledger `feedback-verify-the-shape-of-the-risk.md`: the rule plus a one-line index of all 77 instances stays; the bodies move to the archive. Its description still describes instance 1. *Both reviewers: defer.* |
| D-13 | `reference-codex-runtime-quirks.md`: working commands first, dated incidents below. `project-phase1-s3-design.md`: a "not the resume point" banner. `project-v2-rethink-decisions.md`: a pointer to the fuller decision log in `docs/plans/`. |
| D-14 | `docs/experiments/README.md` is titled "Phase 0" and names 13 of 58 records. Add the S3 records, and for six records that name their output but not their generator, say here which script made each (S-11 below). |
| D-15 | `docs/research/`: 181 of 190 files are review-pass records. **Left in place** (moving breaks 92 citations). Fix the README's status line and add the missing index rows. |
| D-16 | Reply and Codex rules are each written in three or four places. One copy each, pointers elsewhere. |

### U4. Small V2 code fixes that move no number (S each)

| ID | Where | What |
|---|---|---|
| P-1 | `traveltime/attach.py:126` | Delete `nearest_edge_within`: nothing calls it, and its docstring names a script that does not use it. |
| P-2 | `measure/invariants.py:514`, `wire.py:296` | Delete unused `SCALING`; use or delete unused `DEST_MAX`. |
| P-3 | `measure/invariants.py:99` | `DISCRETE_FIELDS` decides nothing. Make it a guard: a test that the answer fields are exactly the four declared groups. Fails if a new field joins no group. |
| P-4 | `measure/admissible.py:534` | The comment "e3 imports nothing from here" is false (`e3.py:50` imports from it). Break the cycle with a small shared module; drop the comment. |
| P-5 | `metros.py:48` | A guard written as `assert`, which Python drops under `-O`. Make it a `raise`, with a test that a non-containing box raises. |
| P-6 | `listings/links.py:14` | A second copy of `metros.BBox`. Import the one. |
| P-8 | `profile.py`, spikes | Private names (`_NODE_EPS` etc.) read from other modules feed the profile digest (the fingerprint recorded with each build); make them public. *Both reviewers: cosmetic, strike.* |
| P-9 | `places/footprint.py:163` | Rename `licenses_supermarket` to `corroborates_supermarket`. *Both reviewers: cosmetic, strike.* |
| S-1 | `tests/test_every_python_file_parses.py:35`, `tests/test_arrays_are_read_once.py:44` | Both guards skip `spikes/`, which holds two live build steps and the shared config. Add it. |
| S-2 | `pyproject.toml`, `uv.lock` | Remove `pydantic` (never imported); declare `networkx` and `pandas` (imported by the library, arriving only through other packages); regenerate `uv.lock` in the same commit (R15). Description still says "Phase 0 experiments". |
| S-3 | `pyproject.toml`, 18 test files | 18 test files patch `sys.path` by hand, in three styles; one imports the same script under two names, giving two module copies. Set `pythonpath` once in the pytest config; one import style. |
| S-4 | `tests/test_browser_conformance.py:52,88,246` | Node runs allow 300 s, but the suite timeout is 120 s, so the longer limit never applies. Give those tests their own timeout. Touches `bc1a739`'s file. |
| S-6 | `v2/` | Delete three leftover review folders: `.uv-review27-cache/`, `.uv-review28-cache/`, `.pytest-review27-tmp/` (R9). A committed report calls the last one "inaccessible", so this may need its permissions reset first. |

Withdrawn after review: **P-7** (`build_layer` is quoted in `docs/plans/2026-11-03-phase0-experiments.md:1161`, so deleting it breaks a committed plan's code, R9); **S-5** (ports 8002 and 8003 are two different Valhalla containers, `VALHALLA` and `VALHALLA_NC`, not a disagreement, R10).

### U5. Give V2 a layout that says what each file is (L, moves files)

> **Both reviewers recommend striking or deferring all of U5.** It costs the most review time,
> carries the most risk of breakage, and changes nothing a household sees. The owner decides.

Today the shipped browser page lives in `v2/spikes/g3-render/`, two publish steps live in
`v2/spikes/`, the shared paths and graph-cache guard live in `v2/spikes/_common.py` (imported by
61 scripts), and two spikes live in `v2/scripts/`. A reader cannot tell product from experiment by
folder. Proposed:

```
v2/locfinder/        the library (gains paths.py and graph_cache.py from _common)
v2/pipeline/         build -> publish steps, including the two layer builds now in spikes/
v2/web/card/         the shipped page (now spikes/g3-render) and its self-tests
v2/tools/            re-runnable guards, controls, mutation scripts, the audit workflow
v2/experiments/      one-off measurement scripts that produced committed records
v2/archive/spikes/   finished spikes, prototypes, and the withdrawn/superseded files
v2/MOVED.tsv         old path -> new path, for every file moved
```

| ID | What |
|---|---|
| S-7 | First, a test over every document: each cited path to a V2 file, written `v2/scripts/...` or bare `scripts/...`/`spikes/...` (157 bare citations), must exist, or appear in `MOVED.tsv` **with a destination that exists** (R6). |
| S-10 | Then, a committed classification of all 115 tracked scripts and spikes (path, class, where cited), produced by a script so it can be re-run. The audit's classification found every file live or cited; one reviewer found 5 cited nowhere, so the table is derived again, not assumed (R6, R14). |
| S-8 | Move `_common.py`'s paths and graph-cache guard into `locfinder`; `_common.py` becomes a re-export so archived spikes still run. Retarget `mutate_graph_cache_guard.py`. |
| S-9 | Move the page to `v2/web/card/` and the publish steps to `v2/pipeline/`; then the rest by S-10's table. |
| S-11 | Six evidence records name their output, not their generator: `docs/experiments/audit/classification-errors-to-check.csv` (`measure_classification_errors.py`), `docs/experiments/s3-14/the-attribution-covers-the-map*.png` (`picture_the_covered_map.py`), `docs/experiments/s3-8-flag-format-cost.json` (`price_flag_encodings.py`), `docs/experiments/s3-8-shipped-disclosure.json` (`measure_shipped_disclosure.py`), `docs/experiments/g1-routing.md` (appended by `s1_drive_gap_mechanism.py`), `docs/experiments/g6-poi-coverage.md` (appended by `g6_school_recall.py`). The records are not edited; the generator is named in the live index (D-14) (R3). |
| S-12 | `tests/test_browser_placement.py` declares itself history. Move to `tests/history/`. |

**What must still work after each move** (R6): the full suite; the card self-test; one republish
run end to end by the runbook; every `control_*` and `mutate_*` script; the headless render, probe,
pointer and keyboard scripts; `v2/.gitignore:21`, which ignores the published bundle at its present
path and must follow it; and a check that `test_export_published.py:443-460` still reads the
page's own files rather than passing on an empty folder. Seven lines in committed evidence
scripts under `docs/` build the old paths; by rule 2 they are not edited, and S-7's table is what
keeps them followable. **unchecked**: the seven lines and the 157 count are a reviewer's.

### U6. Remove duplication in V2 code (M, some items can move numbers)

> **Both reviewers recommend striking or deferring all of U6**, for the same reasons as U5. The
> owner decides.

| ID | What | Gate (must be able to fail) |
|---|---|---|
| P-10 | Store-record reading (name, brand, category, address) is written 10+ times, in two styles that disagree on missing values (one turns a missing category into the text `"nan"`). One accessor module in `locfinder/places/`, used by the library and the live scripts. Evidence-only scripts keep their copies. | For **every reader replaced**, old and new output compared field by field over all 107,484 accepted places; any difference stops the unit and becomes an owner ask (R7). |
| P-11 | The grocery classifier catches `Exception` in three places (`places/grocery.py:446,461,471`) and returns a blank. CLAUDE.md forbids only bare `except:`, so this is a preference ("prefer explicit error handling over silent failures"), not a rule breach (R7). No accepted place reaches those branches today, so a before/after comparison cannot fail. | A test that feeds a wrongly typed field and requires an error, not a blank. |
| P-12 | Name normalisers treat apostrophes differently. **Not in this cleanup**; raised as an ask with a measurement later. | -- |
| S-14 | The mutation helpers are copied into four `mutate_*` scripts. One shared helper. | Each mutation script still catches every deliberately broken copy it plants, and still fails when one is not caught. |
| P-13 | Test-support code (about 2,760 lines) sits among production modules. Group it as `locfinder/measure/oracle/`, leaving re-exports at the old module paths, because committed counterexample scripts under `docs/research/` import `locfinder.measure.toy` and `conformance_cases` (R7). | Those committed scripts are imported before and after; any import failure fails the unit. |
| P-14 | The grid-parameter dictionary is built in three places (`frames.py:231,241`, `profile.py:63`). Build it once; the two digests keep their own hashers and JSON separators, which differ (R7). | Every grid digest recorded in a committed manifest is recomputed and must match. |
| P-15 | `expansion_to_edge_index` is 253 lines in one function. Split at its own "pass 1 / pass 2" comments. | Its 30 tests, plus a run on the published graph comparing the arrays byte for byte. |

Withdrawn after review: **S-13** (the three Web Mercator copies compute the same rows, 0 of 200,001
latitudes differ, and `measure_drawn_pixel.py:193-200` already cross-checks one against another;
merging them would remove that independent check, R7). The `wire.py` split formerly in P-14 is
dropped: seven callers and a test (`test_placement_rerun.py:492`) name `wire.opening_layer`.

### U7. Ignore rules and stray files (S)

| ID | What |
|---|---|
| G-1 | Root `.gitignore`: remove duplicate and dead rules; add `.streamlit/secrets.toml`, a secrets path the V1 proof of concept tried to ignore through a file misnamed `.gitignore.txt`; add `.~lock.*#`. The global `build/` rule stays until U10 has added a narrow rule for the trip cache (rule 3). |
| G-3 | Delete the empty, untracked `review32-i3g8fk_m/` at the root. The review session confirms it is not theirs; a committed report calls it "inaccessible", so it may need its permissions reset. |
| G-7 | A LibreOffice lock file is tracked: `docs/experiments/audit/.~lock.triangle-grocery-walk-chapelhill-with-destinations.csv#`. Untrack and delete it (R15). |

### U7b. Line endings (M, its own unit; recommended: defer)

| ID | What |
|---|---|
| G-2 | A root `.gitattributes` (`* text=auto eol=lf`). Line endings in the repository are clean today only because of this machine's git settings. But it changes the bytes on disk for most of the tree, several scripts write CRLF on purpose (`mutate_card.mjs`'s replacement text, `control_opening_rules.py:341`), and committed review evidence holds digests taken over CRLF bytes. The reviewers disagree on whether anything breaks. If approved: every `mutate_*` and `control_*` script run on an LF checkout first (R8). |

### U8. Move V1 into `v1/` (M)

Moving files on `v2-rethink` deploys nothing: production is paused and nothing here merges. Only
U11 needs ask 33.

| ID | What |
|---|---|
| V-1 | `git mv` into `v1/`: `backend/`, `frontend/`, `Dockerfile`, `railway.toml`, `.env.example`, `DEPLOYMENT.md`, `project_spec.md`, `architecture.md`, `changelog.md`, `project_status.md`, `brainstorm.md`, and the five V1-only commands in `.claude/commands/` (they load into every session today). |
| V-2 | `backend/Dockerfile` and `backend/railway.toml` duplicate the root pair, and which pair Railway uses is unknown (R9). Both move with V1, marked "which is live is settled on revival". The two scripts that call the paused premium-search endpoint move too. Nothing is deleted. |
| V-3 | The 2025 proof of concept `distanceFinder/`: move to `v1/poc/`, renaming its two misnamed files. |
| V-5 | A new root `README.md` and `CLAUDE.md` for V2. Today both describe only V1, and the only route from a new session to the V2 resume note is this machine's private memory. V1's versions go to `v1/README.md` and `v1/CLAUDE.md`, with their known errors corrected (wrong API response fields, a `PLACES_PROVIDER` setting that does not exist, `npm test` with no tests) and a status line: frozen, backend paused. |
| V-6 | `.vscode/` points at V1 paths. Repoint at V2. |
| V-7 | Update the live notes that name V1 paths (`reference-places-provider-needed.md`, `reference-tripadvisor-content-api-retired.md`). Dated records are left as they are. |
| V-8 | Recreate the V1 virtual environment after the move (Windows launchers embed the old path), and confirm the 20 backend tests still collect and the frontend still type-checks. |

Withdrawn after review: **V-4** (deleting V1 dead code). V1 is frozen, the value is small, and
`docs/research/00-existing-assets-audit.md` cites the functions (R9, R15).

### U9. Tracked files that should not be (S, waits on ask 31)

| ID | What |
|---|---|
| G-4 | Ask 31: untrack the three parquet files under `v2/files/`, and in the same commit pass an explicit cache folder to QuackOSM in `fetch_places.py:109`, `geocode_bench.py:42` and `s2_anchor_routability.py:60`, which today write to `./files/` and would re-use these files as a cache (R12). This removes them from checkouts, not from clones. |

### U10. Trip work (S, waits on ask 35)

| ID | What |
|---|---|
| G-6 | Ask 35, in the order given there, then the global `build/` rule can go (G-1). |

### U11. Merge `v2-rethink` into `master` (plan only; nothing done without the owner)

Facts: `master` has nothing `v2-rethink` lacks once U0 is done. Merging carries real V1 code
changes (the TripAdvisor client removed, premium search answering 503), but with production paused
and the standing instruction against deploying, the only question is whether the merge **starts**
a deploy.

| step | who | what |
|---|---|---|
| 1 | owner | Answer ask 33. If Vercel rebuilds `master` on every push, either pause its git integration or set its root to `v1/frontend` first, so the merge starts no failing build. |
| 2 | me | Units as approved, each reviewed. |
| 3 | me | Push `v2-rethink`; open a pull request into `master`. |
| 4 | owner | Review and merge. |

**Reviving V1 is a separate release decision, not part of this cleanup** (R5). If it is ever
taken, note that it changes behaviour twice: GitHub's `master` today still ships the removed
TripAdvisor client, and the merged branch answers premium search with 503. And the check that a
revival worked must run one real search; a health check and a page load both pass while search is
broken.

---

## 3. Order, and what is mine versus yours

**The first tranche both reviewers agree on:** U0 (merge `skills`), U1 with its repaired split,
ask 37, S-1, S-2 and S-4 from U4, the stray-file fixes in U7, and the test job of ask 36.

**Mine, once approved:** U0, then U1, U2, the rest of U4, U7; then U3; then U8. U5 and U6 only if
you keep them against the reviewers' advice. U9 and U10 wait on asks 31 and 35.

**Yours:** asks 31-37 (29 and 30 are still open too), then approve or strike the IDs above.

---

## Appendix A: how the resume note splits (D-11)

Line numbers are of `docs/engineering-notes/project-phase1-s3-progress.md` at `021fd89`. The
ranges are disjoint and cover every line from 1 to 2,468 (R2). U1 re-derives them at the time,
because U0 may move them; a test in U1 checks that the two files together hold every original
line exactly once.

**Stays in the live note:**

| lines | what |
|---|---|
| 1-45 | header (re-dated), the "three things a household is owed" table, section heading |
| 46-65 | the 2026-12-07 current state: suite, runner |
| 91-133 | live numbers and the four likely misreads |
| 156-308 | the 2026-12-07 numbered items 1-7, **kept**: they hold the headless render command, the warning against one-shot `--headless --screenshot`, and the context for open asks 28-31 (R2). Done items shrink to a line each only where nothing live is inside them. |
| 309-385 | item 8 (geocoding, measured), items 9-10, reviews, communication, open asks |
| 1081-1488 | **"Decisions the owner owes"**, kept until each entry is checked: it holds a standing owner restriction (1098-1104) and open encoding and publication questions (1458-1487) (R2). Answered entries then move, one by one, with a line saying where. |
| 1489-1559 | standing and runtime constraints |
| 1631-1650 | queue heading and the still-open repeat walk |
| 2447-2468 | open queue items 4-6 and "still blocked", with item 5 corrected |

**Moves to the archive, verbatim**, into
`docs/engineering-notes/archive/project-phase1-s3-progress-history.md`, headed with the commit it
came from:

| lines | what |
|---|---|
| 66-90 | the 2026-11-30 owner decisions (all applied) |
| 134-155 | the 2026-11-30 code changes |
| 386-515 | current state, 2026-11-24 (superseded) |
| 516-733 | current state, 2026-11-19 (superseded) |
| 734-812 | an owner judgement, since taken |
| 813-866 | verified state, 2026-11-16 |
| 867-1080 | decisions the owner took, 2026-11-17 |
| 1560-1630 | the stale ledger summary ("63 instances") |
| 1651-2446 | the finished queue items 0-3m |

Before the move, a list of every open decision, standing restriction and operating rule in the
"moves" ranges is written into the live note; if any range holds one, that range stays (R2).

---

## Revision, 2026-12-11

Repaired after the review recorded in
`docs/reviews/2026-12-11-repo-cleanup-audit-review-findings.md` (`5c3853f`). Corrected: ask 35's
claim that the trip branch holds the page's generator (R1); the resume-note split (R2); three items
that would have rewritten committed evidence (R3); the order of preservation and removal (R4); the
framing of the paused backend, asks 32 and 33, and U11 (R5); U5's proof and S-7 (R6); the U6
gates, with S-13 withdrawn (R7); G-2 moved to its own unit (R8); S-6, P-7, V-2, V-4 (R9); S-5
withdrawn (R10); the order (R11); ask 31 and G-4 (R12); the unreviewed commits named (R13); counts
(R14); and the lock file, `uv.lock` and the second trip page (R15). The reviewers' advice to strike
U5 and U6 is marked beside them and left for the owner.
