"""Read-only reproducer for the review's saved-record and text-tripwire findings.
Run from v2 with:
  .venv/Scripts/python.exe ../docs/reviews/2026-12-01-credit-below-the-map-evidence/reproduce_assertions.py
No source, fixture, cache, or root files are written. This invokes the ORIGINAL test functions.
This file was prepared but could not be executed in the restricted review environment.
"""
import sys
sys.dont_write_bytecode = True
import copy
import importlib.util
import inspect
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "v2"
sys.path.insert(0, str(V2))
sys.path.insert(0, str(V2 / "scripts"))

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

placement = load("review_placement_tests", V2 / "tests/test_placement_rerun.py")
tripwire = load("review_credit_tests", V2 / "tests/test_browser_conformance.py")
after = json.loads((ROOT / "docs/experiments/s3-15-placement-after-the-credit-moved.json").read_text())
before = json.loads((ROOT / "docs/experiments/s3-14-placement-rerun-headless.json").read_text())
oracle = json.loads((ROOT / "docs/experiments/s3-10-drawn-pixel.json").read_text())

def check_all(doc):
    fixtures = {"doc": doc, "before": before, "oracle": oracle, "run": doc["the_run"]}
    count = 0
    for name, fn in vars(placement).items():
        if name.startswith("test_") and callable(fn):
            fn(**{arg: fixtures[arg] for arg in inspect.signature(fn).parameters})
            count += 1
    return count

print("Baseline original placement test functions:", check_all(after))
mutations = []
d = copy.deepcopy(after)
d["the_run"]["probes"][0]["hover"]["timed_out"] = True
mutations.append(("synthetic timeout without updating disagreements", d))
d = copy.deepcopy(after)
p = next(p for p in d["the_run"]["probes"] if p["id"] == "boundary_north")
p["drawn_cell"]["row"] = 999
p["rgba_under_the_pointer"] = [0, 0, 0, 0]
mutations.append(("raw picture contradicts the saved per-probe verdict", d))
d = copy.deepcopy(after)
for probe in (d["the_run"]["probes"][0]["hover"], d["the_real_pointer_pass"]["probes"][0]):
    probe["card_text"] = "Fabricated agreement"
    probe["cell_label"] = "(row 999, col 999)"
mutations.append(("both pointers agree on a fabricated card and label", d))
d = copy.deepcopy(after)
d["the_run"]["probes"][0]["hover"]["placed_on_the_probe_cell"] = False
d["the_real_pointer_pass"]["probes"][0]["placed_on_the_probe_cell"] = False
mutations.append(("both pointers explicitly missed the requested cell", d))
d = copy.deepcopy(after)
d["findings"] = [{"what": "A current failure was recorded here."}]
mutations.append(("nonempty current findings beside a clean verdict", d))
d = copy.deepcopy(after)
d["the_furniture_over_the_map_pane"]["points_sampled"] = 50001
mutations.append(("lattice count inconsistent with the saved canvas dimensions", d))
for name, doc in mutations:
    print("DOCTORED RECORD ACCEPTED:", name, "/", check_all(doc), "original test functions")

class SourceView:
    def __init__(self, path, replacements):
        self.path = path
        self.name = path.name
        self.replacements = replacements
    def read_text(self, *args, **kwargs):
        source = self.path.read_text(*args, **kwargs)
        pair = self.replacements.get(self.path)
        if pair:
            find, replace = pair
            assert source.count(find) == 1, (self.path, source.count(find))
            source = source.replace(find, replace, 1)
        return source

original_pages = tripwire.MAP_PAGES

def check_tripwire(replacements):
    tripwire.MAP_PAGES = [tuple(SourceView(p, replacements) for p in row) for row in original_pages]
    try:
        tripwire.test_no_page_asks_maplibre_to_draw_the_credit_inside_the_map()
        tripwire.test_every_map_page_mounts_the_credit_into_a_strip_of_its_own()
    finally:
        tripwire.MAP_PAGES = original_pages

css = V2 / "spikes/g3-render/styles.css"
app = V2 / "spikes/g3-render/app.js"
proto_css = V2 / "spikes/g5a-protos/shared.css"
mount = "document.getElementById('map-credit').appendChild(credit.onAdd(map));"
anchor = "#map-credit a { color: inherit; text-decoration: underline; }"
css_mutations = [
    ("alpha-zero text", css, anchor, anchor + "\n#map-credit { color: rgba(107,107,112,0); }"),
    ("ancestor filter", css, anchor, anchor + "\n#map-credit { filter: opacity(0); }"),
    ("transparent text fill", css, anchor, anchor + "\n#map-credit { -webkit-text-fill-color: transparent; }"),
    ("one-pixel text in a full-height line", css, anchor, anchor + "\n#map-credit { font-size: 1px; line-height: 18px; }"),
    ("cancelled click", app, mount, mount + "\ndocument.getElementById('map-credit').addEventListener('click', e => e.preventDefault());"),
    ("wide prototype inner text over the map", proto_css, anchor, anchor + "\n@media (min-width: 900px) { #map-credit .maplibregl-ctrl-attrib-inner { transform: translateY(-100px); } }"),
    ("canvas smaller than the actual pane", css, anchor, anchor + "\n.mapwrap { position: relative; }\n#map canvas { height: 51% !important; }\n#map-credit { position: absolute; right: 0; bottom: 0; }"),
    ("compact true disguised by a trailing comment", app,
     "new maplibregl.AttributionControl({ compact: false })",
     "new maplibregl.AttributionControl({ compact: true }) /* compact: false */"),
]
check_tripwire({})
for name, path, find, replace in css_mutations:
    check_tripwire({path: (find, replace)})
    print("ORIGINAL TEXT TRIPWIRE ACCEPTED:", name)

from render_bundle_headless import contrast
print("Original contrast() for fully transparent text:", contrast("rgba(107,107,112,0)", "rgb(255,255,255)"))
print("No browser execution is performed by this reproducer.")
