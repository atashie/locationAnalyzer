# Review findings: the repository cleanup audit, 2026-12-11

Recorded before any repair. Subject: `docs/plans/2026-12-11-repo-cleanup-audit.md` at `df0cc9f`.
Prompt: `2026-12-11-repo-cleanup-audit-review-prompt.md` (`9c1a279`). Raw replies, verbatim:
`2026-12-11-repo-cleanup-audit-codex-raw.md` and `2026-12-11-repo-cleanup-audit-antigravity-raw.md`.

Both reviewers ran read-only and neither saw the other's reply. Codex ran `gpt-6.1-sol` with
`-s read-only`; Antigravity ran its default model with `--sandbox`. The tree was unchanged
afterwards.

**Each finding says who found it and what I checked myself.** "Checked" means I ran the command in
the review session. "Not checked by me" means the finding rests on the reviewer's own run.

## Verdict

**Both reviewers say: do not approve the plan as a package. I agree.** Its factual base is mostly
sound: of the twelve fact groups in section A, both reviewers confirmed the branch facts, the
2,299 collected tests, the missing ask, every self-contradiction in the resume note and every
"unused" claim in U4. The defects are in four places: one ask rests on a claim that is false, the
archive split is mis-specified, three items break the plan's own rule that evidence is never
rewritten, and the gates on the refactoring units cannot fail.

The reviewers also agree, independently, on proportion: U5 (the file moves) and U6 (the
refactors) cost the most review time, carry the most risk of breakage, and change nothing a
household sees.

## Owner information received during the review

The owner said on 2026-12-11, while the reviewers were running: **"The railway subscription has
been put on hiatus for the time being."** So the backend outage in section 0 is deliberate. That
bears on R5 below.

## P1: the owner would be misled, or something could be lost

### R1. Ask 35 says the trip branch holds the generator. It does not.

*Both reviewers. Checked in part by me.*

The plan says `docs/trips/carolina-pitstop/README.md:7` "wrongly says" the generator "was never
committed", and that the branch `oneoff/gnv-chapelhill-trip` carries it. The README's sentence is
about the generator of the published page's **background tab**. The branch holds a hand-written
`planner.html` and six helper scripts (`build_map.py`, `build_roads.py`, `daylight.py`,
`fetch_images.py`, `inject_map.py`, `route_scan.py`). `inject_map.py` substitutes map data into
an existing page; nothing builds the page. Codex adds that the branch's `planner.html` and this
branch's `page_base.html` are different files (different blob ids).

I checked the branch's file list and the README text. I did not read the six scripts.

**The plan should say:** the branch preserves an earlier planner, its research, images and
component scripts. Whether anything rebuilds the published background tab is unestablished. The
README is not wrong and must not be "corrected" to say the page can be rebuilt.

### R2. The resume-note split (D-11 appendix) overlaps, leaves gaps, and archives live state

*Both reviewers, with identical figures. Overlap checked by me from the plan's own text.*

* Lines 1637 to 1650 (the still-open repeat walk) are listed under "stays" **and** fall inside
  "moves" 1631 to 2446.
* Seventeen lines are assigned to neither: 41 to 45, 65, 91, 133, 156 to 158, 352, 383 to 385,
  2450, 2463. They include the `STILL OPEN` heading.
* Ranges marked "moves to the archive" hold live state. Antigravity: 159 to 308 and 325 to 344
  carry the headless render command, the warning against one-shot `--headless --screenshot`, the
  context for open asks 29, 30 and 31, and ask 28's "open and known". Codex: 1081 to 1488,
  described as "decisions owed, all since answered", holds a continuing owner restriction
  (1098 to 1104) and unresolved encoding and publication questions (1458 to 1487).

**The plan should say:** disjoint ranges that cover every line, plus an explicit list of every
open decision, standing restriction and operating rule, each kept in the live note.

### R3. Three items rewrite committed evidence, against the plan's own rule 2

*Codex F4, Antigravity F10. Not checked by me beyond reading the plan.*

* **D-8** rewrites the links that fail the new rule. Nine of them are inside committed review
  findings and one review prompt in `docs/reviews/`.
* **S-11** adds a generator line to six evidence records. The six are not named.
* A naive link checker will also reject 22 `[[...]]` tokens that sit in code spans, such as
  `[[:space:]]` (Antigravity).

**The plan should say:** live documents are corrected in place; committed review and experiment
records are exempt, and their corrections go in a separate index. Name the six S-11 records.

### R4. Nothing in the plan orders preservation before removal

*Both reviewers. Ignore rule and folder contents checked by me.*

* The root `.gitignore` rule `build/` hides `oneoff/gnv-to-chapelhill-2026-11-28/build/`, which
  holds a 64 MB cache and the hand-made inputs. G-1 removes that rule. Done before G-6, the cache
  shows up as untracked and one `git add` away from history.
* The two inputs that "cannot be rebuilt" are not named in the plan. Codex names them from the
  scripts that read them: `image_overrides.json` and `states_raw.json`.
* Seven commits exist only on the local `skills` branch. G-5 removes the second working folder
  and the branch; the plan says "after the merge is reviewed" and does not say "after the merge
  is pushed".
* Neither reviewer could fully inventory `../distancefinder-skills` for ignored local files.

**The plan should say:** commit and push first, verify the commits and files are reachable from
the kept branch, add the narrow ignore rule before removing the broad one, inventory the second
folder including ignored files, and delete last.

### R5. Section 0, asks 32 and 33, U11: the deploy path is framed wrongly

*Codex F1 and F11, Antigravity F5. The 404 and the standing instruction checked by me.*

* I confirmed the plan's observation: the health address returns
  `404 {"message":"Application not found"}`. Neither reviewer could; both sandboxes blocked the
  request.
* **The outage is deliberate** (owner, above). And the resume note at 1517 to 1520 already holds a
  standing instruction the plan does not mention: *"Deployment: do not ... nobody is using our
  app."* "More urgent than any cleanup" is therefore not so.
* Ask 33 asks the owner to read settings off the Railway dashboard. With the service on hiatus
  that may not be possible; only Vercel's can be read for certain.
* U11 step 3 would freeze production at GitHub's `master`, which still ships the removed
  TripAdvisor client. Step 7 then moves production to the merged branch, where premium search
  returns 503. The plan does not tell the owner that revival changes behaviour twice.
* U11's proof of a working revival is a health check and a page load. A search could be broken
  and both would pass.

**The plan should say:** the backend is paused by the owner's choice; ask 32 becomes "what should
the Vercel page say while it is paused"; U11 step 7 is a separate release decision and not a
cleanup step.

## P2: real defects in the plan

### R6. U5's proof can pass while the move broke something

*Both reviewers. Not checked by me.*

"Same suite, same card self-test, one republish dry run" does not exercise: `v2/.gitignore:21`,
which ignores the published bundle at its present path; the headless render, probe, pointer and
keyboard scripts; every `control_*` and `mutate_*` script; the runbooks; and seven lines in
committed evidence scripts under `docs/` that build the old paths and may not be rewritten.
`test_export_published.py:443-460` could keep passing while no longer looking at the page's files
(Codex).

**S-7** accepts a cited path whenever it appears in `MOVED.tsv`. It does not require the
destination to exist. It also checks only `v2/...` paths, and 157 citations use bare
`scripts/...` or `spikes/...` (Antigravity).

**S-10** refers to "the classification table". The plan contains none (Codex).

### R7. Gates in U6 that cannot fail, and one claim that is wrong

*Both reviewers. S-13 and the CLAUDE.md rule checked by me.*

* **S-13** says three Web Mercator copies "give different answers". They differ in scale and in
  polar clipping; the row each caller computes is the same. `measure_drawn_pixel.py:193-200`
  already computes rows locally, compares them with the other implementation and exits on any
  difference. Merging them removes that independent check. Antigravity ran 200,001 latitudes and
  found 0 differing rows. **Strike S-13.**
* **P-11**: Antigravity ran the three `try` bodies over all 107,484 accepted places and none
  reached an `except`. So "identical results before and after" passes whatever the handlers
  become. P-11 also misquotes the project rule: `CLAUDE.md` forbids bare `except:`, and these are
  `except Exception`.
* **P-14**: "recorded digests unchanged" does not test the `wire.py` split at all. Seven callers
  name `wire.<fn>` and `test_placement_rerun.py:492` asserts the literal text
  `wire.opening_layer`. The two grid digests use different hashers and JSON separators, so only
  the dictionary can be shared.
* **P-10**: the gate covers `classify_grocery` and not the other readers it would change.
* **P-13**: committed counterexample scripts under `docs/research/` import
  `locfinder.measure.toy` and `conformance_cases`. The suite would not notice them break.

### R8. G-2 (`.gitattributes`, `eol=lf`): the reviewers disagree, and neither settles it

*Antigravity F1 (P1: "breaks mutate_card.mjs immediately"). Codex: not established. Checked by me.*

The working copy is CRLF (`core.autocrlf=true`). I read the anchor Antigravity cites:
`mutate_card.mjs:59` matches with `\r?\n`, so the mutation still applies on an LF checkout.
**"Breaks immediately" is not supported for that line.** What is true: its replacement text
writes `\r\n`, `control_opening_rules.py:341` rewrites files to CRLF, and committed review
evidence holds raw-byte digests of text files taken over CRLF bytes.

**My judgement:** G-2 changes bytes on disk for most of the tree. It is not a small item in U7.
Either strike it, or make it its own unit, with every `mutate_*` and `control_*` script run on an
LF checkout first.

### R9. Deletions that are under-specified

*Both reviewers. Third folder and `review32` checked by me.*

* **S-6** names two leftover review caches. There is a third, `v2/.pytest-review27-tmp/`.
* **G-3**: Codex was denied access to `review32-i3g8fk_m/`; I listed it and it is empty. A
  committed report (`docs/research/42-.../REPORT.md:48`) describes it and the pytest folder as
  "inaccessible", so deleting them may need a permissions reset.
* **P-7**: `build_layer` is also called in `docs/plans/2026-11-03-phase0-experiments.md`.
* **V-4**: `query_pois_in_polygon` is named in `docs/research/00-existing-assets-audit.md`.
* **V-2** cannot call `backend/Dockerfile` dead until the deploy root is known.

### R10. S-5 misreads two containers as a disagreement

*Antigravity. Checked by me.*

`_common.py:213-214` defines `VALHALLA` on 8002 and `VALHALLA_NC` on 8003, and the S1 note names
two containers on those two ports. Nothing disagrees. **Strike S-5.**

### R11. The order creates rework

*Both reviewers. Read only.*

* G-5 merges four notes and three changed documents into files that D-5, D-9 and D-13 have just
  rewritten. **Merge `skills` first.**
* D-1 corrects lines that D-11 then moves. Do them together.
* S-1, S-3 and S-5 edit paths that U5 then changes.

### R12. Ask 31 and U9 overstate what untracking saves

*Codex F12. Both reviewers on the cache. Not checked by me.*

Untracking the three parquet files removes them from future checkouts. They stay in history, so
an ordinary clone still downloads them. Both reviewers also confirmed what G-4 left unchecked:
`fetch_places.py:109`, `geocode_bench.py:42` and `s2_anchor_routability.py:60` call QuackOSM with
no working directory, so they would write to `./files/`.

### R13. The three unreviewed commits are touched, and the plan does not say so

*Both reviewers.*

`bc1a739`: S-4 edits `test_browser_conformance.py`; U5 moves the fresh-checkout harness and the
tests it repaired. `8e36260`: U5 moves `measure_what_a_geocoder_costs.py`. `dc714e3`: U1 and U3
edit and split its resume-note changes. **This review did not review those commits.** The review
of each unit that touches them must.

## P3: minor

### R14. Counts and line numbers

| plan says | reviewers found | checked by me |
|---|---|---|
| `_common.py` imported by 60 scripts | Codex 60, Antigravity 61 | 61 |
| `skills` adds five engineering notes | four new, one modified on both sides | four |
| 113 scripts and spikes, "no orphans" | 115 tracked `.py` (Codex); 5 of 113 cited nowhere (Antigravity) | 82 + 33 = 115 |
| `expansion_to_edge_index` is 217 lines | 253 (Antigravity) | no |
| "Not started" at `:2451` | `:2453` | no |
| 32 of 339 links fail | 32 of 339 (Antigravity), 32 of 340 (Codex) | no |
| 12 `skills` commits "on neither `master`" | true of local `master`; 5 are on `origin/master`, as U11 itself says | no |

### R15. Cleanup the audit missed

* A LibreOffice lock file is tracked:
  `docs/experiments/audit/.~lock.triangle-grocery-walk-chapelhill-with-destinations.csv#`
  (Codex; checked by me).
* S-2 changes declared dependencies and does not mention `v2/uv.lock` (Codex).
* A second trip planner lives under `skills/planning-route-stops/examples/` and ask 35 does not
  mention it (Antigravity).
* U5, D-10 and V-4 are design choices presented as cleanup (both).

## What the two reviewers would do

Both recommend a small first tranche and striking or deferring the large units. Where they agree:

* **Do first:** merge `skills` and push; correct the live documents (U1) with a repaired D-11;
  record ask 37; S-1, S-2 and S-4 from U4; the precise ignore fixes; the fresh-clone test job
  (ask 36).
* **Strike or defer:** all of U5; all of U6 (keep P-12 out of cleanup as the plan already does);
  D-10 and D-12; G-2 as written; V-4; S-5; the cosmetic renames P-8 and P-9.

They differ on U8: Antigravity would do it after asks 32 and 33; Codex would keep the move, since
the owner already chose it, and separate it from any deployment step. These agree in substance.

## What this review did not cover

* No test suite, self-test, mutation script, render or republish was run.
* Vercel was not fetched; "the bundle still calls the dead backend" rests on reading
  `frontend/src/api/client.ts`.
* Remote refs were not refreshed; pushed and unpushed are as of the last fetch.
* The three machine-local notes D-4 would copy were not read by either reviewer.
* The six S-11 records and the 18 test files of S-3 were not individually checked.
* `bc1a739`, `8e36260` and `dc714e3` remain unreviewed.
