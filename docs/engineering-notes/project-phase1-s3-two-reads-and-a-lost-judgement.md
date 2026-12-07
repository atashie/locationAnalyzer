---
name: project-phase1-s3-two-reads-and-a-lost-judgement
description: "2026-12-07: two defects of one shape, both repaired -- the destination writer checked one read of the surface and stamped another, and the --emit paste workflow printed the raw derivation over a judgement a person had added by hand"
metadata:
  type: project
---

# Two reads, and a lost judgement

**2026-12-07.** Two items came off the unrepaired list today. They were filed twelve days apart --
2026-11-18 and 2026-11-30; an earlier draft of this line said "months apart", which the repository
does not support -- and they turn out to be the same defect wearing different clothes: **a procedure in two
steps, where what the first step knew does not reach the second one.** Nothing in either case is
wrong at a line. Both were found by inspection, both sat recorded, and both survived reviews that
read the code carefully, because the fault is in a *relationship* and a relationship is not
visible at a line.

## 1. The destination writer checked one read and stamped another

`persist_selected_destination.py` read `own_triangle_grocery_walk.npy` twice:

* **line 343** -- to CHECK that the destination plane describes the surface, cell by cell.
* **line 402** -- to STAMP `surface_fingerprint` on the build record.

Sixty lines apart, with the plane and its side table written in between. The fingerprint exists to
make a derived plane's provenance checkable: pass 48 F3 established that a clear route flag
asserts nothing and cannot be validated from its own contents, so what *can* be checked is which
surface a plane was computed against. A digest taken of a second read is a digest of whatever is
on disk at the second read.

**Recorded on 2026-11-30 with "no race reproduced" beside it**, which is honest and is also what
let it sit for a week: a defect without a reproduction is a claim, and a claim can be deferred.

So it is reproduced now. `scripts/control_destination_fingerprint_reads.py` replaces the surface
between the two reads -- no concurrency and no timing, the file simply differs -- and runs both
shapes over the same swap:

| | digest stamped | the surface it checked | the surface that replaced it |
|---|---|---|---|
| the shape this writer had | `49f01d68...` | **no** | yes |
| the shape it has now | `abca5369...` | **yes** | no |

The old shape binds the record to a surface **no gate ever compared**, while the plane on disk
describes the other one, and the build prints nothing, because every individual step did what it
says. The replacement adds sixty seconds to every journey -- pass 50 finding A2's construction --
so it is also invisible to the journey-presence mask: a reader asking "did the masks agree" sees
agreement.

### The repair is a return value

`check_plane_describes_the_surface` now takes the reason plane and returns `(fingerprint, report)`,
reaching it through `wire.earned_surface_fingerprint`, which the flag writer already used. **The
digest comes back from the function that compared the arrays, and there is no other way to get one
here.** The writer loads each plane once, into a name. This is the flag writer's lesson applied a
second time: *the caller no longer owns the order*.

Behaviour-preserving, measured on the published artifacts rather than assumed. The repaired gate
over the real planes -- 514 x 643, 255,879 journeys, the committed destination plane -- returns
`f4d0e8a2e3f0b956032967e43a889284`, which is the digest already in the build record. Nothing
published moves.

**What that run does not establish, which this paragraph did not say until the review asked
(F5).** The recomputation handed to the gate was `seconds.astype(np.float64)` -- the stored
surface cast, which `wire.earned_surface_fingerprint`'s own docstring names as the input that
satisfies it trivially. So it establishes that the mask half passes on the real planes and that
the digest is continuous with the published record. It does **not** independently validate the
seconds, and it is not a rebuild. Only the build step, with a graph, can earn that half, and the
record says it already did: 255,879 cells compared, 0 differing. The scratchpad script that
produced the figure carried this disclosure in its docstring and the artifact a reader keeps did
not, which is the half that matters.

### And the consuming side had the same shape

`export_published_layers.load_route_flag` parsed `<stem>_restricted_route_build.json` twice, once
for `horizon_s` and once for `surface_fingerprint`, so it could take its horizon from one build of
the flag plane and its fingerprint from another. One read, both fields.

### The guard, and what was measured before writing it

`tests/test_arrays_are_read_once.py`: no function under `scripts/` or `locfinder/` may read an
array twice from a syntactically identical path. **Measured first.** Across both directories that
shape occurred in **exactly one place** -- this writer -- so the rule costs no migration and names
a defect rather than a style. That part survived review.

**The claim about text reads did not, and the way it failed is worth more than the rule.** I wrote
that the same scan found "eleven, every one of them a mutation control that reads a file, mutates
it and reads it back, which is that script's whole job". Recounted at `1f71ddd` with one scope per
function: **10 groups across 7 files and 9 scopes**; eleven was a count of printed PAIRS. And one
of the ten was `export_published_layers.load_route_flag` -- **the defect repaired two files away in
the same commit**. I used it as evidence that duplicates of its kind are deliberate while agreeing
it was not. Nine of the ten are mutation controls; the tenth was the thing I was fixing. Review
2026-12-07, F8, and ledger instance 77.

What it does not establish, written in the file so the claim cannot drift upward: an array read
once into two names, a read inside a helper called twice, and two reads in two different functions
are all invisible to it. A **fourth** hole was unlisted until the same review found it -- a keyword
`np.load(file=p)` and a bare imported `load(p)`, which a rule keyed on positional arguments cannot
see. Both are now read by `path_read_by`, which reads a call by what it calls. **A list of limits
is read as the boundary, so a list missing one is worse than no list.** The control that reproduces
the defect is on an explicit exemption, and its own test asserts the control still contains one.

## 2. The paste workflow printed over a judgement

`recover_brandless_by_name.py --emit` prints a `NAME_CONFIRMED_SUPERMARKETS` block for a person to
paste into `locfinder/places/grocery.py`. It printed the **raw derivation**. On 2026-11-18 a DOUBT
paragraph was added to the ALDI entry by hand -- that 4241 Louisburg Rd may be a store which
relocated to 6101 Capital Blvd in October 2019, left in with the doubt attached rather than
dropped on an unconfirmed match. That paragraph is not in the derivation, because no derivation
knows it. **Run `--emit`, paste the block, as the module instructs, and the judgement is gone.**

The module's defence was separation: a generated table kept apart from the hand-curated ones "so a
data refresh cannot overwrite somebody's judgement". Separation cannot protect a judgement written
*inside* the generated table, and that is where this one was. A test pinned the judgement in the
module (`test_the_hand_added_doubt_on_the_aldi_entry_survives`) -- it would have gone red after
the paste, which is worth having and is not a repair.

`table_block(accepted, existing)` merges instead:

* an id the module already holds comes back with **the module's own text**, whatever the
  derivation now says;
* an id only the derivation has is emitted from the derivation, which is what the script is for;
* a derivation that **disagrees** is printed with both readings and applied to neither, because a
  changed sentence is evidence about a record, not an instruction to overwrite what a person
  wrote;
* an id the derivation **no longer proposes** stays in the block and is named, because removing a
  chain is a decision the same way adding one is.

The strongest of the eleven tests compares the emitted block with the block committed in
`grocery.py` **line for line**: the paste is a no-op, so a diff means something really moved. Not
byte for byte, which is what I first called it -- `read_text()` and `splitlines()` normalise line
endings, deliberately, since each file keeps its own (F12).

The emitter writes keys and values with `json.dumps` rather than interpolating them into quotes.
`print(f'"{why}",')` hands you broken Python the moment a sentence carries a double quote, and an
interpolated KEY is worse: review finding F11 showed `\x61` and `a` emitting as two entries that
Python parses as one, so **the merge preserved the judgement and the serialisation lost it**, with
the report still saying one entry was carried over. Today's keys are UUIDs and cannot do that; the
function did not require it and did not check it.

So the emitter now **reads its own block back** and refuses unless it is the mapping it meant to
emit. That closes F11 and F13 -- a lone surrogate that no UTF-8 file can hold -- as a class rather
than patching each case, and it is the same shape as the morning's repair: the check travels with
the thing it checks. A paste is the one step nobody can undo by re-running something.

`ensure_ascii=False` is a **presentation** choice and I first wrote it as a correctness one,
claiming the default escaping would stop the table matching the record. Measured:
`ast.literal_eval(json.dumps(v, ensure_ascii=True)) == v`, so `"’"` parses to the same
apostrophe as the character. What it buys is the line-for-line match with a committed file that
carries the character itself (F20a).

### Running it for real found a decision, which is the point

The documented workflow was then run, against the real parquet. It reaches **29 candidates today,
accepts 8**, and the eighth is new: **`e88cf882-7a31-42ee-b672-e7460dc20846`, a `Save-A-Lot`**,
corroborated by the 5,621 m2 building its point sits inside. Ask 23 put `Save-A-Lot` into
`SUPERMARKET_BRANDS` on 2026-11-30 and said in as many words that the brand field is empty, so
"that route needs footprint corroboration and a review". The corroboration has now happened. The
review has not: **admitting it is ask 30, and adding a record to a published layer is not
something a re-run gets to do.** A second `Save A Lot` record was reached and REFUTED by the
footprint screen -- the point is inside no building over the floor, and the 1,796 m2 nearby is a
neighbour's -- so the screen did its job on the same chain in the same run.

Two stale claims went with the repair. `grocery.py` warned that a judgement in either confirmed
table "is erased the next time `recover_brandless_by_name.py` or `prefill_from_osm.py` runs":
`prefill_from_osm.py` prints no table to paste at all, and the other half is now false by
construction. And the sentence "accepts eight ids; the table holds seven" was arithmetic that
happened to stay true for a **different reason** -- the eighth used to be the refused Fresh Market
and is now the Save-A-Lot -- which is worse than a count going wrong, because nothing goes red.

## The rule both cases leave, narrowed after review

The first version of this section said **"between two steps, only what is passed survives"**, and
that is a universal these two cases do not support. Immutable, versioned inputs are a
counterexample: two steps can agree about a value neither hands the other, because the value
cannot change underneath them. And if "passed" is widened to cover every way of persisting
something, the sentence stops being falsifiable, which in this project is a defect and not a
slogan (F19).

What the two cases do support is two concrete requirements:

1. **Bind a check and a digest to the same snapshot.** One read, in hand, used by both.
2. **Preserve existing judgement text when regenerating the thing that holds it** -- and report a
   disagreement rather than resolving it.

Neither was wrong at a line, which is why reviews read past them: the fault is a relationship, and
a relationship is not visible at a line. **"Nothing goes red when it breaks again" was also too
strong**: the ALDI judgement test would have gone red after a destructive paste, which this note
says two sections above. A tripwire on one record is worth having and is not a repair -- it tells
you a judgement went missing, after it went missing, if someone happened to pin that one.

Ledger instances 76 and 77.

Suite 2,244 passed / 0 failed / 0 errors / 24 skipped, of 2,268 collected.
