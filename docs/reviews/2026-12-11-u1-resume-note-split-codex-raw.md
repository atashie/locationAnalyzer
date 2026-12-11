The review does **not pass as written**. The numerical corrections are largely sound: I measured all ten table sizes and collected 2,299 tests. The archive is unchanged between the two commits, and neither commit changes protected evidence or V2 code. However, the new standing section omits a still-open performance measurement and several working instructions, promotes an author’s recommendation into an owner decision, broadens one decision’s scope, and repeats an already-corrected building claim. The geocoding correction also attributes a measurement of the broader grocery layer to the page’s opening supermarket view. I made no changes.

References below use **N** for the [live resume note](C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/project-phase1-s3-progress.md), **H** for its [archive](C:/Users/arikt/documents/github/distancefinder/docs/engineering-notes/archive/project-phase1-s3-progress-history.md), and **S** for the original source-line numbers preserved by the archive’s markers. N/H line numbers refer to `f0c9e49`. **Read** means source inspection; **Executed** means a command or calculation checked the claim.

**A. Corrections in the resume note**

| Item | Result | Evidence and method |
|---|---|---|
| A1. Next ask is 38 | **CONFIRMED** | The cleanup plan contains asks 32–37 and records the owner’s “31-37 yes”; no subsequent ask was found at `f0c9e49`. **Read + executed search.** |
| A2. All table sizes | **CONFIRMED** | Imported the modules from `v2/`, using its venv and `PYTHONDONTWRITEBYTECODE=1`; results below match N:134–139. **Executed.** |
| A3. Ledger has 77 instances | **CONFIRMED** | Read the ledger’s numbered/grouped entries through its explicit instance 77; N’s descriptions of 74–77 match them. **Read.** |
| A4. Suite collects 2,299 | **CONFIRMED** | Collection succeeded, exit 0; the counts for 60 test modules sum to **2,299**. **Executed.** |
| A4. Passed/failed/errors/skips | **NOT CHECKED** | I did not run the suite. Collection cannot establish 2,275 passed, zero failures/errors, or 24 skips. **Read only.** |
| A5. Open asks | **CONFIRMED** | Asks 29 and 30 remain unanswered in the recorded owner decisions. Ask 31 is answered. Ask 37 approves recording the underlying question, not removing the record. The third Save-A-Lot and donut-holes decisions are recorded as open. ALDI’s relocation remains unresolved, although keeping its record was already decided. **Read.** |
| A6. Thirty-second-unit correction | **CONFIRMED**, with a quotation defect | S887–889 says not to take the encoding change and to document upward rounding. The linked encoding note explicitly records the owner’s 2026-11-17 decision to keep the encoding. Both corrected passages convey that outcome. N:864 incorrectly calls the archive’s summary the owner’s exact words. **Read.** |
| A7a. Codex process restriction superseded | **CONFIRMED** | H:1171–1175 records successful Python/process execution on November 16; H:1351 records 38 commands in pass 57. The correction appropriately directs readers to a smoke test. **Read.** |
| A7b. Overlay quirk superseded | **CONFIRMED** | The later rendering note and N:198–203 retract the scrollbar requirement and identify the one-shot screenshot’s virtual-time budget as the misleading observation. **Read.** |
| A7c. Grocery classification built | **CONFIRMED** | Archived ask 13(a), the classifier, build runbook and published manifest establish the implemented supermarket default with broader grocery selectable. **Read.** |
| A8. Every statement in current-state block | **WRONG** | Approvals, review protocol, ask numbering and ledger count are supported; collection is verified. The assertion that **everything still in force** was carried into the standing section is false—see B2 and findings F1/F5. Outcome counts remain unverified. **Read + executed collection.** |
| A9. Sentence cut at pointer | **CONFIRMED** | N:971–972 restores the sentence beginning at S1604–1606: the ledger is “the most useful document in the repository for avoiding repeats,” followed by the currently-live instances. Meaning preserved. **Read.** |
| A10. Header/current date | **CONFIRMED** | Title and description now identify December 11, and a corresponding dated state block was added. **Read.** |
| A11. Reading-test correction | **CONFIRMED** | `s3-13-reading-test.md` records the owner’s December 2 pass report and absence of observations. “Still no household” remains consistent with that record. **Read.** |
| A12. Checkout versus clone saving | **CONFIRMED** | Untracking does not remove historical blobs from a full-history clone; the correction distinguishes that from checkout contents. **Read.** |
| A13. “Nothing below is started” | **CONFIRMED** | Archived queue entries record completed work; the replacement removes the obsolete blanket claim. **Read.** |
| A14. Geocoding item marked measured | **WRONG in scope** | Measurement exists, but `s3-20` names `own_triangle_grocery_walk`; the manifest opens on `own_triangle_supermarket_walk`. The 4.93% figure does not establish the opening view’s error rate. **Read.** |
| A15. Default grocery no longer blocks classification work | **CONFIRMED** | The default/classifier is implemented; individual-record eligibility decisions remain. **Read.** |
| A16. Review-cadence replacement | **CONFIRMED locally** | N’s replacement matches `reference-review-session-protocol.md`. Another live note still states the old cadence; see F8. **Read.** |

The table-size measurement returned:

| Table | Measured size |
|---|---:|
| `EXCLUDED_PLACE_IDS` | 30 |
| `PENDING_CLOSURES` | 6 |
| `FSQ_CONFIRMED_CLOSURES` | 12 |
| `INCLUDED_PLACE_IDS["grocery"]` | 23 |
| `CURATED_CHAIN_SUPERMARKETS` | 3 |
| `CURATED_INDEPENDENT_SUPERMARKETS` | 2 |
| `NAME_CONFIRMED_SUPERMARKETS` | 7 |
| `NAME_RECOVERY_REFUSED` | 1 |
| `OSM_CONFIRMED_SUPERMARKETS` | 28 |
| `SUPERMARKET_BRANDS` | 18 |

The prescribed collection command initially failed because pytest’s default capture needed a writable temporary directory. I reran the same collection command with `PYTEST_ADDOPTS=-s`, still disabling bytecode and pytest’s cache provider. No tests were executed.

**B. Standing decisions, rules and open questions**

Each standing-section bullet was compared with its cited source.

| Item | Result | Evidence and method |
|---|---|---|
| B1.1. Four farms held | **CONFIRMED** | S476–482 supplies the individual-place rule; the later ask-20 table confirms the continuing hold. **Read.** |
| B1.2. Preliminary business data/internal caveat | **CONFIRMED** | S572–577 supplies the preliminary-data restriction; retained S1098–1104 supplies the explicit internal-only decision. **Read.** |
| B1.3. Restricted-road penalty | **CONFIRMED** | S869–874 says keep it unchanged and defer the access/snapping problem. **Read.** |
| B1.4. Park designation | **WRONG: wider scope** | S877–879 addresses **parks on the Harris nuclear site**. N:420 turns it into an unrestricted rule for including any site. **Read.** |
| B1.5. Grocery default | **CONFIRMED** | S880–882 supplies the weekly-shop default and selectable specialty grocers. **Read.** |
| B1.6. Apache publication boundary | **CONFIRMED** | S883–886 permits internal progress and requires reconsideration before public distribution. **Read.** |
| B1.7. Whole-minute encoding | **CONFIRMED** | S887–889 plus the encoding decision note support retaining upward-rounded whole minutes. **Read.** |
| B1.8. Places integration/backlog | **CONFIRMED** | S890–895 records the deferred integration and the two backlog populations. **Read.** |
| B1.9. Yelp/FSQ as owner decision | **WRONG: attribution** | S2335–2337 is the author’s licensing conclusion. The linked FSQ coverage note puts “Do not open a Yelp account” under **Recommendation**, not an owner decision. **Read.** |
| B1.10. Ask-22 refusal | **CONFIRMED** | Original note S73 and the refusal table support keeping `a2a12800` out of supermarket. **Read.** |
| B1.11. Reviewer invocation | **CONFIRMED** | S561–570 supports sandboxed read-only use, no `--mode`, and checking the smoke test. **Read.** |
| B1.12. Audit-sheet migration | **CONFIRMED** | S728–732 requires migrating a filled sheet rather than regenerating it. The destructive-regeneration warning is supported by the archived migration history. **Read.** |
| B1.13. Ask 37/236 cells | **CONFIRMED** | Original S121–128 and the ask-22 note support the outstanding broader-layer question and absence of a removal-impact measurement. **Read.** |
| B1.14. Third Save-A-Lot | **CONFIRMED** | Original S82–84 records the taxonomy exclusion and need for an inclusion decision. **Read.** |
| B1.15. ALDI relocation | **CONFIRMED, with context** | S1076–1079 leaves the street-number identity unresolved. N:616–622 also records the prior owner decision to **keep** the record with that doubt attached. **Read.** |
| B1.16. Three deletions | **CONFIRMED** | S1749–1752 records them as still owed; the scripts and named migration test remain in the tree. **Read + executed inventory/search.** |
| B1.17. Donut-holes decision | **CONFIRMED** | S2247–2269 leaves all four decisions untaken at that point; S869–876 later settles 2–4. The donut-holes note still says its options are untaken. **Read.** |
| B1.18. Pharmacy table | **CONFIRMED** | S2360–2363 explicitly distinguishes the shortlist from the still-undecided table. **Read.** |
| B1.19. Variety Pick-Up | **CONFIRMED** | S597–600 and the exclusion documentation identify it as the weakest exclusion and first to revisit. **Read.** |
| B1.20. Seventy-eight uncorroborated records | **CONFIRMED historically; current status NOT CHECKED** | S666–674 supports the old count. N:506–516 already records a later 78→76 change, so the new section’s uncertainty is avoidable. **Read.** |
| B1.21. Food House/stale rasters | **CONFIRMED historically; reconciliation incomplete** | S1053–1074 supports the old warning. Published destination JSON no longer contains the Food House names, but I did not recompute rasters. Appendix A required status confirmation before moving. **Read + executed text search.** |
| B1.22. Wal Mart shared building | **WRONG as current known issue** | It repeats S2411–2413, but the same archive records the borrowed Europa Center building, and the brandless-grocery note explicitly retracts the shared-store inference. **Read.** |
| B1.23. TripAdvisor key | **CONFIRMED as recorded history; present environments NOT CHECKED** | S2295–2296 records the old location; the retained standing constraint supplies the owner’s instruction not to raise it. I did not inspect secrets or Railway. **Read.** |
| B1.24. Three exclusions from the section | **WRONG in part** | Deployment is retained and review cadence superseded. Communication is only partly repeated: S512’s instruction to use the `plain-english` skill is absent from the live note. **Read.** |
| B2. Completeness, archive→standing section | **WRONG** | Missing items include S474’s scope-exclusivity rule, S512’s report-skill instruction, S1585–1586’s predictive/refuting-number rule, and S2134–2138’s outstanding all-enabled slider measurement. **Read.** |
| B3. Recommendation presented as owner decision | **WRONG** | The Yelp instruction is under “Owner decisions in force,” although its supporting note explicitly labels it a recommendation. **Read.** |

I read **all eight archived ranges in full**, not merely by search: **134–155, 386–515, 516–733, 734–812, 813–866, 867–1080, 1560–1605 and 1651–2414**. I subsequently searched them and related notes to check supersession and duplication. **Read + executed searches.**

Some omitted material remains elsewhere in the live note—for example the footprints/attribution restriction from S945–947 survives at N:847–851. That avoids losing that restriction, but does not satisfy the standing section’s claimed completeness.

**C. Other documents**

| Item | Result | Evidence and method |
|---|---|---|
| C1a. Decision-report geocoding correction | **WRONG in scope; style CONFIRMED** | The dated parenthetical correction matches the report’s existing correction style. Measurement/date and 7/40 unmatched addresses are supported, but the opening-view attribution repeats the grocery/supermarket mismatch. **Read.** |
| C1b. Decision-report reading-test correction | **CONFIRMED** | Date, reported pass and missing observations match `s3-13`; preserving the previous wording with a dated correction follows existing style. **Read.** |
| C2a. README phase/layout/live spikes | **CONFIRMED** | Phase-1/S3 notes, the build runbook, `_common.py`, both named builders, shipped browser files, infrastructure documentation and licence files support the descriptions. A static import inventory found `_common` imports in 61 of 115 Python files under scripts/spikes. **Read + executed inventory.** |
| C2b. README commands and paths | **CONFIRMED structurally** | The requested extras exist in `pyproject.toml`; the venv runner and `suite_counts.py` exist; the latter executes pytest and reports outcomes separately. Resume-note path resolves. **Read.** |
| C2c. README historical outcome/runtime claims | **NOT CHECKED by execution** | The uv-interpreter failure is documented; local-data skip guards exist. I did not run setup, the suite, WSL, Docker or a fresh-clone measurement. Only collection was executed. **Read.** |
| C3. Adversarial-review banner | **CONFIRMED** | Correctly replaces review timing/orchestration while retaining the reason for adversarial review by another model family. **Read.** |
| C4. Four index corrections | **CONFIRMED** | Push policy matches the autonomy note; 77 matches the ledger; design is correctly described as history; cadence points to the current protocol. **Read.** |
| C5. Split script/audit trail | **CONFIRMED by inspection** | It reads `021fd89`, compares the working note before writing, rejects differences, constructs the eight ranges and re-reads its outputs for verification. CRLF differences are deliberately normalized. I did not execute this writing script or repeat the already-verified split proof. **Read.** |

**D. What should not have changed**

| Item | Result | Evidence and method |
|---|---|---|
| D1. Archive unchanged between commits | **CONFIRMED** | Both trees identify archive blob `426e319d29174941b279657afbb816f224e65766`; the archive diff is empty. **Executed Git checks.** |
| D2. Protected evidence/V2 code unchanged | **CONFIRMED** | `diff-tree` inventories show no changes under reviews, experiments or research, and no V2 change except `v2/README.md`. **Executed Git checks.** |
| D3a. Relative links after relocation | **WRONG** | H:1076, 1095 and 1132 retain `../experiments/…`, which now resolves beneath `docs/engineering-notes/experiments/`. Their targets do not exist there. **Executed link resolution against the `f0c9e49` tree.** |
| D3b. Wiki links | **WRONG, pre-existing defects retained** | N has five unresolved occurrences under the note-name convention: lines 184, 249, 495, 571 and 652. H has six substantive unresolved occurrences at 187, 271, 601, 622, 670 and 1234. The report retains its unresolved path-shaped wiki link at 225. **Executed link check; read context.** |
| D3c. Newly copied notes’ links | **CONFIRMED** | Their actual wiki links resolve. The archive header’s illustrative `[[note]]` was excluded as an example. **Executed link check + read.** |
| D3d. References whose content moved | **CONFIRMED: stale references found** | `feedback-verify-the-shape-of-the-risk.md:1651` identifies the progress note’s instance-62 write-up; that narrative is now archived. The copied radius note at line 30 also sends readers to the progress note for this context. Historical review links to old progress-note line numbers likewise no longer identify their original passages. **Read + executed searches.** |

The live note’s ordinary relative Markdown links resolve. The unresolved wiki occurrences above were not newly introduced by `f0c9e49`; they remain real defects, with repair already deferred to U2. The three archive-relative links were broken by relocation and are acknowledged in its header.

**E. Commit `dc714e3`**

| Item | Result | Evidence and method |
|---|---|---|
| E1. Geocoding measurement exists | **CONFIRMED** | Its note addition corresponds to the dated `s3-20` record and committed measurement script. The original bench contains 40 queries per provider, with 33 Census and 36 Nominatim matches. **Read + executed JSON counts.** |
| E2. Geocoding numerical claims | **CONFIRMED within the recorded model** | `s3-20` supplies approximately 4.93% Census and 1.15% Nominatim at 20 minutes; the original bench supports seven unresolved Census addresses and the OSM-truth comparison caveat. **Read.** |
| E3. “One household in twenty” at opening view | **WRONG/overstated** | The experiment samples structure-weighted positions on `own_triangle_grocery_walk`; it is neither an observed household error rate nor a measurement of the opening supermarket layer. U1 **kept** the statement and repeated it in the report correction. **Read.** |
| E4. “Two asks open” | **WRONG** | The commit’s message itself names 29, 31 and the additionally waiting 30. U1 corrects the note to open asks 29/30 and answered ask 31. The actual `dc714e3` diff adds only the geocoding paragraph; it does not add those ask entries. **Read `git show`.** |
| E5. Preservation by U1 | **CONFIRMED** | The geocoding addition remains at N:315–322. U1 also repairs queue item 5’s contradictory “Not started” and corrects ask 31’s clone-saving claim. None of this addition was lost in the archive. **Read diffs and resulting note.** |

**Findings, most severe first**

1. **F1 — P1: An open owner performance measurement disappears from the resume point.**  
   **Evidence — Read:** S2134–2138 says the **all-enabled** slider-to-repaint budget remains unmeasured and is an owner item. The standing section omits it. N:357–359 instead removes Auto-bench from the open list after a control-interaction test. `project-phase1-s3-criteria-build.md:173–190` explicitly warns that pressing Auto-bench without enabling all criteria measures the one-layer case. The December 2 control record toggles **Specialty grocer, walk**, then benchmarks; it does not establish the all-enabled budget.  
   **What should change:** Restore the outstanding visible-window, multi-criterion timing measurement, with its enabled-layer configuration and median criterion. Distinguish button functionality from satisfying the performance gate.

2. **F2 — P1: An author recommendation becomes an owner decision.**  
   **Evidence — Read:** N:410–429 places the Yelp prohibition under “Owner decisions in force,” with decisions described as binding until the owner changes them. Its supporting FSQ coverage note puts this instruction under **Recommendation**; S2335–2337 records no owner adoption.  
   **What should change:** Preserve it as the author’s recommendation or supply the actual owner decision. Keep Decision 17’s independently established restrictions distinct.

3. **F3 — P1: The park decision is broadened beyond its recorded scope.**  
   **Evidence — Read:** S877–879 specifically concerns **parks on the Harris nuclear site**. N:420 removes that context and states a general inclusion rule.  
   **What should change:** Restore the site-specific scope, or cite a separate owner decision establishing the broader rule.

4. **F4 — P1: The geocoding figure is attached to the wrong product view.**  
   **Evidence — Read:** `s3-20-what-a-geocoder-costs.json` names `own_triangle_grocery_walk`. The shipped manifest enables `own_triangle_supermarket_walk` by default. N:316–325 and the decision-report correction describe the result as applying to the opening question/view. The experiment also explicitly says it measures disagreement between published cells, rather than real-world correctness.  
   **What should change:** Name the measured grocery layer and simulated, structure-weighted population. Describe the opening supermarket view’s rate as unmeasured until separately evaluated. Correct the retained `dc714e3` prose as well as the newly added report correction.

5. **F5 — P1: Other live operating instructions are omitted despite the completeness claim.**  
   **Evidence — Read:** S474 says alternative scopes must never both be enabled; S512 requires reports through the `plain-english` skill; S1585–1586 requires a predicted number and a stated refuting number before believing a mechanism. None appears in the new section. N:473–474 specifically dismisses S509–512 as repeated, although its skill instruction is missing from the live note.  
   **What should change:** Carry these rules forward with their source references. Where intentionally relying on another live document, provide an explicit pointer and narrow the claim that every item is reproduced here.

6. **F6 — P2: A superseded Wal Mart inference is restored as a known issue.**  
   **Evidence — Read:** N:468–469 repeats S2411–2413’s shared-building/store inference. `project-phase1-s3-brandless-grocery.md:186–199, 230–235` identifies the building as **Europa Center**, 67/81 metres away, and explicitly says nothing establishes the duplicate-store inference.  
   **What should change:** Replace the old inference with the corrected geometry and uncertainty; do not describe these records as occupying one supermarket building.

7. **F7 — P2: Required status reconciliation was left unfinished.**  
   **Evidence — Read + executed text search:** Appendix A requires confirming the uncorroborated-record, Food House and raster statuses before moving them. N:462–467 explicitly leaves them unconfirmed. Yet retained N:506–516 already records 78→76, and the published destination JSON contains neither Food House name.  
   **What should change:** Record the established later status and precisely separate any remaining unverified raster question. Historical warnings should not be presented as unresolved merely because their reconciliation was skipped.

8. **F8 — P2: A third live document still prescribes the replaced review cadence.**  
   **Evidence — Read:** `feedback-autonomous-work-style.md:19–23` still labels “after every major plan” and every analysed result set the **standing** cadence. The corrected index and review feedback note both continue directing readers to this document.  
   **What should change:** Add the same dated protocol supersession there, retaining the unaffected autonomy and trust-order instructions.

9. **F9 — P2: Three relocated Markdown links no longer resolve.**  
   **Evidence — Executed:** H:1076, 1095 and 1132 resolve to nonexistent paths under `docs/engineering-notes/experiments/`.  
   **What should change:** Provide working `../../experiments/…` links in the archive’s editorial header or a link-repair map, preserving the verbatim historical body if required.

10. **F10 — P3: An editorial summary is presented as an exact owner quotation.**  
    **Evidence — Read:** N:864 introduces “30-second units: not taken. Document the rounding instead” as the owner’s words. That is the archive’s summary; the encoding note records the owner’s actual response as “this is fine, but note the upward rounding issue in documentation.”  
    **What should change:** Label the existing wording as a summary, or quote the recorded response accurately.

**What I did not check**

- **Not checked:** Test outcomes, actual skip identities in today’s run, browser/card checks, mutation runs, or measurement reproducibility. I ran collection only.
- **Not checked:** Setup commands, fresh-clone behavior, WSL/Docker state, hosted pages, Railway, or secret-file contents.
- **Not repeated:** The split’s already-established line-conservation proof, machine-local note-copy comparison, or 76-note index completeness.
- **Not checked:** External licensing claims against current online terms; this was a repository review and fetched nothing.
- **Scope limit:** Link checks covered the split notes, decision report and three copied notes; inbound-reference searches identified the examples reported above, rather than auditing every repository link.
- **Workspace handling — Executed/read:** Existing staged V1 moves were present at the start, and additional document edits appeared during review. I used the named commit objects for the reviewed conclusions and made no edits, files, commits or fetches.