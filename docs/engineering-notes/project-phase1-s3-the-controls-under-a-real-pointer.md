---
name: project-phase1-s3-the-controls-under-a-real-pointer
description: "2026-12-02: the G3 render spike's six controls pressed with real browser input events instead of scripted clicks, the two instrument errors that found in my own run, and the six mutations that prove the pass can fail"
metadata:
  type: project
---

# The controls, pressed by a pointer rather than by a script

**2026-12-02.** The debt both placement records name: *"THIS SPOT, Polygonize and Auto-bench are
not touched by this run."*

## Why it mattered

Every state change this project had recorded was made by script. `render_bundle_headless.py`
ticks criteria with `checkbox.click()` and assigns `slider.value`; the two placement runs moved a
real pointer, but only to hover. That is not a quibble about purity:

* The ask-25 review found an `Unmute` button that `btn.click()` pressed happily while
  `pointer-events: none` stopped a household pressing it at all. Ledger 71.
* The ask-27 review found a licence link whose click was cancelled while every geometric
  measurement said it was reachable. Finding F4.

A control that answers to a script and not to a person is a control nobody has tested.

## What was pressed, and what each press had to show

`scripts/press_the_controls_with_a_real_pointer.py` asks the browser's own hit test what is at each
control, presses it with `Input.dispatchMouseEvent`, and then reads **the page's own surface** --
never its internals -- to see whether the control did the thing it is for.

| control | what had to happen | happened |
|---|---|---|
| Polygonize | the polygon's area and total time appear, and Clear becomes pressable | yes |
| Clear polygon | those figures go back to their dash, and Clear disables itself | yes |
| a criterion's checkbox | the criterion ticks and its row stops reading as off | yes |
| the slider of **that same criterion**, dragged | the minute changes and the panel shows the new one | yes |
| Auto-bench | its button goes disabled while it runs, comes back enabled, and the samples window is full at the end -- from 6 of 20 | yes |
| Reset | every criterion and every minute is back to the value the page opened with, element by element | yes |

`docs/experiments/s3-16-the-controls-under-a-real-pointer.json`, which also carries a digest of
the five files the page is made of, so a record cannot be quoted for a page that has changed.

## The two instrument errors, both found by my own tests

**A field I read did not exist.** The run reported `Auto-bench DID NOTHING`. It had: I was reading
`st-repaint` and `st-worker`, and the page's ids are `st-total` and `st-compute`. The lookups
returned null, null read as blank, and blank read as "the control did nothing". A missing field
and an empty field are not the same reading, and only one of them is about the control. The script
now lists every id it depends on and refuses to run if the page lacks one -- including, since the
2026-12-02 review, the per-row `val-*` fields that are built from the manifest and were left out
of a list described as every id it reads.

**And then a condition that was already true.** With the ids corrected, the pass went green -- and
it should not have. It waited for the median timings to stop being blank, and they had stopped
being blank three steps earlier, when ticking a criterion and dragging a slider each caused a
recompute. The condition was satisfied **before the button was pressed**, so Auto-bench was
recorded as working without having done anything. What the button is for is twenty timed changes,
so the condition became the samples window filling: 6 of 20 before the press, 20 of 20 after.
*(Which is still not twenty changes -- the window caps at twenty, so fourteen would do it. The
review's finding 5, below.)*

Both are the same mistake with the before-state, which is [[feedback-verify-the-shape-of-the-risk]]
instance 73.

## And then the review found five more, in the same file, the next day

[2026-12-02-controls-on-the-controls-review-findings.md](../reviews/2026-12-02-controls-on-the-controls-review-findings.md).
All five are repaired and the run was taken again; the table above is the repaired run.

* **Two of the six controls never asked the browser anything.** The hit test was computed for the
  four buttons. For the criterion checkbox and the slider the script passed a dict it had built
  itself -- `the_pointer_reaches_it: true, pointerEvents: "auto"` -- straight into the record. A
  slider under `pointer-events: none` would have been recorded as reached and inert, which is
  ledger 71 inside the guard written to catch ledger 71. One `hit()` helper now serves every
  control, and the row's checkbox and slider carry real readings.
* **A full samples window is not twenty changes.** `app.js` keeps the window at twenty by
  shifting the oldest out, so from 6 it takes fourteen -- and a loop bound of fourteen would have
  satisfied both the run and the record test. Instance 73 again, in the file instance 73 came
  from. The condition is now three things: the window must start unfull, the button must go
  disabled and come back, and the window must be full at the end.
* **Reset was checked against the wrong state.** It accepted any change from `opening`, a name
  reassigned after each of the five earlier steps, plus "not everything checked" -- so `resetAll`
  assigning `checked = false` would have passed, while a comment beside it claimed the comparison
  was against the state the run started from. The opening state is now read once, before anything
  is pressed, and the comparison is element by element.
* **`REQUIRED_IDS` was not every id the script reads.** The per-row `val-*` fields are built from
  the manifest and were not in the list. They are checked now, per row, against the rows the page
  actually built -- which is also a check that it built any.
* **Nothing tied the record to the page.** Changing a button's stylesheet left every historical
  assertion in place, describing a page that no longer existed. The record carries the page's
  digest and the test recomputes it, which is also what R10 and R16 of the ask-27 review asked
  for.

## The guards, and which can see what

* `tests/test_browser_conformance.py -k "wired or real_pointer_pass"` reads the markup and
  `app.js` and checks each button, **the name `app.js` holds it under**, and the handler it must
  be wired to -- all three, because with only the id and the handler the listener could be
  attached to any element and the test still passed. Cheap, in the suite, and blind to everything
  else.
* The browser pass is the one that can see `pointer-events: none`, something drawn over a button,
  or a control that changes the wrong thing.
* `tests/test_controls_under_a_real_pointer.py` pins the record, and **recomputes each verdict
  from the before and after the record saved** rather than reading the `did_it_happen` written
  beside them -- ask-27 review finding F2, applied before it could be made again.
* `scripts/control_real_pointer_presses.py` breaks it on purpose: six rows, four of them caught by
  the browser alone, one -- removing Clear's handler -- caught by **both** the tripwire and the
  browser, and one, rewording a button's label, that neither may object to, because what a
  control is called is a product decision. *(The row for the transparent overlay covers the whole
  action group rather than one button, and the Clear row was described here as caught by the
  tripwire alone, which the review corrected.)*

## What this does not establish

* Anything about how long any of it takes. `docs/experiments/g3-rendering.md` answers that; this
  asks whether pressing a control does anything at all.
* Anything about touch, or about a phone. One desktop Chrome, mouse events, devicePixelRatio 1.
* ~~Anything about the keyboard, which is a separate question and has not been asked.~~ **Asked
  the same day:** [[project-phase1-s3-nobody-had-pressed-tab]]. Every control is reachable by Tab
  and operable by key, and ten sliders were announcing nothing.
* That the polygon is correct. Its area and validity flag are read as evidence that polygonizing
  ran, not checked against the mask.
