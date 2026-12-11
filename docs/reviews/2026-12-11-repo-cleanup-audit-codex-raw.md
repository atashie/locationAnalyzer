I would not approve this plan as a package. Its document corrections and fresh-clone safeguards address real problems, but several proposals would weaken reproducibility or exceed cleanup: the trip branch does not contain the full generator claimed, the archive ranges overlap and contain continuing decisions, and the move/refactor gates can pass after losing coverage. The V1 revival path also needs a separate release decision. Most branch facts and the 2,299-test collection count check out. Approve a smaller first tranche, preserve evidence and unique inputs, and require an explicit file inventory before approving the large moves.

## 1. Findings, most severe first

“Executed” below means I ran the stated read-only search, comparison, count, or collector. “Read” means the behavioral conclusion comes from source inspection; I did not execute that behavior.

### F1 — P1 — U11, U8, asks 32–33: the revival path is not a demonstrated working deployment path

**Evidence — read:** U11 steps 3–8 freeze production temporarily, perform the cleanup, then return both platforms to the substantially changed `master`. U8’s verification is backend test collection and frontend type-checking. U11’s final verification is the health endpoint and page.

That permits a successful health response and a loading frontend while an actual search is broken. The merge also carries the acknowledged premium-search behavior change to 503. Temporarily pinning production protects the cleanup period; it does not establish that returning production to the merged branch is safe.

The plan also omits the existing owner instruction at `project-phase1-s3-progress.md:1517–1520`: do not prepare deployment; nobody is using the app, and V1 defects are not release blockers.

**What it should say instead:** Keep the frozen production branch until a separately approved revival/release change establishes the exact platform configuration, production revision, backend/frontend pairing, intended premium-search behavior, successful production builds, and a real geocoding/analysis search. Treat U11 step 7 as a separate release decision, not an automatic cleanup step. If retirement is chosen, identify the concrete public-site action separately.

### F2 — P1 — Ask 35, G-6: the claimed trip generator is not present

**Evidence — executed inventory; read implementation:**

```text
git ls-tree -r --name-only oneoff/gnv-chapelhill-trip -- oneoff
```

The branch contains `planner.html` and six scripts: `build_map.py`, `build_roads.py`, `daylight.py`, `fetch_images.py`, `inject_map.py`, and `route_scan.py`. It contains no full page generator.

`inject_map.py:10–17` reads an existing `planner.html`, substitutes `__MAPDATA__`, and exits if that token is absent. It reproduces map injection, not the page’s complete content. The branch’s `planner.html` and this branch’s `page_base.html` also have different Git blob IDs:

```text
259ccf4257dd79eca99f815339abfcc9286dbb73
cab94ab4d1e6b810792f0e717626a3d439feb43f
```

The README’s statement is about the generator for a particular published background-tab version. Finding an older page and component-building scripts does not refute it.

**What it should say instead:** The branch preserves an earlier planner, research, images, and component generators. Whether it reproduces the published background tab remains unestablished. Preserve `page_base.html`, both page versions, and the unique inputs; correct the README only to what a documented rebuild demonstrates.

### F3 — P1 — D-11/U3: the archive specification overlaps and labels continuing decisions as answered history

**Evidence — executed range arithmetic; read the affected passages:**

- `1637–1650` is explicitly retained **and** included in the archived `1631–2446`.
- Seventeen lines are unassigned: `41–45`, `65`, `91`, `133`, `156–158`, `352`, `383–385`, `2450`, and `2463`.
- The explicit retained ranges total 253 lines before replacement headings and pointers.

More seriously, the archive’s “decisions owed, all since answered” description is false. Within `1081–1488`:

- `1095` still says “the owner’s decision.”
- `1098–1104` holds a continuing owner restriction against adding an outward-facing preliminary-data disclosure.
- `1458–1487` includes continuing encoding, audit, publication, and shared-node questions.
- `1476–1484` explains several unresolved publication requirements; the short retained carried-items line does not preserve that detail.

Some material should be archived, but “answered” and “no longer live” are different judgments.

**What it should say instead:** Supply disjoint, exhaustive ranges and an explicit inventory of every continuing decision, restriction, and unresolved question. Retain each live item with a useful pointer to its archived reasoning. Preserve the detailed repeat-walk instruction once. Reconcile the supposedly live step-4 queue against completed work before retaining it.

### F4 — P1 — D-8, S-11: the plan directly authorizes rewriting committed evidence

**Evidence — read:**

- The global rule says committed experiment records are never rewritten.
- S-11 says to add generator lines to six evidence records.
- D-8 says to rewrite the links that fail the proposed rule.

**Executed search** found affected links inside committed review findings and a review prompt, including:

```text
docs/reviews/2026-11-19-establishment-pushthrough-review-findings.md:166–169
docs/reviews/2026-11-19-establishment-pushthrough-review-prompt.md:13
```

The review protocol also requires raw replies to remain verbatim.

**What it should say instead:** Correct live documentation directly. Put retrospective generator attribution and historical-link corrections in a separate provenance/corrections index. Define how immutable records are resolved without modifying their original text. Name the six S-11 records and the evidence supporting each attribution before approval.

### F5 — P2 — U5/S-8–S-10: the proposed proof misses path-dependent consumers and can lose test coverage

**Evidence — executed searches; read code:**

- `render_bundle_headless.py:68` and `run_placement_probe_headless.py:59` construct the browser directory as a path.
- `measure_the_suite_in_a_fresh_checkout.py:47–56` separately names the ignored published directory.
- `v2/.gitignore:21` ignores the published output at its present location.
- `test_export_published.py:443–460` scans JSON only under `docs/experiments`, `docs/research`, and `v2/spikes`, with a floor of 20 files.

After the page moves, the strict JSON check can keep passing on the many documentation records while no longer examining the page’s `versions.json` or fixtures. Unless its rule moves too, the newly located published output also loses its current ignore rule.

Outside `v2/`, committed review scripts construct old paths and load modules dynamically:

```text
docs/research/35-codex-review-pass34-counterexamples/analyse.py:35
docs/research/36-codex-review-pass35-counterexamples/check_small.py:30–44
docs/research/44-codex-review-pass43-counterexamples/run_all.py:31–40
```

A TSV entry does not make those programs run. One publish dry run does not exercise all of them.

Finally, S-10 refers to “the classification table,” but the plan supplies no file-by-file classification table.

**What it should say instead:** Provide the move manifest first, including entry points, relative-path assumptions, dynamic imports, ignored outputs, runbooks, and historical consumers. Change coverage roots and ignore rules atomically with each move. Require checks that specifically find the new browser directory and published bundle. Use compatibility paths or revision-pinned reproduction instructions for immutable scripts.

### F6 — P2 — S-7: membership in `MOVED.tsv` does not prove a citation is followable

**Evidence — read:** The proposed test accepts a missing old path whenever that path appears in the table. It does not require:

- The destination to exist.
- A unique mapping.
- A chain to terminate without a cycle.
- A cited subpath or fragment to remain meaningful.
- An old command or import to work.

For example, `old.py → missing.py` satisfies the stated test.

**What it should say instead:** Resolve every mapped citation to an existing terminal target; reject ambiguity and cycles. Distinguish navigation from executable compatibility. Give historical readers a documented way to follow the mapping, and test broken destinations as a negative control.

### F7 — P2 — S-13: different coordinate conventions are presented as inconsistent answers, and consolidation would weaken an independent check

**Evidence — read:**

- `measure_drawn_pixel.py:170–172`: unscaled Mercator ordinate.
- `measure_shipped_disclosure.py:61–69`: the same ordinate, clipped near the poles.
- `measure_export_regrid.py:92–109`: `0.5 − y/(2π)`.

The affine scaling cancels in the normalized row calculation. Clipping does not affect Triangle latitudes. Floating-point boundary effects still deserve checking, but the plan establishes no wrong row or product answer.

There is also deliberate independence: `measure_drawn_pixel.py:193–200` computes rows locally and compares them with the other implementation. Replacing both with one function makes that agreement substantially less informative.

**What it should say instead:** Describe the conventions and intended domains. Preserve an independently expressed oracle. Consolidate only after identifying an actual maintenance problem and retaining a comparison capable of detecting a wrong projection or row rule.

### F8 — P2 — P-8/P-10/P-11/P-13/P-14/S-13: the gates need specific failure cases and explicit scope

**Evidence — read; no refactor or gate execution performed:**

| Item | What the proposed gate can miss | Required correction |
|---|---|---|
| P-8 | Literal digest keys alone do not prove that every renamed value and consumer remains connected. | Record the baseline parameter object and profile version; preserve a control showing that changing the public constant changes the digest. `test_identity.py:246–257` supplies such a control for one expansion constant. |
| P-10 | Classifier equality does not cover address/name output, screening sheets, or other categories. Early classifier returns can hide accessor differences. | Compare affected accessor outputs and downstream artifacts, selected IDs/order, and supported missing-value representations. Retain the published-layer gate. |
| P-11 | A census that never reaches an exceptional case says nothing about which exceptions should be tolerated. | Record branch coverage and add malformed-input controls for each retained fallback and each intended propagated error. |
| P-13 | The suite can pass while external historical imports break. | Preserve import compatibility or provide revision-pinned reproduction. |
| P-14 | Layer digests do not establish Python/browser mirror behavior or all frame/grid identities. | Name the digests explicitly and compare mirror outputs, frame manifests, and both grid-identity contracts. |
| S-13 | Reproducing one existing drawn-pixel record does not protect an independent oracle or boundary behavior. | Keep independent controls and cover domain limits and row boundaries. |

For P-13, this is a concrete omission: committed counterexamples import `locfinder.measure.toy` and `locfinder.measure.conformance_cases`, including pass-37, pass-40, and pass-41 scripts.

P-11 also misstates the written rule: `CLAUDE.md` forbids bare `except:` clauses, not every `except Exception`. The three broad catches exist, but narrowing them requires a behavioral reason.

### F9 — P2 — P-7, V-4, V-2, G-3: deletion approval is insufficiently specified

**Evidence — executed searches; read citations:**

- `build_layer` is used by one current test, but historical plan code imports and calls it at `docs/plans/2026-11-03-phase0-experiments.md:1161,1192`.
- `query_pois_in_polygon` is explicitly discussed in `docs/research/00-existing-assets-audit.md:29,38,170`.
- The root `review32-i3g8fk_m` directory is cited at `docs/research/42-codex-review-pass41-counterexamples/REPORT.md:48`.
- Listing that directory returned **Access denied**. I could not establish that it is empty.
- V-2’s deployment copies cannot be classified as operationally dead before ask 33 is answered.

No tracked references to the two named uv cache directories were found. Their cache role is plausible; that is a different case from cited code or an inaccessible directory.

**What it should say instead:** List exact deletion targets and their citation/deployment checks. Archive cited implementations or provide an explicit historical-revision route. Preserve small compatibility wrappers when they cheaply keep examples usable. Do not call an inaccessible directory empty.

### F10 — P2 — G-1/G-5/G-6: preservation must precede ignore-rule changes and branch/worktree removal

**Evidence — executed inventory; read branch scripts:**

The local trip build directory contains:

```text
overpass_roads.json       63,856,981 bytes
image_overrides.json              122 bytes
states_raw.json                8,569 bytes
```

`build_map.py:123` reads `states_raw.json`; `fetch_images.py:156` reads `image_overrides.json`. The global `build/` ignore rule presently hides this directory.

The plan recognizes two unique inputs but does not name them, require their committed preservation before deleting the branch, or specify a rebuild/preservation checkpoint. Removing the global ignore rule can also expose the large cache before a replacement rule exists.

The second worktree had no ordinary tracked diff or non-ignored untracked files in my checks. I found no specific unique file there to claim is currently endangered. Nevertheless, merging commits is not an inventory of ignored local material.

**What it should say instead:** First name, preserve, commit, review, and push unique inputs and branch content. Add precise cache ignores before removing broad ones. Inventory the second worktree, including ignored material, before removal. Delete branch references only after verifying the intended commits and files are reachable from the retained pushed branch.

### F11 — P2 — Ask 32/section 0: urgency omits the owner’s existing product decision

**Evidence — read:** The resume note at `1517–1520` records that deployment is deliberately deferred, nobody is using the application, and V1 is not a release blocker. Section 0 calls the outage more urgent than any cleanup without acknowledging that decision or supplying evidence of current users.

**Executed network attempt:** The single permitted health GET failed with:

```text
The underlying connection was closed:
An unexpected error occurred on a receive.
```

That establishes neither the asserted 404 nor the health of the service. I made no second request and did not fetch Vercel.

**What it should say instead:** Report the author’s dated outage observation, acknowledge the existing defer-deployment decision, and frame retirement/revival as a product choice. Do not present current visitor harm or deployment urgency as established by this review.

### F12 — P2 — U9/ask 31: removing tracked files does not remove their historical clone cost

**Evidence — read:** The still-open ask at `project-phase1-s3-progress.md:378–379` says untracking the parquet files leaves them in history and takes 14 MB out of every future clone. Those assertions do not describe an ordinary full-history clone: reachable historical blobs remain downloadable.

**Executed search** also found QuackOSM calls in `fetch_places.py:104–109`, `geocode_bench.py:42`, and `s2_anchor_routability.py:60`. Literal filename searches do not settle generated-cache reuse. The audit correctly labels that possibility unchecked.

**What it should say instead:** Untracking removes files from future checkouts, not necessarily from ordinary clone transfer/storage. Resolve cache/input provenance before approval. Explicit cache directories are useful; history rewriting is a separate, much larger decision and is not needed here.

### F13 — P3 — D-8/S-10: counting claims need reproducible definitions

**Evidence — executed counts at `021fd89`:**

- Engineering notes: **69**, excluding README; **39** indexed — confirmed.
- Markdown reference-shaped `[[...]]` occurrences using `[A-Za-z0-9_./-]+`: **340**, with **32** failing the proposed engineering-note rule.
- Exactly one such target has no corresponding document: `feedback-fix-the-claim-not-the-defect`.
- Unrestricted bracket matching also finds code examples and arrays; across all tracked `docs` files it yields 360 matches. A checker must not interpret those as links.
- Tracked Python files under scripts/spikes: **115** — 82 under scripts, 33 under spikes. There are 112 immediate-child Python files and three nested browser Python files. The plan does not define how it obtains 113.
- `_common` is imported by **60** scripts/spikes.
- There are **91** `g3-render` matching lines under `v2/` after excluding its ignore-rule line, including CSS and JSON.

**What it should say instead:** Publish the counting scope and extraction rules. Supply S-10’s classification inventory before claiming every file is live or cited. Do not repair immutable review text merely to satisfy a regex.

### F14 — P3 — Missing cleanup and sequencing: small concrete fixes are omitted while broad refactoring is prioritized

**Evidence — executed inventory; read plan:**

- A LibreOffice lock file is tracked:  
  `docs/experiments/audit/.~lock.triangle-grocery-walk-chapelhill-with-destinations.csv#`.
- S-2 changes dependency declarations but does not explicitly include synchronizing `v2/uv.lock`.
- G-5’s merge changes `CLAUDE.md`, the engineering-notes index, and runtime guidance—the same documents earlier units reorganize.
- U2’s coverage rules precede moves that change their search roots; those updates must accompany the moves.

**What it should say instead:** Inspect the lock file as a likely accidental tracked artifact, synchronize the dependency lockfile, integrate the branch’s document changes before reorganizing those documents, and make coverage-root updates part of each move. Avoid separate rounds of correcting prose immediately before relocating it.

## 2. Section A: independent fact checks

| # | Claim | Result | Evidence and execution status |
|---|---|---|---|
| 1 | Railway returns the stated 404; Vercel still calls it | **NOT CHECKED** | Executed the one allowed GET; connection failed. No HTTP status/body obtained. Vercel was not fetched. |
| 2 | Deployment guide contradicts root Dockerfile and `f5fd1f7` | **CONFIRMED** | Executed file/history reads. `DEPLOYMENT.md:23` selects `backend`; root Dockerfile copies `backend/...`; commit explicitly moved deployment configuration to the repository root. Dashboard settings remain unknown. |
| 3 | Skills: 12 exclusive commits, seven unpushed, three shared changed files; master five behind; no master-only work | **CONFIRMED** | Executed Git comparisons. Shared paths are `CLAUDE.md`, notes README, and runtime-quirks note. `git log master --not v2-rethink` returned nothing. Remote facts are local remote-tracking facts; no fetch performed. |
| 4a | Trip branch contains the supposedly uncommitted full generator | **WRONG** | Executed full branch inventory; read all relevant generator roles. It contains component generators and an existing planner, not the claimed full published-page generator. F2. |
| 4b | Trip work has eight unique commits and five duplicates | **CONFIRMED**, with clarification | Executed cherry-equivalence comparison: **13** branch-only commit identities, comprising **eight** non-equivalent patches and **five** patch-equivalent commits. The plan should state all three figures explicitly. |
| 5 | 2,299 tests collect today | **CONFIRMED** | Executed collector from `v2/`, with bytecode/cache writes disabled and capture disabled. Per-file counts sum to **2,299**. No tests ran. |
| 6 | Resume note promises an `a2a12800` ask absent from its ask list | **CONFIRMED** | Read `progress.md:121–123` and `366–382`. The latter lists 29, 30, 31. The classifier’s refusal explanation also promises the separate decision at `grocery.py:411–412`. |
| 7a | Next ask 24 versus 32 | **CONFIRMED** | Read `progress.md:90,364`. |
| 7b | Exclusion-table counts 27 versus 30 | **CONFIRMED** | Read `progress.md:108,112`. |
| 7c | “TWO ASKS” introduces three asks | **CONFIRMED** | Read `progress.md:366–381`: 29, 30, 31. |
| 7d | Ledger says 76 although 77 exist | **CONFIRMED** | Executed heading search: instance 77 begins at ledger line 2342; resume note says 76 at 358. |
| 7e | Queue says geocoding not started despite measured item 8 | **CONFIRMED** | Read `progress.md:309–324,2451–2454`. Precise “Not started” location is **2453**, not 2451. |
| 7f | “Seen by no household” contradicts reading-test update | **CONFIRMED** | Read `progress.md:33,198–205`. |
| 7g | Header remains dated 2026-11-18 | **CONFIRMED** | Read line 8 and frontmatter description. |
| 8a | 39 of 69 notes indexed | **CONFIRMED** | Executed tracked-note/README comparison. |
| 8b | 32 of 339 wikilinks violate the rule; one missing target | **WRONG on denominator** | Executed reference-shaped Markdown count: **32 of 340**, one missing document. Raw bracket totals depend on code exclusion; F13 gives the method. |
| 9a | P-1: `nearest_edge_within` has no callers; named script does not use it | **CONFIRMED** | Executed literal searches across library, scripts, spikes, tests, and dynamic-reference constructs. Only definition found. Docstring names `measure_park_edge_fallback.py`; no call there found. |
| 9b | P-2: unused `SCALING` and `DEST_MAX` | **CONFIRMED** | Executed searches: definitions at `invariants.py:514`, `wire.py:296`; no code consumers found. |
| 9c | P-4: “e3 imports nothing from here” is false | **CONFIRMED** | Read `admissible.py:534`, `e3.py:50`. The lazy import presently avoids an import-time failure; a new shared module is not established as necessary. |
| 9d | P-6: duplicate `BBox` | **CONFIRMED** | Read both classes: same four fields; metro class additionally has methods. Consumers include the listings spike and tests. |
| 9e | P-7: one test uses `build_layer` | **CONFIRMED**, with qualification | Executed search finds the current call at `test_snap_layer.py:142–149`. Historical plan code also calls it. It wraps seconds-building **and minute encoding**; “one-line” is loose wording. |
| 9f | S-2: no V2 pydantic import; pandas/networkx are directly imported | **CONFIRMED** | Executed V2 searches, including scripts/spikes/tests and dynamic-import constructs. Pydantic appears in declarations/lockfile; pandas/networkx have library imports. |
| 10a | `_common.py` imported by 60 scripts | **CONFIRMED** | Executed importing-file count. |
| 10b | 91 code lines name `g3-render` | **CONFIRMED under stated scope** | Executed count: 92 V2 matches minus `.gitignore`; 91 includes CSS/JSON. |
| 10c | All 113 scripts/spikes are live or cited | **WRONG count; exhaustive liveness NOT CHECKED** | Executed inventory gives **115 tracked Python files**. No classification table is supplied to substantiate the universal liveness claim. |
| 11a | Three Mercator copies give different answers | **WRONG as evidence of inconsistent row answers** | Read formulas: intentional affine normalization and polar clipping; these do not establish inconsistent Triangle rows. No numerical comparison executed. F7. |
| 11b | Three broad exception catches at 446, 461, 471 | **CONFIRMED** | Read `grocery.py`. The asserted blanket project prohibition is wrong; F8. |
| 11c | Missing category can become `"nan"` | **CONFIRMED by reading** | `screen_uncorroborated_grocery.py:114–116` stringifies a truthy NaN primary value. This does not apply to every missing-value representation. No behavioral execution performed. |
| 12 | Archive ranges cover everything exactly once; archive contains only superseded state | **WRONG** | Executed range check: 17 uncovered lines, 14 overlapping lines. Read continuing decisions inside archived ranges. F3. |

For the unused-code checks, the searches covered `v2/locfinder`, `v2/scripts`, `v2/spikes`, and `v2/tests`, plus common dynamic-reference constructs. They establish no discovered repository caller, not an assurance about external users.

## 3. The six asks

These assessments are based on reading the asks and the evidence described above.

| Ask | Answerable from text alone? | Consequence and recommendation |
|---|---|---|
| **32 — revive/retire** | The choice is understandable, but the relevant prior owner decision is missing. | Retirement is consistent with the existing direction. Current urgency/user harm is unestablished here. State the prior deployment deferral and distinguish an offline notice, project removal, and revival. Revival needs a separate release gate. |
| **33 — deploy settings** | The owner can understand what information is needed, but must consult the dashboards. | The risk is truthfully stated. Sound ask. Record exact branch/revision, root/build settings, automatic deploy behavior, and frontend API environment—not merely branch and folder names. Make the “production is master” statement conditional until answered. |
| **34 — merge skills** | Mostly yes. | Commit counts and shared changed files check out. Merging is sound. “Small conflicts” is an expectation, not an executed merge result. Preserve/push the merged work and inventory local worktree material before deleting anything. Do this before reorganizing the same documents. |
| **35 — trip location** | **No**, because the generator claim materially overstates reproducibility. | Consolidation is reasonable. Name the two unique inputs, preserve both page versions, explain eight unique patches plus five duplicates, and demonstrate what can actually be rebuilt before removing the branch. |
| **36 — GitHub tests** | Yes at the decision level; implementation scope needs definition. | A small fresh-clone job is valuable. It would catch collection/import failures without the local data. Do it earlier, before broad moves. Report collected/passed/skipped/error counts and enforce a meaningful expected test set so an all-skipped job cannot appear successful. Browser prerequisites and dependency setup must be explicit. Hosted cost was not verified. |
| **37 — restore missing question** | Yes, if approval means recording the question only. | Sound, appropriately bounded recommendation. Do not interpret approval as authorization to remove the record. Before seeking a data decision, name the layer/grid for the 236 cells and retain the explicit statement that travel-time impact is unmeasured. |

## 4. Items to strike, items to do first

The same proportionality problem identified in passes 25 and 54 applies here: changing many paths and internal names consumes review time without necessarily improving a household’s answer. Repository orientation, preservation, and clone reliability justify work now; most internal reshuffling does not.

| Unit | Disposition |
|---|---|
| **U1** | **Do first**, limited to live-document corrections. Preserve historical measurements as dated measurements rather than replacing them with today’s count. |
| **U2** | Keep a small index/link check, after defining Markdown/code handling and immutable-record resolution. **Strike D-10’s frontmatter normalization for now.** |
| **U3** | Keep the short live resume document. **Reject the appendix as written** and correct the state inventory first. Defer the large ledger split unless navigation remains a demonstrated problem. |
| **U4** | Prioritize **S-1, S-2, S-4**, the false-comment correction, and any demonstrated guard defect. Treat S-3 as bounded import reliability work. **Strike/defer P-4’s cycle refactor, P-6, P-7 deletion, P-8, and P-9**: little immediate return. S-5 needs actual container configuration evidence. |
| **U5** | **Defer approval of the bulk move** until the classification manifest and stronger gates exist. Root orientation and a documented entry point deliver much of its benefit cheaply. |
| **U6** | **Strike/defer P-10/P-11’s broad refactor, S-13 consolidation, S-14, P-13, P-14, and P-15** unless tied to a concrete defect or next task. Retain P-12’s separation from cleanup. |
| **U7** | Keep precise ignore improvements. Preserve unique inputs before changing `build/`. Treat **G-2 as a separate byte-policy change**, and hold G-3 until its contents can be established. |
| **U8** | Respect the already chosen V1 move, after ask 33. Keep V2 orientation work separable from deployment. **Strike V-4’s frozen-code pruning** and replace cited deletions with preservation. |
| **U9** | Hold for ask 31 with corrected clone-cost language and cache/input provenance. |
| **U10** | Integrate and preserve branch work early; remove worktrees/branches last. |
| **U11** | Keep as a conditional merge plan. **Strike automatic return-to-production step 7**; revival is a separate release. |

Recommended first tranche:

1. Correct live state, ask numbering, stale counts, protocol pointers, and root/V2 orientation.
2. Restore ask 37 without changing data.
3. Preserve the trip inputs and side-branch work; integrate overlapping documentation.
4. Add the bounded fresh-clone CI job from ask 36.
5. Extend existing guards to live spikes and synchronize declared dependencies with the lockfile.
6. Reassess whether the remaining moves enable a concrete next task.

For G-2 specifically, `git ls-files --eol` confirms mixed CRLF/LF working files with LF index contents. A later checkout under the proposed attributes would change affected working-copy text bytes. Text is fingerprinted here: mutation harnesses hash Python source bytes, graph-cache code hashes GraphML, and a committed review program hashes raw `manifest.json` bytes. However, the inspected mutation helpers already localize anchors, and browser source-digest helpers normalize line endings. I did **not** establish that G-2 would break those implementations. The plan should explicitly distinguish semantic equality, normalized hashes, and byte identity, and verify the supported checkout forms before claiming harmlessness.

The three intentionally unreviewed commits are touched:

- **`bc1a739`**: S-4 edits `test_browser_conformance.py`; U5 changes paths used by several tests and the fresh-checkout harness that commit repaired.
- **`8e36260`**: U5’s all-script move includes `measure_what_a_geocoder_costs.py`; U2/U3 affect its explanatory notes.
- **`dc714e3`**: U1/U3 directly edit and split its resume-note changes.

Their touched behavior must be named in the affected unit reviews. This audit was not a full review of those commits.

D-11/D-12 also need navigation preservation: bare `[[name]]` links would still reach the shortened document, but quoted phrases and instance bodies would move elsewhere. Require explicit links from the retained indexes to stable archive headings; file-existence checks alone cannot establish that readers still reach the cited passage.

## 5. What I did not check

- No test suite, card self-test, mutation harness, rebuild, browser render, republish, or deployment was run.
- No production HTTP result was obtained. The single permitted GET failed; Vercel was not fetched.
- No dashboard settings, live container port, GitHub workflow execution, or hosted pricing were verified.
- No remote refs were refreshed. “Pushed/unpushed” conclusions use local remote-tracking refs.
- No merge was attempted; three shared changed files do not guarantee exactly three merge conflicts.
- I did not reproduce the 236-cell measurement, accepted-place classifications, or published layer digests.
- I did not establish exhaustive liveness for all scripts, validate the six unspecified S-11 generator attributions, or inspect the machine-local-only notes proposed for copying.
- I could not inspect the access-denied root review directory.
- Local hooks, external consumers, and platform configuration outside tracked files remain unchecked.
- I did not inspect the other cleanup reviewer’s reply.

The initial collector failed because output capture required a writable temporary directory. Collection succeeded using:

```text
.\.venv\Scripts\python.exe -m pytest --collect-only -q -s -p no:cacheprovider
```

with bytecode writing disabled. Its counts total **2,299**. Final working-tree and index comparisons both returned no differences; the branch remained `v2-rethink` at `9c1a279`. No files, commits, or branches were changed.