"""A muted criterion card in the G5a prototypes, as a browser draws it. Ask 25.

Why this exists
---------------
`spikes/g5a-protos/shared.css` struck the title of a muted card through, which is the same wrong
signal ask 24a removed from the criteria panel: a line through a name reads as *gone*, and the
card is what a household clicks to bring the criterion back. The badge beside it already says
"Muted - removed from the region (not just hidden)", so the words carry the meaning and the line
only misstated it.

**I reported that rule as dead code, and it is live.** The class is never written down:
`shared.js` builds `'card state-' + st` from a status function, so a search for `state-off` found
the stylesheet and nothing else. That is ledger instance 69, and it is why this check drives the
real page instead of reading either file. It fills the entry form, presses Compute, clicks **Mute**
on a card and asks the browser what the title looks like.

    v2/.venv/Scripts/python.exe scripts/check_prototype_card_state.py

Exit 0 when the muted card reads as off, 1 with every problem printed.

What it asserts, and why each one is here
-----------------------------------------
* **The instrument can see what it is looking for.** A control node carrying a strikethrough and
  a known black-on-white pair is measured in the same call, and its contrast must come out near
  21:1. A blind probe's silence looks exactly like a clean page.
* **Mute really reached the card.** If the click changes no class, every later assertion passes
  for the wrong reason.
* **Nothing is struck through, hidden, faded, filtered, clipped or made unclickable.** Review
  finding R2 found the first version of this file *collecting* `visibility`, `filter`,
  `clip-path` and `pointer-events` and then accepting whatever they said -- so
  `visibility: hidden` on the title, or `pointer-events: none` on the Mute button, passed. Each
  watched property now has a rule, and `btn.click()` is exactly why `pointer-events` matters:
  the scripted transition keeps working while a household cannot press the button.
* **The muted title and the way back stay readable**, against the nearest PAINTED ancestor rather
  than against the card. Review finding C4: a grey background on `.card-head` put the muted title
  on identical grey while this check still read ~6:1 off the card's white.
* **Muted still looks different from applied**, in the badge text and the pressed state as well
  as in colour, and no part exists on one card and not the other.
* **Un-muting puts the same cards back.** Review finding R3: the first version asked only for two
  cards and no `state-off`, so replacing un-mute with a delete passed. Ids, count, titles and
  `aria-pressed` are compared against the pre-mute snapshot.
* **At two viewports.** A strikethrough inside `@media (max-width: 800px)` is invisible to a run
  at 1600px and to a text walker looking for a literal keyword. The narrow pass also exercises a
  layout nothing else has looked at.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from render_bundle_headless import (                                        # noqa: E402
    WS, attach, contrast, find_chrome, js, screenshot, serve,
)

SPIKE = HERE.parent / "spikes" / "g5a-protos"

#: Two viewports. The wide one is the layout a desktop gets; the narrow one is below the
#: prototype's own 880px breakpoint, and it is what makes a `@media (max-width: 800px)` rule
#: visible to this check at all.
VIEWPORTS = [("wide", "1600,1200"), ("narrow", "700,1000")]

#: Every property that could carry an off state. Each one has a RULE below -- a watched property
#: with no rule is a property this check collects and then accepts, which is review finding R2.
WATCHED = [
    "color", "textDecorationLine", "textDecorationStyle", "textDecorationColor",
    "opacity", "filter", "backgroundColor", "backgroundImage", "textShadow",
    "borderLeftColor", "borderBottomStyle", "borderBottomWidth",
    "visibility", "display", "contentVisibility", "clipPath", "pointerEvents",
    "fontStyle", "fontWeight", "webkitTextStrokeWidth", "textEmphasisStyle",
]

#: The value each property must hold on a RENDERED element of a card, whatever its state. A
#: property absent from here is one the comparison may see differ; a property present here is one
#: no state may change, because each of these hides or defaces the text rather than dimming it.
MUST_HOLD = {
    "visibility": {"visible"},
    "contentVisibility": {"visible", "auto", "normal"},
    "filter": {"none"},
    "clipPath": {"none"},
    "textDecorationLine": {"none"},
    "textEmphasisStyle": {"none", "normal", ""},
    "webkitTextStrokeWidth": {"0px"},
    "display": {"block", "inline", "inline-block", "flex", "inline-flex", "grid",
                "inline-grid", "list-item", "table", "table-row", "table-cell",
                "contents", "flow-root"},
}

#: Only on the controls a household has to press. A decorative span may ignore the pointer.
INTERACTIVE_MUST_HOLD = {"pointerEvents": {"auto"}}

#: Fill the form the way a household would, then press Compute. `?demo=1` prefills two people;
#: this adds an amenity row so the card set holds more than one kind of criterion.
SETUP_JS = r"""
  (async () => {
    document.getElementById('add-amenity-row').click();
    document.getElementById('compute-btn').click();
    await new Promise((ok) => setTimeout(ok, 300));
    return document.querySelectorAll('#cards .card').length;
  })()
"""

CARDS_JS = r"""
  ((watched) => {
    const snap = (node) => {
      const s = window.getComputedStyle(node);
      const out = {};
      for (const k of watched) out[k] = s[k];
      // Opacity multiplies down the tree, so a faded ANCESTOR of this node is a faded node.
      // The first version computed this once from the card upward, which missed
      // `.card-title { opacity: 0 }` entirely -- review finding R2.
      let eff = 1;
      for (let n = node; n && n !== document.documentElement; n = n.parentElement) {
        eff *= parseFloat(window.getComputedStyle(n).opacity || '1');
      }
      out.effectiveOpacity = eff;
      // The nearest ancestor that actually paints a background, which is what this node's text
      // is read against. Falling back to the CARD skipped a grey `.card-head` -- finding C4.
      let behind = null;
      for (let n = node; n && !behind; n = n.parentElement) {
        const bg = window.getComputedStyle(n).backgroundColor;
        if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') behind = bg;
      }
      out.nearestPaintedBackground = behind || 'rgb(255, 255, 255)';
      out.rendered = node.getClientRects().length > 0;
      // Carried for the failure messages, NOT compared: `prop in watched` filters it out. The
      // class is the mechanism by which a state shows, so it is the one thing that is meant to
      // differ, and it must not be part of the key.
      out.classes = String(node.className || '');
      return out;
    };
    // **Tag and POSITION, never the class.** Keying by class put `span.badge ok` against
    // `span.badge off` and reported the two cards as having different parts -- which is true of
    // the class and false of the element. The class is exactly what a state changes.
    const describe = (node) => node.tagName.toLowerCase();

    const cards = [...document.querySelectorAll('#cards .card')].map((card) => {
      const mute = card.querySelector('[data-action="toggle"]');
      const parts = { card: snap(card) };
      // A card carries three `button.small` elements -- Edit, Mute, Delete -- so a key of tag
      // plus class collapses them. The position among ALL descendants is appended, which keeps
      // them apart AND makes a renumbering visible: finding R6 showed a per-key counter renumber
      // silently when a control is omitted on one state only, pairing Unmute against Edit.
      const nodes = [...card.querySelectorAll('*')];
      nodes.forEach((node, i) => { parts[describe(node) + '@' + i] = snap(node); });
      // And the two parts this check reasons about by NAME rather than by position.
      const title = card.querySelector('.card-title');
      if (title) parts.cardTitle = snap(title);
      if (mute) parts.muteButton = snap(mute);

      return {
        id: card.getAttribute('data-id'),
        title: ((title || {}).textContent || '').trim(),
        badge: ((card.querySelector('.badge') || {}).textContent || '').trim(),
        body: ((card.querySelector('.card-body') || {}).textContent || '').trim(),
        cardClass: String(card.className),
        muted: String(card.className).split(/\s+/).includes('state-off'),
        muteLabel: mute ? (mute.textContent || '').trim() : null,
        mutePressed: mute ? mute.getAttribute('aria-pressed') : null,
        interactive: nodes.filter((n) => n.matches('button, input, select, textarea, a'))
                          .map((n) => describe(n) + '@' + nodes.indexOf(n)),
        rendered: card.getClientRects().length > 0,
        parts,
      };
    });

    // The control carries BOTH readings this check depends on, in the same call that reads the
    // cards. Black on an EXPLICIT white rather than white on whatever the page provides: the
    // first version set white and asked whether the contrast came out low, which would have
    // reported a correct probe as blind on any dark page.
    const probe = document.createElement('span');
    probe.style.textDecoration = 'line-through';
    probe.style.color = '#000000';
    probe.style.backgroundColor = '#ffffff';
    probe.style.visibility = 'visible';
    probe.textContent = 'control';
    document.body.appendChild(probe);
    const control = snap(probe);
    probe.remove();

    return { cards, control, watched, viewport: { width: window.innerWidth,
                                                  height: window.innerHeight } };
  })(%s)
"""

MUTE_JS = r"""
  ((index) => {
    const card = document.querySelectorAll('#cards .card')[index];
    if (!card) throw new Error('no card at index ' + index);
    const before = String(card.className);
    const btn = card.querySelector('[data-action="toggle"]');
    if (!btn) throw new Error('card ' + index + ' has no mute button');
    const label = (btn.textContent || '').trim();
    btn.click();
    const after = document.querySelectorAll('#cards .card')[index];
    return { before, after: String(after.className), clicked: label };
  })(%s)
"""


def classes(value: str) -> set[str]:
    return {c for c in value.split() if c}


def read_cards(ws: WS) -> dict:
    return js(ws, CARDS_JS % json.dumps(WATCHED))


def card_shape(card: dict) -> dict:
    """What must come back unchanged after un-muting. Review finding R3."""
    return {"id": card["id"], "title": card["title"], "body": card["body"],
            "pressed": card["mutePressed"], "muted": card["muted"]}


def check_cards(got: dict, *, when: str, expect_muted: bool) -> list[str]:
    """What the card rail looks like in this browser. Returns every failure, never raises."""
    cards, control = got["cards"], got["control"]
    failures: list[str] = []

    # ---- the instrument first -------------------------------------------------------------
    if control["textDecorationLine"] != "line-through":
        failures.append(
            f"[{when}] the probe cannot see a strikethrough (control decoration "
            f"{control['textDecorationLine']!r}), so its silence about the cards means nothing")
        return failures
    control_ratio = contrast(control["color"], control["nearestPaintedBackground"])
    if control_ratio < 20.0:
        failures.append(
            f"[{when}] the probe cannot read colour: a control set to black on white measures "
            f"{control['color']} on {control['nearestPaintedBackground']}, {control_ratio:.2f}:1 "
            "where 21:1 is expected. The contrast checks below mean nothing")
        return failures
    for prop, allowed in MUST_HOLD.items():
        if prop == "textDecorationLine":
            continue
        if control[prop] not in allowed:
            failures.append(
                f"[{when}] the control node itself reports {prop}={control[prop]!r}, which this "
                f"check treats as a defect. Something is styling every span on the page, so a "
                "card cannot be judged against it")
            return failures

    # ---- the rail is there, and in the state this call was told to expect -----------------
    if len(cards) < 2:
        failures.append(
            f"[{when}] {len(cards)} criterion cards on screen; a rail with nothing to compare "
            "cannot show an off state against an applied one")
        return failures
    muted = [c for c in cards if c["muted"]]
    if expect_muted and not muted:
        failures.append(
            f"[{when}] no card carries `state-off`, so Mute never reached one and every check "
            f"below would pass for the wrong reason. Classes seen: "
            f"{sorted({c['cardClass'] for c in cards})}")
        return failures
    if not expect_muted and muted:
        failures.append(
            f"[{when}] {len(muted)} card(s) still carry `state-off`: "
            f"{[c['title'] for c in muted]}")

    for card in cards:
        if not card["rendered"]:
            failures.append(f"[{when}] the card for {card['title']!r} has no box on screen")

    # ---- every watched property with a rule, on every rendered part -----------------------
    # The first version of this collected these and then accepted them. `visibility: hidden` on
    # the title, `filter: opacity(0)`, `clip-path: inset(50%)` and `pointer-events: none` on the
    # Mute button all passed. Review finding R2.
    unrendered: list[str] = []
    for card in cards:
        for part, style in card["parts"].items():
            if not style["rendered"]:
                # Hidden editor descendants are real elements with real styles and no screen
                # presence. Judging them would fail on a decoration nobody can see; ignoring
                # them silently would hide one that becomes visible when the editor opens. They
                # are listed instead.
                for prop, allowed in MUST_HOLD.items():
                    if style[prop] not in allowed:
                        unrendered.append(f"{card['title']}/{part}.{prop}={style[prop]}")
                continue
            for prop, allowed in MUST_HOLD.items():
                if style[prop] not in allowed:
                    failures.append(
                        f"[{when}] {card['title']!r} {part} has {prop}={style[prop]!r}; a "
                        "criterion that is off must be dimmed, not hidden, defaced or struck "
                        "through")
            if abs(style["effectiveOpacity"] - 1.0) > 1e-6:
                failures.append(
                    f"[{when}] {card['title']!r} {part} renders at effective opacity "
                    f"{style['effectiveOpacity']:.3f}; fading is the strikethrough problem in "
                    "another property")
        for part in card["interactive"] + ["muteButton"]:
            style = card["parts"].get(part)
            if style is None or not style["rendered"]:
                continue
            for prop, allowed in INTERACTIVE_MUST_HOLD.items():
                if style[prop] not in allowed:
                    failures.append(
                        f"[{when}] {card['title']!r} {part} has {prop}={style[prop]!r}. "
                        "`btn.click()` ignores pointer-events, so a scripted check would keep "
                        "passing while a household could not press it")
    if unrendered:
        print(f"  [{when}] note: {len(unrendered)} off-screen element/property pairs would fail "
              f"if rendered: {', '.join(unrendered[:4])}"
              f"{', ...' if len(unrendered) > 4 else ''}")

    # ---- a muted card is still readable, title and way back both --------------------------
    for card in muted:
        for part, what in (("cardTitle", "title"), ("muteButton", "Unmute button")):
            style = card["parts"].get(part)
            if not style:
                failures.append(f"[{when}] the muted card has no {part} to read")
                continue
            behind = style["nearestPaintedBackground"]
            ratio = contrast(style["color"], behind)
            if ratio < 4.5:
                failures.append(
                    f"[{when}] the muted card's {what} is {style['color']} on {behind}, "
                    f"{ratio:.2f}:1. Un-muting starts with reading the card, so dimming it "
                    "below WCAG AA is the same defect in a quieter form")
            if style["backgroundImage"] != "none":
                failures.append(
                    f"[{when}] the muted card's {what} carries a background image "
                    f"({style['backgroundImage'][:60]}), which can draw a line through text "
                    "without any text-decoration at all")

    # ---- muted still looks different from applied, and says so more than one way ----------
    if expect_muted:
        off = muted[0]
        on = next((c for c in cards if not c["muted"]), None)
        if on is None:
            failures.append(f"[{when}] every card is muted, so the two states were never "
                            "compared against each other")
            return failures
        # A part on one card and not the other is reported, not skipped. The criteria-panel
        # version of this check reported it and this one did not -- review finding R6.
        only_off = sorted(set(off["parts"]) - set(on["parts"]))
        only_on = sorted(set(on["parts"]) - set(off["parts"]))
        if only_off or only_on:
            failures.append(
                f"[{when}] the muted and applied cards do not have the same parts, so the "
                f"comparison below pairs different elements. Only muted: {only_off[:6]}; only "
                f"applied: {only_on[:6]}")
        differences = sorted(
            f"{part}.{prop}"
            for part, style in off["parts"].items()
            if part in on["parts"]
            for prop, value in style.items()
            if prop in got["watched"] and value != on["parts"][part][prop])
        if not differences:
            failures.append(
                f"[{when}] a muted card renders identically to an applied one in all "
                f"{len(got['watched'])} watched properties, so nothing but the button's label "
                "says the criterion has been removed from the region")
        if off["badge"] == on["badge"]:
            failures.append(
                f"[{when}] the muted card's badge reads the same as the applied one's "
                f"({off['badge']!r}); the words are what carry the meaning now")
        if off["mutePressed"] != "true":
            failures.append(
                f"[{when}] the muted card's Mute button reports aria-pressed="
                f"{off['mutePressed']!r}; a screen reader has only that and the badge")
    return failures


def describe_states(got: dict) -> list[str]:
    """The measured figures, so a run records what it saw rather than only that it was content."""
    cards = got["cards"]
    off = next((c for c in cards if c["muted"]), None)
    on = next((c for c in cards if not c["muted"]), None)
    if off is None or on is None:
        return [f"no muted/applied pair to describe (muted={off is not None})"]
    lines = []
    for label, card in (("applied", on), ("muted", off)):
        for part, what in (("cardTitle", "title"), ("muteButton", "button")):
            style = card["parts"].get(part, {})
            colour = style.get("color", "?")
            behind = style.get("nearestPaintedBackground", "?")
            lines.append(f"{label} {what} {colour} on {behind}, "
                         f"{contrast(colour, behind):.2f}:1")
    differing = sorted(
        f"{part}.{prop}"
        for part, style in off["parts"].items()
        if part in on["parts"]
        for prop, value in style.items()
        if prop in got["watched"] and value != on["parts"][part][prop])
    lines.append(f"muted differs from applied in {len(differing)} element/property pairs over "
                 f"{len(got['watched'])} watched properties")
    return lines


def run_one_viewport(ws: WS, *, label: str, png: pathlib.Path | None) -> list[str]:
    """Fill the form, mute, read, un-mute, read. Returns every failure found at this size."""
    failures: list[str] = []
    count = js(ws, SETUP_JS)
    print(f"[{label}] cards after Compute: {count}")
    if not count:
        return [f"[{label}] Compute produced no cards, so there was nothing to mute"]

    before = read_cards(ws)
    print(f"  viewport as the page sees it: {before['viewport']}")
    applied = check_cards(before, when=f"{label}/before muting", expect_muted=False)
    failures.extend(applied)
    print(f"  applied rail: {'as specified' if not applied else str(len(applied)) + ' problems'}")
    shape_before = [card_shape(c) for c in before["cards"]]

    moved = js(ws, MUTE_JS % 0)
    print(f"  clicked {moved['clicked']!r}: {moved['before']!r} -> {moved['after']!r}")
    gained = classes(moved["after"]) - classes(moved["before"])
    if "state-off" not in gained:
        failures.append(
            f"[{label}] clicking Mute did not put `state-off` on the card (gained "
            f"{sorted(gained)}), so this run proves nothing about the muted state")
    time.sleep(0.3)
    muted_state = read_cards(ws)
    muted = check_cards(muted_state, when=f"{label}/muted", expect_muted=True)
    failures.extend(muted)
    print(f"  muted rail: {'as specified' if not muted else str(len(muted)) + ' problems'}")
    print("  " + "; ".join(describe_states(muted_state)))
    if png:
        png.parent.mkdir(parents=True, exist_ok=True)
        screenshot(ws, png)
        print(f"  screenshot: {png}")

    back = js(ws, MUTE_JS % 0)
    print(f"  clicked {back['clicked']!r}: {back['before']!r} -> {back['after']!r}")
    time.sleep(0.3)
    after = read_cards(ws)
    restored = check_cards(after, when=f"{label}/after un-muting", expect_muted=False)
    failures.extend(restored)

    # **Un-muting must put the SAME cards back** -- review finding R3. The first version asked
    # only for two cards and no `state-off`, so replacing the un-mute branch with a delete passed
    # on a rail that still had two valid-looking cards.
    shape_after = [card_shape(c) for c in after["cards"]]
    if shape_after != shape_before:
        failures.append(
            f"[{label}] un-muting did not restore the rail. Before: {shape_before}. "
            f"After: {shape_after}")
    print(f"  restored rail: "
          f"{'as specified' if not restored and shape_after == shape_before else 'problems'}")
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8101)
    ap.add_argument("--debug-port", type=int, default=9224)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--png", type=pathlib.Path, default=None,
                    help="write a screenshot of the muted rail here (the wide pass)")
    args = ap.parse_args(argv)

    # The Mute button's label carries an eye emoji, and this console is cp1252. Escaping it is
    # better than dropping it: the label is evidence that the click found the right control.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    chrome = args.chrome or find_chrome()
    url = f"http://127.0.0.1:{args.port}/address-first.html?demo=1"
    httpd = serve(SPIKE, args.port)
    failures: list[str] = []
    try:
        for i, (label, window) in enumerate(VIEWPORTS):
            profile = tempfile.mkdtemp(prefix=f"g5a-card-{label}-")
            proc = subprocess.Popen(
                [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
                 "--no-default-browser-check", f"--user-data-dir={profile}",
                 f"--remote-debugging-port={args.debug_port + i}",
                 f"--window-size={window}", url],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                ws = attach(args.debug_port + i, match=str(args.port))
                ws.call("Runtime.enable")
                ws.call("Page.enable")
                end = time.time() + 40
                while time.time() < end:
                    if js(ws, "Boolean(window.G5A && document.getElementById('compute-btn'))"):
                        break
                    time.sleep(0.4)
                else:
                    failures.append(f"[{label}] the prototype never finished loading")
                    continue
                failures.extend(run_one_viewport(
                    ws, label=label, png=args.png if label == "wide" else None))
                ws.close()
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                shutil.rmtree(profile, ignore_errors=True)
    finally:
        httpd.shutdown()
        httpd.server_close()

    print()
    if failures:
        print("FAILED:")
        for f in failures:
            print("  -", f)
        return 1
    print("a muted card reads as off, not as unavailable, at both viewports")
    return 0


if __name__ == "__main__":
    sys.exit(main())
