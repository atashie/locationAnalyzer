---
title: "Review findings, 2026-12-01: the guards were weaker than the fix, and one of my facts was wrong"
date: 2026-12-01
status: findings committed before any repair, per the standing rule
---

# What the review found

Target: `8147e77`, the ask-24a repair. Prompt: `9acb776`, committed first. Raw reply:
[[2026-12-01-criterion-off-state-codex-raw]].

The four-line presentation change survived. **Everything I built to assert it did not.** I asked
for the machinery to be attacked and it was, and separately Codex refuted a statement of fact in
my own commit message.

Every verdict below was re-run here before being credited, because the review ran read-only and
said so: its browser outcomes are inferred from source and specification, not measured. Two of its
claims do not reproduce.

## 1. My file guard has seven reproduced false passes. CONFIRMED, mine to answer

Each line below was **appended** to the stylesheet, leaving the real rule in place, and the two
pytest assertions still passed while Chrome renders the defect:

| appended to `styles.css` | both file tests | why it gets through |
|---|---|---|
| `.layer.off .name { /* } */ color: #ffffff; }` | **pass** | the brace inside the comment ends the rule for my walker; the rest becomes a rule with an empty selector, and the `.layer` filter never looks at it |
| `:root { --muted: #ffffff; }` | **pass** | `_css_variables` returns on the **first** `:root`; the browser applies the last |
| `.layer.off .name { opacity: .1; }` | **pass** | nothing reads opacity |
| `.layer.off .name { color: #fff; }` | **pass** | my regex matches six hex digits, not three |
| `.layer.off .name { color: white; }` | **pass** | named colours are not matched |
| `.layer.off .name { text-decoration: LINE-THROUGH; }` | **pass** | CSS keywords are case-insensitive; my substring check is not |
| `.layer.off .name { content: "}"; text-decoration: line-through; }` | **pass** | a brace inside a string, same as the comment |

Two more are **false failures**, which block work rather than ship a defect, and both are real:

* `.layer.off .name { background-color: #ffffff; }` fails the contrast test, because `color\s*:`
  matches the tail of `background-color`.
* `.layer.offstage .name { ... }` is treated as an `.off` rule, because the selector test is a
  substring match. Codex claims this one is a false *pass*; it is not, in either direction I
  tried. **NOT REPRODUCED as stated**, though the underlying sloppiness is real.

The honest summary of the walker: **a stylesheet is not text, and my test pretended it was.**
Brace depth is not a CSS parser. Comments, strings and attribute selectors all carry braces, and
each one shifts every rule after it.

## 2. The browser guard caught the one I ran end to end. CONFIRMED, and it is the lesson

I took the sharpest payload and ran it through both guards and a real Chrome:

```css
.layer.off .name { color: var(--muted); /* } */ text-decoration: line-through; }
```

* pytest: **both tests pass.** The readable colour sits before the fake brace and satisfies the
  contrast assertion; the strikethrough lands after it, in a rule my walker labels with an empty
  selector.
* `render_bundle_headless.py`: **exit 1**, naming nine struck `label.name` elements.

So the layered defence did its job, and the layer that held is the one reading what the browser
computed. That is the finding worth keeping: the text check is a tripwire for a naive
reintroduction, nothing more, and the assertions that mean anything belong where the answer is
computed rather than parsed.

## 3. `_off_class` does not establish what I said it does. CONFIRMED

It collects source spellings of `classList.toggle('…')`. Codex reproduced both tests passing
after changing **only** the reset call site to `toggle("disabled", !on)` with double quotes, to a
template literal, to `classList.add`, and after deleting the sync's toggle outright or reversing
its condition. One recognised toggle anywhere in the file satisfies the set; the other call site
is then unconstrained, which is exactly the half-finished rename the test was written to catch.

Two details I did not know and checked: `classList.toggle` takes **one token** and throws on a
space, so `toggle('off disabled', !on)` is a runtime error my test would accept; and
`toggle('off', 'disabled')` does not toggle two classes — the second argument is a force value,
truthy, so it always adds. A regex scoped to `row` would still miss the `.closest('.layer')`
receiver. Codex's conclusion is right: this wants behaviour, not text.

## 4. Claims in my commit message that outrun the evidence. CONFIRMED

* **"the stylesheet edit disturbed nothing the map does"** is not what I measured.
  `COUNT_JS` thresholds a fixed crop — 72% of the screenshot width, not the measured map
  rectangle — and reduces it to one integer. Equal counts permit a translated mask, swapped
  regions or compensating changes. The defensible sentence is the narrow one: *the thresholded
  blue-pixel counts in three sampled states were unchanged.*
* **"every one of those assertions was watched to fail"** happened, and nothing in the repository
  can show it. `control_24a.py`, `control_onscreen.py` and `probe_offstate.py` live in a session
  scratchpad, one cleanup away from gone, and `CLAUDE.md` already says anything needed to rebuild
  an artifact is committed alongside it. A control that cannot be re-run is an anecdote.
* **"18 struck elements is nine rows times two"** is consistent but unproven by the guard, which
  prints a count and one example. It cannot show the elements were spread over nine distinct rows.

## 5. The browser guard's own gaps. CONFIRMED, not all worth closing

* `line !== 'none'` reports an **underline or overline** as a strikethrough. Wrong word, real
  misreport.
* It runs once, on cold load. `resetAll` is never inspected, and that is the second call site.
* "Rows on screen" counts DOM matches, so hidden, transparent or offscreen rows satisfy it, and
  two surviving rows satisfy the `< 2` floor while eight criteria vanish.
* `allClickable` reads `!input.disabled`. A checkbox inside a disabled `fieldset` reports
  `disabled === false` while being inoperable; `:disabled` is the matcher that knows.
* It reads no colour at all, so every construction in finding 1 evades it too.
* `::selection { color: #fff; background: #fff }` is missed by both guards. Reproduced. Minor:
  it only afflicts selected text.
* Decoration propagates down the box tree rather than by inheritance, so an ancestor outside
  `#layers .layer` could paint a line that no descendant's computed value reports. Codex did not
  reproduce this against the current flex layout and neither did I. **Suspicion, recorded.**

## 6. My "dead CSS" claim was false. CONFIRMED, and it was my own verification failure

I wrote, in the commit message and in the note, that `spikes/g5a-protos/shared.css:234` —
`.card.state-off .card-title { text-decoration: line-through; }` — is dead because *nothing in
that spike ever adds `state-off`*. It is live. The chain, which I read myself after being pointed
at it:

* `shared.js:293` — `cardStatus` returns `'off'` when `c.off`;
* `shared.js:703` — `var cls = 'card state-' + st + …`;
* `shared.js:1036` — the `toggle` action sets `c.off = !c.off` and re-renders.

**I grepped for the literal `state-off` and concluded absence.** The class is built by
concatenation, so no grep for the whole name could ever have found it. The same trap is finding 3
in this very review, one file away, and I walked into it while writing the review prompt that
asked about it.

That changes what the prototype is: not a stale rule, but the same defect the owner ruled on
this morning, live, in a second place, reached by an action labelled *removes from region*. The
semantics differ enough that it is a decision rather than a consequence, so it goes to the owner
rather than into this repair.

## 7. What the review got right that cost nothing, and what it cleared

* **The contrast arithmetic is correct.** Codex's independent figures agree with mine to ten
  digits: `#6b6b70` on `#ffffff` is 5.3000746073:1, `#1d1d1f` on `#ffffff` is 16.8299723514:1.
  It adds `#6b6b70` on `#f7f7f5` = 4.9410958954:1, which also clears the floor. The 0.03928
  constant in older WCAG wording changes nothing at eight bits.
* **4.5:1 is the right floor**, and the inactive-control exception does not apply, because an
  unchecked but operable checkbox is not an inactive control.
* **`--panel` is the real background**; asserting against `--bg` as well is an extra constraint,
  not evidence about this element.
* **No WCAG 1.4.1 regression is demonstrated.** The visible native checkbox is a non-colour cue
  and `app.js:566` associates the label with it, so the defence I gave holds — with a limit worth
  writing down: in forced-colors mode the authored grey is overridden entirely, and the checkbox
  is then the only thing left carrying the state.
* **The rename is complete.** Nothing else in `card.js`, `worker.js`, the selftests,
  `make_review_page.py` or tracked scripts depends on the old class. `ROWS_JS.disabled` is
  `input.disabled`, the DOM property, and no Python consumer reads it as the class.
* 200% zoom and the label/checkbox association at that size are unexamined by anything.

## What I am repairing, and what I am not

Repairing now:

1. Move the assertions that mean something **into the browser**, where `getComputedStyle` answers
   instead of a regex: computed colour and contrast per row element, decoration by its actual
   value, the distribution across rows, `:disabled` rather than the property, and the state after
   `resetAll` as well as on cold load.
2. Keep the file checks as an explicit tripwire and close the cheap holes anyway: strip comments
   and strings before walking, refuse a stylesheet whose braces do not balance, match
   `line-through` case-insensitively, let the **last** `:root` win, and anchor the colour property
   so `background-color` stops matching.
3. Commit the control scripts, so "watched to fail" is a command rather than a claim.
4. Correct both overreaching claims in the notes, and the false dead-CSS claim.
5. Ledger instance 69, two rules: a grep for a literal is not a search for a constructed name, and
   a stylesheet is not text.

Not repairing:

* A real CSS parser, or a JavaScript parser for the toggle sites. The browser is the parser, and
  it is already in the loop.
* `::selection`, and the ancestor-propagation suspicion. Recorded above; neither has a household
  consequence I can state.
* `spikes/g5a-protos` — the owner's call, raised as an ask.
* 200% zoom, which needs the reading test with a person that this project has owed for weeks.
