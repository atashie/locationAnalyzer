---
title: "Codex raw reply, 2026-12-01: the criterion off state, and the guards I wrote for it"
date: 2026-12-01
status: raw, unedited; my assessment is in the findings file beside it
---

Model `gpt-6.1-sol`, read-only sandbox. Prompt committed first in `9acb776`. Reproduced before
crediting; the reproductions are in the findings file, including the two claims that did not
reproduce. Pasted unedited, including the parts I think are wrong.

**Codex states its own limit up front and it matters:** the sandbox was read-only, so every
browser outcome in this reply is inferred from the probe source and the CSS specifications rather
than measured in Chrome. I ran the browser side myself.

---

I found reproducible false passes in both file tests, substantial gaps in the browser guard, and a false claim about the prototype’s “dead CSS.”

I reviewed `8147e77`; the four implementation/test files match the current checkout. Both added tests pass under pytest. I also executed their exact functions against mutations held in memory. **Browser outcomes below are inferred from the probe’s code and CSS specifications, not newly measured in Chrome.** This session is read-only, so I did not run the render script or modify files.

**1. The contrast guard can pass with invisible labels. [P2]**

Look at [test_browser_conformance.py:320](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:320) and [the colour extraction at line 399](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:399).

Each of these additions leaves **both file tests passing**, reproduced:

```css
.layer.off .name { color: white; }
.layer.off .name { color: rgb(255 255 255); }
.layer.off .name { color: #fff; }
.layer.off .name { opacity: .1; }
:root { --muted: #ffffff; }
```

The first three are unsupported colour syntaxes; the existing readable declaration supplies enough evidence for the test. Opacity is ignored. The last construction works because `_css_variables` returns immediately after the **first** `:root` block, whereas the browser applies the later override.

[DECO_JS:223](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/render_bundle_headless.py:223) reads no colours, opacity, filters, or backgrounds. These constructions therefore evade its assertions too.

There are additional extraction errors:

- `.layer.offstage .name` satisfies the substring test for `.layer.off`. Replacing the real selector with that selector leaves both tests passing, reproduced, while no actual off row matches it.
- A harmless `.layer.off .name { background-color:#ffffff; }` makes the contrast test fail, reproduced: `color\s*:` matches the suffix of `background-color`.
- The test examines declarations independently of specificity, inheritance, `!important`, selector applicability, and local custom-property overrides.

The arithmetic is sound; the selection of inputs is not.

**2. `_off_class` does not establish agreement between the two call sites. [P2]**

At [line 330](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:330), the result is a set of particular source spellings—not an inventory of row-state operations.

I reproduced both tests passing after:

- Changing only reset’s toggle to `toggle("disabled", !on)`.
- Changing that call to a template literal, a computed string, or `classList.add('disabled')`.
- Deleting the checkbox sync’s toggle entirely.
- Reversing the sync condition to `checkbox.checked`.
- Changing reset to `toggle('off disabled', !on)`, which would throw when executed.

The last construction is important: `toggle` accepts **one token**, not multiple classes. A space-containing token throws. Conversely, `toggle('off', 'disabled')` does not toggle two classes: its second argument is a truthy force value, so it always adds `off`. That construction also passes the tests.

For the requested variants:

| Change | File-test behaviour |
|---|---|
| One call uses double quotes, template literal, variable, or add/remove | Passes while the other recognised toggle remains |
| Both calls use only those forms | Fails for no recognised toggle |
| One toggle moves into `card.js` | Passes; remaining toggle supplies the set |
| Both move into `card.js` | Fails unless some recognised occurrence remains |
| A comment contains `classList.toggle('off')` | Counts as evidence |
| An unrelated single-quoted toggle adds another class | Fails, reproduced with `expanded` |
| An unrelated toggle uses double quotes | Is ignored |

Scoping the regex to `row` would reduce noise but miss the existing `.closest('.layer')` receiver and future aliases. Another regex will not resolve this reliably.

The stronger guard is behavioural: for every manifest row, verify checkbox state against row state at load, after label/checkbox interaction, after scope exclusion, and after reset. If source inspection remains necessary, use a JavaScript parser and an explicitly identified state-setting function.

**3. `_css_rules` loses declarations on valid CSS. [P2]**

The failure starts at [line 306](C:/Users/arikt/documents/github/distanceFinder/v2/tests/test_browser_conformance.py:306): every brace is structural, including braces inside comments and strings.

With the original stylesheet retained, I appended these inputs:

| Input | Actual result |
|---|---|
| `.layer.off .name { /* { */ text-decoration:line-through; }` | **False pass** |
| `.layer.off .name { /* } */ text-decoration:line-through; }` | **False pass** |
| `.layer.off .name { content:"}"; text-decoration:line-through; }` | **False pass** |
| Same with `content:"{"` | **False pass** |
| `.layer.off .name[data-x="{"] { text-decoration:line-through; }` | **False pass**; selector must match an element to cause a visible defect |
| Same attribute selector with `"}"` | **False pass**, same qualification |
| `.layer.off .name { /* never line-through */ color:var(--muted); }` | **False failure** |
| Nested `@media` containing `@supports` containing the strike rule | Correctly fails |
| Minified equivalent | Correctly fails |

A particularly useful combined construction is:

```css
.layer.off .name { /* } */ color:#ffffff; }
```

**Both file tests pass**, reproduced. Chrome ignores the comment and applies white text; DECO checks no contrast.

Nested `@media` and `@supports` are not themselves broken by the walker. It does, however, discard their conditions, so it can reject a rule that never applies. It also mishandles ordinary CSS nesting: declarations before a nested block can become part of the supposed nested selector and escape inspection.

This needs a CSS tokenizer/parser, not merely brace depth.

**4. Which guard catches each visual regression**

Here “browser” means the automated DECO assertion, not a person inspecting its saved PNG. Assume the change applies during cold-load inspection; later states have weaker coverage.

| Construction | File check | Browser check |
|---|---|---|
| Low opacity or a filter reducing readability | Misses | Misses |
| Gradient drawing a line across text | Misses | Misses |
| Border positioned across the text | Misses | Misses |
| Ordinary border-bottom | Misses | Misses—but that is normally an underline, not a strike |
| `::before`/`::after` drawing a line using positioning/background/border | Misses | Misses |
| Pseudo-element with literal `text-decoration:line-through` in a `.layer` selector | Catches | Misses the pseudo-element |
| Ordinary shorthand containing literal `line-through` | Catches | Catches on enumerated elements |
| `LINE-THROUGH`, escaped keyword, or `var(--strike)` defined outside a `.layer` rule | Misses | Catches on enumerated elements |
| Direct strike in another loaded stylesheet | Misses | Catches |
| Direct strike injected by `app.js` before inspection | Misses | Catches |
| Strike introduced after inspection | Depends on source spelling/location | Misses |
| Low-contrast text in another stylesheet or runtime injection | Misses | Misses |
| `.layer.off .name::selection { color:white; background:white; }` | Misses, reproduced | Misses |
| Literal strike in `.layer … ::selection` | Catches text | Does not inspect selection styling |

Selection foreground/background is a valid concern. Selection text-decoration support varies by browser, so I would not claim that particular visual strike without a Chrome experiment. The specification distinguishes highlight styling from the originating element’s styles. [CSS highlight styling](https://www.w3.org/TR/css-pseudo-4/#highlight-styling).

Another candidate is decoration propagated from an ancestor outside `#layers .layer`. Decorations propagate through the box tree rather than ordinary inheritance, so descendants’ computed values need not describe all painted decoration. **I have not reproduced that against this page’s current flex layout; treat it as a browser-test candidate.** [CSS text-decoration propagation](https://drafts.csswg.org/css-text-decor/#line-decoration).

The browser guard has further concrete scope problems at [line 408](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/render_bundle_headless.py:408):

- It runs once, before the subsequent interactions, and never exercises reset.
- “Rows on screen” means DOM matches. Hidden, transparent, or offscreen rows count.
- Two surviving rows satisfy the guard even if most criteria disappeared.
- `allClickable` tests only `!input.disabled`. It does not establish visibility, hit testing, keyboard access, or working event handlers.
- A checkbox inside a disabled fieldset can have `input.disabled === false` while being effectively disabled. Use `:disabled` for that distinction, followed by actual interaction checks. [HTML disabled controls](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#enabling-and-disabling-form-controls:-the-disabled-attribute).
- `line !== 'none'` rejects underlines and overlines too, while reporting them as strikethroughs.

The control proves that reading an explicitly decorated span works. It does not validate collection coverage, state coverage, effective clickability, or visual readability.

**5. Contrast numbers and accessibility**

Your `_contrast` matches the current WCAG sRGB formula, including coefficients and threshold. Older WCAG wording used `0.03928`; that difference does not change these eight-bit colour calculations. [WCAG relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance).

My independent results are:

| Foreground | Background | Ratio |
|---|---|---:|
| `#6b6b70` | `#ffffff` | **5.3000746073:1** |
| `#6b6b70` | `#f7f7f5` | **4.9410958954:1** |
| `#1d1d1f` | `#ffffff` | **16.8299723514:1** |

**4.5:1 is the correct floor** for 14px normal-weight text. An unchecked but operable checkbox is not an inactive control qualifying for the contrast exception. [WCAG contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).

The actual background here is `--panel`: [styles.css:71](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g3-render/styles.css:71) paints it opaquely behind the rows. Checking `--bg` is an extra constraint, not evidence about this element’s present background.

I could not audit a second `probe_offstate` implementation: it is absent from the target tree.

I do **not** find a demonstrated WCAG 1.4.1 regression from removing the line. The visible native checkbox supplies a shape cue, and [app.js:566](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g3-render/app.js:566) associates the label with it. The defence is sound while that checkbox remains visible and recognisable. [WCAG use of colour](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html).

The limits are empirical:

- At 200% zoom, wrapping and checkbox/label association need inspection; the current guards provide none.
- Greyscale preserves the checkbox shape and luminance distinction.
- In forced-colors mode, the authored muted colour is overridden; the class remains, but its intended grey distinction cannot be relied upon. The native checkbox becomes especially important. [CSS forced-colors behaviour](https://drafts.csswg.org/css-color-adjust/#forced-colors-properties).

A second cue is optional robustness, not a proven compliance requirement. A stylesheet-only option within the existing generated-content vocabulary is:

```css
.layer.off .name::after { content: " (off)"; font-size: 12px; }
```

Validate wrapping and accessible-name output if adopting it.

**6. Rename completeness**

I found no additional dependency on the old row class in `card.js`, `worker.js`, `selftest.mjs`, `card_selftest.mjs`, `make_review_page.py`, or tracked scripts. The worker’s “disabled” terminology is about fold participation.

[make_review_page.py:350](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g3-render/make_review_page.py:350) copies the current CSS and JavaScript. That establishes generator behaviour, not that an already hosted artifact was republished.

`fixtures/published/` is gitignored and absent from the commit tree. The local generated fixture text contains no matching class/decorative dependency; those local artifacts cannot establish what existed at the reviewed commit.

`ROWS_JS.disabled` is exactly `c.disabled`. I found no Python consumer treating it as the class; current consumers use `label` and `checked`. Renaming it `disabledProperty` would remove ambiguity, but the more consequential correction is distinguishing that property from effective disabled state.

**7. The measurement claims overreach their evidence**

- **“Every assertion was watched to fail”: unverified history.** Four described mutations do not establish failure coverage for every assertion and branch. An unavailable scratch script prevents checking the mutations, isolation, expected failures, and restoration. That is a reproducibility problem, not proof the runs never happened. Your tracked documentation rule directly applies here.
- **“18 = nine rows × two elements”: plausible and structurally consistent.** Each row contains one `.name` and one `.val`, and the old selector targets both. But the committed script prints only the count and first example. Eighteen alone cannot prove distribution across nine distinct rows or complete descendant coverage.
- **“Unchanged blue counts means nothing the map does changed”: unsupported.** [COUNT_JS:204](C:/Users/arikt/documents/github/distanceFinder/v2/scripts/render_bundle_headless.py:204) reduces a fixed crop to thresholded pixel counts. Equal counts permit a translated mask, swapped regions, changed boundaries, or compensating pixel changes. The crop is 72% of screenshot width, not the measured map rectangle.
- The script does not assert those three historical counts exactly. Its assertions are broad paint/scope/narrowing checks.
- The committed render guard does not measure label contrast or `.val` colour.

A defensible claim is: “The thresholded blue-pixel counts in three sampled states were unchanged.”

**8. The prototype rule is live; the dead-CSS claim is false.**

The execution chain is explicit:

- [shared.js:293](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g5a-protos/shared.js:293): `c.off` produces status `'off'`.
- [shared.js:703](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g5a-protos/shared.js:703): the renderer constructs `'card state-' + st`.
- [shared.js:1036](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g5a-protos/shared.js:1036): the Mute action flips `c.off` and rerenders.
- [shared.css:234](C:/Users/arikt/documents/github/distanceFinder/v2/spikes/g5a-protos/shared.css:234) strikes the resulting title.

I exercised the actual renderer in memory, with a minimal DOM stub and geographic dependency stubbed:

```text
before: ok  class="card state-ok
after:  off class="card state-off
struck target exists: true
```

To confirm visually, open `address-first.html?demo=1` through a local server and click **Mute (removes from region)** on a card.

Leaving another spike unchanged is defensible as scope control. Calling its rule dead is not. Its “removed from the region” semantics may justify a separate design decision, but the commit’s factual explanation must be corrected.
