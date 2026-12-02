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
| that criterion's slider, dragged | the minute changes and the panel shows the new one | yes |
| Auto-bench | the samples window fills to twenty and the medians are shown | yes |
| Reset | the criteria go back to the opening state, **not** to everything on | yes |

`docs/experiments/s3-16-the-controls-under-a-real-pointer.json`.

## The two instrument errors, both found by my own tests

**A field I read did not exist.** The run reported `Auto-bench DID NOTHING`. It had: I was reading
`st-repaint` and `st-worker`, and the page's ids are `st-total` and `st-compute`. The lookups
returned null, null read as blank, and blank read as "the control did nothing". A missing field
and an empty field are not the same reading, and only one of them is about the control. The script
now lists every id it depends on and refuses to run if the page lacks one.

**And then a condition that was already true.** With the ids corrected, the pass went green -- and
it should not have. It waited for the median timings to stop being blank, and they had stopped
being blank three steps earlier, when ticking a criterion and dragging a slider each caused a
recompute. The condition was satisfied **before the button was pressed**, so Auto-bench was
recorded as working without having done anything. What the button is for is twenty timed changes,
so the condition is now the samples window filling: 6 of 20 before the press, 20 of 20 after.

Both are the same mistake with the before-state, which is [[feedback-verify-the-shape-of-the-risk]]
instance 73.

## The guards, and which can see what

* `tests/test_browser_conformance.py -k "wired or real_pointer_pass"` reads the markup and
  `app.js` and checks each button against the handler it must be wired to. Cheap, in the suite,
  and blind to everything else.
* The browser pass is the one that can see `pointer-events: none`, something drawn over a button,
  or a control that changes the wrong thing.
* `tests/test_controls_under_a_real_pointer.py` pins the record, and **recomputes each verdict
  from the before and after the record saved** rather than reading the `did_it_happen` written
  beside them -- ask-27 review finding F2, applied before it could be made again.
* `scripts/control_real_pointer_presses.py` breaks it on purpose: six rows, four of them caught by
  the browser alone, one by the tripwire alone, and one -- rewording a button's label -- that
  neither may object to, because what a control is called is a product decision.

## What this does not establish

* Anything about how long any of it takes. `docs/experiments/g3-rendering.md` answers that; this
  asks whether pressing a control does anything at all.
* Anything about touch, or about a phone. One desktop Chrome, mouse events, devicePixelRatio 1.
* Anything about the keyboard, which is a separate question and has not been asked.
* That the polygon is correct. Its area and validity flag are read as evidence that polygonizing
  ran, not checked against the mask.
