"""Mark the part of the map a pointer cannot reach, and photograph it. Ask 27.

`0.609% of the map pane` is a true sentence and a hard one to act on. This loads the page, reads
the covered region back out of `s3-14-placement-rerun-headless.json`, draws it on the page, and
captures two pictures: the whole page with the region outlined, and a magnified crop of the
corner with the published footprint's SE corner marked.

Nothing here measures anything. The numbers come from the record; this only draws them, so a
reader can see what the figure means before deciding whether it matters.

    v2/.venv/Scripts/python.exe scripts/picture_the_covered_map.py
"""

from __future__ import annotations

import argparse
import base64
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
    WS, attach, find_chrome, js, screenshot, serve, wait_ready,
)

V2 = HERE.parent
SPIKE = V2 / "spikes" / "g3-render"
DOCS = V2.parent / "docs"
RECORD = DOCS / "experiments" / "s3-14-placement-rerun-headless.json"

OUTLINE_JS = r"""
  ((box, corner, label) => {
    const mark = (style, text) => {
      const el = document.createElement('div');
      el.style.cssText = 'position:fixed;z-index:99999;pointer-events:none;' + style;
      if (text) el.textContent = text;
      document.body.appendChild(el);
      return el;
    };
    // The region a real pointer cannot reach, from the record rather than re-measured.
    mark(`left:${box.left}px;top:${box.top}px;width:${box.width}px;height:${box.height}px;`
         + 'border:2px solid #d81b60;background:rgba(216,27,96,0.28);');
    mark(`left:${box.left - 2}px;top:${box.top - 26}px;`
         + 'font:600 13px system-ui;color:#d81b60;background:#fff;padding:1px 5px;'
         + 'border:1px solid #d81b60;border-radius:3px;', label);
    // And the published footprint's SE corner, which is the probe that found it.
    if (corner) {
      mark(`left:${corner.x - 9}px;top:${corner.y - 9}px;width:18px;height:18px;`
           + 'border:2px solid #0b5fff;border-radius:50%;');
      // Clear of both the strip and the region label: 12px below the marker lands on the credit
      // strip, which is the other half of what this picture is now for, and above it collides
      // with the region label.
      mark(`left:${corner.x - 150}px;top:${corner.y + 34}px;`
           + 'font:600 13px system-ui;color:#0b5fff;background:#fff;padding:1px 5px;'
           + 'border:1px solid #0b5fff;border-radius:3px;',
           'corner_se: the SE corner of the published area');
    }
    return true;
  })(__BOX__, __CORNER__, __LABEL__)
"""

#: A magnified crop, drawn from the captured PNG so the zoom cannot disturb the page.
CROP_JS = r"""
  (async (dataUrl, box, scale, pad) => {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = no; img.src = dataUrl; });
    const sx = Math.max(0, box.left - pad);
    const sy = Math.max(0, box.top - pad);
    const sw = Math.min(img.naturalWidth - sx, box.width + pad * 2);
    const sh = Math.min(img.naturalHeight - sy, box.height + pad * 2);
    const c = document.createElement('canvas');
    c.width = sw * scale; c.height = sh * scale;
    const x = c.getContext('2d');
    x.imageSmoothingEnabled = false;
    x.drawImage(img, sx, sy, sw, sh, 0, 0, c.width, c.height);
    return c.toDataURL('image/png');
  })(__URL__, __BOX__, __SCALE__, __PAD__)
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record", type=pathlib.Path, default=RECORD)
    ap.add_argument("--out", type=pathlib.Path, default=DOCS / "experiments" / "s3-14")
    ap.add_argument("--port", type=int, default=8109)
    ap.add_argument("--debug-port", type=int, default=9232)
    ap.add_argument("--chrome", default=None)
    args = ap.parse_args(argv)

    doc = json.loads(args.record.read_text(encoding="utf-8"))
    covering = next(f for f in doc["findings"] if "covered" in f["what"])
    # **The same box, on whatever page is served now.** Once the record says the defect is
    # repaired, this draws where the credit USED to stand, over a page where it no longer does --
    # which is the before-and-after picture and needs the label to stop claiming the present
    # tense. Ask 27. The box and the share still come from the record; nothing here re-measures.
    repaired = doc.get("repaired_by")
    measured = covering["how_much_of_the_map_pane"]
    box = measured["bounding_box_of_the_covered_sample_cells"]
    share = measured["share_of_the_map_pane_percent"]
    corner = next((p["pointer"] for p in doc["the_real_pointer_pass"]["probes"]
                   if p["id"] == "corner_se"), None)
    corner_xy = ({"x": corner["viewport_x"], "y": corner["viewport_y"]} if corner else None)
    window = "1600,1000"

    chrome = args.chrome or find_chrome()
    profile = tempfile.mkdtemp(prefix="g3-picture-")
    url = f"http://127.0.0.1:{args.port}/index.html"
    httpd = serve(SPIKE, args.port)
    proc = subprocess.Popen(
        [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
         "--no-default-browser-check", f"--user-data-dir={profile}",
         f"--remote-debugging-port={args.debug_port}", f"--window-size={window}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws = attach(args.debug_port, match=str(args.port))
        ws.call("Runtime.enable")
        ws.call("Page.enable")
        if not wait_ready(ws):
            raise SystemExit("the page never reported G3Probe.ready()")
        time.sleep(1.0)

        label = (f"the credit used to stand here, over {share}% of the pane "
                 f"(repaired {repaired['when']})" if repaired else
                 f"a pointer cannot reach the map here: {share}% of the pane")
        js(ws, OUTLINE_JS.replace("__BOX__", json.dumps(box))
               .replace("__CORNER__", json.dumps(corner_xy))
               .replace("__LABEL__", json.dumps(label)))
        args.out.mkdir(parents=True, exist_ok=True)
        stem = "where-the-credit-used-to-stand" if repaired else "the-attribution-covers-the-map"
        whole = args.out / (stem + ".png")
        screenshot(ws, whole)
        print(f"wrote {whole.name} ({whole.stat().st_size:,} bytes)")

        b64 = base64.b64encode(whole.read_bytes()).decode()
        crop = js(ws, CROP_JS
                      .replace("__URL__", json.dumps("data:image/png;base64," + b64))
                      .replace("__BOX__", json.dumps(box))
                      .replace("__SCALE__", "3").replace("__PAD__", "110"))
        close = args.out / (stem + "-magnified.png")
        close.write_bytes(base64.b64decode(crop.split(",", 1)[1]))
        print(f"wrote {close.name} ({close.stat().st_size:,} bytes)")
        print(f"  the region is {box['width']}x{box['height']} px at ({box['left']}, "
              f"{box['top']}), {share}% of a "
              f"{measured['map_canvas']['width']}x{measured['map_canvas']['height']} pane")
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
