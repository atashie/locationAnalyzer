"""Render the published bundle in a real browser and save PNGs, with no extension.

Why this exists
---------------
For five republishes the bundle was never looked at, because looking needed a browser
and the only route on offer was a Chrome extension that was not connected. This script
removes that dependency: it serves the render spike on loopback, drives a local Chrome
over the DevTools Protocol, and writes one PNG per named state. No third-party Python
package is required -- the WebSocket client it needs is ~70 lines and is included.

Run it from `v2/`:

    .venv/Scripts/python.exe scripts/render_bundle_headless.py --out ../docs/experiments/renders

What it checks while it is in there
-----------------------------------
Rendering is cheap; the useful part is the assertions that come free once a real
browser is driving the page.

* **Cold first paint.** Samples the frame WITHOUT touching the page, so "the overlay
  needs a panel-scrollbar drag to first paint" can be tested rather than repeated.
* **Intersection.** Enabling a second criterion from a different scope group must
  shrink the in-region area. worker.js folds every enabled layer into `anyFail`, so a
  second criterion can only ever remove cells. If the area grows, the fold is wrong.
* **Scope groups.** Enabling one member of a scope group must switch its siblings off,
  because intersected criteria would otherwise make a two-scope selection empty.

Layers are chosen BY LABEL, never by index. Publishing `Specialty grocer, walk` into
position 2 shifted every later index by one, so an index-based selection silently
changes which layer it means the next time the manifest grows.

A note on measuring the frame
-----------------------------
The WebGL canvas cannot be read back (`preserveDrawingBuffer` is not set), so pixels
are counted by handing the captured PNG back into the page, drawing it to a 2D canvas
and thresholding there. Counting also ignores the right-hand panel, whose blues would
otherwise swamp the map's.

Do NOT measure this page with `chrome --headless --screenshot`. That mode captures on
a virtual-time budget and will happily return a frame from before the Web Worker has
folded anything -- a bare basemap that the page never actually showed a user. It
produced a false "the overlay does not paint" reading once already; see
`docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md`.
"""

from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import re
import os
import pathlib
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SPIKE = HERE.parent / "spikes" / "g3-render"

CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    found = shutil.which("chrome") or shutil.which("google-chrome") or shutil.which("chromium")
    if found:
        return found
    raise SystemExit("no Chrome found; pass --chrome with the executable path")


# --------------------------------------------------------------------------------------
# A client-side WebSocket, text frames only -- enough for the DevTools Protocol.
# --------------------------------------------------------------------------------------


class WS:
    def __init__(self, ws_url: str):
        if not ws_url.startswith("ws://"):
            raise ValueError(ws_url)
        hostport, _, path = ws_url[len("ws://"):].partition("/")
        host, _, port = hostport.partition(":")
        self.sock = socket.create_connection((host, int(port or 80)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            (
                f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("handshake closed early")
            buf += chunk
        if b"101" not in buf.split(b"\r\n", 1)[0]:
            raise RuntimeError(f"handshake refused: {buf[:160]!r}")
        self._rx = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _exact(self, n: int) -> bytes:
        while len(self._rx) < n:
            chunk = self.sock.recv(1 << 16)
            if not chunk:
                raise RuntimeError("socket closed")
            self._rx += chunk
        out, self._rx = self._rx[:n], self._rx[n:]
        return out

    def _send(self, text: str) -> None:
        payload = text.encode()
        hdr = bytearray([0x81])
        n = len(payload)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < (1 << 16):
            hdr += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            hdr += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        hdr += mask
        self.sock.sendall(bytes(hdr) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _recv(self) -> str:
        while True:
            b0, b1 = self._exact(2)
            ln = b1 & 0x7F
            if ln == 126:
                ln = struct.unpack(">H", self._exact(2))[0]
            elif ln == 127:
                ln = struct.unpack(">Q", self._exact(8))[0]
            data = self._exact(ln)
            op = b0 & 0x0F
            if op == 0x8:
                raise RuntimeError("closed by peer")
            if op == 0x9:
                self.sock.sendall(b"\x8a\x80" + os.urandom(4))
                continue
            if op in (0x1, 0x2):
                return data.decode("utf-8", "replace")

    def call(self, method: str, params: dict | None = None, timeout: float = 90.0):
        self._id += 1
        mid = self._id
        self.sock.settimeout(timeout)
        self._send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def js(ws: WS, expr: str):
    res = ws.call(
        "Runtime.evaluate",
        {"expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True},
    )
    if res.get("exceptionDetails"):
        d = res["exceptionDetails"]
        raise RuntimeError("JS threw: " + str(d.get("exception", {}).get("description") or d))
    return res.get("result", {}).get("value")


def screenshot(ws: WS, path: pathlib.Path) -> int:
    data = ws.call("Page.captureScreenshot", {"format": "png"})["data"]
    raw = base64.b64decode(data)
    path.write_bytes(raw)
    return len(raw)


# --------------------------------------------------------------------------------------
# Page helpers
# --------------------------------------------------------------------------------------

COUNT_JS = r"""
  (async (dataUrl) => {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = no; img.src = dataUrl; });
    const c = document.createElement('canvas');
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const x = c.getContext('2d');
    x.drawImage(img, 0, 0);
    const W = Math.floor(c.width * 0.72);   // map pane only; the panel is blue too
    const d = x.getImageData(0, 0, W, c.height).data;
    let blue = 0, grey = 0, total = 0;
    for (let i = 0; i < d.length; i += 4) {
      const r = d[i], g = d[i + 1], b = d[i + 2];
      total++;
      if (b > 150 && b - r > 45 && b - g > 25) blue++;
      else if (Math.abs(r - g) < 7 && Math.abs(g - b) < 7 && r > 140 && r < 205) grey++;
    }
    return { blue, grey, total, bluePct: +(100 * blue / total).toFixed(2) };
  })(%s)
"""

PANEL_JS = r"""
  (() => {
    // Every property that could carry an off state, read off the ELEMENTS rather than the
    // stylesheet. The pytest guard beside this one reads `styles.css` as text, and a brace
    // inside a comment hid a strikethrough from it while Chrome applied it; what a browser
    // computed is the only answer about what a browser shows.
    const WATCHED = [
      'color', 'textDecorationLine', 'textDecorationStyle', 'textDecorationColor',
      'opacity', 'filter', 'backgroundColor', 'backgroundImage', 'textShadow',
      'borderBottomStyle', 'borderBottomWidth', 'visibility', 'display',
      'fontStyle', 'fontWeight', 'webkitTextStrokeWidth',
    ];
    const snap = (node) => {
      const s = window.getComputedStyle(node);
      const out = {};
      for (const k of WATCHED) out[k] = s[k];
      return out;
    };
    // The key has to name the same part in every row, and it must separate the two `input`
    // elements -- the checkbox and the threshold slider -- which share a tag and carry no class.
    const describe = (node) =>
      node.tagName.toLowerCase()
      + (node.className ? '.' + String(node.className) : '')
      + (node.type ? '[' + node.type + ']' : '');

    const rows = [...document.querySelectorAll('#layers .layer')].map((row) => {
      const box = row.querySelector('input[type=checkbox]');
      // Keyed 'row' rather than by class, because the class is exactly what differs between an
      // on row and an off one, and these snapshots get compared part by part.
      const parts = { row: snap(row) };
      // Every DESCENDANT, never the row alone. The rule this guards sat on `label.name` and
      // `span.val`, children of the row, and the row answered `none` for a subtree that was
      // struck through: a computed style belongs to an element, not to a subtree.
      for (const node of row.querySelectorAll('*')) parts[describe(node)] = snap(node);

      // Opacity multiplies down the tree, so a faded ancestor is a faded label.
      // `getComputedStyle(label).opacity` is 1 under a parent at 0.1.
      let effectiveOpacity = 1;
      for (let n = row; n && n !== document.body; n = n.parentElement) {
        effectiveOpacity *= parseFloat(window.getComputedStyle(n).opacity || '1');
      }
      return {
        label: ((row.querySelector('.name') || {}).textContent || '').trim(),
        checked: !!(box && box.checked),
        rowClass: String(row.className),
        // `:disabled`, not the property: a checkbox inside a disabled fieldset reports
        // `disabled === false` while being inoperable, and the matcher knows the difference.
        reallyDisabled: !box || box.matches(':disabled'),
        rendered: !!box && box.getClientRects().length > 0,
        effectiveOpacity,
        parts,
      };
    });

    // The control carries BOTH readings this guard depends on -- a decoration and a colour --
    // because silence from a blind probe looks exactly like a clean page.
    const probe = document.createElement('span');
    probe.style.textDecoration = 'line-through';
    probe.style.color = '#ffffff';
    probe.textContent = 'control';
    document.body.appendChild(probe);
    const control = snap(probe);
    probe.remove();

    return {
      rows,
      control,
      panelBackground: window.getComputedStyle(
        document.querySelector('.panel') || document.body).backgroundColor,
      watched: WATCHED,
    };
  })()
"""

ROWS_JS = r"""
  [...document.querySelectorAll('#layers input[type=checkbox]')].map((c) => {
    const row = c.closest('.layer') || c.parentElement;
    const name = row ? (row.querySelector('.name') || {}).textContent : null;
    return { label: (name || '').trim(), checked: c.checked, disabled: c.disabled };
  })
"""


def measure(ws: WS, path: pathlib.Path) -> dict:
    screenshot(ws, path)
    b64 = base64.b64encode(path.read_bytes()).decode()
    out = js(ws, COUNT_JS % json.dumps("data:image/png;base64," + b64))
    out["png_bytes"] = path.stat().st_size
    return out


def set_layer(ws: WS, label: str, want: bool) -> list:
    """Click the checkbox whose row label matches `label`, if it is not already `want`."""
    return js(
        ws,
        r"""
      ((label, want) => {
        const boxes = [...document.querySelectorAll('#layers input[type=checkbox]')];
        const hit = boxes.find((c) => {
          const row = c.closest('.layer') || c.parentElement;
          const n = row ? (row.querySelector('.name') || {}).textContent : '';
          return (n || '').trim() === label;
        });
        if (!hit) throw new Error('no layer row labelled ' + JSON.stringify(label));
        if (hit.checked !== want) hit.click();
        return %s;
      })(%s, %s)
    """
        % (ROWS_JS.strip(), json.dumps(label), json.dumps(want)),
    )


def wait_ready(ws: WS, timeout: float = 40.0, settle: float = 3.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if js(ws, "Boolean(window.G3Probe && G3Probe.ready())"):
                time.sleep(settle)
                return True
        except RuntimeError:
            pass
        time.sleep(0.4)
    return False


def attach(port: int, match: str) -> WS:
    """The page serving `match`, and nothing else.

    **This used to fall back to ANY page when no URL matched.** An existing debugging listener on
    the port -- a Chrome left open from an earlier run, or a developer's own session -- plus a
    failed startup would attach to an unrelated tab and every measurement afterwards would be of
    some other document. Nothing checked, nothing said. Found by the ask-25/26 review, R11.

    It now waits for a page whose URL contains `match` and says what it did see if none arrives.
    """
    end = time.time() + 40
    last = None
    seen: list[str] = []
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as r:
                targets = json.loads(r.read().decode())
            pages = [t for t in targets if t.get("type") == "page"]
            seen = [t.get("url") or "" for t in pages]
            wanted = [t for t in pages if match in (t.get("url") or "")]
            if wanted:
                return WS(wanted[0]["webSocketDebuggerUrl"])
        except Exception as exc:  # chrome still coming up
            last = exc
        time.sleep(0.5)
    raise SystemExit(
        f"could not attach to a page serving {match!r} on debugging port {port}. "
        f"Pages seen: {seen or 'none'}. Last error: {last}. If another Chrome is already "
        f"listening on {port}, close it or pass a different --debug-port; this used to attach "
        "to whatever page it found, which measured the wrong document silently")


# --------------------------------------------------------------------------------------


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D102 - keep the run readable
        pass


def serve(directory: pathlib.Path, port: int) -> socketserver.TCPServer:
    handler = functools.partial(Quiet, directory=str(directory))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def channels(text: str) -> tuple[list[float], float]:
    """The three colour channels of a computed colour, 0-1, and its alpha.

    **The alpha is the point.** This used to take `re.findall(...)[:3]` and drop the fourth
    number, so `color: transparent` -- which computes to `rgba(0, 0, 0, 0)` -- was read as pure
    black and scored 21:1 against white: the best mark the contrast function can give, for text
    nobody can see. MapLibre's own `rgba(0, 0, 0, 0.75)` was being read as pure black too.
    """
    nums = [float(n) for n in re.findall(r"[\d.]+", text)]
    rgb = [n / 255 for n in nums[:3]] or [0.0, 0.0, 0.0]
    alpha = nums[3] if len(nums) > 3 else 1.0
    return rgb, max(0.0, min(1.0, alpha))


def luminance(rgb: list[float]) -> float:
    """WCAG relative luminance of three 0-1 channels."""
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(rgb: str, background: str) -> float:
    """WCAG 2.x contrast ratio between two computed colours, the first composited over the second.

    A partly transparent foreground is what the eye sees mixed with what is behind it, so it is
    mixed here too: `transparent` over white is white, and the ratio comes out 1.00:1 rather than
    21:1. A partly transparent BACKGROUND is not composited -- the caller is expected to have
    walked to the nearest painted ancestor -- and its own alpha is ignored, which is wrong by at
    most the difference between it and white and is recorded here rather than silently assumed.
    """
    fg, alpha = channels(rgb)
    bg, _ = channels(background)
    mixed = [f * alpha + b * (1 - alpha) for f, b in zip(fg, bg)]
    lighter, darker = sorted((luminance(mixed), luminance(bg)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def check_panel(ws: WS, expected_rows: int, *, when: str) -> list[str]:
    """What the criteria panel actually looks like, per element, in this browser.

    Ask 24a is a claim about appearance, and the review of the first repair found seven ways to
    reintroduce the defect that a text search of `styles.css` cannot see -- a brace inside a
    comment, a second `:root`, `opacity`, `#fff`, `white`, an uppercase keyword. None of them
    survive asking the browser. This is the guard that counts; the pytest one beside it is a
    tripwire for the naive case.

    Returns the failures rather than raising, so one run reports every one of them.
    """
    got = js(ws, PANEL_JS)
    rows, control = got["rows"], got["control"]
    background = got["panelBackground"]
    failures: list[str] = []

    # ---- the instrument first ------------------------------------------------------------
    if control["textDecorationLine"] != "line-through":
        failures.append(
            f"[{when}] the probe cannot see a strikethrough (control decoration "
            f"{control['textDecorationLine']!r}), so its silence about the rows means nothing"
        )
        return failures
    if contrast(control["color"], background) > 1.5:
        failures.append(
            f"[{when}] the probe cannot see a colour (control reads {control['color']!r} where "
            f"white was set), so the contrast checks below mean nothing"
        )
        return failures

    # ---- the panel is all there ----------------------------------------------------------
    if len(rows) != expected_rows:
        failures.append(
            f"[{when}] {len(rows)} criterion rows on screen, {expected_rows} in the manifest; "
            "a panel missing rows has fewer places to carry a defect"
        )
    for row in rows:
        if row["reallyDisabled"]:
            failures.append(
                f"[{when}] {row['label']!r} matches :disabled -- every criterion is meant to "
                "stay operable, because clicking it is how a household chooses"
            )
        if not row["rendered"]:
            failures.append(f"[{when}] {row['label']!r} has no box on screen to click")
        if abs(row["effectiveOpacity"] - 1.0) > 1e-6:
            failures.append(
                f"[{when}] {row['label']!r} renders at effective opacity "
                f"{row['effectiveOpacity']:.3f}; fading a criterion is the strikethrough "
                "problem in another property"
            )

    # ---- nothing is struck through, and say what it really is ----------------------------
    struck: dict[str, list[str]] = {}
    for row in rows:
        for part, style in row["parts"].items():
            line = style["textDecorationLine"]
            if line and line != "none":
                struck.setdefault(line, []).append(f"{row['label']}/{part}")
    for line, where in sorted(struck.items()):
        labels = sorted({w.split("/")[0] for w in where})
        failures.append(
            f"[{when}] text-decoration-line {line!r} on {len(where)} elements across "
            f"{len(labels)} rows ({', '.join(where[:3])}"
            f"{', ...' if len(where) > 3 else ''}); a line through a criterion reads as "
            "unavailable rather than off"
        )

    # ---- an off criterion's label is still readable --------------------------------------
    for row in rows:
        if row["checked"]:
            continue
        name = row["parts"].get("label.name")
        if not name:
            failures.append(f"[{when}] {row['label']!r} has no label.name to read")
            continue
        ratio = contrast(name["color"], background)
        if ratio < 4.5:
            failures.append(
                f"[{when}] {row['label']!r} is {name['color']} on {background}, {ratio:.2f}:1. "
                "An off criterion's label is what a household clicks to switch it ON, so "
                "dimming it below WCAG AA is the same defect in a quieter form"
            )

    # ---- off differs from on in the label colour and in nothing else ---------------------
    on = next((r for r in rows if r["checked"]), None)
    off = next((r for r in rows if not r["checked"]), None)
    if on and off:
        differences: list[str] = []
        # `text-decoration-color` initialises to `currentColor`, so it tracks the label
        # colour by definition and paints nothing while `text-decoration-line` is `none`.
        # The LINE is not allowed to differ and is checked above, which is the property
        # that would show a strikethrough.
        allowed = {("label.name", "color"), ("label.name", "textDecorationColor")}
        for part, style in off["parts"].items():
            twin = on["parts"].get(part)
            if twin is None:
                failures.append(f"[{when}] an off row has a part no on row has: {part}")
                continue
            for prop, value in style.items():
                if value != twin[prop]:
                    differences.append(f"{part}.{prop}")
                    if (part, prop) not in allowed:
                        failures.append(
                            f"[{when}] off rows differ from on rows in {part}.{prop}: "
                            f"{value!r} against {twin[prop]!r}. The off state is meant to be "
                            "the label colour and the unticked box, nothing else"
                        )
        # And it must differ SOMEWHERE. A rename finished in one file, or a deleted toggle,
        # leaves the off state with no appearance at all: every row then looks in use, which is
        # harder to notice than a strikethrough and just as wrong about what a household chose.
        if not differences:
            failures.append(
                f"[{when}] an off row renders identically to an on row in all "
                f"{len(got['watched'])} watched properties, so nothing but the checkbox says "
                "which criteria are in use"
            )
    else:
        failures.append(
            f"[{when}] no on/off pair on screen (on={on is not None}, off={off is not None}), "
            "so the two states were never compared"
        )
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(HERE.parent / "files" / "renders"))
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--debug-port", type=int, default=9222)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--window", default="1600,1000")
    ap.add_argument(
        "--keep-profile",
        action="store_true",
        help="keep the throwaway Chrome profile (debugging this script)",
    )
    args = ap.parse_args(argv)

    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g3-render-profile-")
    url = f"http://127.0.0.1:{args.port}/index.html"

    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
            f"--remote-debugging-port={args.debug_port}",
            f"--window-size={args.window}",
            url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    failures: list[str] = []
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")
        if not wait_ready(ws):
            raise SystemExit("page never reported G3Probe.ready()")

        # ---- cold first paint, with nothing touched -----------------------------------
        cold = measure(ws, out / "01-default-supermarket-walk.png")
        print(f"cold load, untouched      blue {cold['blue']:>9,} ({cold['bluePct']:>5}%)")
        if cold["blue"] < 1000:
            failures.append(
                f"overlay did not paint on cold load (blue={cold['blue']}); "
                "first paint may genuinely need an interaction"
            )

        rows = js(ws, ROWS_JS)
        on = [r["label"] for r in rows if r["checked"]]
        print(f"  layers on by default: {on}")

        # ---- ask 24a: an unused criterion must not be dressed as an unavailable one ----
        expected_rows = len(json.loads(
            (SPIKE / "fixtures" / "published" / "manifest.json").read_text("utf-8"))["layers"])
        panel = check_panel(ws, expected_rows, when="cold load")
        failures.extend(panel)
        print(f"  criteria panel on cold load: "
              f"{'as specified' if not panel else str(len(panel)) + ' problems'}")


        # ---- scope group: specialty must switch supermarket off ------------------------
        rows = set_layer(ws, "Specialty grocer, walk", True)
        time.sleep(3.0)
        now_on = [r["label"] for r in rows if r["checked"]]
        spec = measure(ws, out / "02-specialty-grocer-walk.png")
        print(f"specialty grocer, walk    blue {spec['blue']:>9,} ({spec['bluePct']:>5}%)")
        print(f"  layers on now: {now_on}")
        if "Supermarket, walk" in now_on:
            failures.append(
                "enabling Specialty grocer, walk left Supermarket, walk on; "
                "intersected scope siblings would make the selection empty"
            )

        # ---- intersection: a second group must narrow the area -------------------------
        set_layer(ws, "Specialty grocer, walk", False)
        rows = set_layer(ws, "Supermarket, walk", True)
        time.sleep(3.0)
        base = measure(ws, out / "_base.png")
        rows = set_layer(ws, "Park, walk", True)
        time.sleep(3.0)
        both = measure(ws, out / "03-supermarket-and-park.png")
        on2 = [r["label"] for r in rows if r["checked"]]
        print(
            f"supermarket AND park      blue {both['blue']:>9,} ({both['bluePct']:>5}%)"
            f"   was {base['blue']:,}"
        )
        print(f"  layers on now: {on2}")
        if len(on2) != 2:
            failures.append(f"expected two criteria enabled together, got {on2}")
        elif both["blue"] >= base["blue"]:
            failures.append(
                f"a second criterion did not narrow the map "
                f"({base['blue']:,} -> {both['blue']:,}); the anyFail fold is suspect"
            )
        (out / "_base.png").unlink(missing_ok=True)

        # ---- the same panel after Reset, which is the SECOND place the class is set ---------
        # `resetAll` carries its own copy of the toggle, and the cold-load check never reaches
        # it. A guard that only ever looks at the opening state leaves half the call sites
        # unexamined.
        js(ws, "document.getElementById('btn-reset').click(); true")
        time.sleep(2.0)
        after_reset = check_panel(ws, expected_rows, when="after Reset")
        failures.extend(after_reset)
        print(f"  criteria panel after Reset: "
              f"{'as specified' if not after_reset else str(len(after_reset)) + ' problems'}")

        print()
        if failures:
            print("FAILED:")
            for f in failures:
                print("  -", f)
        else:
            print("all render checks passed")
        print(f"PNGs in {out}")
        ws.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        httpd.shutdown()
        httpd.server_close()
        if not args.keep_profile:
            shutil.rmtree(profile, ignore_errors=True)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
