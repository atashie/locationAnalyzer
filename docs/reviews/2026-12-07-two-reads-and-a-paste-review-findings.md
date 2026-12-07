# The two-reads-and-a-paste review, triaged

Codex v0.167.0, `gpt-6.1-sol`, effort high, read-only, session
`01a25255-c241-7120-9ae4-c09f5565f60b`. Prompt committed before the run as `679d2d8`; reply
verbatim in [2026-12-07-two-reads-and-a-paste-codex-raw.md](2026-12-07-two-reads-and-a-paste-codex-raw.md).
**This file is committed before any repair.**

**No P1.** The production repair holds: the writer has no path to a digest with no comparison
behind it, the control is faithful on the point at issue, the reason-shape check cannot reject a
legitimate pair, and the exporter's single parse preserves behaviour for unchanged inputs across
ten constructed inputs. Each of those was checked rather than granted, which is what the prompt
asked for.

**What the review takes apart is mostly my CLAIMS rather than my code.** That is the more useful
outcome and the harder one to find by reading a diff: the code does what I said, and several
sentences about it say more than the evidence supports. Four P2 and six P3 are confirmed below and
nothing is disputed.

## Confirmed, verified by my own measurement

### P2 -- F7. A keyword argument evades the array guard, and so does a bare `load`

`tests/test_arrays_are_read_once.py` matches `np.load(p)` through `node.args`, so neither of these
is seen, and both are the same defect:

```python
def build():
    checked = np.load(file=P)
    stamped = np.load(file=P)
```

Measured against the committed scanner: `double_reads` returns `{}` for that source and `{}` for
`from numpy import load` with two bare `load(P)` calls. **A fourth hole, and the file lists three
and says so with confidence** -- which is worse than listing none, because a reader takes the list
for the boundary.

### P2 -- F8. The measurement that set the guard's scope is wrong, and its conclusion is worse

The commit message says the text-read scan found "eleven, every one of them a mutation control
that reads a file, mutates it and reads it back, which is that script's whole job."

Recounted at `1f71ddd`, one scope per function with nested functions walked with their parent, the
way the committed guard reads them: **10 duplicate groups across 7 files and 9 scopes.** Eleven was
a count of printed PAIRS -- a function reading one path three times printed two lines.

And the conclusion is the real error. **One of those ten is
`export_published_layers.load_route_flag`**, which parsed one build record twice and which I
repaired in the same commit for being that defect. So "every one of them deliberate" was
contradicted by my own repair, two files away, and the evidence for leaving text reads out of the
guard's scope included a case I had just agreed was a defect.

My first attempt to verify the reviewer's recount was also wrong, in the opposite direction: it
walked the whole tree for the module scope as well as each function, counting every function's
group twice, and reported 22. Three counts of one thing, and the one that is right is the one that
matches the guard's own reading semantics.

### P2 -- F11. The merged block can still lose a judgement, through the KEY

`table_block` writes values with `json.dumps` and interpolates KEYS into quotes. Measured:

```python
table_block({"a": "Z derived"}, {r"\x61": "A hand DOUBT"})
```

emits `"\x61":` and `"a":`, **which Python parses as the same key**, so the derived value wins and
the hand-written text is gone. The report says `carried_over=1` while the block carries none of
it. Today's keys are UUIDs and cannot trigger this; the function does not require that and does
not check it.

### P2 -- F5. The behaviour-preserving claim does not say what it rests on

The note says the repaired gate was run over the real planes and returned the digest already in
the build record. True, and I ran it with `seconds.astype(np.float64)` as the recomputation --
which `wire.earned_surface_fingerprint`'s own docstring names as the input that satisfies it
trivially. **The note does not say so**, so it reads as an end-to-end rebuild check and is a
mask-and-digest continuity check. The scratchpad script that produced it carried the disclosure in
its docstring; the artifact a reader keeps did not.

## Confirmed, P3

* **F14. The printed sentence says the opposite of the result.** "Nothing a person wrote is in the
  block from this run" -- the block contains the hand-written ALDI doubt *because it was
  preserved*. I meant "nothing a person wrote is lost". As written it tells the operator the
  repair did not happen.
* **F14b. The report's categories overlap and the print implies a partition.** `carried_over`
  counts every id the module holds, including the ones also listed as disagreeing or as no longer
  proposed.
* **F13. `json.dumps(..., ensure_ascii=False)` is not valid Python source for every string.** A
  lone surrogate is retained literally and the block cannot be encoded as UTF-8. Reproduced:
  `UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800'`.
* **F12. "Byte for byte" is overstated.** The test reads the module with `read_text()` and
  compares `splitlines()`, which normalises and discards line endings. It is line for line. The
  slice boundary is also brittle: a triple-quoted value containing a newline and a column-zero
  `}` would truncate it. The current block matches; the claimed strength does not.
* **F20a. My `ensure_ascii` reasoning was wrong.** I wrote that the default escaping would have
  "mangled" the curly apostrophe and stopped the table matching the record. Measured:
  `ast.literal_eval(json.dumps(value, ensure_ascii=True)) == value` is **True**. The escaped form
  parses to the same string. What `ensure_ascii=False` actually buys is that the emitted bytes
  match the committed file, which is the byte-comparison test -- a presentation reason, not a
  correctness one, and I stated it as the latter.
* **F20b. "A re-run emits exactly the ids already in the table" is still in the docstring and is
  false.** Today's emitted union is eight ids and the table holds seven. That sentence was true
  when it was written, became false when ask 23 made a new record reachable, and I edited the
  paragraph around it without re-reading it.
* **F20c. "124 files, read by AST" is not the committed file count.** At `450f516` the guard
  searched 122 files and ran 124 cases, the extra two being the scanner's own controls. I quoted
  the case count as a file count. (Today it is 124 files and 126 cases, because two scripts have
  since been added -- which is why the figure has to be stated against a commit.)
* **F20d. "Filed separately, months apart" is unsupported.** The two findings were recorded on
  2026-11-18 and 2026-11-30, twelve days apart, and the scripts first appear on 13 and 18
  November.
* **F19. Ledger 76 states a universal the two cases do not support.** "Between two steps, only
  what is passed survives" is falsified by immutable, versioned inputs, which maintain agreement
  without a handoff; and if "passed" is widened to include every persistence mechanism the rule
  becomes unfalsifiable. "Nothing goes red when it breaks again" is also wrong for the paste case:
  the ALDI judgement test would have gone red after the destructive paste, which the note itself
  says two paragraphs earlier.

## Accepted as refinements, not findings

* The control reads and validates the reason plane before the swap, which the parent did not. The
  file already says it is a reconstruction faithful on the point at issue.
* The exemption assertion detects the removal of a syntactic double read, not that the remaining
  one still exercises the original scenario.
* The empty-search control establishes a non-empty search, not future coverage.

## Useful facts the review established that I did not have

* **All 24 skips are parameter cases of one test**,
  `test_a_total_is_affine_in_the_scale_where_only_one_journey_exists`, whose condition is
  `n_journeys != 1`. Neither of these commits adds a skip. I had been quoting "24 skipped" without
  being able to say what they were.
* The historical candidate population reconciles: **34 - 9 + 4 = 29**. The nine departures are
  seven Walmart collection bays, Weaver Street Market Administration and the Food House, every one
  excluded by a recorded decision; the four arrivals are Food Lion, The Fresh Market and the two
  `Save-A-Lot` records. I had explicitly left this unattributed, and the review did the
  attribution and found no unexplained disappearance.

## The repair plan, in the order the findings rank

1. **The emitter verifies its own output** -- parse the block back with `ast.literal_eval` and
   refuse unless it equals the mapping it meant to emit. That closes F11 and F13 as a class rather
   than patching each case, and it is the shape the destination gate's repair took this morning:
   the check travels with the thing it checks.
2. **The array guard reads a call by what it calls**, not by its positional arguments: keyword
   `file=`, and a bare `load` imported from numpy.
3. **Every claim above is corrected where it was written**, not only where it was found: the
   guard's docstring, the note, the ledger entry, the two emitter sentences, the stale docstring
   line and the figure in the commit message, which is immutable and so is corrected here and in
   the ledger instead.
