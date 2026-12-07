---
name: project-phase1-s3-nobody-could-run-the-tests
description: "2026-12-07: ask-27 F9 measured at last -- in a fresh clone of this repository the suite ran ZERO of its 2,289 tests, because one module read a gitignored build output at import and aborted collection. Repaired: 2,221 pass in a fresh checkout, nothing fails"
metadata:
  type: project
---

# Nobody could run the tests

**2026-12-07.** Ask-27 finding F9 was recorded on 2026-12-01 and filed as "pre-existing debt":

> "Everything needed is committed" needs a qualification. `v2/spikes/g3-render/fixtures/published`
> is gitignored, and the page, the runner and the record tests all read it. The generators are
> tracked, which is not the same as the inputs being present in a fresh checkout.

That is true, measured, and much too gentle. **The number nobody had was the point**, because a
skip reads like a pass (ledger 74): a suite that reports 2,265 passing here and quietly skips a
hundred tests elsewhere is not the suite a reviewer or a second machine is running.

`scripts/measure_the_suite_in_a_fresh_checkout.py` holds the gitignored inputs aside by **rename**
-- never delete -- runs the suite, groups the skips by their own reason, and puts everything back
in a `finally`.

## The answer, and it is not "some tests skip"

| | tests that ran | passed | skipped | failed | errors |
|---|---:|---:|---:|---:|---:|
| as the repository stands | 2,289 | 2,265 | 24 | 0 | 0 |
| **a fresh checkout, before today** | **0** | **0** | 0 | 0 | 1 |
| a fresh checkout, after today | 2,279 | 2,221 | 58 | 0 | 0 |

**Zero.** Not "fewer". `tests/test_drawn_pixel.py` resolves the layer under test at import time:

```python
STEM = wire.opening_layer(manifest())["id"]
```

`manifest()` reads `fixtures/published/manifest.json`, which a fresh clone does not have, so the
import raised `FileNotFoundError` during **collection** -- and a collection error is not a skipped
test. pytest prints `Interrupted: 1 error during collection` and runs nothing at all. One line in
one file, and **everybody who cloned this repository got a suite that would not start.** The line
was added on 26 November for a good reason (ask 26: stop a third copy of the layer stem drifting
from the page), and it has been taking the suite down ever since.

A module-level `pytest.skip(..., allow_module_level=True)` is the repair. Then the run reaches the
rest of the suite, and **five more tests failed rather than skipped** -- `test_browser_conformance`,
`test_export_published`, `test_placement_rerun` and two in `test_wire`, every one of them reading
the bundle with no existence check while its neighbours in the same file had one. A failure tells
somebody who has just cloned the repository that the code is broken. Five `skipif` decorators, and
the fresh-checkout run is **2,221 passed, 58 skipped, nothing failed, nothing errored**.

## Three things found by running it rather than by reasoning about it

**The restore was defeated by the suite itself.** The first run held `v2/data` aside, and the suite
recreated `data/layers` and `data/triangle` while it was gone -- something does
`mkdir(parents=True, exist_ok=True)` at import. The rename back found the name taken, refused, and
left 3 GB under the aside name. Nothing was lost, the refusal said exactly which command would undo
it, and the restore now removes an empty tree -- a directory with no FILE at any depth, removed
bottom-up -- and still refuses anything else.

**My own guard caught 14 MB of cruft.** I listed `files/` as a gitignored input because
`.gitignore` says `files/`, and the guard answered that it is **TRACKED**: `git check-ignore`
reports a path as ignored only if it is not already tracked, and three `osmfinder` parquet outputs
under `v2/files/` were committed before the ignore rule existed -- 14 MB, referenced by no code, no
document and no experiment record in this repository, not even by their slice ids. An ignore rule
does not untrack what is already tracked. **Ask 31** asks whether to untrack them.

**The syntactic guard I wanted does not work, and the measurement said so.** A rule like "no test
module may read a file at import" sounds like the obvious tripwire. Measured: **0 of 61 test
modules** read anything at import by that rule, including the one that aborted the suite -- because
its read sits behind a call to a local helper, one level of indirection from the module body. An
AST rule cannot see it without evaluating it. So the guard for this class is the measurement
itself, run by hand, and saying that is better than shipping a rule that passes on the defect it
was written for.

## What it does not establish

That a fresh clone can **rebuild** these inputs. Holding them aside measures what the suite does
without them; it says nothing about how long the generators take, whether they need the network, or
whether a pinned Overture release is still downloadable. The 58 skips name their own reasons, and
four of them say "run `scripts/export_published_layers.py`" -- which needs `data/layers`, which
needs a graph build. That chain is still unmeasured.

## Why this one stings

Everything about this project's method says the same thing: a guard never shown to fail is
decoration, a skip reads like a pass, a figure must say what it counts. **And the suite those rules
are enforced by could not be started by anyone but me, for eleven days, and no number anywhere
said so.** The debt was recorded, correctly, in a sentence that made it sound like a
reproducibility footnote. The measurement took forty minutes.

Suite 2,265 passed / 0 failed / 0 errors / 24 skipped, of 2,289 collected, by
`scripts/suite_counts.py`. Fresh checkout: 2,221 passed / 0 failed / 0 errors / 58 skipped, of
2,279. Record: `docs/experiments/s3-18-the-suite-in-a-fresh-checkout.json`.
