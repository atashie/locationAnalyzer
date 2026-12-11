---
title: Repository cleanup audit
date: 2026-12-11
status: awaiting owner approval -- nothing in this report has been carried out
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

**How it was done.** Five read-only reviewers, one per area: the V1 app and root files; the V2
library `v2/locfinder/`; V2 scripts, spikes and tests; the documents; git hygiene and branches.
I re-checked the main claims of each against the repository myself before writing them here.
Where a reviewer was wrong, this report says so (one case: see G-4). Where a claim was not
checked, it is marked **unchecked**.

---

## 0. Found on the way, and more urgent than any cleanup

**The live V1 backend is down.** Checked 2026-12-11:
`https://locationanalyzer-production.up.railway.app/api/v1/health` returns
`404 {"message":"Application not found"}`, which is Railway's answer when no application is
attached to the address. The Vercel frontend still loads (HTTP 200), and its bundle still calls
that dead backend, so the public V1 site currently cannot run a search. Why the service is gone
(deleted, paused, plan ended) is visible only in the Railway dashboard. See ask 32.

---

## 1. Owner asks

Numbered on from the resume note, whose next ask is 32. Asks 29, 30 and 31 are still open from
2026-12-07 and are not repeated, except that unit U9 waits on 31.

**32. Revive or retire the V1 backend?** The Railway service behind the V1 site returns
"Application not found", so the public site loads but cannot search. If it is left alone, visitors
get a broken page, and every later step that touches deploy settings is guessing at a service
that may not exist. **Recommendation:** retire it, because V1 is frozen and V2 is the product. Then
put a one-line "this version is offline" notice on the Vercel page, or take the Vercel project
down. If you would rather revive it, say so and the merge plan in section 4 keeps a working path.

**33. What do Railway and Vercel deploy from?** Nothing in the repository records which branch
and which folder each platform builds, and the two documents that try contradict each other
(`DEPLOYMENT.md:23` says Railway builds from `backend/`; the root `Dockerfile` and commit
`f5fd1f7` say the repository root). If this stays unknown, moving V1 into `v1/` and merging to
`master` could break the next deploy without warning. **Recommendation:** read the
"production branch" and "root directory" settings off both dashboards and send them to me; I will
write them into the V1 deployment notes. If ask 32 is "retire", this shrinks to confirming
nothing deploys automatically from `master`.

**34. Merge the `skills` branch into `v2-rethink`, then delete it?** The `skills` branch holds 12
commits that are on neither `master` nor `v2-rethink` (7 of them never pushed), including five
engineering notes and an updated route-stops skill example. The `skills/` folder on this branch
is a stale copy of it. If left, the two copies keep drifting and those five notes stay invisible
to anyone working on `v2-rethink`. **Recommendation:** yes. Three files changed on both sides
(`CLAUDE.md`, the engineering-notes index, `reference-codex-runtime-quirks.md`), all documents, so
the conflicts are small. The branch is checked out in a second working folder
(`../distancefinder-skills`); I would remove that folder and the branch, locally and on GitHub,
only after the merge is reviewed.

**35. Where should the trip pages live?** The Gainesville-to-Chapel Hill trip work is split three
ways: `docs/trips/carolina-pitstop/` on this branch (the published page's data), the
`oneoff/gnv-chapelhill-trip` branch (8 commits of its own, including the generator that
`docs/trips/carolina-pitstop/README.md:7` wrongly says "was never committed"), and an untracked
local `oneoff/` folder holding a 61 MB cache plus two hand-made inputs that cannot be rebuilt.
If left, the page cannot be rebuilt from this branch, and its README states the opposite.
**Recommendation:** one top-level `oneoff/` folder for personal, non-product work:
`oneoff/carolina-pitstop/` takes the `docs/trips` content plus the branch's files and the two
hand-made inputs, the README is corrected, then the branch is deleted (its other 5 commits are
duplicates already on this branch). `docs/` then holds only product documentation.

**36. Add automatic test runs on GitHub?** Nothing runs the 2,299 V2 tests automatically; every
run is by hand on this machine. Many tests need the 3 GB of local data, so a GitHub job could only
run the data-free part. If left, a broken commit is only caught when someone remembers to run the
suite -- which is how a fresh clone ran zero tests for eleven days. **Recommendation:** yes, a small
job that runs the data-free tests and the browser card self-test, and reports how many tests
skipped. It costs nothing on a public repository's free minutes. Not urgent; it can come last.

**37. One store question that fell out of the ask list.** The resume note says (line 121) that
whether record `a2a12800` should also leave the switchable `grocery` layer "is undecided and is in
the owner asks". It is not in the ask list. The record was refused as a supermarket on 2026-11-30
(ask 22) but still answers 236 cells in the `grocery` layer. If left, the question is lost, since
no list holds it. **Recommendation:** I record it as an open ask in the resume note with the
detail from `project-phase1-s3-ask22-a-duplicate-is-not-a-new-store.md`; no data change as part of
this cleanup. I have not studied the record itself.

Not asked, because a reviewer found it and it is a product decision rather than cleanup: the
grocery name matcher fails on "Trader Joes" without an apostrophe (P-12 below). No published
number is wrong today. I will raise it as an ask with a measurement when it matters, not here.

---

## 2. Proposed work, in the order I would do it

Each unit is one commit or a short series, sent to the review session once finished. Effort is
S (under an hour), M (an afternoon), L (more). **Approve or strike by ID** -- for example
"approve U1-U4, strike P-9, hold U8 for ask 33".

**Two rules that apply to every unit.** (1) No change may move a published number unless the
item says so and the owner approved it; where code that feeds the published layers changes, the
unit proves the layers are byte-identical before and after. (2) Committed experiment records
quote old paths and are evidence, so they are never rewritten; moves are recorded in a lookup
table instead (U5).

### U1. Correct the wrong facts in live documents (S, documents only)

| ID | What is wrong | Fix |
|---|---|---|
| D-1 | The resume note (`project-phase1-s3-progress.md`) contradicts itself in its own live block: next ask "24" (:90) and "32" (:364); `EXCLUDED_PLACE_IDS` "27" and "30" in one paragraph (:108, :112); "TWO ASKS ARE OPEN" above a list of three (:366); risk ledger (the running list of checks that could not fail the way the change could) "76 instances" (:358) while 77 exist; queue item 5 "Not started" (:2451) while item 8 says "MEASURED"; "seen by no household" (:33) while :198 records the reading test; header dated 2026-11-18. | Correct each in place, dated. |
| D-2 | `docs/s3-decision-report.md:175` says the geocoding audit "is unstarted", and :197 that no household has seen the card. Both are out of date. | Dated correction, in the style the report already uses. |
| D-3 | The new review protocol is linked from nowhere, and two documents still say "run Codex after every major plan and every result set" (resume note :1495, `feedback-codex-adversarial-review.md`), which the protocol replaces. | Point both at the protocol; "superseded 2026-12-11" banner on the feedback note. |
| D-4 | Three notes exist only in the machine-local memory store, and one of them is cited from git (`feedback-fix-the-claim-not-the-defect`, from `...the-measurement-was-of-the-wrong-layer.md:204`). | Copy `feedback-fix-the-claim-not-the-defect`, `feedback-a-radius-is-not-an-address` and `feedback-reply-style` into `docs/engineering-notes/`. |
| D-5 | The engineering-notes index lists 39 of 69 notes, and four of its descriptions are wrong (e.g. "eight times now" for a ledger at 77; "never push" where the note says "push freely"; two notes both called the place to resume). | Add the 30 missing notes, fix the four lines. U2 then keeps it true. |
| D-6 | `v2/README.md` says "Phase 0" and `uv run pytest`; the resume note says never use `uv run` for the suite. | Rewrite: current phase, the right test command, a link to the resume note. |
| D-7 | Test counts disagree: the resume note says 2,268 collected, a record from the same day says 2,289, and collection today gives 2,299 (later commits added tests). | State the figure once, in the resume note, with the date and command that produced it. |

### U2. Make link and index rules checkable (S-M, adds tests)

| ID | What | Why |
|---|---|---|
| D-8 | A link checker test: every relative link and every `[[note]]` link in `docs/` must resolve. Rule written into the notes README: `[[name]]` is a note in `docs/engineering-notes/`; anything else uses a relative path. Rewrite the 31 links that rely on other rules. | 32 of 339 `[[...]]` links fail the documented rule today; 1 points at nothing. A rule alone has already failed to hold. |
| D-9 | An index test: every note must appear in the engineering-notes index. | The index drifted 30 notes behind. |
| D-10 | Frontmatter: give every note `name`, `description`, `type`, `date`; drop `originSessionId`/`node_type`/`modified`, which mean nothing in git. Only if D-9 generates the index from it; otherwise skip. | Three frontmatter shapes today; 17 notes have none. |

### U3. Archive superseded documentation (M, documents only, nothing deleted)

| ID | What |
|---|---|
| D-11 | Split the 2,468-line resume note: keep ~250 lines of live state, constraints and open items; move the superseded "CURRENT STATE" blocks, the answered decisions and the finished queue, verbatim, into `docs/engineering-notes/archive/project-phase1-s3-progress-history.md`, headed with the commit they came from. Line ranges are in the appendix. |
| D-12 | Same for the 2,374-line ledger `feedback-verify-the-shape-of-the-risk.md`: the rule plus a one-line index of all 77 instances stays; the bodies move to the archive. Its description still describes instance 1. |
| D-13 | `reference-codex-runtime-quirks.md`: working commands first, dated incidents below. `project-phase1-s3-design.md`: a "not the resume point" banner. `project-v2-rethink-decisions.md`: a pointer to the fuller decision log in `docs/plans/`, since its "next step" line is a month stale. |
| D-14 | `docs/experiments/README.md` is still titled "Phase 0" and names 13 of 58 records. Add the S3 records. |
| D-15 | `docs/research/`: 181 of its 190 files are review-pass records, not research. **Leave them in place** (moving them breaks 92 citations); fix the README's status line and add the missing index rows (passes 14-59). Banner on 00-06 and 08 pointing at the decisions they fed. |
| D-16 | Reply and Codex rules are each written in three or four places. Keep one copy each, with pointers elsewhere. |

### U4. Small V2 code fixes that move no number (S each)

| ID | Where | What |
|---|---|---|
| P-1 | `traveltime/attach.py:126` | Delete `nearest_edge_within`: nothing calls it, and its docstring names a script that does not use it. |
| P-2 | `measure/invariants.py:514`, `wire.py:296` | Delete unused `SCALING`; use or delete unused `DEST_MAX`. |
| P-3 | `measure/invariants.py:99` | `DISCRETE_FIELDS` decides nothing. Make it a guard: a test that the answer fields are exactly the four declared groups. |
| P-4 | `measure/admissible.py:534` | The comment "e3 imports nothing from here" is false (`e3.py:50` imports from it). Break the cycle with a small shared module; drop the comment. |
| P-5 | `metros.py:48` | A guard written as `assert`, which Python drops under `-O`. Make it a `raise`. |
| P-6 | `listings/links.py:14` | A second copy of `metros.BBox`. Import the one. |
| P-7 | `traveltime/layer.py:59` | `build_layer` is a one-line wrapper used by one test. Remove; the test calls the two real functions. |
| P-8 | `profile.py`, spikes | Private names (`_NODE_EPS` etc.) read from other modules feed the profile digest (the fingerprint recorded with each build); make them public. The digest keys are literal strings, so no digest changes. |
| P-9 | `places/footprint.py:163` | `licenses_supermarket` means "the building supports promotion", in a package where "licence" means a data licence. Rename `corroborates_supermarket`. |
| S-1 | `tests/test_every_python_file_parses.py:35`, `tests/test_arrays_are_read_once.py:44` | Both guards skip `spikes/`, which holds two live build steps and the shared config. Add it. |
| S-2 | `pyproject.toml` | `pydantic` is declared and never imported: remove. `networkx` and `pandas` are imported by the library but only arrive through other packages: declare them. Description still says "Phase 0 experiments". |
| S-3 | `pyproject.toml`, 18 test files | 18 test files patch `sys.path` by hand, in three styles; one test file imports the same script twice under two names, giving two module copies. Set `pythonpath` once in the pytest config and use one import style. |
| S-4 | `tests/test_browser_conformance.py:52,88,246` | Node runs allow 300 s, but the suite-wide timeout is 120 s, so the longer limit never applies. Give those tests their own timeout. |
| S-5 | `spikes/_common.py:213` | The default Valhalla port is 8002; the setup notes say the server runs on 8003. Check which the running container uses and make them agree. |
| S-6 | `v2/.uv-review27-cache/`, `.uv-review28-cache/` | Leftover review caches that ignore themselves. Delete. |

### U5. Give V2 a layout that says what each file is (M-L, moves files)

Today the shipped browser page lives in `v2/spikes/g3-render/`, two steps of the publish pipeline
live in `v2/spikes/`, the shared paths and graph-cache guard live in `v2/spikes/_common.py`
(imported by 60 scripts), and two spikes live in `v2/scripts/`. A reader cannot tell product from
experiment by folder.

Proposed:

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
| S-7 | First, a test that fails when a `v2/...` path cited in any document neither exists nor appears in `MOVED.tsv`. Committed records keep their old paths; this test is what keeps them followable. |
| S-8 | Move `_common.py`'s paths and graph-cache guard into `locfinder`; leave `_common.py` as a thin re-export so archived spikes still run. Retarget `mutate_graph_cache_guard.py`. |
| S-9 | Move the page to `v2/web/card/` and the pipeline steps to `v2/pipeline/` (91 code lines name `g3-render`; the republish runbook must be updated and re-run end to end). |
| S-10 | Then move the rest by the classification table: `tools/`, `experiments/`, `archive/`. The reviewer found **no orphans**: all 113 scripts and spikes are live or cited evidence. |
| S-11 | Six evidence records name their output but not the script that made them. Add the generator line to each. |
| S-12 | `tests/test_browser_placement.py` declares itself history. Move to `tests/history/`. |

**Proof the move changed nothing:** after each move the full suite, the card self-test, and one
republish dry run must give the same results and the same layer digests (the fingerprints recorded for each published file) as before.

### U6. Remove duplication in V2 code (M, some items can move numbers -- gated)

| ID | What | Gate |
|---|---|---|
| P-10 | Store-record reading (name, brand, category, address) is written 10+ times across the library and scripts, in two styles that disagree on missing values (one turns a missing category into the text `"nan"`). One accessor module in `locfinder/places/`, used by the library and the live scripts. Evidence-only scripts keep their copies, since changing them changes what reproduced a record. | `classify_grocery` must give identical results on every accepted place before and after. If any record changes, stop and bring it to the owner as an ask. |
| P-11 | The grocery classifier catches `Exception` in three places (`places/grocery.py:446,461,471`), against the project's own rule. Narrow to the real error types. | Count first how many records reach those branches today; same gate as P-10. |
| P-12 | Three name normalisers treat apostrophes differently ("Trader Joes" misses the chain). **Not merged in this cleanup**; raised as an ask with a measurement later. | -- |
| S-13 | Three copies of the Web Mercator conversion in live scripts give **different answers** (one unclipped, one clipped at +-85.05 deg, one scaled to 0-1). One documented function in the library. | Drawn-pixel measurement unchanged. |
| S-14 | The mutation harness (`digest`, `read`, `localise`, `run_tests`) is copied into four `mutate_*` scripts. One shared helper. | Each mutation script still catches every deliberately broken copy it plants. |
| P-13 | Test-support code (about 2,760 lines: `toy`, `conformance`, `conformance_cases`, `invariants`, `mutants`) sits among production modules. Group it as `locfinder/measure/oracle/` -- not `tests/`, because four scripts import it. | Suite unchanged. |
| P-14 | `wire.py` is the wire format (the binary layout the page reads) plus a Python mirror of the page's behaviour (lines 502-629). Split the mirror into its own module. Build the grid-parameter dictionary in one place, not three (`frames.py:231,241`, `profile.py:63`). | Recorded digests unchanged. |
| P-15 | `expansion_to_edge_index` is 217 lines in one function. Split at its own "pass 1 / pass 2" comments. | Its 30 tests unchanged. |

### U7. Ignore rules and attributes (S)

| ID | What |
|---|---|
| G-1 | Root `.gitignore`: remove duplicate and dead rules; replace the global `build/` and `lib/` rules, which have silently ignored folders nobody chose to ignore; add `.streamlit/secrets.toml`, a secrets path the V1 proof of concept tried to ignore through a file misnamed `.gitignore.txt`. |
| G-2 | Add a root `.gitattributes` (`* text=auto eol=lf`, binary for parquet, images, `.bin`). Line endings are clean today only because of this machine's git settings. |
| G-3 | Delete the empty `review32-i3g8fk_m/` folder at the root, after confirming the review session does not use it. |

### U8. Move V1 into `v1/` (M, waits on asks 32 and 33)

| ID | What |
|---|---|
| V-1 | `git mv` into `v1/`: `backend/`, `frontend/`, `Dockerfile`, `railway.toml`, `.env.example`, `DEPLOYMENT.md`, `project_spec.md`, `architecture.md`, `changelog.md`, `project_status.md`, `brainstorm.md`, and the five V1-only commands in `.claude/commands/` (they load into every session today). Fix `DEPLOYMENT.md` to the new paths and to what ask 33 reports. |
| V-2 | Delete the dead duplicates `backend/Dockerfile` and `backend/railway.toml` (the backend copy predates the `$PORT` fix), and the two scripts that call the retired premium-search endpoint. |
| V-3 | The 2025 proof of concept `distanceFinder/`: referenced only by the changelog and a research note that rates it "Drop". Move to `v1/poc/` with its two misnamed files renamed. |
| V-4 | V1 dead code, kept small since V1 is frozen: an unused duplicate POI query, an unused cache-clear function, two unused frontend hooks. |
| V-5 | Write a new root `README.md` and `CLAUDE.md` for V2. Today both describe only V1, and the only route from a new session to the V2 resume note is this machine's private memory. V1's versions go to `v1/README.md` and `v1/CLAUDE.md`, with their known errors corrected (wrong API response fields, a `PLACES_PROVIDER` setting that does not exist, `npm test` with no tests) and a status line: frozen, backend offline. |
| V-6 | `.vscode/` points at V1 paths. Repoint at V2. |
| V-7 | Update the live notes that name V1 paths (`reference-places-provider-needed.md`, `reference-tripadvisor-content-api-retired.md`). Dated records are left as they are. |
| V-8 | Recreate the V1 virtual environment after the move (Windows launchers embed the old path), and confirm the 20 backend tests still collect and the frontend still type-checks. |

Moving files on `v2-rethink` cannot affect production on its own: production builds from
`master` (to be confirmed by ask 33), and nothing here merges.

### U9. Tracked files that should not be (S, waits on ask 31)

| ID | What |
|---|---|
| G-4 | Ask 31: untrack the three `osmfinder` parquet files under `v2/files/` (14 MB). Confirmed again: nothing names them. One reviewer adds that they look like QuackOSM cache files, which a few spikes would silently re-use if run from `v2/` (**unchecked**); if so, those spikes should be given an explicit cache folder. |

### U10. Branches (S, waits on asks 34 and 35)

| ID | What |
|---|---|
| G-5 | Merge `skills` into `v2-rethink`, resolve the three document conflicts, then remove the second working folder and the branch (ask 34). |
| G-6 | Bring the trip work together under `oneoff/` and delete the trip branch (ask 35). |

### U11. Merge `v2-rethink` into `master` (plan only; nothing done without the owner)

Facts: `master` has nothing that `v2-rethink` lacks, but GitHub's `master` is 5 commits ahead of
the local one (the 5 pushed `skills` commits), so after G-5 `v2-rethink` contains everything on
GitHub's `master`. Merging carries real V1 changes, not just new folders: the TripAdvisor client
removed, premium search returning 503. (The V1 reviewer said local `master` was ahead of GitHub's;
it is behind. Corrected here.)

| step | who | what |
|---|---|---|
| 1 | owner | Answer asks 32 and 33. |
| 2 | me | Record the deploy settings in `v1/DEPLOYMENT.md`. |
| 3 | owner (or me, if approved) | If V1 is to be revived: create a frozen `v1-production` branch at GitHub's current `master` and point Railway and Vercel at it, so the merge cannot move production. If retired: skip. |
| 4 | me | Units U1-U10 as approved, each reviewed. |
| 5 | me | Push `v2-rethink`; open a pull request into `master`. |
| 6 | owner | Review and merge. |
| 7 | owner, if revived | Point the platforms at `v1/` (Railway root `v1`, Vercel root `v1/frontend`) and back at `master`; redeploy. Remove the unused `TRIPADVISOR_API_KEY` from Railway. |
| 8 | me | Check the health endpoint and page; record the date and settings in the deployment notes. |

---

## 3. Recommended order and what is mine versus yours

**Mine, once approved:** U1, U2, U4, U7 can start at once and touch no published number. Then U3,
then U5, then U6 (gated). U8-U10 wait on your answers.

**Yours:** asks 32-37, plus the still-open 29-31. Then approve or strike the IDs above.

Repairs found by the review session on each unit get one follow-up check, not a new full pass.

---

## Appendix: how the resume note splits (D-11)

Line numbers are of `docs/engineering-notes/project-phase1-s3-progress.md` at `021fd89`. U1 edits
the note first, so the ranges will be re-derived at the time; these show the shape.

**Stays (target about 250 lines):** header :1-16, re-dated; the "three things a household is owed"
table :17-40, refreshed; from the 2026-12-07 block, suite and runner :46-64, live numbers and
likely misreads :92-132, item 8 :309-324, carried items :345-351, reviews, communication and open
asks :353-382; standing constraints :1489-1527; runtime constraints :1528-1559; the still-open
queue items :1637-1650 (the repeat walk), :2447-2449 (phone latency), :2456-2462 (step 4),
:2464-2468 (blocked); one-line pointers for finished items.

**Moves to the archive, verbatim:** the 2026-11-30 decisions :66-90 and code changes :134-155;
finished items :159-308 and :325-344; the 2026-11-24 state :386-515; the 2026-11-19 state
:516-733; the owner judgement :734-812; the 2026-11-16 verified state :813-866; decisions taken
2026-11-17 :867-1080; decisions owed, all since answered, :1081-1488; the stale ledger summary
:1560-1630; the finished queue :1631-2446 and the superseded item 5 :2451-2455.

Only one document cites the note by line number (`docs/reviews/2026-11-19-...-antigravity-raw.md`),
and those numbers already refer to an older commit; it is left alone.
