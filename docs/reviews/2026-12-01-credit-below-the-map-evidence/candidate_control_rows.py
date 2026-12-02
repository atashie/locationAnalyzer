"""Candidate rows for control_credit_strip.py, prepared from source analysis.
NOT observed browser results: False/False below are predictions to verify in Chrome.
Importing this file only defines rows; it NEVER invokes run_controls or edits source files.
M01 is the proposed fourteenth row. No third-party JavaScript is included.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "v2/scripts"))
from control_credit_strip import G3, PROTO, STRIP_RULE, MOUNT, PROTO_MOUNT
from control_off_state_guards import Mutation

A = "#map-credit a { color: inherit; text-decoration: underline; }"
CANDIDATES = [
    Mutation("M01: transparent ink passes opaque contrast arithmetic", "styles.css", STRIP_RULE,
             STRIP_RULE.replace("color: var(--muted);", "color: rgba(107, 107, 112, 0);"),
             False, False, "Invisible ink; contrast() ignores the alpha channel", guard=G3),
    Mutation("M02: filter on the unexamined strip ancestor", "styles.css", A,
             A + "\n#map-credit { filter: opacity(0); }", False, False,
             "The control's own filter is none and CSS opacity remains 1", guard=G3),
    Mutation("M03: transparent glyph fill with opaque color", "styles.css", A,
             A + "\n#map-credit { -webkit-text-fill-color: transparent; }", False, False,
             "Chrome glyph fill differs from computed color", guard=G3),
    Mutation("M04: one-pixel credit in an eighteen-pixel line", "styles.css", A,
             A + "\n#map-credit { font-size: 1px; line-height: 18px; }", False, False,
             "Container dimensions pass; the collected font size is never judged", guard=G3),
    Mutation("M05: licence link hit but its navigation cancelled", "app.js", MOUNT,
             MOUNT + "\ndocument.getElementById('map-credit').addEventListener('click', e => e.preventDefault());",
             False, False, "Hit testing does not exercise the click default action", guard=G3),
    Mutation("M06: copyright substring on the wrong host", "shared.js",
             'href="https://www.openstreetmap.org/copyright"',
             'href="https://example.invalid/?openstreetmap.org/copyright"', False, False,
             "MUST_LINK is a substring test, not a parsed URL check", guard=PROTO),
    Mutation("M07: wide prototype text translated over the map", "shared.css", A,
             A + "\n@media (min-width: 900px) { #map-credit .maplibregl-ctrl-attrib-inner { transform: translateY(-100px); } }",
             False, False, "Below-fold cover missed before scroll; only outer details box checked after", guard=PROTO),
    Mutation("M08: credit inside pane but beyond shrunken canvas", "styles.css", A,
             A + "\n.mapwrap { position: relative; }\n#map canvas { height: 51% !important; }\n#map-credit { position: absolute; right: 0; bottom: 0; }",
             False, False, "Pane and canvas rectangles are never required to agree", guard=G3),
    Mutation("M09: compact true disguised by inline comment", "app.js",
             "new maplibregl.AttributionControl({ compact: false })",
             "new maplibregl.AttributionControl({ compact: true }) /* compact: false */",
             False, False, "Initial open credit passes, then drag removes compact-show and hides inner text", guard=G3),
]
