---
name: project-phase1-s3-nobody-had-pressed-tab
description: "2026-12-02: the render spike driven by keyboard alone for the first time -- every control reachable and operable, focus visible everywhere, and eleven of thirty-one tab stops with no accessible name, since repaired in three lines"
metadata:
  type: project
---

# Nobody had pressed Tab

**2026-12-02.** Every state change this project had recorded was made by a script, and then by a
mouse: `press_the_controls_with_a_real_pointer.py` answered *can a person press this?* with
`Input.dispatchMouseEvent` after the ask-25 review found an `Unmute` button that a scripted click
pressed happily while `pointer-events: none` stopped a household pressing it at all (ledger 71).

That left the other half untouched. `CLAUDE.md`'s first line says the audience is
**non-tech-savvy users**, and some of them do not use a mouse: a tremor, a trackpad they cannot
aim, a screen reader. **No measurement this project holds was of the page they get.** The pointer
record said so itself, in its own list of what it does not establish: *"anything about the
keyboard, which is a separate question and has not been asked."*

`scripts/reach_the_controls_with_a_keyboard.py` asks it.
`docs/experiments/s3-17-the-controls-under-a-keyboard.json` is the record.

## What it does

Walks the tab order from a clean load, naming every stop, then operates each control with the key
its role implies -- arriving at every one **by tabbing**, never by `el.focus()`, because arriving
is half of what is being tested. Three questions a pointer run cannot ask:

1. **Is the control in the tab order at all?** A control reachable only by mouse is not a control
   for the people this product names first.
2. **Does the stop say what it is?** Measured as the accessible name the browser would compute:
   `aria-label`, then `aria-labelledby`, then the associated `<label>`, then the element's own
   text, then `title`. An input's own text content is never its name.
3. **Can you see where you are?** Measured in pixels. The focused control is screenshotted, focus
   is dropped, the same box is screenshotted twice more, and the difference is counted. A box that
   differs from itself means the page was repainting, and that stop's verdict is withheld rather
   than invented.

## What it found

**Thirty stops in the document, then focus leaves and the order cycles.** The map canvas is first
(MapLibre gives it `tabindex="0"` and the name "Map"), the OpenStreetMap credit link second --
which answers a question ask 27 left open, since the credit moved below the map -- then ten
criterion rows as checkbox-then-slider pairs, then Polygonize, Auto-bench and Reset, then the
page's four diagnostic elements.

| question | answer |
|---|---|
| every control reachable by Tab | **yes**, all six |
| Space on a checkbox | ticks it, and the row stops reading as off |
| ArrowRight on a slider | one minute more, and the figure beside it follows |
| Enter on Polygonize | the polygon's area and total appear |
| `Clear polygon` | **not in the tab order at load**, correctly: it is `disabled` until there is a polygon. It joins the order as soon as Polygonize has run, and Space clears it |
| Enter on Auto-bench | the button goes busy and the samples window fills |
| Enter on Reset | every criterion back to its opening value |
| ArrowRight on the focused map | pans east, 0.1635 degrees of longitude per four presses, latitude unchanged |
| focus visible at every stop | **yes**, measured against each control's perimeter |
| **a name at every stop** | **no. Eleven of thirty-one have none** |

Two negative controls, so a key is not credited with something another key did: **Enter on the
focused map moves nothing**, and **ArrowRight on the focused Reset button changes no criterion**.

## The defect: ten sliders that announce nothing

`th-0` through `th-9`, the threshold sliders, have no accessible name. The markup is

```html
<input type="checkbox" id="en-3">
<label class="name" for="en-3">Park, walk</label>
<span class="val" id="val-3"></span>
<input type="range" id="th-3" min="1" max="60" step="1">
```

The label belongs to the checkbox. The slider has no `<label>`, no `aria-label`, no
`aria-labelledby` and no `aria-valuetext`, so a screen reader announces "slider, 20" -- no
criterion, no unit, and a bare number whose meaning is in a `<span>` nothing connects to it. The
visible text says `<= 20 min`; the accessible name says nothing at all.

**Half the controls a household actually adjusts are the sliders.** Ten of the thirty stops are
these, and `textarea#results` makes eleven unnamed.

### Repaired, and the record is green

Three lines. The row's label takes an id, the slider points at it with `aria-labelledby`, and
`sync()` -- which already writes `<= 20 min` into the span whenever the value moves -- also sets
`aria-valuetext` to `20 minutes or less`, because a name without a unit still announces a bare
number. The `<span>` holding the visible figure is wired up as `aria-describedby`. The diagnostic
textarea takes an `aria-label`.

Re-measured: **thirty-one stops, none without a name, none without visible focus, and nothing
withheld.** A reader now announces `Park, walk, slider, 20 minutes or less`.

The guard asks for the spoken value too, not just the name, and `tests/test_browser_conformance.py
-k slider_is_named` catches a half-finished edit in a second without a browser.
`scripts/control_keyboard_reach.py` breaks the page on purpose, and **all seven rows behaved as
recorded**:

| mutation | tripwire | browser |
|---|---|---|
| Polygonize given `tabindex="-1"` | missed | **caught** |
| the focus ring hidden with `outline: none` | missed | **caught** |
| MapLibre's `keyboard` handler turned off | missed | **caught** |
| the sliders' `aria-labelledby` removed | caught | caught |
| the sliders' `aria-valuetext` removed | caught | caught |
| the label's id removed, so the name points at nothing | caught | caught |
| a criterion's label reworded | missed | missed |

The first three are why the browser pass exists, and the last is why the table is worth anything:
what a control is **called** is a product decision, and a table where every row is caught cannot
tell a guard from an alarm.

**The pair that separates this pass from the pointer pass:** `pointer-events: none` is invisible
to a keyboard, and `tabindex="-1"` is invisible to a pointer. Each pass has a row the other
cannot see, which is the argument for keeping both.

The prototypes under `v2/spikes/g5a-protos/` have no range inputs and already carry `aria-label`
on their map and their controls, so the defect was this page's alone.

## Two instrument errors, both found by its own first runs

**The stop key conflated three elements.** Keyed on the tag alone, the page's three `<summary>`
elements read as one, the walk reported a cycle at stop 28, and the last three stops -- including
two of the three focusable anchors -- were never seen. A dedup key has to be unique per element;
the box is in it now.

**And the focus threshold encoded the wrong shape.** It was a fraction of the control's area, at
half a percent, and the first run failed the MAP on it: the canvas's ring painted 4,026 pixels,
which is a complete one-pixel ring around a 1184x825 box (perimeter 4,018) and 0.4% of its
992,936-pixel area. A focus indicator is a ring, so its pixel count grows with the perimeter and
an area threshold is strict on big controls and loose on small ones. The floor is half a ring now,
and the measured value for each stop is in the record either way.

## What this does not establish

* **Nothing about a screen reader.** The accessible name is what the browser computes and is
  checkable; whether NVDA or VoiceOver reads a row sensibly is a reading test, not a measurement.
* **One viewport, 1600x1000.** The panel is beside the map here and below it on a narrow window,
  which may change the tab order.
* **The tab order is recorded, not judged.** Whether checkbox-then-slider-then-checkbox is a
  surprising order for a household is not a thing this can measure.
* **Nothing about a focus trap inside the map.** MapLibre's canvas takes the arrow keys; whether
  every one of its own interactions is reachable is a separate question.
