"""Ask 27: the OpenStreetMap credit is in a strip below the map, and the whole map pane is reachable.

Why this exists
---------------
`docs/experiments/s3-14-placement-rerun-headless.json` recorded a real pointer landing on the
word `contributors` at the published footprint's south-east corner. MapLibre draws its attribution
control inside the map pane, bottom-right, and the control takes the pointer: 0.609% of the pane
at 1600x1000, every cell underneath unreadable. Two earlier sessions probed that same corner with
a synthetic `MouseEvent`, which skips hit testing, and read a card there.

Owner decision, 2026-12-01: *"27) render the credit in teh strip below the map"*.

What this asserts, and why each assertion is here
-------------------------------------------------
1. **The credit exists and is MapLibre's own.** Found by MapLibre's class, not by our container,
   so deleting the control fails this check instead of passing it by having nothing to find.
2. **It is outside the map pane** -- not a descendant of `#map`, and its box does not overlap the
   map canvas.
3. **It is below the map**, in the strip, which is what the owner asked for rather than merely
   somewhere else.
4. **A pointer reaches the map everywhere.** `elementFromPoint` on a 4-pixel lattice over the
   whole canvas, which is the browser's own hit test and the measurement that found the defect.
5. **The credit is still visible and still clickable.** A licence credit nobody can read or follow
   is not a credit: the text is checked for the required words, the link for its href, and the
   link's centre is hit-tested so `pointer-events: none` cannot sneak in. Legibility is a measured
   contrast ratio against the nearest *painted* ancestor background.
6. **Both viewports.** The pane is 52vh with a 260px floor below the 880px breakpoint, and the
   control's own size barely changes, so a narrow page is where a strip inside the map would be
   the largest share of it.

And the instrument is checked before its silence is believed. Two decoys are drawn over the map:
one that takes the pointer, which the lattice must report, and one with `pointer-events: none`,
which it must not. Without the first, a lattice that had lost its selector would report a clean
pane forever; without the second, it would be objecting to anything drawn anywhere.

    v2/.venv/Scripts/python.exe scripts/check_credit_outside_the_map.py
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from render_bundle_headless import (                                        # noqa: E402
    WS, attach, contrast, find_chrome, js, screenshot, serve, wait_ready,
)

V2 = HERE.parent
SPIKES = V2 / "spikes"

#: Wide is the configuration s3-14 measured, so the before and after are the same question.
#: Narrow is below the 880px layout breakpoint, where `#map` becomes 52vh and the strip inside
#: the map would have been the biggest share of the pane.
VIEWPORTS = [("wide", "1600,1000"), ("narrow", "700,1000")]


@dataclasses.dataclass(frozen=True)
class Page:
    """One page with a map, and what may legitimately stand between a pointer and that map.

    `nothing_may_cover_the_map` is the whole rule on the render spike, which adds no controls of
    its own: every sampled point must reach the map. The G5a prototypes deliberately carry zoom
    buttons, so there the covered elements are REPORTED with their share rather than judged -- and
    the rule that holds on every page, the one ask 27 is about, is that the credit is never among
    them.
    """
    key: str
    spike: str
    path: str
    nothing_may_cover_the_map: bool
    needs_network: bool
    note: str
    #: The covers this page is allowed, named rather than assumed. Review finding F3: the rule was
    #: `"attrib" not in the element string`, which tolerated every OTHER cover -- a dialog, a
    #: banner, anything a later change drops over the map. A cover that matches nothing here is
    #: reported as a failure even on a page where some covers are deliberate.
    may_cover: tuple[str, ...] = ()


PAGES = {p.key: p for p in (
    Page("g3", "g3-render", "index.html", True, False,
         "the render spike: served from the checkout, no CDN, nothing drawn over the map"),
    Page("address-first", "g5a-protos", "address-first.html?demo=1", False, True,
         "a G5a prototype: MapLibre and the tiles come from the network, and the zoom buttons "
         "are a deliberate cover",
         ("maplibregl-ctrl", "maplibregl-marker", "maplibregl-ctrl-icon", "anchor")),
    Page("describe-it", "g5a-protos", "describe-it.html?demo=1", False, True,
         "the other G5a prototype, same arrangement",
         ("maplibregl-ctrl", "maplibregl-marker", "maplibregl-ctrl-icon", "anchor")),
)}

#: The sample step for the hit-test lattice, in CSS pixels. Same as s3-14, so the two numbers are
#: comparable. A LATTICE ESTIMATE, not an area: a cover thinner than the step and lying between
#: two sample rows would be missed entirely.
STEP = 4

#: What the credit must say and where its link must point. The tiles are OpenStreetMap's and the
#: licence requires the credit; a strip that renders empty satisfies the geometry and nothing else.
MUST_SAY = "OpenStreetMap"
#: Parsed, not matched as a substring: review finding F4 showed that
#: `https://example.invalid/?openstreetmap.org/copyright` satisfies `"openstreetmap.org/copyright"
#: in href`, and a credit linking nowhere answers for nothing.
MUST_LINK_HOST = {"openstreetmap.org", "www.openstreetmap.org"}
MUST_LINK_PATH = "/copyright"

#: How far below the pane the strip may start. It carries a 1px top border and 2px of padding, so
#: anything past a few pixels is a gap between the map and its credit rather than the strip itself.
#: Measured at 2.4px on the render spike and 2.0px on the prototypes.
MAX_GAP_PX = 12

#: Small text, so AA wants 4.5:1. Measured against the nearest PAINTED ancestor, because a
#: transparent background with a grey box behind it reads as whatever is actually behind it --
#: the bypass review finding C4 found in the prototype guard.
MIN_CONTRAST = 4.5

#: The smallest glyph this check will call readable, in CSS pixels. The strip sets 11px on the
#: render spike and 0.7rem (11.2px) on the prototypes. Review finding F1: `font-size: 1px` with
#: `line-height: 18px` leaves the box exactly as it was, and `fontSize` was collected and never
#: judged.
MIN_FONT_PX = 9

#: How much of the credit's box must be ink, and how far a pixel must be from the background to
#: count as ink. **This is the assertion that answers for the others**: review finding F1 found
#: four ways to leave a correctly sized box holding the right `textContent` with nothing painted
#: in it -- a transparent colour, a filter on an ancestor, a transparent glyph fill, and a 1px
#: font. A screenshot does not care which of them was used. Measured on the repaired pages: 3.58%
#: of the box wide and 6.25% narrow on the render spike, 3.62% and 6.76% on the prototypes. The
#: floor is a third of the smallest of those, because the share depends on how much of the strip
#: the text occupies and that changes with the width.
MIN_INK_FRACTION = 0.005
INK_DISTANCE = 24

PROBE_JS = r"""
  (() => {
    const box = (el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { left: +r.left.toFixed(1), top: +r.top.toFixed(1),
               right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1),
               width: +r.width.toFixed(1), height: +r.height.toFixed(1) };
    };
    // Multiplied from the node upward, not read once from a container: a faded child inside an
    // opaque parent is invisible to the container's own opacity.
    const effectiveOpacity = (node) => {
      let eff = 1;
      for (let n = node; n && n !== document.documentElement; n = n.parentElement) {
        eff *= parseFloat(window.getComputedStyle(n).opacity || '1');
      }
      return eff;
    };
    // **And a filter anywhere up the tree**, which `opacity` knows nothing about. Review finding
    // F1: `#map-credit { filter: opacity(0) }` sits on the STRIP, while the only filter read was
    // the control's own, so an invisible credit reported `filter: none` and an opacity of 1.
    const filtersAbove = (node) => {
      const found = [];
      for (let n = node; n && n !== document.documentElement; n = n.parentElement) {
        const f = window.getComputedStyle(n).filter;
        if (f && f !== 'none') {
          found.push((n.tagName.toLowerCase() + (n.id ? '#' + n.id : '')) + ': ' + f);
        }
      }
      return found;
    };
    // The nearest ancestor that actually paints a background, which is what this node's text is
    // read against. Falling back to the container skips a grey box drawn in between.
    const nearestPaintedBackground = (node) => {
      for (let n = node; n; n = n.parentElement) {
        const bg = window.getComputedStyle(n).backgroundColor;
        if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') return bg;
      }
      return 'rgb(255, 255, 255)';
    };

    const map = document.getElementById('map');
    const strip = document.getElementById('map-credit');
    const canvas = document.querySelector('#map canvas');
    // **MapLibre's own control, wherever it is.** Looking for it inside our strip would make a
    // deleted credit pass, and a credit put back inside the map pass too.
    const credit = document.querySelector('.maplibregl-ctrl-attrib');
    const style = credit ? window.getComputedStyle(credit) : null;

    const links = [...(credit ? credit.querySelectorAll('a') : [])].map((a) => {
      const r = a.getBoundingClientRect();
      const cx = r.left + r.width / 2;
      const cy = r.top + r.height / 2;
      const at = r.width > 0 && r.height > 0 ? document.elementFromPoint(cx, cy) : null;
      const ls = window.getComputedStyle(a);
      return {
        href: a.getAttribute('href'),
        resolved_href: a.href,
        text: (a.textContent || '').trim(),
        box: box(a),
        fontSize: parseFloat(ls.fontSize),
        webkitTextFillColor: ls.webkitTextFillColor,
        filtersAbove: filtersAbove(a),
        // `a.click()` would fire whatever `pointer-events` says, exactly as `btn.click()` does;
        // the hit test is the only thing that answers for a household's pointer.
        the_pointer_reaches_this_link: !!at && (at === a || a.contains(at)),
        what_the_pointer_lands_on_instead: at && !(at === a || a.contains(at))
          ? at.tagName.toLowerCase() + (at.className ? '.' + String(at.className) : '')
          : null,
        pointerEvents: ls.pointerEvents,
        color: ls.color,
        nearestPaintedBackground: nearestPaintedBackground(a),
        effectiveOpacity: effectiveOpacity(a),
      };
    });

    // Every rectangle the credit paints into, not just the outer one. Review finding F3: a
    // `transform: translateY(-100px)` on the inner element put the link over the map while the
    // `details` box it is judged by stayed exactly where it was.
    const inner = credit ? credit.querySelector('.maplibregl-ctrl-attrib-inner') : null;
    const parts = [...(credit ? credit.querySelectorAll('*') : []), credit, inner]
      .filter((n, i, all) => n && all.indexOf(n) === i)
      .map((n) => ({ what: n.tagName.toLowerCase()
                       + (n.className ? '.' + String(n.className).split(' ')[0] : ''),
                     box: box(n) }))
      .filter((p) => p.box && p.box.width > 0 && p.box.height > 0);

    return {
      map: box(map),
      canvas: box(canvas),
      strip: box(strip),
      strip_exists: !!strip,
      credit_exists: !!credit,
      credit: box(credit),
      credit_parts: parts,
      credit_filters_above: credit ? filtersAbove(credit) : null,
      credit_is_inside_the_map_pane: !!(credit && map && map.contains(credit)),
      credit_is_in_the_strip_below_the_map: !!(credit && strip && strip.contains(credit)),
      credit_text: credit ? (credit.textContent || '').trim() : null,
      credit_rendered: !!(credit && credit.getClientRects().length > 0),
      credit_style: style ? {
        display: style.display, visibility: style.visibility, opacity: style.opacity,
        clipPath: style.clipPath, filter: style.filter, color: style.color,
        fontSize: parseFloat(style.fontSize),
        webkitTextFillColor: style.webkitTextFillColor,
        textDecorationLine: style.textDecorationLine,
      } : null,
      credit_effective_opacity: credit ? effectiveOpacity(credit) : null,
      credit_nearest_painted_background: credit ? nearestPaintedBackground(credit) : null,
      links,
      device_pixel_ratio: window.devicePixelRatio,
      viewport: { width: window.innerWidth, height: window.innerHeight },
    };
  })()
"""

#: The browser's own hit test over the whole map pane. Substituted with `.replace` rather than
#: `%`, because the prose below quotes a percentage and `%.` is not a format specifier -- that
#: raised `unsupported format character` twice on 2026-12-01 in the two scripts this one follows.
LATTICE_JS = r"""
  ((step) => {
    const canvas = document.querySelector('#map canvas');
    if (!canvas) return { ran: false, why: 'no #map canvas to sample' };
    const cr = canvas.getBoundingClientRect();
    const seen = new Map();
    let sampled = 0, covered = 0, outside = 0;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let y = cr.top + step / 2; y < cr.bottom; y += step) {
      for (let x = cr.left + step / 2; x < cr.right; x += step) {
        // A point scrolled out of the viewport gets no hit test at all, and counting its `null`
        // as a cover would report furniture that is not there. Counted apart and failed on.
        if (x < 0 || y < 0 || x >= window.innerWidth || y >= window.innerHeight) {
          outside++;
          continue;
        }
        sampled++;
        const el = document.elementFromPoint(x, y);
        if (el === canvas) continue;
        covered++;
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
        // Id AND class: the instrument's own decoy carries an id and no class, and a key
        // built from the class alone called it `div`, so the check for "can this see a decoy"
        // could not find the decoy it had just drawn.
        const key = el
          ? el.tagName.toLowerCase() + (el.id ? '#' + el.id : '')
            + (el.className ? '.' + String(el.className) : '')
          : '(nothing)';
        const rec = seen.get(key) || { element: key, points: 0,
                                       text: ((el && el.textContent) || '').trim().slice(0, 80) };
        rec.points++;
        seen.set(key, rec);
      }
    }
    return {
      ran: true,
      map_canvas: { left: Math.round(cr.left), top: Math.round(cr.top),
                    width: Math.round(cr.width), height: Math.round(cr.height) },
      viewport: { width: window.innerWidth, height: window.innerHeight },
      sample_step_px: step,
      points_sampled: sampled,
      // Not a defect in itself: a G5a prototype's map pane is 2,402px tall at 1600x1000, because
      // the rail beside it is that long and the grid row stretches to match. The share below is
      // then the share OF THE VISIBLE PART, and saying which is the difference between a
      // measurement and an impression.
      points_outside_the_viewport: outside,
      points_a_pointer_cannot_reach_the_map_at: covered,
      share_of_the_map_pane_percent: sampled ? +((100 * covered) / sampled).toFixed(3) : null,
      what_a_pointer_lands_on_instead: [...seen.values()].sort((a, b) => b.points - a.points),
      bounding_box_of_the_covered_sample_cells: covered
        ? { left: Math.round(minX - step / 2), top: Math.round(minY - step / 2),
            width: Math.round(maxX - minX) + step, height: Math.round(maxY - minY) + step }
        : null,
    };
  })(__STEP__)
"""

#: **Was any ink painted?** The screenshot comes back into the page as a data URL, is drawn on a
#: canvas and read pixel by pixel inside the credit's box -- the same route
#: `render_bundle_headless.COUNT_JS` takes to count mask pixels. Review finding F1: a box of the
#: right size holding the right `textContent` is not evidence that a glyph was painted, and four
#: separate CSS properties can empty it while every other measurement stays exactly as it was.
#: The darkest pixel is the measured colour of the text, after compositing, antialiasing, filters
#: and glyph fill -- which is the number the contrast assertion should have been using all along.
INK_JS = r"""
  (async (dataUrl, box, background, distance) => {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = no; img.src = dataUrl; });
    const c = document.createElement('canvas');
    c.width = img.naturalWidth;
    c.height = img.naturalHeight;
    const ctx = c.getContext('2d');
    ctx.drawImage(img, 0, 0);
    const left = Math.max(0, Math.round(box.left));
    const top = Math.max(0, Math.round(box.top));
    const width = Math.min(c.width - left, Math.round(box.width));
    const height = Math.min(c.height - top, Math.round(box.height));
    if (width <= 0 || height <= 0) {
      return { ran: false, why: 'the credit box lies outside the captured image',
               box, image: { width: c.width, height: c.height } };
    }
    const bg = (background.match(/[\d.]+/g) || ['255', '255', '255']).slice(0, 3).map(Number);
    const data = ctx.getImageData(left, top, width, height).data;
    let inked = 0;
    let worst = null;
    let worstDistance = -1;
    for (let i = 0; i < data.length; i += 4) {
      const px = [data[i], data[i + 1], data[i + 2]];
      // Manhattan distance from the background, which is enough to tell a glyph from the paper
      // and does not pretend to be a perceptual metric.
      const d = Math.abs(px[0] - bg[0]) + Math.abs(px[1] - bg[1]) + Math.abs(px[2] - bg[2]);
      if (d >= distance) inked++;
      if (d > worstDistance) { worstDistance = d; worst = px; }
    }
    return {
      ran: true,
      box: { left, top, width, height },
      pixels: width * height,
      inked_pixels: inked,
      inked_fraction: +(inked / (width * height)).toFixed(5),
      background_sampled: 'rgb(' + bg.join(', ') + ')',
      // The pixel furthest from the background: the text's own colour as painted.
      darkest_pixel: 'rgb(' + worst.join(', ') + ')',
      how_this_was_measured: ('the page screenshot, read back through a canvas and compared with '
        + 'the credit background, inside the credit element box. A pixel counts as ink at a '
        + 'Manhattan distance of ' + distance + ' or more from the background. ANTIALIASING means '
        + 'the darkest pixel is close to, and never darker than, the text colour as painted'),
    };
  })(__URL__, __BOX__, __BACKGROUND__, __DISTANCE__)
"""

#: A decoy over the middle of the map, to find out whether the lattice can see one at all.
DECOY_JS = r"""
  ((pointerEvents) => {
    const canvas = document.querySelector('#map canvas');
    const r = canvas.getBoundingClientRect();
    // The centre of the VISIBLE part of the pane, not of the pane. A prototype's pane is 2,402px
    // tall at 1600x1000, so a decoy at the pane's own centre was placed 1,200px down a 1,000px
    // viewport, never hit-tested, and reported the instrument as blind.
    const left = Math.max(r.left, 0);
    const top = Math.max(r.top, 0);
    const right = Math.min(r.right, window.innerWidth);
    const bottom = Math.min(r.bottom, window.innerHeight);
    const el = document.createElement('div');
    el.id = 'credit-check-decoy';
    el.style.cssText = 'position:fixed;z-index:99999;background:#d81b60;'
      + 'left:' + ((left + right) / 2 - 20) + 'px;'
      + 'top:' + ((top + bottom) / 2 - 10) + 'px;width:40px;height:20px;'
      + 'pointer-events:' + pointerEvents + ';';
    document.body.appendChild(el);
    return { placed: true, at: { left: (left + right) / 2, top: (top + bottom) / 2 } };
  })(__POINTER_EVENTS__)
"""

#: A credit below the fold still has to be clickable, and `elementFromPoint` answers nothing about
#: a point outside the viewport -- it returns `null`, which reads as "something else is there".
#: So it is scrolled to first, and whether it had to be is reported rather than hidden: on a G5a
#: prototype at 1600x1000 the map pane is 2,402px tall, so the bottom of the map is below the fold
#: wherever the credit sits. MapLibre's own control was equally below it, being positioned against
#: the pane rather than the window.
SCROLL_TO_CREDIT_JS = r"""
  (() => {
    const credit = document.querySelector('.maplibregl-ctrl-attrib');
    if (!credit) return { scrolled: false, why: 'no credit to scroll to' };
    const r = credit.getBoundingClientRect();
    const onscreen = r.top >= 0 && r.bottom <= window.innerHeight
                     && r.left >= 0 && r.right <= window.innerWidth;
    // **Both terms from the same instant.** This added a PRE-scroll `rect.top` to a POST-scroll
    // `scrollY` and reported 4,534px for a credit at 2,489px -- review finding F7. The document
    // coordinate is taken before anything moves.
    const documentY = Math.round(r.top + window.scrollY);
    if (onscreen) {
      return { scrolled: false, was_already_on_screen: true,
               how_far_down_the_page_it_is: documentY };
    }
    credit.scrollIntoView({ block: 'center', inline: 'nearest' });
    return { scrolled: true, was_already_on_screen: false,
             how_far_down_the_page_it_is: documentY };
  })()
"""

#: A real drag across the map. Review finding F5: both pinned MapLibre versions remove
#: `maplibregl-compact-show` when the map is dragged, and every reading in this check was taken on
#: the opening snapshot. With `compact: false` the container never carries `maplibregl-compact`
#: and the rule that hides the inner text cannot match -- which is an argument, and arguments
#: about rendering are what this project keeps getting wrong. So the map is dragged and the credit
#: is read again.
def drag_the_map(ws: WS, canvas: dict) -> None:
    x = canvas["left"] + canvas["width"] / 2
    y = canvas["top"] + min(canvas["height"], 400) / 2
    ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": float(x), "y": float(y),
                                         "button": "left", "buttons": 1, "clickCount": 1})
    for step in range(1, 5):
        ws.call("Input.dispatchMouseEvent",
                {"type": "mouseMoved", "x": float(x - 12 * step), "y": float(y - 8 * step),
                 "button": "left", "buttons": 1})
    ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": float(x - 48),
                                         "y": float(y - 32), "button": "left", "buttons": 0,
                                         "clickCount": 1})
    time.sleep(0.6)

#: Does a real click on the licence link actually do anything? Review finding F4: a `click`
#: listener calling `preventDefault()` leaves the hit test, the box, the colour and the href
#: exactly as they were and cancels the navigation. The listener below is added on `window` in the
#: BUBBLE phase, so it runs after every handler on the path and can read what they decided; it
#: then prevents the default itself, because a guard that navigates away has nothing left to
#: measure.
WATCH_CLICK_JS = r"""
  (() => {
    window.__creditClick = null;
    // **Removed before it is added.** The check runs twice per viewport -- once on arrival and
    // once after a drag -- and the first pass's listener was still attached for the second,
    // where it prevented the click before the new listener read it. The guard then reported the
    // page as cancelling its own licence link. An instrument that fails its own second reading.
    if (window.__creditClickHandler) {
      window.removeEventListener('click', window.__creditClickHandler, false);
    }
    window.__creditClickHandler = (e) => {
      window.__creditClick = {
        target: e.target.tagName.toLowerCase(),
        defaultPrevented: e.defaultPrevented,
        in_the_credit: !!e.target.closest('.maplibregl-ctrl-attrib'),
        href: (e.target.closest('a') || {}).href || null,
      };
      // Our own prevention, AFTER reading theirs. Otherwise the page follows the link and the
      // rest of this check is about openstreetmap.org.
      e.preventDefault();
    };
    window.addEventListener('click', window.__creditClickHandler, false);
    return true;
  })()
"""

READ_CLICK_JS = "window.__creditClick"

REMOVE_DECOY_JS = r"""
  (() => {
    const el = document.getElementById('credit-check-decoy');
    if (el) el.remove();
    return !document.getElementById('credit-check-decoy');
  })()
"""


def rects_overlap(a: dict, b: dict) -> float:
    """Overlapping area in square CSS pixels, 0 when the two boxes are disjoint."""
    if not a or not b:
        return 0.0
    wide = min(a["right"], b["right"]) - max(a["left"], b["left"])
    high = min(a["bottom"], b["bottom"]) - max(a["top"], b["top"])
    return max(0.0, wide) * max(0.0, high)


def check_the_instrument(ws: WS, *, when: str, baseline: dict) -> list[str]:
    """Can the lattice see a cover, and does it stay quiet about one that ignores the pointer?

    A watched property with no rule is a property you have accepted (ledger 71); a measurement
    nobody has watched report the thing it is for is the same mistake one level up.

    Both decoys are judged AGAINST THE BASELINE rather than against zero. Asserting zero made the
    second control fail on a page that was already covered by the thing this check is about,
    which would have made the instrument unverifiable on exactly the page it was written for.
    """
    failures: list[str] = []
    was = baseline.get("points_a_pointer_cannot_reach_the_map_at")
    if was is None:
        return [f"[{when}] no baseline lattice reading, so the decoys have nothing to move"]

    js(ws, DECOY_JS.replace("__POINTER_EVENTS__", json.dumps("auto")))
    got = js(ws, LATTICE_JS.replace("__STEP__", str(STEP)))
    named = [e for e in got["what_a_pointer_lands_on_instead"] if "decoy" in e["element"]]
    if got["points_a_pointer_cannot_reach_the_map_at"] <= was or not named:
        failures.append(
            f"[{when}] the lattice cannot see a 40x20 decoy taking the pointer over the middle "
            f"of the map: {was} covered points before it, "
            f"{got['points_a_pointer_cannot_reach_the_map_at']} with it, and it is "
            f"{'named' if named else 'NOT named'} in what a pointer lands on. A clean reading "
            "from an instrument that cannot see a cover means nothing")
    js(ws, REMOVE_DECOY_JS)

    js(ws, DECOY_JS.replace("__POINTER_EVENTS__", json.dumps("none")))
    got = js(ws, LATTICE_JS.replace("__STEP__", str(STEP)))
    if got["points_a_pointer_cannot_reach_the_map_at"] != was:
        failures.append(
            f"[{when}] a decoy with `pointer-events: none` moved the reading from {was} to "
            f"{got['points_a_pointer_cannot_reach_the_map_at']} covered points. A pointer passes "
            "straight through one of those, so the lattice is measuring what is drawn over the "
            "map rather than what a household cannot reach")
    if not js(ws, REMOVE_DECOY_JS):
        failures.append(f"[{when}] the decoy could not be removed, so every later reading is "
                        "about a page this check broke")
    return failures


def click_the_licence_link(ws: WS, link: dict, *, when: str) -> list[str]:
    """Press the link with a real browser input event and find out whether anything would happen.

    The hit test says the pointer lands on the anchor. It says nothing about whether a click on it
    is cancelled -- review finding F4, whose one-line mutation passes every other assertion here.
    """
    box = link["box"]
    x = box["left"] + box["width"] / 2
    y = box["top"] + box["height"] / 2
    js(ws, WATCH_CLICK_JS)
    for kind in ("mousePressed", "mouseReleased"):
        ws.call("Input.dispatchMouseEvent",
                {"type": kind, "x": float(x), "y": float(y), "button": "left",
                 "buttons": 1 if kind == "mousePressed" else 0, "clickCount": 1})
    time.sleep(0.2)
    seen = js(ws, READ_CLICK_JS)
    if not seen:
        return [f"[{when}] a real click at the centre of the licence link raised no click event "
                "at all, so nothing on this page would follow it"]
    if not seen["in_the_credit"]:
        return [f"[{when}] a real click at the licence link was received by "
                f"{seen['target']!r} outside the credit"]
    if seen["defaultPrevented"]:
        return [f"[{when}] a real click on the licence link is cancelled before it can navigate "
                f"(`preventDefault` by a handler on the page, target {seen['target']!r}). The "
                "pointer reaches the link and the link does nothing"]
    return []


def licence_link(link: dict) -> bool:
    """Does this anchor actually point at the OpenStreetMap licence?

    Review finding F4: `MUST_LINK in href` is a substring test, and
    `https://example.invalid/?openstreetmap.org/copyright` satisfies it. The host and the path are
    parsed and compared instead, from the RESOLVED href, so a relative or scheme-less link cannot
    pass by looking right.
    """
    try:
        url = urllib.parse.urlparse(link.get("resolved_href") or "")
    except ValueError:
        return False
    host = (url.hostname or "").lower()
    return (url.scheme in {"http", "https"}
            and host in MUST_LINK_HOST
            and url.path.rstrip("/").lower() == MUST_LINK_PATH)


def measure_the_ink(ws: WS, got: dict, *, when: str) -> dict:
    """Read the painted pixels inside the credit's box, and judge those rather than the CSS.

    Everything above this asks the page what it intends to paint. This asks the screenshot what
    was painted: the fraction of the box that differs from its background, and the colour of the
    pixel furthest from it, which is the text's own colour after compositing, antialiasing,
    filters and glyph fill. Review finding F1 found four separate ways to empty the box while
    every declaration stayed respectable.
    """
    data = ws.call("Page.captureScreenshot", {"format": "png"})["data"]
    background = got["credit_nearest_painted_background"]
    ink = js(ws, INK_JS
                 .replace("__URL__", json.dumps("data:image/png;base64," + data))
                 .replace("__BOX__", json.dumps(got["credit"]))
                 .replace("__BACKGROUND__", json.dumps(background))
                 .replace("__DISTANCE__", str(INK_DISTANCE)))
    failures: list[str] = []
    if not ink.get("ran"):
        return {"failures": [f"[{when}] the ink check did not run: {ink.get('why')} ({ink})"],
                "painted_ratio": "unmeasured", "inked_fraction": "unmeasured"}
    painted = contrast(ink["darkest_pixel"], background)
    if ink["inked_fraction"] < MIN_INK_FRACTION:
        failures.append(
            f"[{when}] only {ink['inked_fraction']:.4%} of the credit's box differs from its "
            f"background ({ink['inked_pixels']:,} of {ink['pixels']:,} pixels), under the "
            f"{MIN_INK_FRACTION:.1%} floor. The box is the right size and says the right thing, "
            "and nothing was painted in it")
    if painted < MIN_CONTRAST:
        failures.append(
            f"[{when}] the darkest pixel painted in the credit is {ink['darkest_pixel']} on "
            f"{background}, {painted:.2f}:1, under {MIN_CONTRAST}:1. This is the contrast a "
            "household gets; the declared colour is what the page intended")
    return {"failures": failures, "painted_ratio": f"{painted:.2f}:1",
            "inked_fraction": f"{ink['inked_fraction']:.2%}", "measured": ink}


def check_the_credit(ws: WS, *, when: str) -> list[str]:
    """The credit is below the map, legible, clickable, and off the map pane."""
    scroll = js(ws, SCROLL_TO_CREDIT_JS)
    if scroll.get("scrolled"):
        # **Printed every run, and accepted by decision rather than by silence.** The OSM tile
        # usage policy names off-screen attribution, and on the G5a prototypes the pane grows past
        # the window beside a long rail, which puts the credit below the fold wherever it sits --
        # as MapLibre's in-pane control also was. Ask 28, answered 2026-12-02: leave it. The
        # figure stays in the output so the decision is visible to whoever reads a run, instead of
        # being rediscovered as a defect.
        print(f"  [{when}] the credit is {scroll['how_far_down_the_page_it_is']:,}px down the "
              "page, below the fold at this window, and was scrolled to before being hit-tested "
              "(ask 28, 2026-12-02: left as it is)")
    got = js(ws, PROBE_JS)
    failures: list[str] = []

    if not got["credit_exists"]:
        failures.append(
            f"[{when}] no `.maplibregl-ctrl-attrib` anywhere on the page. The OpenStreetMap "
            "credit is required by the tile licence; moving it below the map is not removing it")
        return failures
    if not got["strip_exists"]:
        failures.append(f"[{when}] the page has no `#map-credit` strip to put the credit in")
    if got["credit_is_inside_the_map_pane"]:
        failures.append(
            f"[{when}] the credit is a descendant of `#map` again, which is where it was drawn "
            "over the footprint's SE corner")
    if not got["credit_is_in_the_strip_below_the_map"]:
        failures.append(
            f"[{when}] the credit is not in `#map-credit`. Ask 27 was answered `render the "
            "credit in the strip below the map`, so somewhere else is not the answer either")

    canvas, credit, pane = got["canvas"], got["credit"], got["map"]
    if canvas is None:
        failures.append(f"[{when}] there is no `#map canvas`, so the map never drew")
        return failures
    # **The canvas IS the pane, and that has to be asserted rather than assumed** -- review
    # finding F3. `#map canvas { height: 51% !important }` leaves `#map` where it is and shrinks
    # what this check calls the map, so a credit absolutely positioned over the lower half of the
    # pane is "below the canvas" and the lattice samples half as many points.
    for edge in ("width", "height"):
        if abs(canvas[edge] - pane[edge]) > 2:
            failures.append(
                f"[{when}] the map canvas is {canvas['width']:.0f}x{canvas['height']:.0f} inside "
                f"a {pane['width']:.0f}x{pane['height']:.0f} `#map`. The canvas is what this "
                "check calls the map, so a canvas smaller than its own pane makes every figure "
                "below about a smaller map than a household sees")
            break
    # Overlap against BOTH boxes: the canvas is what a pointer hits, and `#map` is the area the
    # map is meant to occupy, which a shrunken canvas no longer describes.
    for name, area in (("map pane", canvas), ("`#map` element", pane)):
        overlap = rects_overlap(area, credit)
        if overlap > 0:
            failures.append(
                f"[{when}] the credit's box overlaps the {name} by {overlap:,.0f} square pixels "
                f"({credit} against {area})")
    # **Every rectangle the credit paints into**, not only the outer one: finding F3's
    # `transform: translateY(-100px)` on the inner element moved the link over the map and left
    # the `details` box untouched.
    for part in got["credit_parts"]:
        overlap = rects_overlap(canvas, part["box"])
        if overlap > 0:
            failures.append(
                f"[{when}] the credit's {part['what']} overlaps the map pane by "
                f"{overlap:,.0f} square pixels ({part['box']}). A transform on a descendant moves "
                "what a household sees and touches without moving the box this check used to read")
    if credit["top"] < canvas["bottom"] - 1:
        failures.append(
            f"[{when}] the credit's top is at y={credit['top']} and the map pane ends at "
            f"y={canvas['bottom']}, so the credit is not BELOW the map")
    # **And NEXT to it, not merely after it.** `below the map` alone is satisfied by a credit
    # 400px down the page with the whole criteria panel in between, which `margin-top` can do
    # without touching the markup or the script. Found by re-reading this check, not by a row.
    gap = credit["top"] - canvas["bottom"]
    if gap > MAX_GAP_PX:
        failures.append(
            f"[{when}] the credit sits {gap:.0f}px below the map pane, past the {MAX_GAP_PX}px a "
            "strip of its own can account for; it reads as something else on the page rather "
            "than as the map's credit")

    # ---- it is still a credit: visible, readable, followable ------------------------------
    if not got["credit_rendered"]:
        failures.append(f"[{when}] the credit element has no client rects: it renders nowhere")
    if credit["width"] < 40 or credit["height"] < 8:
        failures.append(
            f"[{when}] the credit's box is {credit['width']}x{credit['height']}, which is not a "
            "readable strip")
    style = got["credit_style"]
    for prop, allowed in (("display", {"block", "flex", "inline-block", "list-item"}),
                          ("visibility", {"visible"}),
                          ("clipPath", {"none"}),
                          ("filter", {"none"})):
        if style[prop] not in allowed:
            failures.append(
                f"[{when}] the credit has {prop}={style[prop]!r}. A credit hidden in CSS is the "
                "same defect as a credit covered by the map: nobody reads it")
    if abs(got["credit_effective_opacity"] - 1.0) > 1e-6:
        failures.append(
            f"[{when}] the credit renders at effective opacity "
            f"{got['credit_effective_opacity']:.3f}")
    if MUST_SAY not in (got["credit_text"] or ""):
        failures.append(
            f"[{when}] the credit reads {got['credit_text']!r}, which does not say "
            f"{MUST_SAY!r}")
    ratio = contrast(style["color"], got["credit_nearest_painted_background"])
    if ratio < MIN_CONTRAST:
        failures.append(
            f"[{when}] the credit reads {style['color']} on "
            f"{got['credit_nearest_painted_background']}, {ratio:.2f}:1, under the {MIN_CONTRAST}"
            ":1 small text needs")
    # ---- the three declarations that empty a box without changing it ----------------------
    if got["credit_filters_above"]:
        failures.append(
            f"[{when}] a filter is applied above the credit: {got['credit_filters_above']}. "
            "`opacity` is multiplied up the tree and knows nothing about `filter`, so "
            "`filter: opacity(0)` on the strip left every other reading untouched (finding F1)")
    if style["webkitTextFillColor"] != style["color"]:
        failures.append(
            f"[{when}] the credit's glyph fill is {style['webkitTextFillColor']} while its colour "
            f"is {style['color']}. `-webkit-text-fill-color` is what Chrome paints the letters "
            "with, and the contrast check reads `color`")
    if style["fontSize"] < MIN_FONT_PX:
        failures.append(
            f"[{when}] the credit is set at {style['fontSize']}px, under the {MIN_FONT_PX}px this "
            "check will call readable. A 1px font in an 18px line box leaves every box exactly as "
            "it was")

    licence = [a for a in got["links"] if licence_link(a)]
    if not licence:
        failures.append(
            f"[{when}] no link to {MUST_LINK_HOST}{MUST_LINK_PATH} in the credit: "
            f"{[a['resolved_href'] for a in got['links']]}. A substring test used to accept "
            "`https://example.invalid/?openstreetmap.org/copyright` (finding F4)")
    for link in licence:
        # **A box first.** A collapsed credit leaves the anchor in the DOM with a 0x0 rectangle at
        # the document origin, and every check that works from its centre then reports whatever
        # is at (0, 0) -- the page header, in the measurement that found this. Saying so plainly
        # beats three downstream failures about the wrong element. Review finding F5: with
        # `compact: true`, dragging the map removes `maplibregl-compact-show` and MapLibre's own
        # stylesheet hides the inner element the link lives in.
        if link["box"]["width"] <= 0 or link["box"]["height"] <= 0:
            failures.append(
                f"[{when}] the licence link has no box at all ({link['box']}). It is in the DOM "
                "and nothing is painted for a household to press")
            continue
        if not link["the_pointer_reaches_this_link"]:
            failures.append(
                f"[{when}] a pointer at the centre of the licence link lands on "
                f"{link['what_the_pointer_lands_on_instead']} rather than the link "
                f"(pointer-events: {link['pointerEvents']}). The credit has to stay clickable")
        if abs(link["effectiveOpacity"] - 1.0) > 1e-6:
            failures.append(f"[{when}] the licence link renders at effective opacity "
                            f"{link['effectiveOpacity']:.3f}")
        if link["filtersAbove"]:
            failures.append(f"[{when}] a filter is applied above the licence link: "
                            f"{link['filtersAbove']}")
        if link["fontSize"] < MIN_FONT_PX:
            failures.append(f"[{when}] the licence link is set at {link['fontSize']}px")
        if link["webkitTextFillColor"] != link["color"]:
            failures.append(
                f"[{when}] the licence link's glyph fill is {link['webkitTextFillColor']} while "
                f"its colour is {link['color']}")
        link_ratio = contrast(link["color"], link["nearestPaintedBackground"])
        if link_ratio < MIN_CONTRAST:
            failures.append(
                f"[{when}] the licence link reads {link['color']} on "
                f"{link['nearestPaintedBackground']}, {link_ratio:.2f}:1")
        failures += click_the_licence_link(ws, link, when=when)

    if got["device_pixel_ratio"] != 1:
        failures.append(f"[{when}] devicePixelRatio is {got['device_pixel_ratio']} and every "
                        "figure here is recorded as being at 1")

    # ---- and the assertion that answers for all of the above: was any ink painted? ---------
    ink = measure_the_ink(ws, got, when=when)
    failures += ink["failures"]
    print(f"  [{when}] credit {credit['width']:.0f}x{credit['height']:.0f} at "
          f"y={credit['top']:.0f}, map pane ends at y={canvas['bottom']:.0f}, gap {gap:.1f}px, "
          f"declared {ratio:.2f}:1, painted {ink['painted_ratio']}, "
          f"{ink['inked_fraction']} of the box inked, {len(licence)} licence link(s)")
    return failures


def check_the_pane_is_reachable(ws: WS, *, when: str, page: Page) -> tuple[list[str], dict]:
    """Every sampled point over the map pane reaches the map -- where that is the page's rule."""
    got = js(ws, LATTICE_JS.replace("__STEP__", str(STEP)))
    failures: list[str] = []
    if not got["ran"]:
        return [f"[{when}] the lattice did not run: {got['why']}"], got
    # **On every page, whatever else covers the map, the credit may not.** This is the rule ask 27
    # answered, and it is the one assertion the prototypes share with the render spike.
    credit_cover = [e for e in got["what_a_pointer_lands_on_instead"]
                    if "attrib" in e["element"]]
    if credit_cover:
        failures.append(
            f"[{when}] the credit is covering the map again at "
            f"{sum(e['points'] for e in credit_cover):,} sampled points: "
            f"{[e['element'] for e in credit_cover]}")
    if got["points_outside_the_viewport"]:
        said = (f"{got['points_outside_the_viewport']:,} sample points over the map pane are "
                f"outside the viewport, where there is no hit test to read, so the share below "
                f"is of the {got['points_sampled']:,} visible ones")
        if page.nothing_may_cover_the_map:
            failures.append(
                f"[{when}] {said}. On this page the pane is meant to fit the window, so a pane "
                "running off it is a layout change rather than a reading")
        else:
            print(f"  [{when}] note: {said}")
    if got["points_sampled"] < 10_000:
        failures.append(
            f"[{when}] only {got['points_sampled']:,} points were sampled over the pane, which "
            "is too few for a clean reading to mean much")
    if got["points_a_pointer_cannot_reach_the_map_at"]:
        landing = ", ".join(f"{e['points']} on {e['element']}"
                            for e in got["what_a_pointer_lands_on_instead"])
        said = (f"a pointer cannot reach the map at {got['share_of_the_map_pane_percent']}% of "
                f"the pane ({got['points_a_pointer_cannot_reach_the_map_at']:,} of "
                f"{got['points_sampled']:,} sampled points): {landing}. Box "
                f"{got['bounding_box_of_the_covered_sample_cells']}")
        if page.nothing_may_cover_the_map:
            failures.append(f"[{when}] {said}")
        else:
            # Printed, never swallowed: this page's zoom buttons are a deliberate cover, and the
            # share they take is worth seeing even where it is not a failure.
            print(f"  [{when}] note, not a failure on this page: {said}")
            # But only the covers this page NAMES. Finding F3: tolerating everything that is not
            # the credit tolerates a dialog, a banner, or whatever a later change drops over the
            # map.
            strangers = [e for e in got["what_a_pointer_lands_on_instead"]
                         if not any(allowed in e["element"] for allowed in page.may_cover)]
            if strangers:
                failures.append(
                    f"[{when}] something this page does not declare is covering the map at "
                    f"{sum(e['points'] for e in strangers):,} sampled points: "
                    f"{[(e['element'], e['points']) for e in strangers]}. Add it to the page's "
                    "`may_cover` if it is deliberate, with a reason")
    print(f"  [{when}] {got['points_sampled']:,} points sampled over a "
          f"{got['map_canvas']['width']}x{got['map_canvas']['height']} pane, "
          f"{got['points_a_pointer_cannot_reach_the_map_at']:,} cannot reach the map")
    return failures, got


MAP_IS_UP_JS = r"""
  (() => ({
    library: typeof maplibregl,
    canvas: !!document.querySelector('#map canvas'),
    credit: !!document.querySelector('.maplibregl-ctrl-attrib'),
  }))()
"""


def wait_for_the_map(ws: WS, *, timeout: float = 40.0) -> dict:
    """Poll until the map has a canvas and a credit, and say what is missing if it never does.

    `wait_ready` answers for the render spike only -- it waits on `G3Probe.ready()`, which the
    prototypes do not define. A page whose library never arrived has to SAY so: a check that
    quietly passes because there was nothing to look at is the silent skip this project keeps
    catching.
    """
    deadline = time.time() + timeout
    got = {}
    while time.time() < deadline:
        got = js(ws, MAP_IS_UP_JS)
        if got["canvas"] and got["credit"]:
            return got
        time.sleep(0.5)
    return got


def check_one_page(ws: WS, *, page: Page, when: str, window: str) -> tuple[list[str], dict]:
    """Every assertion for one page at one viewport, as a list of failures."""
    if page.key == "g3":
        if not wait_ready(ws):
            return [f"[{page.key}/{when}] the page never reported G3Probe.ready()"], {}
    up = wait_for_the_map(ws, timeout=40.0)
    if not up.get("canvas") or not up.get("credit"):
        return ([f"[{page.key}/{when}] the map never came up: MapLibre is "
                 f"{up.get('library')!r}, canvas {up.get('canvas')}, credit {up.get('credit')}. "
                 + ("This page pulls MapLibre and its tiles from the network, so a check that "
                    "cannot see the map is a check that answered nothing -- re-run it rather "
                    "than reading the silence as a pass." if page.needs_network else
                    "This page is served from the checkout, so nothing external can explain it.")],
                {})
    # The control is added at construction and MapLibre repaints it on `styledata`; a reading
    # taken before layout settles measures a box that is still moving.
    time.sleep(1.0)
    print(f"{page.key} {when} ({window}):")
    # The baseline first, so the decoys can be judged against the page as it is, and the
    # instrument before the result it is meant to qualify.
    failures, lattice = check_the_pane_is_reachable(ws, when=when, page=page)
    failures += check_the_instrument(ws, when=when, baseline=lattice)
    failures += check_the_credit(ws, when=when)
    # **And again where the page now is.** The credit check scrolls to a credit below the fold,
    # and the lattice above ran before that: review finding F3's `transform: translateY(-100px)`
    # on the credit's inner element puts the link over the bottom of a tall pane, which the first
    # sample could not reach and the geometry check reads the wrong box for.
    after_scroll, _ = check_the_pane_is_reachable(ws, when=f"{when}, scrolled", page=page)
    failures += after_scroll
    # **And after a drag.** Finding F5: both MapLibre versions drop `maplibregl-compact-show` on
    # drag, and every reading until here was of the opening snapshot.
    canvas = js(ws, "(() => { const c = document.querySelector('#map canvas');"
                    " if (!c) return null; const r = c.getBoundingClientRect();"
                    " return { left: r.left, top: r.top, width: r.width, height: r.height }; })()")
    if canvas:
        drag_the_map(ws, canvas)
        failures += check_the_credit(ws, when=f"{when}, dragged")
    return failures, lattice


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", choices=sorted(PAGES) + ["all"], default="all")
    ap.add_argument("--port", type=int, default=8111)
    ap.add_argument("--debug-port", type=int, default=9234)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--png", type=pathlib.Path, default=None,
                    help="write a screenshot of each page and viewport beside this path")
    ap.add_argument("--json", type=pathlib.Path, default=None,
                    help="write the lattice measurements here")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    chrome = args.chrome or find_chrome()
    pages = list(PAGES.values()) if args.page == "all" else [PAGES[args.page]]
    failures: list[str] = []
    measured: dict = {}
    for page in pages:
        httpd = serve(SPIKES / page.spike, args.port)
        url = f"http://127.0.0.1:{args.port}/{page.path}"
        try:
            for when, window in VIEWPORTS:
                profile = tempfile.mkdtemp(prefix=f"credit-{page.key}-{when}-")
                proc = subprocess.Popen(
                    [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
                     "--no-default-browser-check", f"--user-data-dir={profile}",
                     f"--remote-debugging-port={args.debug_port}",
                     f"--window-size={window}", url],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    ws = attach(args.debug_port, match=str(args.port))
                    ws.call("Runtime.enable")
                    ws.call("Page.enable")
                    more, lattice = check_one_page(ws, page=page, when=when, window=window)
                    failures += more
                    measured[f"{page.key}/{when}"] = {"window": window, "page": page.path,
                                                      "lattice": lattice}
                    if args.png:
                        shot = args.png.with_name(
                            f"{args.png.stem}-{page.key}-{when}{args.png.suffix}")
                        shot.parent.mkdir(parents=True, exist_ok=True)
                        screenshot(ws, shot)
                        print(f"  [{when}] wrote {shot.name}")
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

    if args.json and measured:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(measured, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json.name}")

    print()
    if failures:
        print(f"FAILED: {len(failures)} problem(s)")
        for line in failures:
            print("  -", line)
        return 1
    print(f"the OpenStreetMap credit sits below the map on {len(pages)} page(s), readable and "
          "clickable, with nothing of its own between a pointer and the map, at both viewports")
    return 0


if __name__ == "__main__":
    sys.exit(main())
