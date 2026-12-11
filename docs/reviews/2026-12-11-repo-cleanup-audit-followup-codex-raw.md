[Executed/read] Checked the repair at `8139712` against `df0cc9f` and findings R1–R15. No files changed; tracked working-tree and index diffs remain empty. Below, **P** means the repaired plan; **N** means `project-phase1-s3-progress.md` at `021fd89`. “Read” means source inspection; “executed” means arithmetic, inventory or Git checks.

[Read] **1. Repair verdicts**

| Finding | Verdict | Evidence | Check |
|---|---|---|---|
| R1 | REPAIRED | P:81–96 preserves the earlier planner and components without claiming they rebuild the published background tab; README stays unchanged. | Read |
| R2 | PARTLY | Appendix ranges cover all 2,468 lines exactly once, but “all applied” is false and move ranges still contain live decisions/rules. P:372–373 postpones the required explicit inventory. | Executed/read |
| R3 | REPAIRED | P:128–131,166 exempts committed evidence and code spans; P:226 names all six generator mappings and puts corrections in the live index. | Read |
| R4 | REPAIRED | Ask 34 pushes both branches and verifies reachability before deletion; ask 35 preserves named inputs; G-1 retains the broad ignore until the narrow one exists. | Read |
| R5 | PARTLY | Backend hiatus and deployment restriction are acknowledged; revival is separate and requires a real search. Unsupported Vercel assertions remain. | Read |
| R6 | PARTLY | Move checks now cover controls, mutations, rendering, runbook and ignore rule; S-10 requires a classification. S-7 still omits path classes, and mapping paths does not restore evidence-script execution. | Executed/read |
| R7 | REPAIRED | S-13 and the `wire.py` split are withdrawn; P-10 covers every replaced reader, P-11 requires an error case, P-13 preserves imports, and P-14 preserves distinct hashers. | Read |
| R8 | REPAIRED | G-2 is a separate, recommended-deferred unit requiring every mutation/control script on an LF checkout. | Read |
| R9 | REPAIRED | S-6 names all three folders and permissions caveat; G-3 acknowledges permissions; P-7/V-4 are withdrawn; V-2 preserves both deploy configurations. | Read |
| R10 | REPAIRED | P:198 explicitly withdraws S-5 and identifies the two separate Valhalla containers. | Read |
| R11 | PARTLY | U0 precedes document edits; D-1/D-11 are combined. If U5 survives, S-1/S-3 still edit paths before the moves. | Read |
| R12 | REPAIRED | Ask 31 distinguishes checkout savings from clone size; G-4 names all three QuackOSM callers and requires explicit cache folders. | Read |
| R13 | PARTLY | Rule 5 names the commits, but makes review coverage depend on optional U5 without assigning fallback coverage. | Executed/read |
| R14 | PARTLY | Confirmed 61 importers, 115 Python scripts/spikes, 73 notes after U0, 253 function lines, and `:2453`. The link-count discrepancy remains; “157” lacks reproducible counting scope. | Executed/read |
| R15 | REPAIRED | G-7 handles the lock file; S-2 includes `uv.lock`; ask 35 includes the skill example; U5/D-10 are explicitly discretionary and V-4 is withdrawn. | Read |

[Read] **2. Defects in the repair, most severe first**

1. **[Executed/read] Review coverage can disappear when U5 is struck.** P:137–139 assigns `8e36260` solely to U5 and splits `bc1a739` between S-4 and U5. Commit inventories show no explicit surviving assignment for the geocoder measurement, its tests and supporting records; likewise the fresh-checkout harness and the other fresh-checkout test changes are not explicitly covered by S-4’s timeout review. **Instead:** require review of both complete commits independently of whether U5 proceeds.

2. **[Executed/read] Appendix A’s new “all applied” assertion is false.** P:362 describes N:66–90 that way, but N:66 says one decision was not applied, N:73 says ask 22 was **REFUSED**, and N:84 records an inclusion decision nobody has made. Other move ranges contain standing rules (N:509–512,572–577,877–889,2334–2337), unfinished owner work (N:1749–1752), and decisions explicitly untaken (N:2247–2269,2360–2363). **Instead:** correct the descriptions and supply the explicit retained decision/rule inventory now. The final safeguard prevents unconditional archival, but does not complete R2.

3. **[Executed/read] Deployment assumptions exceed repository evidence.** Ask 33 guarantees a failed Vercel build and preservation of the last good page (P:65–66); P:273,304 generalizes the backend hiatus to “production.” The repository does not establish Vercel’s current settings or behavior. U11 also offers setting `v1/frontend` *before* the merge, although `origin/master` contains `frontend/package.json` and no `v1/frontend`. **Instead:** distinguish the paused backend from the frontend, mark platform behavior/settings unverified, and coordinate the root change with the commit containing that directory.

4. **[Executed/read] S-7 still underspecifies preservation.** P:222 lists `v2/scripts/...` and bare `scripts/...`/`spikes/...`, omitting bare `tests/...` and `locfinder/...`. For example, `project-phase1-s3-republish-2026-11-22.md:44` cites `tests/test_browser_placement.py`, which S-12 moves. P:234 also implies a lookup table preserves runnable evidence scripts; their hard-coded paths do not consult it. **Instead:** cover every V2 path class and specify how committed reproduction scripts remain runnable.

5. **[Executed/read] Two references are unresolved.** P:60 still cites nonexistent “section 4”; P:234 newly cites “S-7’s table,” although S-7 defines a test. **Instead:** cite U11 and `v2/MOVED.tsv`, respectively.

[Executed/read] The other specifically requested checks passed: ask 34 has no deletion before the pushes and reachability verification; on the trip branch, `build_map.py:123` reads `states_raw.json`, no tracked script writes it, and `fetch_images.py:156–177` reads overrides and instructs manual entry.

[Read] All six S-11 attributions are supported: CSV writer `measure_classification_errors.py:160–165`; PNG outputs `picture_the_covered_map.py:91,136–147`; JSON writers `price_flag_encodings.py:37,71,163` and `measure_shipped_disclosure.py:58,164,265`; Markdown appenders `s1_drive_gap_mechanism.py:281` and `g6_school_recall.py:69–70`.

[Executed/read] I could not confirm **157** as a reproducible count. The cited reviewer counted unique paths across **four** bare roots, not just scripts/spikes. A documented scan of tracked Markdown and JSON at `df0cc9f`, excluding prefixed paths and trimming terminal punctuation, finds 156 unique targets without wildcard characters or 158 with them. This establishes scope ambiguity, not a definitive replacement count.

[Read] **3. What I did not check**

[Read] No network, fetch, dashboard, deployment, tests, generators, mutations, renders or republishes were run. I did not review untouched proposals, perform full reviews of the three unreviewed commits, or inventory the second worktree and ignored cache. Git status reported permission-denied directories for `review32-i3g8fk_m/` and `v2/.pytest-review27-tmp/`; their contents remain unchecked.