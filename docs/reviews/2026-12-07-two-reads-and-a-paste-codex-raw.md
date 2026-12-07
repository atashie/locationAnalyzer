**Adversarial review: two reads, and a paste that deleted a judgement -- 2026-12-07.** Codex v0.167.0, model `gpt-6.1-sol`, reasoning effort high, `--sandbox read-only`, session `01a25255-c241-7120-9ae4-c09f5565f60b`, 41 commands run, no files changed. Prompt: [2026-12-07-two-reads-and-a-paste-review-prompt.md](2026-12-07-two-reads-and-a-paste-review-prompt.md), committed before the run as `679d2d8`. Reviewed `1f71ddd..450f516` -- `57b7bc6` (the destination writer's two reads) and `450f516` (the `--emit` paste). The reviewer collected 2,268 tests from the committed tree and observed 143 relevant tests passing with filesystem writes blocked; it did not run the full suite and says so. Verbatim; my triage of each finding is in [2026-12-07-two-reads-and-a-paste-review-findings.md](2026-12-07-two-reads-and-a-paste-review-findings.md).

---

The production writer repair holds. The broader claims do not: I found four P2 findings and several P3 corrections, with no P1.

I changed no files. I observed **143 relevant tests passing** with filesystem writes blocked, excluding the disk-swap test. I separately collected **2,268 committed-tree tests**, excluding untracked workspace additions.

1. **The writer has no comparison bypass.** The raster-writing branch computes `recomputed` independently, calls the gate, and stamps its returned digest. Refusals raise before that assignment; branches that skip raster writing stamp no digest. This is a claim about this writer’s current control flow—not a guarantee supplied by `earned_surface_fingerprint` itself.

2. **The control is faithful on the surface-read defect.** The parent compares the first seconds read and fingerprints the second. The reconstruction does exactly that. It additionally reads and validates reasons before the swap, unlike the parent, so it is not a complete behavioral reconstruction; that difference does not affect its valid-reason-plane construction. The file already acknowledges that it is a reconstruction, so that is not a finding.

3. **The swap preserves the journey mask.** I observed both digests as quoted:
   `abca5369d4410a9616b3cbaacbbe6e99` and `49f01d6834879c0d8805c8d29f63755d`. The masks compare equal, and the reported field computes that equality correctly. I did not execute the control’s filesystem swap.

4. **The reason-shape check is appropriate, and the named precedence test passes.** Legitimate paired planes have the same grid shape; the published pair is `(514, 643)`. The new shape refusal now precedes the mask refusal, but mask disagreement still precedes seconds disagreement when reason shape is valid. The challenged test was among the observed passes.

5. **P2 — The artifact-verification note overstates its evidence.**  
   [project-phase1-s3-two-reads-and-a-lost-judgement.md:56](C:/Users/arikt/documents/github/distanceFinder/docs/engineering-notes/project-phase1-s3-two-reads-and-a-lost-judgement.md:56)

   The note does **not** disclose that the “recomputation” was `seconds.astype(np.float64)`. I repeated that read-only check and observed the quoted shape, **255,879 journeys**, and digest `f4d0e8a2e3f0b956032967e43a889284`.

   That establishes mask compatibility and fingerprint continuity. It does not independently validate the recomputed seconds or establish that rebuilding preserves published behavior. The commit message repeats the broader claim. The helper’s documented limitation is already acknowledged; the new finding is its omission from this claimed measurement.

6. **The exporter preserves behavior for unchanged inputs.** I compared the parent and repaired functions with in-memory inputs covering absent flags, absent metadata, empty metadata, matching and mismatching fields, invalid JSON, and non-mapping JSON. All ten produced equivalent results and warnings/errors. Missing metadata still takes the warning path. Behavior under metadata replacement deliberately differs—that is the repair’s purpose.

7. **P2 — Keyword arguments evade the array guard.**  
   [test_arrays_are_read_once.py:63](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_arrays_are_read_once.py:63)

   This unacknowledged fourth hole returns `{}` from the actual scanner:

   ```python
   def build():
       checked = np.load(file=P)
       stamped = np.load(file=P)
   ```

   Both reads use the identical path expression inside one function. The `node.args` requirement excludes both calls. Imported `load(P)` calls also evade it. These are distinct from the three documented limitations.

8. **P2 — The text-read measurement is wrong.**  
   [test_arrays_are_read_once.py:14](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_arrays_are_read_once.py:14)

   Scanning `1f71ddd`, including nested functions and comprehensions, found:

   | Scan | Duplicate path/function groups |
   |---|---:|
   | `.load`, identical first path argument | 1 |
   | `.read_text` / `.read_bytes`, identical receiver | 9 |
   | Additional array/data readers searched | 0 |

   The single `.load` group is the destination writer, lines **343/402**. The nine text groups occupy eight functions: eight mutation-control groups and **the exporter’s `load_route_flag`, parent lines 212/229**.

   Thus both “eleven” and “every one deliberate” are unsupported by this recount. The exporter itself disproves the latter. I found no additional duplicate group among `loadtxt`, `genfromtxt`, `fromfile`, `read_parquet`, `read_csv`, `read_feather`, or `read_pickle`.

9. **The exemption assertion is reached and works.** The real control passes the allowlisted branch. Substituting an in-memory rewrite containing only one load made that branch raise its intended assertion. It detects removal of the syntactic double read; it does not prove that a remaining double read still exercises the original scenario.

10. **The empty-search control is adequate for emptiness.** Empty parametrization alone could become a skip, but the separate test fails its `len(files) > 100` assertion. Its named-file checks also pass. This establishes a nonempty search, not exhaustive future coverage.

11. **P2 — Serialization can delete a judgement after the merge preserved it.**  
    [recover_brandless_by_name.py:183](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/recover_brandless_by_name.py:183)

    Keys are interpolated without escaping. I observed:

    ```python
    table_block({"a": "Z derived"}, {r"\x61": "A hand DOUBT"})
    ```

    emitting:

    ```python
    NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {
        "\x61":
            "A hand DOUBT",
        "a":
            "Z derived",
    }
    ```

    Python parses both keys as `"a"`; the derived value silently overwrites the judgement. The report nevertheless says one entry was carried over. Current UUID keys do not trigger this, but the function neither validates UUIDs nor escapes arbitrary string keys.

    For ordinary exact keys, the merge branches work: whitespace-only value differences are reported while retaining the module text; empty module strings survive. Case variants remain separate keys, preserving both texts rather than resolving identity. `None` does not silently select the derivation—it instead breaks sorting or produces `null`, outside the annotated string contract.

12. **P3 — The “byte-for-byte” test compares normalized lines and has a brittle boundary.**  
    [test_name_recovery_emit.py:70](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_name_recovery_emit.py:70)

    The current slice is correct: it spans the actual declaration at lines **347–362**, and the test passes. Another dictionary above it is harmless. A same-line `}` inside a quoted value is harmless too.

    A valid triple-quoted value containing a newline followed by a column-zero `}` truncates the slice. Also, `read_text()` and `splitlines()` normalize/discard line endings, so this is not a byte comparison. The current committed block matches; the claimed strength of the assertion does not.

13. **P3 — JSON serialization does not cover every Python string.**  
    [recover_brandless_by_name.py:184](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/recover_brandless_by_name.py:184)

    A value containing a lone surrogate, such as `"\ud800"`, is retained literally by `ensure_ascii=False`. Passing the emitted block to Python’s AST parser raises `UnicodeEncodeError`; it cannot become normal UTF-8 Python source. I observed that failure. Ordinary quoted/backslashed sentences pass the existing test. The separate key-escaping defect is finding 11.

14. **P3 — The printed preservation sentence says the opposite of the result.**  
    [recover_brandless_by_name.py:310](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/recover_brandless_by_name.py:310)

    “Nothing a person wrote is in the block from this run” is false: the block now contains the hand-written ALDI doubt precisely because it was preserved.

    The counts themselves are consistent: `carried_over` includes existing entries also classified as disagreeing or no longer proposed. These categories overlap. The useful sentence would say that existing judgements were retained and new entries are proposals requiring review.

15. **The Save-A-Lot decision is real, and this commit admits nothing.** The committed CSV has **29 rows and eight proposals**. `e88cf882-7a31-42ee-b672-e7460dc20846` has host area **5,621 m²** and `corroborated`. `9857900c-b12c-4b2b-bfcb-60ebe9bdd612` has no qualifying host, a **1,796 m²** neighbor, and no proposal.

    Comparing `locfinder/` across the commit shows comment changes only; no table gained a member. Merging the actual CSV derivation retains seven existing entries, reports only this Save-A-Lot as new, and reports ALDI’s text disagreement.

16. **The substantive replacements are correct.** `prefill_from_osm.py` writes a CSV and prints summaries, not a pasteable membership table. The recovery emitter preserves existing text. Fresh Market’s refusal is applied before acceptance, so today’s eighth acceptance is Save-A-Lot, not Fresh Market. Merely running either script does not edit a membership table.

17. **The dated counts are reproducible, with a population distinction.** The historical footprint probe has **272 rows and 34 name matches** under its broader probe matcher. The initial recovery CSV has **33**, because `Kroger Store` was outside the permitted brand table then. Today’s recovery CSV has **29**, eight proposed; the module has seven entries.

    I reconciled the historical probe to today: **34 − 9 + 4 = 29**. The nine departures are seven Walmart collection bays, Weaver Street Market Administration, and the Food House—all explicitly excluded by recorded decisions. Four arrivals are Food Lion, Fresh Market, and the two Save-A-Lot records. Kroger was already in the original 34-record probe.

    Leaving that reconciliation undone was explicitly disclosed, so it is not a new finding. I found no unexplained disappearing record in that difference.

18. **The suite figures recount correctly as historical results.** Using `suite_counts.counts` on the existing XML reports:

    | Report | Passed | Failed | Errors | Skipped | Cases |
    |---|---:|---:|---:|---:|---:|
    | December 7, 15:53 | 2,235 | 0 | 0 | 24 | 2,259 |
    | December 7, 16:02 | 2,244 | 0 | 0 | 24 | 2,268 |

    All 24 skips are parameter cases of `test_a_total_is_affine_in_the_scale_where_only_one_journey_exists`, whose condition is `n_journeys != 1`. Both reports contain the same skipped cases; these commits add no skip.

    I confirmed current committed collection at **2,268**. I did not run `suite_counts.main`, because it writes XML and launches tests that write files. The pass totals above are recounted historical evidence, not a fresh full-suite result.

19. **P3 — Ledger 76 turns two examples into an unsupported universal rule.**  
    [feedback-verify-the-shape-of-the-risk.md:2308](C:/Users/arikt/documents/github/distanceFinder/docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md:2308)

    These cases support two concrete requirements: bind validation and fingerprinting to the same snapshot, and preserve existing judgement text when regenerating a replacement.

    They do not establish that direct handoff is the only way to maintain agreement; immutable, versioned inputs are a counterexample. If “passed” includes every persistence mechanism, the slogan becomes unfalsifiable rather than a useful constraint. “Nothing goes red” also overstates matters: the existing ALDI preservation test would fail after the destructive paste, as the note itself acknowledges.

20. **Additional P3 claim corrections remain.**

    - [recover_brandless_by_name.py:156](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/recover_brandless_by_name.py:156): ASCII escaping does **not** change the parsed apostrophe or prevent matching. I observed `ast.literal_eval(json.dumps(value, ensure_ascii=True)) == value`. The commit message’s “mangled” claim and the test’s failure explanation confuse source presentation with string value.
    - [recover_brandless_by_name.py:53](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/recover_brandless_by_name.py:53): “a re-run emits exactly the ids already in the table” remains false. Today’s emitted union has eight IDs while the table holds seven.
    - [test_arrays_are_read_once.py:72](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_arrays_are_read_once.py:72): the committed search covers **122 Python files**. Its **124 test cases** include two scanner-control tests. The first commit message’s “124 files” is not the committed file count.
    - [project-phase1-s3-two-reads-and-a-lost-judgement.md:10](C:/Users/arikt/documents/github/distanceFinder/docs/engineering-notes/project-phase1-s3-two-reads-and-a-lost-judgement.md:10): “filed separately, months apart” is unsupported by the repository chronology. These scripts first appear on November 13 and November 18, respectively, less than a month before this note.
