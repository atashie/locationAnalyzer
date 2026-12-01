"""A muted criterion card in the G5a prototypes, as a browser draws it. Ask 25.

Why this exists
---------------
`spikes/g5a-protos/shared.css` struck the title of a muted card through, which is the same wrong
signal ask 24a removed from the criteria panel: a line through a name reads as *gone*, and the
card is what a household clicks to bring the criterion back. The badge beside it already says
"Muted - removed from the region (not just hidden)", so the words carry the meaning and the line
only misstates it.

**I reported that rule as dead code, and it is live.** The class is never written down: `shared.js`
builds `'card state-' + st` from a status function, so a search for `state-off` found the
stylesheet and nothing else. That is ledger instance 69, and it is why this check drives the real
page instead of reading either file. It fills the entry form, presses Compute, clicks **Mute** on
a card and asks the browser what the title looks like -- so the assertion rests on what renders,
not on what a parser can be talked out of seeing.

    v2/.venv/Scripts/python.exe scripts/check_prototype_card_state.py

Exit 0 when the muted card reads as off, 1 with every problem printed.

What it asserts, and why each one is here
-----------------------------------------
* **The instrument can see what it is looking for.** A control node carrying a strikethrough and
  a white title is measured in the same call. A blind probe's silence looks exactly like a clean
  page, and this is the second time that has had to be said in writing.
* **Mute really reached the card.** If the click changes no class, every later assertion passes
  for the wrong reason. The probe fails unless the card's class gained `state-off`.
* **No element in any card is struck through**, reported by the decoration's real value and the
  cards it lands on, because `underline` is a different defect from `line-through` and both are
  worth naming.
* **The muted title stays readable** -- WCAG AA against the card's own background, since a
  household has to read the card to un-mute it.
* **Muted still looks different from applied**, and says so in more than one way. Deleting the
  rule without checking this is how a card ends up with no off state at all, which is harder to
  notice than a strikethrough and just as wrong about what somebody chose.
* **Un-muting puts it back.** The toggle is one call site in both directions, and a check that
  only ever looks at the way in leaves the way out unexamined.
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

#: Every property that could carry an off state, the same list the criteria panel is read with in
#: `render_bundle_headless.PANEL_JS`. One list, because the two pages carry the same idea and a
#: property watched in one place and not the other is a hole with a precedent.
WATCHED = [
    "color", "textDecorationLine", "textDecorationStyle", "textDecorationColor",
    "opacity", "filter", "backgroundColor", "backgroundImage", "textShadow",
    "borderLeftColor", "borderLeftStyle", "visibility", "display",
    "fontStyle", "fontWeight", "webkitTextStrokeWidth",
]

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
      return out;
    };
    // The key names the same part in every card. `.card-title` and `.badge` are the two the off
    // state is meant to speak through, and the rest are here so a defect that lands somewhere
    // unexpected is still reported rather than stepped over.
    const describe = (node) =>
      node.tagName.toLowerCase() + (node.className ? '.' + String(node.className) : '');

    const cards = [...document.querySelectorAll('#cards .card')].map((card) => {
      const mute = card.querySelector('[data-action="toggle"]');
      // Keyed 'card' rather than by class, because the class is exactly what differs between a
      // muted card and an applied one, and these snapshots get compared part by part.
      const parts = { card: snap(card) };
      // A card carries THREE `button.small` elements -- Edit, Mute, Delete -- so a key of tag
      // plus class collapses them and two thirds of the controls go unexamined. The occurrence
      // number keeps them apart; DOM order is fixed by `renderCards`.
      const seen = {};
      for (const node of card.querySelectorAll('*')) {
        const base = describe(node);
        seen[base] = (seen[base] || 0) + 1;
        parts[seen[base] > 1 ? base + '#' + seen[base] : base] = snap(node);
      }
      // And the control a household uses to undo this, named rather than guessed at by class.
      if (mute) parts.muteButton = snap(mute);

      // Opacity multiplies down the tree, so a faded ancestor is a faded title.
      let effectiveOpacity = 1;
      for (let n = card; n && n !== document.body; n = n.parentElement) {
        effectiveOpacity *= parseFloat(window.getComputedStyle(n).opacity || '1');
      }
      return {
        id: card.getAttribute('data-id'),
        title: ((card.querySelector('.card-title') || {}).textContent || '').trim(),
        badge: ((card.querySelector('.badge') || {}).textContent || '').trim(),
        cardClass: String(card.className),
        muted: String(card.className).split(/\s+/).includes('state-off'),
        muteLabel: mute ? (mute.textContent || '').trim() : null,
        mutePressed: mute ? mute.getAttribute('aria-pressed') : null,
        rendered: card.getClientRects().length > 0,
        effectiveOpacity,
        parts,
      };
    });

    // The control carries BOTH readings this check depends on -- a decoration and a colour --
    // in the same call that reads the cards, so a probe that has gone blind says so.
    const probe = document.createElement('span');
    probe.style.textDecoration = 'line-through';
    probe.style.color = '#ffffff';
    probe.textContent = 'control';
    document.body.appendChild(probe);
    const control = snap(probe);
    probe.remove();

    const first = document.querySelector('#cards .card');
    return {
      cards,
      control,
      watched,
      cardBackground: first
        ? window.getComputedStyle(first).backgroundColor
        : window.getComputedStyle(document.body).backgroundColor,
    };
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


def check_cards(got: dict, *, when: str, expect_muted: bool) -> list[str]:
    """What the card rail looks like in this browser. Returns every failure, never raises."""
    cards, control = got["cards"], got["control"]
    background = got["cardBackground"]
    failures: list[str] = []

    # ---- the instrument first -------------------------------------------------------------
    if control["textDecorationLine"] != "line-through":
        failures.append(
            f"[{when}] the probe cannot see a strikethrough (control decoration "
            f"{control['textDecorationLine']!r}), so its silence about the cards means nothing")
        return failures
    if contrast(control["color"], background) > 1.5:
        failures.append(
            f"[{when}] the probe cannot see a colour (control reads {control['color']!r} where "
            f"white was set), so the contrast checks below mean nothing")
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
            f"[{when}] {len(muted)} card(s) still carry `state-off` after un-muting: "
            f"{[c['title'] for c in muted]}")

    for card in cards:
        if not card["rendered"]:
            failures.append(f"[{when}] the card for {card['title']!r} has no box on screen")
        if abs(card["effectiveOpacity"] - 1.0) > 1e-6:
            failures.append(
                f"[{when}] {card['title']!r} renders at effective opacity "
                f"{card['effectiveOpacity']:.3f}; fading a card is the strikethrough problem in "
                "another property")

    # ---- nothing is struck through, and say what it really is -----------------------------
    struck: dict[str, list[str]] = {}
    for card in cards:
        for part, style in card["parts"].items():
            line = style["textDecorationLine"]
            if line and line != "none":
                struck.setdefault(line, []).append(f"{card['title']}/{part}")
    for line, where in sorted(struck.items()):
        titles = sorted({w.split("/")[0] for w in where})
        failures.append(
            f"[{when}] text-decoration-line {line!r} on {len(where)} elements across "
            f"{len(titles)} cards ({', '.join(where[:3])}{', ...' if len(where) > 3 else ''}); a "
            "line through a criterion's name reads as unavailable rather than muted, and the "
            "card is what a household clicks to bring it back")

    # ---- a muted card is still readable, title and way back both --------------------------
    # The title says which criterion this is and the Mute button says how to undo it. Both dim
    # with the card, because `shared.css` gives every control `color: inherit`, so both are
    # checked: a muted card nobody can read is the same defect as a struck-through one.
    for card in muted:
        for part, what in (("span.card-title", "title"),
                           ("muteButton", "Unmute button")):
            style = card["parts"].get(part)
            if not style:
                failures.append(f"[{when}] the muted card has no {part} to read: "
                                f"{sorted(card['parts'])}")
                continue
            behind = style["backgroundColor"]
            if behind in ("rgba(0, 0, 0, 0)", "transparent"):
                behind = background
            ratio = contrast(style["color"], behind)
            if ratio < 4.5:
                failures.append(
                    f"[{when}] the muted card's {what} is {style['color']} on {behind}, "
                    f"{ratio:.2f}:1. Un-muting starts with reading the card, so dimming it "
                    "below WCAG AA is the same defect in a quieter form")

    # ---- muted still looks different from applied, and says so more than one way ----------
    if expect_muted:
        off = muted[0]
        on = next((c for c in cards if not c["muted"]), None)
        if on is None:
            failures.append(f"[{when}] every card is muted, so the two states were never "
                            "compared against each other")
            return failures
        differences = sorted(
            f"{part}.{prop}"
            for part, style in off["parts"].items()
            if part in on["parts"]
            for prop, value in style.items()
            if value != on["parts"][part][prop])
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
    """The measured figures, so a run records what it saw rather than only that it was content.

    A check that prints "as specified" and nothing else leaves a reader no way to tell a passing
    run from a blind one, and no number to quote.
    """
    cards = got["cards"]
    background = got["cardBackground"]
    off = next((c for c in cards if c["muted"]), None)
    on = next((c for c in cards if not c["muted"]), None)
    if off is None or on is None:
        return [f"no muted/applied pair to describe (muted={off is not None})"]
    lines = []
    for label, card in (("applied", on), ("muted", off)):
        for part, what in (("span.card-title", "title"), ("muteButton", "button")):
            style = card["parts"].get(part, {})
            colour = style.get("color", "?")
            behind = style.get("backgroundColor", background)
            if behind in ("rgba(0, 0, 0, 0)", "transparent"):
                behind = background
            lines.append(f"{label} {what} {colour} on {behind}, "
                         f"{contrast(colour, behind):.2f}:1")
    differing = sorted(
        f"{part}.{prop}"
        for part, style in off["parts"].items()
        if part in on["parts"]
        for prop, value in style.items()
        if value != on["parts"][part][prop])
    lines.append(f"muted differs from applied in {len(differing)} element/property pairs over "
                 f"{len(got['watched'])} watched properties: {', '.join(differing)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8101)
    ap.add_argument("--debug-port", type=int, default=9224)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--window", default="1600,1200")
    ap.add_argument("--png", type=pathlib.Path, default=None,
                    help="write a screenshot of the muted rail here")
    args = ap.parse_args(argv)

    # The Mute button's label carries an eye emoji, and this console is cp1252. Escaping it is
    # better than dropping it: the label is evidence that the click found the right control.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g5a-card-profile-")
    url = f"http://127.0.0.1:{args.port}/address-first.html?demo=1"

    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={profile}",
         f"--remote-debugging-port={args.debug_port}", f"--window-size={args.window}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    failures: list[str] = []
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")

        end = time.time() + 40
        while time.time() < end:
            if js(ws, "Boolean(window.G5A && document.getElementById('compute-btn'))"):
                break
            time.sleep(0.4)
        else:
            raise SystemExit("the prototype never finished loading")

        count = js(ws, SETUP_JS)
        print(f"cards after Compute: {count}")
        if not count:
            raise SystemExit("Compute produced no cards, so there was nothing to mute")

        # ---- applied, before anything is muted ------------------------------------------
        before = read_cards(ws)
        applied = check_cards(before, when="before muting", expect_muted=False)
        failures.extend(applied)
        print(f"  applied rail: {'as specified' if not applied else str(len(applied)) + ' problems'}")

        # ---- Mute, through the control a household uses ---------------------------------
        moved = js(ws, MUTE_JS % 0)
        print(f"  clicked {moved['clicked']!r}: {moved['before']!r} -> {moved['after']!r}")
        gained = classes(moved["after"]) - classes(moved["before"])
        if "state-off" not in gained:
            failures.append(
                f"clicking Mute did not put `state-off` on the card (gained {sorted(gained)}), "
                "so this run proves nothing about the muted state")
        time.sleep(0.3)
        muted_state = read_cards(ws)
        muted = check_cards(muted_state, when="muted", expect_muted=True)
        failures.extend(muted)
        print(f"  muted rail: {'as specified' if not muted else str(len(muted)) + ' problems'}")
        print("  " + "; ".join(describe_states(muted_state)))
        if args.png:
            args.png.parent.mkdir(parents=True, exist_ok=True)
            screenshot(ws, args.png)
            print(f"  screenshot: {args.png}")

        # ---- and back, because the toggle is one call site in both directions -----------
        back = js(ws, MUTE_JS % 0)
        print(f"  clicked {back['clicked']!r}: {back['before']!r} -> {back['after']!r}")
        time.sleep(0.3)
        restored = check_cards(read_cards(ws), when="after un-muting", expect_muted=False)
        failures.extend(restored)
        print(f"  restored rail: "
              f"{'as specified' if not restored else str(len(restored)) + ' problems'}")

        print()
        if failures:
            print("FAILED:")
            for f in failures:
                print("  -", f)
        else:
            print("a muted card reads as off, not as unavailable")
        ws.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        httpd.shutdown()
        httpd.server_close()
        shutil.rmtree(profile, ignore_errors=True)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
