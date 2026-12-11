### 1. Verdict

**Do not approve this plan as written.** It surfaces two urgent real issues (a reportedly dead live V1 backend and a dropped owner ask on `a2a12800`) and several genuine hygiene wins (syncing the 7 unpushed commits on `skills`, correcting the self-contradictory resume note, untracking 14 MB of `v2/files/` parquets, and fixing the 300 s/120 s pytest timeout mismatch), **but approving it wholesale would mislead the owner on key facts, risk silent breakage or data loss, and spend large review budgets on disproportionate churn.** Specifically: `G-2` (`eol=lf`) breaks `mutate_card.mjs` immediately on the next checkout; Ask 35 wrongly claims the trip branch holds the missing background-tab HTML generator and omits non-destructive ordering around gitignored `oneoff/` inputs and 7 unpushed `skills` commits; `D-11`'s split appendix overlaps on an open owner action, drops live headings, and archives active operational rules; `U5`'s move proof and `S-7` miss 157 bare-path doc citations, `v2/.gitignore`, and every headless/control/mutation script; `P-11`'s gate exercises 0 of 107,484 records; `S-13`'s "different answers" claim produces 0 row differences; and multiple units silently touch code from the three unreviewed commits (`bc1a739`, `8e36260`, `dc714e3`).

---

### 2. Findings

#### **F1 — P1 — `G-2` (`* text=auto eol=lf`) breaks mutation scripts and shifts text-file digests**
* **Plan item:** U7 / G-2
* **Check type:** Executed + read
* **Evidence:**
  * Executed `git config --list --show-origin`: `core.autocrlf=true` (`C:/Program Files/Git/etc/gitconfig`). Executed `git ls-files --eol`: tracked text files are `i/lf w/crlf` on disk today.
  * Read [mutate_card.mjs](file:///C:/Users/arikt/documents/github/distancefinder/v2/spikes/g3-render/mutate_card.mjs#L60) (`"    const published = layer && layer.default_threshold_min;\r\n"`) and [mutate_card.mjs](file:///C:/Users/arikt/documents/github/distancefinder/v2/spikes/g3-render/mutate_card.mjs#L286-L287) (hardcoded `\r\n` inside the replacement anchor). Flipping working-copy files to LF breaks both anchors.
  * Read [control_opening_rules.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/control_opening_rules.py#L341): hardcodes `.replace("\n", "\r\n")` when writing mutated files back, which will silently rewrite LF files to CRLF during a control run.
  * Read [recomputed-evidence.json](file:///C:/Users/arikt/documents/github/distancefinder/docs/reviews/2026-12-01-credit-below-the-map-evidence/recomputed-evidence.json#L802-L804): committed review evidence records raw-byte SHA-256 digests of `index.html`, `styles.css`, and `app.js` taken over CRLF bytes (by contrast, [reading_source.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/tests/reading_source.py#L59-L60) explicitly normalizes `\r\n -> \n`).
* **What the plan should say instead:** Either strike `G-2`, or require fixing CRLF-hardcoded anchors/writers in `mutate_card.mjs:60,286` and `control_opening_rules.py:341` (and running every `mutate_*` / `control_*` script on an LF checkout) *before* adding `.gitattributes`, while noting that historical raw-byte hashes of text files in `docs/reviews/` were computed over CRLF.

#### **F2 — P1 — Ask 35 misstates what the trip branch contains (`README.md:7` is not wrong about the generator), and G-5 / G-6 / G-1 lack a safe non-destructive order**
* **Plan item:** Ask 35, U10 / G-5, U10 / G-6, U7 / G-1
* **Check type:** Executed + read
* **Evidence:**
  * Read [README.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/trips/carolina-pitstop/README.md#L5-L8): states the background tab's "own generator was never committed, so its data lives only in `page_base.html`."
  * Executed `git log --stat v2-rethink..oneoff/gnv-chapelhill-trip -- oneoff/` and read all six scripts on `oneoff/gnv-chapelhill-trip`: `planner.html` was written directly as an 874-line HTML file in `3665e3a` and hand-edited across five later commits (`d1154d4`, `da5153c`, `57b2ecb`, `9c12219`, `a782592`). The branch's scripts (`route_scan.py`, `daylight.py`, `build_map.py`, `build_roads.py`, `fetch_images.py`, `inject_map.py`) compute intermediate JSON/images and splice `__MAPDATA__` into `planner.html` — **none of them generates the HTML page from data**.
  * Executed `Get-ChildItem -Recurse -File oneoff` and `git check-ignore -v oneoff/gnv-to-chapelhill-2026-11-28/build/images.json`: root [.gitignore](file:///C:/Users/arikt/documents/github/distancefinder/.gitignore#L9) (`build/`) silently hides `oneoff/gnv-to-chapelhill-2026-11-28/build/` (6 files: 63.86 MB `overpass_roads.json`, plus `images.json`, `image_overrides.json`, `mapdata.json`, `roads.json`, `states_raw.json`). Note also that `fetch_images.py` writes `images.json`, while `image_overrides.json` is the hand-made override.
  * Executed `git rev-list --oneline refs/heads/skills --not refs/remotes/origin/skills --`: 7 commits (`a5c98fb..27799f6`) exist **only** in the local `skills` branch/worktree.
  * **Ordering / data-loss hazards:** (a) Running G-1 (removing `build/` from `.gitignore`) before G-6 exposes the 61 MB `overpass_roads.json` as untracked; (b) moving/cleaning `oneoff/` or deleting `oneoff/gnv-chapelhill-trip` before committing the branch's 8 unique commits' files and `build/` inputs into `v2-rethink` can silently lose untracked files; (c) deleting `../distancefinder-skills` or local `skills` before merging and pushing `v2-rethink` destroys the 7 unpushed commits permanently.
* **What the plan should say instead:** Correct Ask 35: `oneoff/gnv-chapelhill-trip` holds `planner.html`, its research/data/images, and map/image scripts, not a generator that builds `page_base.html` from data, so `README.md:7` needs clarification rather than retraction. Specify an explicit safe order for G-5 and G-6: merge/copy and commit (explicitly ignoring `overpass_roads.json`) and push `v2-rethink` *before* removing `../distancefinder-skills` or deleting either branch.

#### **F3 — P1 — `U3` appendix (`D-11`) overlaps on an open owner action, drops live headings, and archives still-live operational state**
* **Plan item:** U3 / D-11 and Appendix
* **Check type:** Executed + read
* **Evidence:**
  * Executed Python range check on [project-phase1-s3-progress.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s3-progress.md) (2,468 lines):
    * **14-line overlap:** `:1637-1650` (the still-open owner action to repeat-walk `band15min_pass-03`, with exact coordinates and grid-mismatch warning) is listed in **both** "Stays" (`:1637-1650`) and "Moves to the archive" (`:1631-2446`).
    * **17 gap lines:** `:41-45` (includes `## In flight right now, and what comes next` at `:42` and `### CURRENT STATE, 2026-12-07...` at `:44`), `:65`, `:91`, `:133`, `:156-158` (includes `**STILL OPEN.**` at `:157`), `:352`, `:383-385`, `:2450`, `:2463`.
  * Read `:159-308` and `:325-344` (both marked "Moves to the archive"):
    * `:161-162` & `:192-197` carry the live headless render command (`render_bundle_headless.py`) and active operational warning against `chrome --headless --screenshot`.
    * `:198-205` carries the live context for **open Ask 29** (reading test passed 2026-12-02, `reading-test-01.csv` empty).
    * `:245-251` records **Ask 28** as explicitly *"Open and known, on two gate-G5a comparison prototypes"*.
    * `:295` and `:325-344` carry the context for **open Asks 30 and 31**, the fresh-checkout suite counts (`2,221 passed / 58 skipped`), and the standing rule that import-time file reads are guarded by running `measure_the_suite_in_a_fresh_checkout.py` by hand.
* **What the plan should say instead:** Partition 1..2,468 cleanly with zero overlap and zero dropped headings, and keep active operational rules (`render_bundle_headless.py`, fresh-checkout manual guard), Ask 28's open prototype note, and brief context for Asks 29–31 in the live note.

#### **F4 — P1 — `U5`'s move proof and `S-7` (`MOVED.tsv`) can both pass while breaking live paths and leaving cited paths unfollowable**
* **Plan item:** U5 (S-7, S-8, S-9, S-10, proof paragraph)
* **Check type:** Executed + read
* **Evidence:**
  * **S-7 gaps:** Executed Python scan across `docs/`: documents cite **180** unique `v2/...` paths AND **157** unique bare `scripts/...`, `spikes/...`, `locfinder/...`, `tests/...` paths **without** a `v2/` prefix (e.g., `scripts/price_destination_encodings.py` in `docs/experiments/s3-9-*.json`, `scripts/export_published_layers.py` and `spikes/g3-render/fixtures/published/*.bin` in engineering notes). A test checking only `v2/...` paths misses nearly half of all citations. Worse, S-7 as written checks only whether a cited path appears as a key in `MOVED.tsv` — it does not assert that `MOVED.tsv`'s target path actually exists on disk or forbid multi-hop/stale entries.
  * **Proof-block blind spots:** "Full suite, card self-test, and one republish dry run" do **not** exercise:
    1. [v2/.gitignore](file:///C:/Users/arikt/documents/github/distancefinder/v2/.gitignore#L21) (`spikes/g3-render/fixtures/published/`): if not updated, moving `g3-render` leaves generated 1.3 MB binaries untracked on the next publish.
    2. All headless browser, control, and mutation scripts (`render_bundle_headless.py`, `run_placement_probe_headless.py`, `press_the_controls_with_a_real_pointer.py`, `reach_the_controls_with_a_keyboard.py`, `check_credit_outside_the_map.py`, `picture_the_covered_map.py`, `control_off_state_guards.py`, `control_credit_strip.py`, `control_keyboard_reach.py`, `control_opening_rules.py`, `control_real_pointer_presses.py`, `measure_the_suite_in_a_fresh_checkout.py`), none of which run in pytest.
    3. Live runbooks ([project-phase1-s3-criteria-build.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s3-criteria-build.md#L44-L182), [project-phase1-s3-progress.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s3-progress.md#L2438), `project-phase1-s3-republish-*.md`).
    4. 7 code lines outside `v2/` in committed evidence scripts (`docs/research/35-.../analyse.py:35`, `docs/research/44-.../run_all.py:31,40`, `docs/reviews/2026-12-01-credit-below-the-map-evidence/reproduce_assertions.py:94-95`, `docs/reviews/2026-12-01-wrong-layer-and-real-pointer-evidence/{recompute,run-placement-selftest}.mjs`) — rule 2 forbids rewriting them, so moving `g3-render` breaks re-running them at HEAD.
* **What the plan should say instead:** Strike U5 (see Section 4). If kept, expand S-7 to scan bare `scripts/|spikes/|locfinder/|tests/` paths too and assert every `MOVED.tsv` destination exists; add `v2/.gitignore`, all `control_*`/`mutate_*`/headless scripts, and live runbooks to S-9's checklist and verify with a post-move `git grep` + headless/control run.

#### **F5 — P1 — `U11` hides a production behaviour swing if Ask 32 is "revive", and Ask 33 assumes a deleted Railway service still has readable settings**
* **Plan item:** Section 0, Asks 32–33, U8, U11
* **Check type:** Executed + read
* **Evidence:**
  * Executed `git diff --stat origin/master..v2-rethink -- backend/ frontend/ Dockerfile railway.toml .env.example DEPLOYMENT.md`: 20 V1 files changed on `v2-rethink` (`backend/app/services/tripadvisor.py` deleted, `backend/app/services/places/` added, `/api/v1/premium-search` returns `503` instead of silent cached failures, `frontend/src/api/client.ts` & `PremiumSearchPanel.tsx` updated).
  * Read U11 steps 3 and 7: if the owner chooses "revive", step 3 branches `v1-production` from `origin/master` (`d727ee1`) — which still ships the broken TripAdvisor client — and step 7 later switches back to merged `master` (now shipping the 503 contract). The plan does not tell the owner that step 3 revives a broken Premium Search path that step 7 then changes.
  * If Railway returns `404 {"message":"Application not found"}` because the service no longer exists, the owner cannot read "production branch" and "root directory" off the Railway dashboard (Ask 33); reviving requires recreating the service.
  * U8's safety claim ("Moving files on `v2-rethink` cannot affect production on its own") rests on unverified Ask 33 and omits non-deploy V1 path consumers already in the repo (`.claude/commands/{deploy-check,start-dev}.md`, `.vscode/{launch,settings,tasks}.json`, `backend/scripts/manual/premium_search*.py`).
* **What the plan should say instead:** In Ask 32/U11, explicitly ask whether a revived V1 should come from `v2-rethink` (TripAdvisor removed, 503 contract) rather than `origin/master`, and note in Ask 33 that a deleted Railway service has no dashboard settings left to read (only Vercel does).

#### **F6 — P2 — `P-11`'s gate cannot fail: 0 of 107,484 real places hit any of the three `except Exception` branches**
* **Plan item:** U6 / P-11
* **Check type:** Executed
* **Evidence:** Executed the exact `try` bodies of `_brand_name` ([grocery.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/places/grocery.py#L446)), `_record_name` ([grocery.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/places/grocery.py#L461)), and `_primary` ([grocery.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/places/grocery.py#L471)) across all **107,484** rows of `v2/data/triangle/overture_places_accepted.parquet`: **`except counts: brand=0, name=0, primary=0`**. Because zero accepted places reach those branches, narrowing `except Exception` to the wrong exception (or deleting the `except` block) still passes P-10's gate.
* **What the plan should say instead:** State the measured `0 / 107,484` count up front and gate P-11 on synthetic unit tests supplying malformed/missing `brand`, `names`, and `taxonomy` shapes (`None`, `float('nan')`, `pd.NA`, scalar int/str, non-dict mappings) that actually hit each narrowed `except` clause.

#### **F7 — P2 — `S-13` misrepresents the three Web Mercator copies as giving "different answers", gates only 1 of 3 scripts, and contradicts rule 2 on evidence scripts**
* **Plan item:** U6 / S-13
* **Check type:** Executed + read
* **Evidence:**
  * Read [measure_drawn_pixel.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/measure_drawn_pixel.py#L170-L199), [measure_export_regrid.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/measure_export_regrid.py#L92-L109), and [measure_shipped_disclosure.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/measure_shipped_disclosure.py#L61-L69).
  * Executed all three `mercator_rows` calculations across 200,001 latitudes over `[35.6, 36.3]` (`nrows=668`): raw `mercator_y(35.9)` differs (`0.6721...` vs `0.3930...`) and polar clipping differs at `89.0°`, **but every caller uses `mercator_y` only inside the affine ratio `mercator_rows`, where scaling cancels and Triangle latitudes never reach ±85.05°**. Result: **`r1 == r2` and `r1 == r3` with 0 differences out of 200,001**. Moreover, `measure_drawn_pixel.py:195-199` already imports `measure_shipped_disclosure.mercator_rows` and asserts exact equality at runtime.
  * S-13's gate ("Drawn-pixel measurement unchanged") checks only 1 of the 3 scripts, and the other 2 (`measure_export_regrid.py`, `measure_shipped_disclosure.py`) are committed-record generators (`s3-8-shipped-disclosure.json`, etc.), which P-10 itself notes should keep their copies so committed evidence stays reproducible.
* **What the plan should say instead:** Drop "give different answers" and strike S-13.

#### **F8 — P2 — `P-14`'s gate ("Recorded digests unchanged") does not test its `wire.py` split, which also breaks a source-text assertion**
* **Plan item:** U6 / P-14
* **Check type:** Executed (`git grep`) + read
* **Evidence:**
  * Read [wire.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/wire.py#L502-L629), [frames.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/measure/frames.py#L231-L246), and [profile.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/profile.py#L53-L71).
  * Only the grid-dict deduplication affects digests (and note a hazard: `frames.grid_digest` uses SHA-256 + default `json.dumps` spacing, while `profile.grid_version` uses BLAKE2b + `separators=(",", ":")`; only the dict builder can be shared, not serialization).
  * Splitting `wire.py:502-629` touches no digests, so the gate cannot detect regressions in the split. Seven callers (`test_drawn_pixel.py`, `test_export_published.py`, `test_placement_rerun.py`, `test_wire.py`, `test_browser_conformance.py`, `run_placement_probe_headless.py`, `control_opening_rules.py`) reference `wire.<fn>`, and [test_placement_rerun.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/tests/test_placement_rerun.py#L492) asserts the literal text `assert "wire.opening_layer" in source`.
* **What the plan should say instead:** Strike the `wire.py` split (or give it its own gate covering `control_opening_rules.py`, browser conformance, and `test_placement_rerun.py:492`), and state explicitly that `frames.grid_digest` and `profile.grid_version` must keep their distinct hashers and JSON separators.

#### **F9 — P2 — `P-10`'s `"nan"` description is imprecise and its gate omits `resolve.py` and `persist_selected_destination.py`**
* **Plan item:** U6 / P-10
* **Check type:** Executed + read
* **Evidence:**
  * Read [grocery.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/places/grocery.py#L460), [rebuild_missing_grocery_stores.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/rebuild_missing_grocery_stores.py#L122-L127), [screen_uncorroborated_grocery.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/screen_uncorroborated_grocery.py#L111-L116): `str(x or "")` turns a float `NaN` into `"nan"` because `bool(float("nan"))` is `True`. Conversely, [resolve.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/places/resolve.py#L789-L798) (`_first`) and [persist_selected_destination.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/scripts/persist_selected_destination.py#L97-L120) (`scalar`) already guard `None`/`NaN`/`pd.NA`.
  * Executed check on `overture_places_accepted.parquet` (107,484 rows): `nan` values inside `names`/`brand`/`taxonomy` structs = **0** (missing struct fields arrive as `None`, producing `""`), whereas `basic_category` has **3,644** `isna()` rows (already guarded by `resolve.py:865` and `persist_selected_destination.py:196`).
  * P-10's gate checks only `classify_grocery`, leaving `resolve.from_overture` and `persist_selected_destination.place_record` ungated.
* **What the plan should say instead:** Clarify that the `"nan"` bug is latent in `str(x or "")` helpers (`grocery._record_name`, `rebuild_missing_grocery_stores.primary_of`, `screen_uncorroborated_grocery.primary_of`) and fires 0 times on today's parquet structs; if P-10 is kept, gate `from_overture` and `place_record` as well as `classify_grocery`.

#### **F10 — P2 — `D-8` rewrites committed review records and lacks a code-span exclusion; `D-11`/`D-12` degrade 77+ incoming citations**
* **Plan item:** U2 / D-8, U3 / D-11, U3 / D-12
* **Check type:** Executed + read
* **Evidence:**
  * Executed wikilink scan of `docs/` at `021fd89`: 9 of the 31 non-conforming `[[...]]` links live inside committed review documents (`docs/reviews/2026-11-18-name-{floor,recovery}-review-findings.md`, `2026-11-19-establishment-pushthrough-review-{prompt,findings}.md`, `2026-12-01-criterion-off-state-review-findings.md`). Editing them conflicts with the review-record immutability convention ([reference-review-session-protocol.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/reference-review-session-protocol.md#L34-L41)).
  * Executed raw vs code-stripped wikilink scan: 22 additional `[[...]]` tokens sit inside fenced code or inline backticks (e.g., `[[:space:]]`, `[["geometry"]]`, `[[300.0, inf]]`, `[[note]]`), which a naive regex checker will reject.
  * Executed `git grep`: `project-phase1-s3-progress` is cited **26** times, `feedback-verify-the-shape-of-the-risk` **51** times, and `"ledger instance"` / `"ledger "` **42 / 95** times across `docs/` and `v2/`. Moving bodies out of both files leaves `[[name]]` resolving to the stub, while quoted-phrase and instance-number lookups stop landing on the content directly.
* **What the plan should say instead:** Exempt committed `docs/reviews/` (and `docs/research/` pass records) from D-8 rewrites, specify code-fence/inline-code stripping in the D-8 checker, strike D-12, and put a prominent archive pointer at the top of D-11.

#### **F11 — P2 — `U5` miscounts `_common.py` importers (61, not 60), undercounts `g3-render` references outside `v2/` code, and wrongly claims "no orphans" (5 of 113 are uncited)**
* **Plan item:** U5 (intro, S-8, S-9, S-10)
* **Check type:** Executed
* **Evidence:**
  * AST scan of tracked `v2/**/*.py`: **61** files import `_common` (`v2/scripts`: 32, `v2/spikes`: 29), not 60.
  * `git grep -n "g3-render"`: **91** lines in `v2/` code/JSON (`.py`: 75, `.mjs`: 8, `.html`: 3, `.js`: 2, `.json`: 2, `.css`: 1), **+1** in `v2/.gitignore` (92 in `v2/`), **+7** code lines in `docs/` evidence scripts (98 code/config lines total; 291 total including Markdown/JSON).
  * Tracked `v2/scripts/*` (83) + top-level `v2/spikes/*.py` (30) = **113** (plus 3 `.py` inside `v2/spikes/g3-render/`). Full-repo search across all tracked non-lock text files shows **5 of those 113 are referenced nowhere in tracked files**: `v2/scripts/measure_classification_errors.py`, `v2/scripts/picture_the_covered_map.py`, `v2/scripts/price_flag_encodings.py`, `v2/spikes/g6_school_recall.py`, `v2/spikes/s1_drive_gap_mechanism.py`. (They generated committed outputs/commits, so they are evidence generators missing citations — tying into S-11 — not "cited evidence".)
* **What the plan should say instead:** Correct 60 → 61, note `v2/.gitignore` and the 7 `docs/` script lines for `g3-render`, and report the 5 uncited scripts/spikes accurately.

#### **F12 — P2 — `S-6` misses a third leftover review cache (`v2/.pytest-review27-tmp/`) and omits the Windows ACL issue**
* **Plan item:** U4 / S-6, U7 / G-3
* **Check type:** Executed + read
* **Evidence:**
  * Executed `Get-ChildItem -Force v2`: three leftover review directories exist: `.uv-review27-cache/`, `.uv-review28-cache/`, and **`.pytest-review27-tmp/`** (omitted by S-6).
  * Executed `git grep -n "review32"`: [REPORT.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/research/42-codex-review-pass41-counterexamples/REPORT.md#L48) cites both `review32-i3g8fk_m/` and `v2/.pytest-review27-tmp/` as *"pre-existing inaccessible"* scratch dirs (neither is evidence, so deletion is safe, but removing them may require resetting Windows ACLs).
  * Also checked V-2 and V-4 citations (executed `git grep`): `backend/Dockerfile`, `backend/railway.toml`, `backend/scripts/manual/premium_search*.py`, `clear_geocode_cache`, `useValidateLocation`, and `useHealthCheck` have 0 citations in `docs/`. `query_pois_in_polygon` is named in [00-existing-assets-audit.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/research/00-existing-assets-audit.md#L38) and [:170](file:///C:/Users/arikt/documents/github/distancefinder/docs/research/00-existing-assets-audit.md#L170) as dead code to drop.
* **What the plan should say instead:** Add `v2/.pytest-review27-tmp/` to S-6 and note that both it and `review32-i3g8fk_m/` are inaccessible Codex scratch directories.

#### **F13 — P2 — Unit ordering creates four avoidable rework loops**
* **Plan item:** Section 2 & Section 3 ("Recommended order")
* **Check type:** Read
* **Evidence:**
  1. **U1 before U3:** U1 edits [project-phase1-s3-progress.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s3-progress.md) (including lines `:1495` and `:2451-2453`) right before U3 (`D-11`) splits it and re-derives every range.
  2. **U1 / U2 before U10 (`G-5`):** U1 (`D-5`) rewrites `docs/engineering-notes/README.md` and U2 (`D-9`) locks it with a test, *before* U10 (`G-5`) merges `skills`, which adds 4 more notes and conflicts on `docs/engineering-notes/README.md`.
  3. **U4 before U5:** U4 edits `spikes/_common.py` (S-5), adds `"spikes"` to `test_every_python_file_parses.py` & `test_arrays_are_read_once.py` (S-1), and rewrites `pyproject.toml` `pythonpath` + 18 test files (S-3) — all immediately invalidated if U5 reorganizes `spikes/` and `scripts/` into `pipeline/`, `tools/`, `experiments/`, `archive/spikes/`.
  4. **U2 before U5:** U2 writes link checks before U5 moves every `v2/` path.
* **What the plan should say instead:** Run `G-5` (merge `skills`) before `D-5` (index update); combine `D-1` and `D-11` in one edit; and if U5 were kept, fold `S-1`, `S-3`, and `S-5` into U5 rather than doing them in U4 first.

#### **F14 — P2 — The plan touches code from all three unreviewed commits (`bc1a739`, `8e36260`, `dc714e3`) without noting it**
* **Plan item:** U1 (D-1, D-5), U2 (D-8, D-10), U3 (D-11, D-14), U4 (S-3, S-4), U5 (S-7, S-8, S-9, S-10), U6 (P-14)
* **Check type:** Executed (`git show --stat` and `git grep`) + read
* **Evidence:**
  * `bc1a739` touched `v2/scripts/measure_the_suite_in_a_fresh_checkout.py` (S-9, S-10), `v2/tests/test_browser_conformance.py` (S-4, S-9), `v2/tests/test_drawn_pixel.py` (S-3, S-9, P-14), `v2/tests/test_export_published.py` (S-3, S-9, P-14), `v2/tests/test_placement_rerun.py` (S-3, S-9, P-14), `v2/tests/test_wire.py` (S-9, P-14), `docs/engineering-notes/project-phase1-s3-nobody-could-run-the-tests.md` (D-5, D-10), `docs/experiments/s3-18-the-suite-in-a-fresh-checkout.json` (D-14, S-7), and `project-phase1-s3-progress.md` (D-1, D-11).
  * `8e36260` touched `v2/scripts/measure_what_a_geocoder_costs.py` (S-8, S-9, S-10), `v2/tests/test_what_a_geocoder_costs.py` (S-3), `docs/engineering-notes/project-phase1-s3-one-cell-of-error.md` (D-5, D-10), and `docs/experiments/s3-20-what-a-geocoder-costs.json` (D-14, S-7).
  * `dc714e3` touched `docs/engineering-notes/project-phase1-s3-progress.md` (D-1, D-11).
  * Per [reference-review-session-protocol.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/reference-review-session-protocol.md#L45-L47), any unit touching these files must have its review report whether it covered those commits.
* **What the plan should say instead:** Flag explicitly in U1, U3, U4, U5, and U6 which files come from unreviewed commits `bc1a739`, `8e36260`, and `dc714e3` so their reviews cover them.

#### **F15 — P3 — Minor factual inaccuracies, unchecked G-4 QuackOSM risk confirmed, and decisions disguised as cleanup**
* **Plan item:** Ask 34, U4 (P-6, S-5), U6 (P-15), U9 (G-4), U1 (D-1), Ask 35
* **Check type:** Executed + read
* **Evidence:**
  * **Ask 34:** `git diff --name-status 3c0360c..skills -- docs/engineering-notes/` shows **4** new engineering notes on `skills` (`feedback-a-dropped-stop-is-a-new-measurement.md`, `feedback-a-published-page-must-name-its-source.md`, `feedback-a-tab-without-a-generator-freezes-the-page.md`, `reference-repo-identity.md`), not **5** (`reference-codex-runtime-quirks.md` already exists on `v2-rethink` and is modified on both sides). Also, Ask 34's "neither `master` nor `v2-rethink`" is true only for **local** `master` (`3c0360c`); 5 of the 12 commits are already on `origin/master` (`d727ee1`).
  * **G-4 (`**unchecked**` now confirmed):** Executed `git grep -n "convert_pbf_to_geodataframe" v2/`: `v2/scripts/fetch_places.py:109`, `v2/spikes/geocode_bench.py:42`, and `v2/spikes/s2_anchor_routability.py:60` call QuackOSM with no explicit `working_directory`, so they default to `./files/`. Untracking `v2/files/*.parquet` should be paired with passing an explicit cache folder under `v2/data/`.
  * **S-5 (port 8002 vs 8003):** Read [project-phase1-s1-complete.md](file:///C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s1-complete.md#L17): two distinct containers exist (`valhalla-slice` on `:8002` and `valhalla-nc` on `:8003`). Changing `_common.py:213` globally without checking which metro is selected could point slice scripts at NC or vice versa.
  * **Line/count offsets:** `P-6` `class BBox:` is at [links.py](file:///C:/Users/arikt/documents/github/distancefinder/v2/locfinder/listings/links.py#L15) (`:14` is `@dataclass(frozen=True)`); `P-15` `expansion_to_edge_index` spans lines 157–409 (**253 lines**, not 217); `D-1` `"Not started."` is at `project-phase1-s3-progress.md:2453` (`:2451` is the heading).
  * **Decisions presented as cleanup / missed duplication:** `U5` (whole-tree restructure), `D-10` (frontmatter schema), and `V-4` (editing frozen V1 internals) are policy/design choices rather than cleanup. Also missed by Ask 35: the repo already hosts a second personal trip planner under `skills/planning-route-stops/examples/chapel-hill-thomasville/` alongside `docs/trips/carolina-pitstop/`.
* **What the plan should say instead:** Fix the counts/lines, confirm the QuackOSM `working_directory` fix inside G-4, treat S-5 as metro-dependent (or strike it), and label U5/D-10/V-4 as optional choices rather than cleanup.

---

### Evaluation of the Six Asks (Section E)

* **Ask 32 (Revive or retire V1 backend?):** Answerable from text, recommendation ("retire") is sound. **Missing:** does not state that if revived, `origin/master` still carries the broken TripAdvisor client while `v2-rethink` removes it (F5); also "every later step that touches deploy settings is guessing" conflates Ask 32 with Ask 33.
* **Ask 33 (What do Railway and Vercel deploy from?):** Answerable *only if* the Railway service still exists (F5 — if deleted, there is no Railway dashboard setting to read). Contradiction between `DEPLOYMENT.md:23` and root `Dockerfile` is truthfully stated; recommendation is sound once amended for a deleted Railway service.
* **Ask 34 (Merge `skills` into `v2-rethink`, then delete?):** Answerable from text; risk of drift and 7 unpushed commits is real; recommendation ("yes") is sound. **Minor misstatements:** 4 new notes (not 5), and 5 of the 12 commits are already on `origin/master` (F15); must require push before worktree/branch deletion (F2).
* **Ask 35 (Where should trip pages live?):** **Not cleanly answerable as written** because it falsely claims the branch holds the generator `README.md:7` says was never committed (F2) and does not mention the second trip planner living in `skills/planning-route-stops/examples/chapel-hill-thomasville/`. Recommendation (consolidate under `oneoff/`, keep `overpass_roads.json` out of git, delete branch only after commit+push) is reasonable once corrected.
* **Ask 36 (GitHub Actions for data-free tests?):** Answerable from text; risk (11 days of zero tests on fresh clone) is truthful (`bc1a739`); recommendation is sound and proportionate. **Missing:** whether the job runs on `v2-rethink`, `master`, or all branches/PRs, and how Node/Python versions are pinned.
* **Ask 37 (Restore dropped `a2a12800` grocery-layer ask?):** Answerable from text; problem is truthfully stated; recommendation (record it as an open ask without changing data here) is sound.

---

### 3. Section A Table

| # | Claim checked | Verdict | Evidence & Check Type |
|---|---|---|---|
| 1 | Section 0: Railway returns `404 {"message":"Application not found"}`; Vercel bundle still calls it | **NOT CHECKED** | **Not executed** (sandbox has no network; `Invoke-WebRequest` failed DNS lookup). **Read** `frontend/src/api/client.ts:11` & `DEPLOYMENT.md:66,117-118` (config points at Railway, live responses unverified). |
| 2 | Ask 33: `DEPLOYMENT.md:23` vs root `Dockerfile` + `f5fd1f7` contradict on Railway build root | **CONFIRMED** | **Executed + Read:** `DEPLOYMENT.md:23` sets Root Directory to `backend`; `git show f5fd1f7` & root `Dockerfile:19,25` build from repo root (`COPY backend/...`). |
| 3 | Ask 34 & U11: `skills` has 12 commits on neither `master` nor `v2-rethink` (7 unpushed); 3 files changed on both sides; local `master` 5 behind `origin/master`; `master` has nothing `v2-rethink` lacks | **WRONG** (partially) | **Executed:** 12 commits not on **local** `master`/`v2-rethink` (CONFIRMED), but **5 of the 12 are already on `origin/master`** (`d727ee1`); 7 unpushed (CONFIRMED); 3 overlapping files (`CLAUDE.md`, `docs/engineering-notes/README.md`, `reference-codex-runtime-quirks.md`) (CONFIRMED); local `master` 5 behind `origin/master` (CONFIRMED); local `master` has nothing `v2-rethink` lacks (CONFIRMED); Ask 34 says 5 notes, actually **4** new notes. |
| 4 | Ask 35: trip branch carries the generator `README.md:7` says was never committed; other 5 commits are duplicates on `v2-rethink` | **WRONG** (1st half) / **CONFIRMED** (2nd half) | **Executed + Read:** `oneoff/gnv-chapelhill-trip` carries hand-written `planner.html` + data/map/image helper scripts, **no HTML generator** (1st half **WRONG**). `git cherry -v v2-rethink oneoff/gnv-chapelhill-trip` marks all 5 non-`oneoff` commits with `-` (2nd half **CONFIRMED**). |
| 5 | Ask 36 & D-7: 2,299 tests collected today | **CONFIRMED** | **Executed:** `v2/.venv/Scripts/python.exe -m pytest --collect-only` from `v2/` → `2299 tests collected in 1.90s`. |
| 6 | Ask 37: resume note says `a2a12800` question "is in the owner asks" and no ask holds it | **CONFIRMED** | **Executed + Read:** `project-phase1-s3-progress.md:121-123` (and `ask22` note `:111-116`) say it is in the owner asks; open asks 29–31 (`:366-382`) do not hold it. |
| 7 | D-1: every self-contradiction listed, at the line given | **CONFIRMED** (1 minor offset) | **Executed + Read:** `:90` ("24") vs `:364` ("32"); `:108` ("27") vs `:112` ("30"); `:366` ("TWO ASKS ARE OPEN" above 29/30/31); `:358` ("76 instances" vs 77 in ledger); `:2451` heading / **`:2453`** ("Not started.") vs `:309` ("MEASURED"); `:33` ("seen by no household") vs `:198-200`; `:3,8` dated `2026-11-18`. |
| 8 | D-5 & D-8: 39 of 69 notes indexed; 32 of 339 `[[...]]` links fail rule and 1 points at nothing | **CONFIRMED** | **Executed:** 69 notes excl. `README.md`, 39 indexed, 30 missing; at `021fd89` stripping code spans: 339 `[[...]]` links, 32 fail the rule, 1 points at nothing (`[[feedback-fix-the-claim-not-the-defect]]`). (22 more `[[...]]` sit in code spans.) |
| 9 | U4 unused/never-imported claims: P-1, P-2, P-4, P-6, P-7, S-2 and line numbers | **CONFIRMED** (1 minor offset) | **Executed + Read:** P-1 `attach.py:126` (`nearest_edge_within` unused); P-2 `invariants.py:514` (`SCALING`), `wire.py:296` (`DEST_MAX`) unused; P-4 `admissible.py:534` false vs `e3.py:50`; P-6 `links.py:14` is `@dataclass`, `class BBox:` is **`:15`**; P-7 `layer.py:59` (`build_layer` called only by `test_snap_layer.py:142,149`); S-2 `pyproject.toml` (`pydantic` 0 imports; `networkx`/`pandas` imported in library & undeclared; description says Phase 0). |
| 10 | U5: `_common.py` imported by 60 scripts; 91 code lines name `g3-render`; all 113 scripts/spikes are live or cited evidence | **WRONG** | **Executed:** AST scan finds **61** `_common` importers (32 scripts, 29 spikes); `g3-render` has **91** lines in `v2/` code/JSON **+ 1** in `v2/.gitignore` **+ 7** in `docs/` evidence scripts (291 total); **5 of 113** scripts/top-level spikes have 0 references in tracked text files (`measure_classification_errors.py`, `picture_the_covered_map.py`, `price_flag_encodings.py`, `g6_school_recall.py`, `s1_drive_gap_mechanism.py`). |
| 11 | U6: S-13's 3 Web Mercator copies "give different answers"; P-11's 3 `except Exception` lines; P-10's `"nan"` behaviour | **WRONG** (S-13) / **CONFIRMED** (P-11, P-10 w/ nuance) | **Executed + Read:** S-13: raw `mercator_y` differs, but all 3 `mercator_rows` agree with **0 differences** across 200,001 Triangle latitudes. P-11: `grocery.py:446,461,471` CONFIRMED (**0/107,484** rows hit them). P-10: `str(x or "")` yields `"nan"` on float `NaN` (CONFIRMED in `grocery.py:460`, `rebuild_missing_grocery_stores.py`, `screen_uncorroborated_grocery.py`; 0 struct NaNs in today's parquet, 3,644 `basic_category` NaNs already guarded). |
| 12 | U3 appendix: resume-note split has no gap/overlap, and nothing archived holds live state | **WRONG** | **Executed + Read:** **14-line overlap** (`:1637-1650`, open walk action), **17 gap lines** (`:41-45`, `:65`, `:91`, `:133`, `:156-158`, `:352`, `:383-385`, `:2450`, `:2463`), and archived ranges `:159-308` & `:325-344` hold live operational rules (`render_bundle_headless.py`, manual fresh-checkout guard), open Ask 28 caveat, and open Ask 29–31 context. |

---

### 4. Items to Strike, Items to Do First

**Proportionality judgement:** Applying the pass-25 / pass-54 standard (*does this retire real risk to the household product or to the next person who clones the repo?*), roughly half of this plan is high-churn tidiness that costs review passes and risks breakage without improving a single published answer or workflow.

**Do first (in this order):**
1. **Owner answers Asks 32, 33, 37** (confirm live site disposition and recover the dropped `a2a12800` grocery-layer ask).
2. **U10 / G-5** (merge `skills` into `v2-rethink`, push, *then* remove worktree/branch — secures 7 unpushed commits and avoids double-merging `docs/engineering-notes/README.md`).
3. **U1 (D-1 through D-7) combined with a fixed D-11** (one pass to make the resume note, `v2/README.md`, and notes index truthful and readable).
4. **U4 surgical subset + U7 cleanup:** `P-5` (`assert` → `raise`), `S-1` (parse/read-once guards cover `spikes/`), `S-2` (`pyproject.toml` deps), `S-4` (pytest timeout vs 300 s node runs), `S-6` (delete all **3** leftover caches including `v2/.pytest-review27-tmp/`), `G-3` (`review32-i3g8fk_m/`), and `G-1` (root `.gitignore`, coordinated with `G-6`).
5. **U9 / G-4** (once Ask 31 approved: untrack 14 MB `v2/files/*.parquet` *and* set explicit QuackOSM `working_directory` in `fetch_places.py`, `geocode_bench.py`, `s2_anchor_routability.py`).
6. **U8 (V-1, V-3, V-5, V-6, V-7, V-8 — after Asks 32–33)** so the root `README.md`/`CLAUDE.md` and `.vscode/` describe V2 for a fresh clone.
7. **U2 minimal (`D-9` index test + code-span-aware `D-8` link test for live notes only, exempting `docs/reviews/` and `docs/research/`)** and **Ask 36** (lightweight GitHub Actions job for data-free tests + card selftest).

**Strike:**
* **All of U5 (`S-7`–`S-12`)** — Moving 113+ files and renaming `spikes/g3-render` breaks historical evidence scripts, adds permanent `MOVED.tsv` indirection, risks breaking un-pytested headless/control/mutation scripts and `v2/.gitignore`, and retires zero product risk. Document the layout in `v2/README.md` instead.
* **All of U6 (`P-10`–`P-15`, `S-13`, `S-14`)** — Internal refactoring of working, tested code (and evidence scripts) with broken/incomplete gates (`P-11` gate hits 0 rows, `S-13` has 0 row differences, `P-14` gate misses `wire.py`). At most add a synthetic unit test for `grocery.py` edge cases; strike the refactors.
* **U4 cosmetic/churn items (`P-1`, `P-2`, `P-3`, `P-4`, `P-6`, `P-7`, `P-8`, `P-9`, `S-3`, `S-5`)** — Low-return renames, moving a 5-line `BBox`, rewriting 18 test files' `sys.path`, and `S-5` which misreads a two-container Valhalla setup (`:8002` slice vs `:8003` NC).
* **U2 / D-10** (frontmatter rewrite across 69 notes) and **U3 / D-12–D-16** (splitting the 77-instance risk ledger cited 51+ times, indexing 46 old review passes, reorganizing secondary notes).
* **U7 / G-2 (`.gitattributes` `eol=lf`)** unless mutation scripts are made LF-safe first (F1).
* **U8 / V-4** (deleting dead code inside frozen V1) and **V-2** until Ask 33 confirms Railway did not use `backend/`.

---

### 5. What I Did Not Check

* **Live network state (Section 0 / Ask 32):** Could not GET `https://locationanalyzer-production.up.railway.app/api/v1/health` or inspect the live Vercel frontend bundle (`https://location-analyzer-three.vercel.app`) because the sandbox blocks network access.
* **Second working folder (`../distancefinder-skills`):** Outside the workspace sandbox (`Access is denied`), so I could not verify whether it has uncommitted local edits beyond `git branch -a -v` showing `skills` at `27799f6`.
* **Machine-local Claude memory store (`~/.claude/projects/...`):** Outside the workspace sandbox, so I did not verify the contents of the three notes cited in `D-4` (`feedback-fix-the-claim-not-the-defect`, `feedback-a-radius-is-not-an-address`, `feedback-reply-style`).
* **Running the test suite or V1 backend/frontend builds:** Did not run pytest (forbidden by review rules; ran `--collect-only` only), did not run `backend/` pytest or `frontend/` `tsc`, and did not check live Docker containers on ports 8002/8003.
* **Full line-by-line audit of `docs/experiments/README.md` (D-14), `docs/research/README.md` (D-15), and `S-11`'s six unnamed-generator records:** Spot-checked file counts (`docs/research/`: 190 files, 181 review/pass files; `docs/experiments/README.md` titled Phase 0), did not verify the exact list of 6 records in `S-11` or all 18 `sys.path` test files individually (confirmed count = 18 via `git grep`).
