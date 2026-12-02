---
name: project-phase1-s3-the-exclusion-rules-had-no-control
description: "2026-12-02: the six exclusion rules that skip when the Overture frame is absent now have positive controls that run with no data at all, plus the quiet control that found a rule reading a table no monkeypatch could reach, and the inert half of a rule that could not fail"
metadata:
  type: project
---

# The exclusion rules had no control

**2026-12-02.** Owner request: *"do the exclusion guard positive controls"*.

## What was wrong

Six tests in `tests/test_place_exclusions.py` carry
`skipif(not ACCEPTED_PLACES_PARQUET.exists())`. `data/triangle/` is gitignored -- the accepted
Overture extract is a 19,745,620-byte build output, not a repository file -- so they run wherever
the frame has been built and skip wherever it has not, which today means this machine and nowhere
else. **A skip reads like a pass.** Nothing in a green suite says that these were never checked:

* every id in every table exists in the data, and lands where the table says it does;
* the three published counts are the numbers the notes record;
* no record the owner admitted by hand is missing from the layer a household gets by default;
* nothing published as a grocery is a record our own classifier refuses;
* every ask-15 removal is gone and its reason carries its evidence;
* no tienda, tortilleria or ethnic market was removed.

Measured, by renaming the frame and running the module: **65 of the 71 tests pass with the data
absent, and the six that carry the rules above skip.** That was the hole.

## What was done

Each rule is now a function, used twice: by the real-data test, which is the claim about the
published selection, and by a positive control that builds a frame of one or two records breaking
it on purpose. The controls carry no `skipif`, so **the rules are exercised on a machine with no
data at all**. Fourteen of them:

| control | the violation it plants |
|---|---|
| table contract x5 | an id in a table and not in the data; an admission that is **in** the frame, is excluded, and so never reaches `grocery`; an exclusion still published; a held bay dropped, so its site loses its only record; a lifted bay whose replacement is absent |
| counts | a frame the selector answers with one, against the recorded 539 / 265 / 26 |
| admissions | an admission keyed on `grocery` and filed as a `department_store`, which is the shape of the three that stayed out of the default layer until ask 18 |
| classifier | a published record whose brand is in `NOT_A_GROCERY_BRANDS`, which is owner ask 14's defect |
| ask-15 evidence | a reason that says only "it looked wrong" |
| ask-15, undated | a well-formed reason with its date taken out |
| ask-15, still published | a removal that is still in the layer |
| protected words | `Tortilleria La Perla` among the removals |
| protected words, quiet | an ordinary removal that must NOT be flagged |
| every rule, quiet | a frame that breaks nothing, where all six must stay silent |

`scripts/control_exclusion_rules.py` then breaks the rules themselves: each is redefined to return
nothing, and its own control must go red; each is redefined to object to everything, and the quiet
control must go red. **Twelve mutations, all behaving as recorded.** Without the second half, a
rule that flagged every record would pass the twelve controls that plant a violation -- the two
quiet ones already reject it, which is what they are for.

## Two things the controls found in the rules they control

**A rule was reading a table the controls' monkeypatch could not reach.**
`LIFTED_BAY_PARENTS` lives in the test module rather than in `exclusions`, which is the one place
every other control patches, so `monkeypatch.setattr(exclusions, ...)` never replaced it:
the rule went on checking seven real bays against a two-record synthetic frame. The positive
controls hid it, because they asked whether the planted violation was *among* the complaints. The
quiet control, which requires silence, reported all seven immediately. The rule takes the mapping
as an argument now.

**And half of one rule could not fail.** `admissions_missing_from_the_default_layer` also checked
that every admitted record *in* the default layer classifies as `supermarket`. It cannot be
otherwise: `supermarket` carries `grocery_classes: {"supermarket"}` and `select_overture` applies
that filter with `&` after the inclusions, so nothing in that selection can classify as anything
else. The control that was meant to exercise it planted a specialty-branded admission and watched
the *other* half object. A line no input can reach is not doing anything
([[feedback-verify-the-shape-of-the-risk]] instance 75 -- instance 72, cited here before, is
about a text guard matching its own documentation, which is a different idea), so it is gone and
what remains is the claim the test was written for.

Two qualifications from the 2026-12-02 review. *Implied by the current filter* is not
*unreachable by any mutation*: changing `grocery_classes` would invalidate the implication. And
`tests/test_categories.py` already guards specialty-admission leakage independently, so nothing
was left uncovered by the deletion.

**And a second line no input could reach, found by that review.** The ask-15 rule recognised an
entry by `"ask 15, 2026-11-23"` and then asked whether `"2026-11-23"` was missing -- which it
never could be. Worse than dead: an ask-15 reason that had lost its date was not reported, it was
skipped, so it left the rule's attention altogether. The marker is now `"ask 15"` alone and the
date is required; measured when it changed, both markers select the same eleven entries, so
nothing about the real table moved. Two controls now cover that branch and the
still-published one.

## What this does not establish

* That the rules are **right**. They are the rules this project decided on; the controls say each
  one can object and does not object to everything.
* Anything about the real selection on a machine without the frame. The six real-data tests still
  skip there, and still carry the only statement about the published 539 / 265 / 26.
* That the frame itself is correct. `fixtures/published` and `data/triangle/` are both gitignored
  build outputs, which the ask-27 review recorded as reproducibility debt (F9) and nothing here
  repays.
