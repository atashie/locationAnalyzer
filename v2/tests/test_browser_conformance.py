"""The browser decoder, checked against Python's — S3.5.

`spikes/g3-render/worker.js` is the only implementation a household's answer actually passes
through, and a Python round trip cannot protect it. `worker_conformance.mjs` replays
`scripts/make_wire_vectors.py`'s vectors through the real worker, driven by its real message
protocol with `self` shimmed. This runs that under pytest, so the browser check happens on every
suite run rather than when someone remembers to type `node`.

It **skips** when node is absent and when the vectors have not been generated, and says which —
a silent pass would be worse than no test.
"""
from __future__ import annotations

import ast
import functools
import inspect
import json
import os
import pathlib
import re
import sys
import shutil
import subprocess

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from locfinder import wire  # noqa: E402
from locfinder.wire import READABLE_ENCODINGS  # noqa: E402

SPIKE = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g3-render"
HARNESS = SPIKE / "worker_conformance.mjs"
VECTORS = SPIKE / "fixtures" / "conformance" / "vectors.json"
#: The exported bundle's manifest, a gitignored build output. Defined HERE rather than beside its
#: first use further down, because a decorator is evaluated at import: the first version of the
#: guard below referred to the copy declared on line 66 and raised `NameError` at collection,
#: which took the whole suite down -- the very defect the guard was being added to prevent.
#: There are two more copies of this path in this file; they are not worth the churn today.
BUNDLE = SPIKE / "fixtures" / "published" / "manifest.json"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
@pytest.mark.skipif(not VECTORS.exists(),
                    reason="run scripts/make_wire_vectors.py to generate the vectors")
# The harness reads the published bundle, which is a gitignored build output. Without this it
# FAILED in a fresh checkout rather than skipping -- measured 2026-12-07,
# `docs/experiments/s3-18-the-suite-in-a-fresh-checkout.json`. A failure tells somebody who has
# just cloned the repository that the code is broken.
@pytest.mark.skipif(not BUNDLE.exists(),
                    reason="run scripts/export_published_layers.py to build the bundle")
def test_the_browser_decoder_agrees_with_the_python_one():
    out = subprocess.run(["node", str(HARNESS)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, f"{out.stdout}\n{out.stderr}"
    assert "all browser conformance checks passed" in out.stdout
    # A harness that silently ran nothing would also exit 0.
    assert out.stdout.count("PASS  ") >= 30, out.stdout


@pytest.mark.skipif(not VECTORS.exists(), reason="vectors not generated")
def test_the_vectors_cover_every_status_code_the_published_layer_produces():
    """The real-window group is only evidence if the window actually contains every code. The
    generator refuses to write one that does not; this asserts the artifact on disk kept that
    property, so a stale regeneration cannot quietly weaken the check."""
    data = json.loads(VECTORS.read_text(encoding="utf-8"))
    assert data["encoding"] in READABLE_ENCODINGS
    real = [g for g in data["groups"] if "published layer window" in g["name"]]
    assert real, "no real-layer group in the vectors"
    present = set(real[0]["status_codes_present"])
    assert {0, 1, 2} <= present, f"the window is missing a status code: {sorted(present)}"

CARD = SPIKE / "card_selftest.mjs"
PUBLISHED = SPIKE / "fixtures" / "published" / "manifest.json"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
@pytest.mark.skipif(not PUBLISHED.exists(),
                    reason="run scripts/export_published_layers.py to build the bundle")
def test_the_card_says_the_right_thing_including_what_it_declines_to_say():
    """The per-criterion card's **words**, which no message-level check can see.

    `worker_conformance.mjs` checks the `explainAt` reply. A correct reply still becomes a wrong
    disclosure if the rendering prints "no restrictions" where the layer does not disclose, a bare
    "20 min" where the 20 is a lower bound, or one shop where the pipeline chose a node carrying
    three. `card.js` holds those as pure functions for exactly that reason, and
    `card_selftest.mjs` feeds them both hand-built replies and 40,000 real ones from the shipped
    bundle.
    """
    out = subprocess.run(["node", str(CARD)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, f"{out.stdout}\n{out.stderr}"
    assert "all card checks passed" in out.stdout
    assert out.stdout.count("PASS  ") >= 15, out.stdout
    # The real-bundle pass is only evidence if the sample reached all three outcomes and a
    # shared-node destination, which that check asserts and prints. A run that silently exercised
    # 40,000 identical passing cells would otherwise look the same from here.
    assert '"PASS":' in out.stdout and '"UNKNOWN":' in out.stdout, out.stdout
    assert "of those a shared node" in out.stdout, out.stdout


CARD_JS = SPIKE / "card.js"
PUBLISHED_MANIFEST = SPIKE / "fixtures" / "published" / "manifest.json"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_the_cards_estimate_note_is_the_encoders_own_rounding_rule():
    """**The card makes two claims about this pipeline, and this is what holds them to it.**

    `card_selftest.mjs` pins the sentence as a literal, which is a tautology: the sentence is
    checked against itself. The two claims inside it are checkable against code.

    * "rounded up to the whole minute". `grid.encode_minutes` is `ceil`, so a cell displaying
      12 min holds a model time in `(11, 12]` and the number shown **overstates** by up to 60 s.
      "Rounded" alone reads as "to the nearest", which is a different and flattering claim --
      601 s is 11 minutes to this encoder and 10 to the nearest. The byte is a decision input and
      `ceil` is right; `grid.py` justified its display cost with "nothing displays it", and this
      card displays it, so the word has to carry the direction.
    * "measured from the centre of this cell". `build_layer_surface` evaluates
      `grid.cell_centers_xy()`, not a door and not the pointer. A household standing at an actual
      address is up to half a cell diagonal from the point we answered for.

    Both are read from the running code rather than from a copy: the string comes out of the real
    `card.js` through node, the minute out of the real `encode_minutes`.
    """
    import numpy as np

    from locfinder.grid import ENCODING, encode_minutes
    from locfinder.traveltime.layer import build_layer_surface

    # The encoder, by behaviour and not by name.
    assert int(encode_minutes(np.array([601.0]))[0]) == 11, "encode_minutes no longer rounds up"
    assert int(np.rint(601.0 / 60.0)) == 10, "the control for what 'to the nearest' would claim"
    assert "ceil" in ENCODING, ENCODING

    # **This check used to license the wrong sentence** -- pass 55 F1. It asserts that the
    # producer evaluates SOURCE cell centres, which is true, and that was used to justify the
    # card saying "measured from the centre of this cell". The card's cell is a cell of the
    # REPROJECTED raster, which is a different grid. The fact is right; the sentence it was
    # quoted in support of was not. Both halves are now checked.
    src = inspect.getsource(build_layer_surface)
    assert "cell_centers_xy()" in src, (
        "the published seconds are no longer evaluated at source cell centres, so the card's "
        "'a nearby grid point' no longer describes anything")

    # The card, from the running file rather than a transcription of it.
    script = (
        "require(process.argv[1]);"
        "const C = globalThis.G3Card;"
        "console.log(JSON.stringify({ note: C.ESTIMATE_NOTE, included: C.VERDICT_TEXT.INCLUDED }));"
    )
    out = subprocess.run(["node", "-e", script, str(CARD_JS)],
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, f"{out.stdout}\n{out.stderr}"
    card = json.loads(out.stdout)

    assert "rounded up" in card["note"], (
        f"the encoder rounds up and the card does not say so: {card['note']!r}")
    assert "nearest" not in card["note"], (
        f"the encoder is ceil, so 'nearest' overstates its own accuracy: {card['note']!r}")
    assert "not your address" in card["note"], card["note"]
    assert "centre of this cell" not in card["note"], (
        "the card names the displayed cell's centre as the measurement origin again; "
        "test_the_displayed_cells_centre_is_not_where_the_time_was_measured says how far that is "
        "from the truth")

    # And the headline is a claim about the model, not about the place. The sentence it replaced
    # is recorded here because it is what a reader of `docs/experiments/s3-11/` sees on the
    # screenshot, and a silent revert would otherwise look like the original wording.
    assert card["included"] == "The model estimates this cell meets your limits.", card["included"]
    assert "satisfied here" not in card["included"], (
        "the affirmative headline asserts a fact about the place again; pass 54 asked for a "
        "statement about the model")


def test_the_displayed_cells_centre_is_not_where_the_time_was_measured():
    """**The measurement behind pass 55 F1**, so the card's wording cannot drift back.

    The card names a cell. That cell is a cell of the PUBLISHED raster -- WGS84 lon/lat, 514 x
    643. The seconds were computed at the centres of a **UTM** grid of 100 m squares, and the
    published raster is a NEAREST reprojection of it (the manifest's own `note` says so). So a
    published cell carries a time measured at some UTM cell's centre, and that point is not the
    published cell's centre.

    This measures the gap instead of arguing about it. If it ever collapses -- if the publication
    stops being a reprojection, or the two grids are aligned -- "the centre of this cell" becomes
    sayable again and this test will say so by failing.
    """
    pyproj = pytest.importorskip("pyproj")
    manifest = PUBLISHED_MANIFEST
    if not manifest.exists():
        pytest.skip("run scripts/export_published_layers.py to build the bundle")
    man = json.loads(manifest.read_text(encoding="utf-8"))
    entry = next(l for l in man["layers"] if l["id"] == "own_triangle_grocery_walk")
    cell_m = float(entry["cell_m"])
    assert "Reprojected from UTM" in man["note"], (
        "the publication no longer declares itself a reprojection, so this test's premise is "
        "no longer established by the artifact")

    import numpy as np

    nrows, ncols = man["nrows"], man["ncols"]
    west, south, east, north = man["bounds_wgs84"]
    # Every 7th centre: enough to characterise the distribution, fast enough for a unit test.
    lons = west + (np.arange(0, ncols, 7) + 0.5) * (east - west) / ncols
    lats = north - (np.arange(0, nrows, 7) + 0.5) * (north - south) / nrows
    to_utm = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32617", always_xy=True)
    LON, LAT = np.meshgrid(lons, lats)
    x, y = to_utm.transform(LON.ravel(), LAT.ravel())
    # Distance from each published centre to the centre of the 100 m square it falls in. The
    # source grid's origin phase does not matter: NEAREST takes the nearest source centre.
    gap = np.hypot(np.mod(x, cell_m) - cell_m / 2.0, np.mod(y, cell_m) - cell_m / 2.0)

    assert np.median(gap) > 20.0, (
        f"the two grids now agree to within {np.median(gap):.1f} m at the median, so the card "
        "could say 'the centre of this cell' again -- check before loosening the wording")
    assert gap.max() > 60.0, gap.max()
    assert gap.max() <= cell_m * 2 ** 0.5 / 2 + 1e-6, (
        f"{gap.max():.2f} m exceeds half the {cell_m:.0f} m diagonal, so this is not the "
        "offset it is supposed to be measuring")


CONTROL = SPIKE / "byteswap_control.mjs"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
@pytest.mark.skipif(not VECTORS.exists(), reason="vectors not generated")
def test_a_recorded_expectation_and_not_a_structural_check_catches_a_byte_swap():
    """**A positive control on a check**, and the reason the byte-swap group exists.

    The destination plane is the only `uint16` plane, so it is the only one with a byte order, and
    read the wrong way round its ordinals are *valid* -- they index real destinations -- and wrong.
    With small ordinals a swap lands out of range and the bounds check fires, which hides the real
    hazard. The `byte-swap survivors` group holds a 300-entry table with cells at ordinals 1 and
    256, which swap into each other, so no structural check can see the difference.

    This runs the big-endian mutation against **only** that group, because the mutation runner
    stops at the first failing check -- a different group's bounds check -- so without this the
    group built for the hazard would never be the thing that caught it.

    **Renamed after pass 49 finding 6**, which withdrew the claim this test used to assert. The
    name comparison is not what catches a byte swap: the vectors record the expected *ordinal*
    too, so the ordinal comparison fires first. What a swap survives is the structural bounds
    check; what catches it is comparing against a recorded expectation at all. The same finding
    showed the control could print `CONFIRMED` without performing an endian mutation, so it now
    requires its mutation to have applied, the baseline to answer completely correctly, and the
    mutated ordinals to be exactly the byte-swaps of the baseline's.
    """
    out = subprocess.run(["node", str(CONTROL)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, f"{out.stdout}\n{out.stderr}"
    assert "CONFIRMED" in out.stdout, out.stdout
    assert "became exactly its byte-swap" in out.stdout, out.stdout
    assert "comparing against a recorded expectation" in out.stdout, out.stdout
    # The withdrawn claim must not come back.
    assert "only thing that catches" not in out.stdout, out.stdout


@pytest.mark.skipif(not VECTORS.exists(), reason="vectors not generated")
def test_the_vectors_carry_two_naming_layers_and_a_byte_swap_survivor():
    """Pass 48's twenty-seventh instance, encoded rather than remembered.

    Every *disclosing* fixture had exactly one disclosing layer, so a flag read from layer 0 was
    correct by accident and three real mutations passed all fifty checks. The destination plane
    was built with two naming layers from the start; this asserts the artifact on disk kept that
    property, because a fixture set can be weakened by a regeneration without anything failing.
    """
    data = json.loads(VECTORS.read_text(encoding="utf-8"))
    groups = {g["name"]: g for g in data["groups"]}

    two = groups.get("two layers that both name destinations")
    assert two, "no group with two naming layers"
    naming = [l for l in two["layers"] if l.get("dest_file")]
    assert len(naming) == 2, f"{len(naming)} naming layers, expected 2"
    # `or True` made this vacuous in the first version -- a check that cannot fail, in the test
    # written to stop checks that cannot fail. What it has to assert is the property that makes a
    # layer-0 read WRONG: the two layers must name DIFFERENT ordinals at the same cell, or reading
    # layer 0 for layer 1 would be right by accident.
    planes = {}
    for case in two["cases"]:
        for q in case.get("destination_at", []):
            for n in (q.get("names") or []):
                planes.setdefault(q["col"], {})[n["layer"]] = n["ordinal"]
    differing = [col for col, byl in planes.items()
                 if len(byl) > 1 and len(set(byl.values())) > 1]
    assert differing, (
        "no cell has two layers naming different ordinals, so a destination read from layer 0 "
        f"would be correct by accident: {planes}")
    # And one layer must have a cell the other does not publish, which is what makes the per-layer
    # indexing inside the INIT invariant loop load-bearing rather than only the query's.
    assert len(two["dest_tables"]) == 2 and all(two["dest_tables"])
    assert any(c.get("destination_at") for c in two["cases"])

    mixed = groups.get("one layer names a destination and one does not")
    assert mixed, "no mixed naming/silent group"
    assert sum(1 for l in mixed["layers"] if l.get("dest_file")) == 1

    swap = groups.get("destination ordinals that survive a byte swap")
    assert swap, "no byte-swap group"
    table = swap["dest_tables"][0]
    assert len(table["destinations"]) > 256, (
        "the byte-swap table must be larger than 256 entries, or a swapped ordinal lands out of "
        "range and the bounds check catches it instead of the name comparison")
    ordinals = [n["ordinal"] for c in swap["cases"] for q in c["destination_at"]
                for n in (q["names"] or [])]
    assert 1 in ordinals and 256 in ordinals, (
        f"the group must exercise a byte-swap PAIR; it uses {sorted(set(ordinals))}")


# ---- ask 24a: a criterion you are not using must not look like one you cannot have ----------
#
# THIS IS A TRIPWIRE, NOT THE GUARD. It reads `styles.css` and `app.js` as text, and the review
# of the first repair (docs/reviews/2026-12-01-criterion-off-state-review-findings.md) found
# seven ways to reintroduce the defect that no text search can see: `opacity`, a named colour, a
# three-digit hex, an uppercase keyword, a second `:root`, and a brace hidden inside a comment or
# a string. What a browser computes is the only answer about what a browser shows, so the
# assertions that matter live in `scripts/render_bundle_headless.py::check_panel`. These catch
# the naive reintroduction cheaply, on every suite run, with no browser.

STYLES = SPIKE / "styles.css"
APP = SPIKE / "app.js"

#: Colour keywords this tripwire can evaluate. Deliberately tiny: anything else makes it say so
#: rather than skip the declaration, because a silent skip is how `color: white` got through.
NAMED_COLOURS = {"white": "#ffffff", "black": "#000000"}


def _strip_css_noise(css: str) -> str:
    """Comments and quoted strings replaced by spaces, so counting braces means something.

    Every false pass the review found in the walker below came from a brace that was not
    structural: `/* } */`, `content: "}"`, `[data-x="{"]`. Each one ended a rule early and
    shifted every rule after it, and the strikethrough then sat in a block whose selector came
    out empty. Spaces of the same length keep offsets intact.
    """
    out: list[str] = []
    i, n = 0, len(css)
    while i < n:
        if css.startswith("/*", i):
            end = css.find("*/", i + 2)
            end = n if end == -1 else end + 2
            out.append(" " * (end - i))
            i = end
        elif css[i] in "\"'":
            quote = css[i]
            j = i + 1
            while j < n and css[j] != quote:
                j += 2 if css[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(" " * (j - i))
            i = j
        else:
            out.append(css[i])
            i += 1
    return "".join(out)


def _css_rules(css: str, *, name: str = "styles.css") -> list[tuple[str, str]]:
    """(selector, declarations) for every rule, including rules inside `@media`.

    Depth-aware rather than a regex, so a `.layer` rule that moves inside a media query is still
    checked, and over comment-stripped text, so a brace inside a comment cannot end a rule.
    Refuses a stylesheet whose braces do not balance: a file this cannot parse must not be a
    file this passes.
    """
    text = _strip_css_noise(css)
    out: list[tuple[str, str]] = []
    buffer = ""
    stack: list[str] = []
    for char in text:
        if char == "{":
            stack.append(buffer.strip())
            buffer = ""
        elif char == "}":
            assert stack, f"{name} has a closing brace with nothing open; cannot be read"
            selector = stack.pop()
            if not selector.startswith("@"):
                out.append((selector, buffer))
            buffer = ""
        else:
            buffer += char
    assert not stack, f"{name} leaves {len(stack)} block(s) unclosed; cannot be read"
    return out


def _selector_targets(selector: str, *, inside: set[str], target: str) -> bool:
    """Whether this selector styles `.target` within an element carrying every class in `inside`.

    Class sets, not substrings. `".layer.off" in selector` calls `.layer.offstage` an off rule,
    which the review reproduced as a false failure, and the same sloppiness would accept a rule
    that never matches an off row.
    """
    compounds = [part for part in re.split(r"[\s>+~]+", selector.strip()) if part]
    if not compounds:
        return False
    classes = [set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", part)) for part in compounds]
    if target not in classes[-1]:
        return False
    return any(inside <= found for found in classes[:-1])


def _mentions_layer(selector: str) -> bool:
    """Whether any compound in this selector carries the `layer` class."""
    return any("layer" in set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", part))
               for part in re.split(r"[\s>+~]+", selector.strip()) if part)


def _css_variables(css: str, *, name: str = "styles.css") -> dict[str, str]:
    """The `:root` custom properties that hold a hex colour, LAST declaration winning.

    The first version returned on the first `:root` block it found. Appending
    `:root { --muted: #ffffff; }` therefore left the test reading the original value while the
    browser painted white, which the review reproduced.
    """
    found: dict[str, str] = {}
    for selector, body in _css_rules(css, name=name):
        if selector == ":root":
            found.update(re.findall(r"--([a-z-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\s*;", body))
    assert found, f"{name} has no :root colour variables"
    return found


def _resolve_colour(raw: str, variables: dict[str, str]) -> str:
    """A declared colour as `#rrggbb`, or an assertion naming what this cannot evaluate."""
    value = raw.strip().rstrip(";").strip()
    reference = re.fullmatch(r"var\(\s*--([a-z-]+)\s*\)", value)
    if reference:
        assert reference.group(1) in variables, f"--{reference.group(1)} is not defined in :root"
        value = variables[reference.group(1)]
    value = NAMED_COLOURS.get(value.lower(), value)
    if re.fullmatch(r"#[0-9a-fA-F]{3}", value):
        value = "#" + "".join(ch * 2 for ch in value[1:])
    assert re.fullmatch(r"#[0-9a-fA-F]{6}", value), (
        f"this tripwire cannot evaluate the colour {raw.strip()!r}. Add it to NAMED_COLOURS or "
        "rely on the browser guard for this page -- `render_bundle_headless.py::check_panel` "
        "for the criteria panel, `check_prototype_card_state.py` for the prototype cards -- "
        "which read what the browser computed. But do not let it pass unread, which is how "
        "`color: white` got through"
    )
    return value.lower()


def _off_class(app_js: str) -> str:
    """The one class the panel puts on a row whose criterion is not in use.

    A tripwire, and a weak one: it matches source spellings of `classList.toggle('…')`, so a
    call site rewritten with double quotes, a template literal, `classList.add`, or deleted
    outright is simply not seen. The review reproduced all of those. Requiring at least two
    occurrences that agree closes the case it was written for -- one of the two call sites
    reverted while the other is left alone -- and `check_panel` covers the rest by reading the
    panel after `Reset` as well as on load.
    """
    toggled = re.findall(r"classList\.toggle\(\s*'([A-Za-z-]+)'", app_js)
    assert len(toggled) >= 2, (
        f"found {len(toggled)} recognised row-class toggle(s) in app.js, expected at least two: "
        "the checkbox sync and `resetAll` both set it. A call site that stopped matching this "
        "pattern is unchecked by this test -- see `check_panel` for the guard that reads the "
        "rendered panel instead"
    )
    names = set(toggled)
    assert len(names) == 1, (
        f"the row's off state is written {len(names)} ways: {sorted(names)}. Every call site "
        "must name the same class, or `Reset` leaves rows styled by a selector nothing else sets"
    )
    return names.pop()


def _contrast(foreground: str, background: str) -> float:
    """WCAG 2.x contrast ratio between two `#rrggbb` colours."""
    def luminance(colour: str) -> float:
        channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                    for c in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def test_a_criterion_you_are_not_using_is_styled_off_not_unavailable():
    """Ask 24a, answered yes on 2026-12-01.

    The first render of the bundle showed nine of ten criteria struck through and greyed while
    every checkbox stayed clickable, so each criterion a household was NOT using was dressed as
    one it could not have. Strikethrough means "gone" nearly everywhere else on the web, and
    `CLAUDE.md`'s first line names the audience as non-tech-savvy.

    This pins the three properties that were wrong rather than the stylesheet's current text.
    """
    app = APP.read_text(encoding="utf-8")
    css = STYLES.read_text(encoding="utf-8")
    off = _off_class(app)

    assert off != "disabled", (
        "an unticked criterion is OFF, not disabled: its checkbox stays clickable and clicking "
        "it is the whole point of the panel (`input.disabled` is false on every row). "
        "`worker.js` correctly calls a layer contributing nothing to the fold disabled; the "
        "panel must not borrow that word for a control that is merely unticked."
    )

    styled = [selector for selector, _ in _css_rules(css)
              if _selector_targets(selector, inside={"layer", off}, target="name")]
    assert styled, (
        f"app.js puts `.{off}` on the row and styles.css styles no `.layer.{off} .name`. A "
        "rename finished in one file leaves the off state with no appearance at all, which is "
        "harder to notice than the bug it replaced."
    )

    for selector, body in _css_rules(css):
        if _mentions_layer(selector):
            # Case-insensitively: CSS keywords are, and `LINE-THROUGH` passed the first version.
            assert "line-through" not in body.lower(), (
                f"`{selector}` strikes a criterion out. Struck-through text reads as "
                "unavailable, not as off (ask 24a)."
            )


def test_an_unused_criterions_label_stays_readable():
    """Dimming is what replaced the strikethrough, so how far it dims is now load bearing.

    A label nobody can read is the same defect in a quieter form: this is the control a
    household has to find in order to switch the criterion ON. WCAG AA for body text is 4.5:1,
    and the rows sit on `--panel` while the page behind them is `--bg`, so both have to clear it.

    `check_panel` measures the rendered colour, which is the authority. This reads the
    declaration, so it cannot see `opacity`, specificity, `!important` or a runtime style.
    """
    css = STYLES.read_text(encoding="utf-8")
    variables = _css_variables(css)
    off = _off_class(APP.read_text(encoding="utf-8"))

    colours: list[str] = []
    for selector, body in _css_rules(css):
        if not _selector_targets(selector, inside={"layer", off}, target="name"):
            continue
        # `(?<![\w-])` so `background-color` stops matching, which the review reproduced as a
        # false failure.
        for raw in re.findall(r"(?<![\w-])color\s*:\s*([^;}]+)", body):
            colours.append(_resolve_colour(raw, variables))
    assert colours, f"no text colour is set for `.layer.{off} .name`"

    for foreground in colours:
        for background in (variables["panel"], variables["bg"]):
            ratio = _contrast(foreground, background)
            assert ratio >= 4.5, (
                f"an off criterion's label is {foreground} on {background}, {ratio:.2f}:1. "
                "Dimmed past readable is the strikethrough problem again: the household cannot "
                "read the thing it needs to click (ask 24a)."
            )


# ---- the opening-layer rule, in two languages -----------------------------------------------

OPENS_ON_CASES = [
    {},
    {"default_on": True},
    {"default_on": False},
    {"default_on": None},
    {"default_on": 0},
    {"default_on": 1},
    {"default_on": ""},
    {"default_on": "false"},
    {"default_on": "no"},
    {"default_on": []},
]

NODE_OPENS_ON = """
const vm = require('vm');
const fs = require('fs');
vm.runInThisContext(fs.readFileSync(process.env.CARD_JS, 'utf8'));
const cases = JSON.parse(process.env.CASES);
console.log(JSON.stringify(cases.map((c) => globalThis.G3Card.layerOpensOn(c))));
"""

#: The slider's opening minute, whose falsy cases diverge from the ON/OFF rule's. `0` is a finite
#: number and is HONOURED; `false` is a boolean and falls back -- and `isinstance(False, int)` is
#: True in Python, so a mirror that forgets to exclude bool honours it as the minute 0.
#: Held as named objects so the two traps can be looked up by IDENTITY. `list.index` compares
#: with `==`, and `0 == False` is True in Python, so looking them up by value read the `0` case
#: twice and left the `false` case unasserted -- this test's own subject, in this test.
THRESHOLD_ZERO = {"mode": "walk", "default_threshold_min": 0}
THRESHOLD_FALSE = {"mode": "walk", "default_threshold_min": False}
OPENING_THRESHOLD_CASES = [
    {"mode": "walk"},
    {"mode": "bike"},
    {"mode": "drive"},
    {"mode": "transit"},
    {"mode": "walk", "default_threshold_min": 35},
    {"mode": "drive", "default_threshold_min": 35},
    THRESHOLD_ZERO,
    {"mode": "walk", "default_threshold_min": None},
    THRESHOLD_FALSE,
    {"mode": "walk", "default_threshold_min": True},
    {"mode": "walk", "default_threshold_min": "35"},
    {"mode": "walk", "default_threshold_min": []},
    {"default_threshold_min": 12},
    {},
]

NODE_OPENING_THRESHOLD = """
const vm = require('vm');
const fs = require('fs');
vm.runInThisContext(fs.readFileSync(process.env.CARD_JS, 'utf8'));
const cases = JSON.parse(process.env.CASES);
console.log(JSON.stringify(cases.map((c) => globalThis.G3Card.layerOpeningThreshold(c))));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_the_python_opening_threshold_is_the_pages_opening_threshold():
    """Ask 26, the second constant. `measure_drawn_pixel.py` held the opening minute as a
    literal 20 beside a comment naming `app.js` as the source of truth, which is exactly how the
    layer stem drifted: a copy that agrees on the day it is written and is never compared again.

    The falsy cases are the point, and they do not line up with `layerOpensOn`'s. `0` is a
    finite number, so the page honours it and opens the slider at zero minutes. `false` is a
    boolean, so the page falls back to the mode's default -- and `isinstance(False, int)` is
    True in Python, so a mirror that checks only for a number reads `false` as the minute 0 and
    disagrees with the page about a slider a household is looking at.
    """
    env = dict(os.environ, CARD_JS=str(SPIKE / "card.js"),
               CASES=json.dumps(OPENING_THRESHOLD_CASES))
    done = subprocess.run(["node", "-e", NODE_OPENING_THRESHOLD], capture_output=True, text=True,
                          timeout=120, env=env)
    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    from_page = json.loads(done.stdout.strip())
    from_python = [wire.opening_threshold_min(case) for case in OPENING_THRESHOLD_CASES]

    assert len(from_page) == len(OPENING_THRESHOLD_CASES), "node answered a different number"
    disagreements = [(case, page, py) for case, page, py
                     in zip(OPENING_THRESHOLD_CASES, from_page, from_python) if page != py]
    assert not disagreements, (
        "the page and Python disagree about the minute the slider opens on: "
        + "; ".join(f"{case} -> card.js {page}, wire {py}"
                    for case, page, py in disagreements)
    )
    # A table every case answered 20 to would also show no disagreement.
    assert len(set(from_page)) >= 4, (
        f"the table no longer separates the answers it was written to separate: {from_page}"
    )
    # And the two traps are present rather than merely passing: `0` honoured, `false` not.
    # By identity, for the reason given at the table.
    at = {id(case): i for i, case in enumerate(OPENING_THRESHOLD_CASES)}
    assert from_page[at[id(THRESHOLD_ZERO)]] == 0, (
        "the page no longer honours a published 0, so the case this mirror was written around "
        "is gone and `isinstance(False, int)` would stop mattering"
    )
    assert from_page[at[id(THRESHOLD_FALSE)]] == 20, (
        "the page now honours `false` as a minute; a Python mirror reading it as 0 would then "
        "be right, and this test's reason for existing has changed"
    )


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_the_python_opening_rule_is_the_pages_opening_rule():
    """`wire.opens_on` decides which layer a Python measurement describes; `layerOpensOn` in
    `card.js` decides which criterion the page actually opens with. The same sentence in two
    languages, and nothing compared them until a measurement script drifted onto a layer no
    household sees unless they tick it.

    The falsy cases are the whole point. `card.js` asks `default_on !== false`, so `null`, `0`
    and `""` all open ON; a mirror written as `not layer["default_on"]`, or with `!=` instead of
    `is not`, agrees on `true` and `false` and disagrees on every one of those.
    """
    env = dict(os.environ, CARD_JS=str(SPIKE / "card.js"), CASES=json.dumps(OPENS_ON_CASES))
    done = subprocess.run(["node", "-e", NODE_OPENS_ON], capture_output=True, text=True,
                          timeout=120, env=env)
    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    from_page = json.loads(done.stdout.strip())
    from_python = [wire.opens_on(case) for case in OPENS_ON_CASES]

    assert len(from_page) == len(OPENS_ON_CASES), "node answered a different number of cases"
    disagreements = [(case, page, py) for case, page, py
                     in zip(OPENS_ON_CASES, from_page, from_python) if page != py]
    assert not disagreements, (
        "the page and Python disagree about which criteria open on: "
        + "; ".join(f"{case} -> card.js {page}, wire {py}" for case, page, py in disagreements)
    )
    # A run where card.js answered `true` to everything would also show no disagreement.
    assert from_page.count(False) == 1 and from_page.count(True) == len(OPENS_ON_CASES) - 1, (
        f"the table no longer separates the two answers: {from_page}"
    )


# ---- ask 25: the same signal in the G5a prototypes ------------------------------------------
#
# `spikes/g5a-protos/shared.css` struck the TITLE of a muted card through, which is ask 24a's
# defect on another page: the badge beside it already reads "Muted - removed from the region
# (not just hidden)", so the words carry the meaning and the line only misstated it.
#
# **This tripwire exists under a correction.** I reported that rule as dead code because a grep
# for `state-off` found the stylesheet and nothing else. The class is assembled -- `shared.js`
# builds `'card state-' + st` -- so no search for the whole name could have found the call site,
# and the rule was live the whole time (ledger instance 69). What settles it is
# `scripts/check_prototype_card_state.py`, which clicks Mute in a real browser and reads the
# computed style. This is the cheap half, and it says below what it cannot see.

PROTOS = pathlib.Path(__file__).resolve().parents[1] / "spikes" / "g5a-protos"
SHARED_CSS = PROTOS / "shared.css"
SHARED_JS = PROTOS / "shared.js"

#: The prefix a card's state class is built from. This is the only half that must still be read
#: as text, because `renderCards` is not exported and needs a DOM; the STATUS half is executed.
CLASS_PREFIX = re.compile(r"'card state-'\s*\+\s*(\w+)")

#: Cards whose status `cardStatus` is asked about, chosen to separate the five values it returns.
CARD_STATUS_CASES = [
    {"off": True},
    {"off": True, "kind": "amenity", "category": "park"},
    {"kind": "amenity", "category": "park"},
    {"kind": "amenity", "category": "no-such-category"},
    {"options": [{"id": "a"}, {"id": "b"}], "optionsOf": "main street"},
    {},
]

#: **`global.window = {}` is the whole trick**, and not knowing it cost a false claim.
#: `shared.js` branches on `isNode` and `require`s `fixtures.js` and `regions.js`; the latter is
#: `window.REGIONS = {...}` with no module export, which throws a ReferenceError under node and
#: returns an empty `exports`. The shim prevents the throw, and an empty regions object is
#: sufficient for `cardStatus`, which touches only the card.
NODE_CARD_STATUS = """
const path = require('path');
global.window = global.window || {};
const api = require(path.join(process.env.PROTOS, 'shared.js'));
const cases = JSON.parse(process.env.CASES);
console.log(JSON.stringify(cases.map((c) => api.cardStatus(c))));
"""


@functools.lru_cache(maxsize=1)
def _muted_card_class() -> str:
    """The class a muted card carries, with the status half EXECUTED and only the prefix read.

    **This docstring used to say `shared.js` cannot be executed.** It said so on the strength of
    `regions.js` having no module export, and it said so in the same paragraph that cites ledger
    instance 69 -- a grep result read as proof of absence. Review finding C2: `global.window = {}`
    and it loads. So `cardStatus` is called here rather than pattern-matched, which closes every
    "a status written with double quotes / a template literal / a lookup table" hole at once.

    What is still a text read is the `'card state-' + st` prefix, because `renderCards` builds it
    inline and needs a DOM. `scripts/check_prototype_card_state.py` clicks Mute in a browser and
    reads the computed style; that remains the guard that settles anything.
    """
    source = SHARED_JS.read_text(encoding="utf-8")
    prefixes = CLASS_PREFIX.findall(source)
    assert len(prefixes) == 1, (
        f"`'card state-' + …` appears {len(prefixes)} times in shared.js. A card's state class "
        "is built from a prefix and a status, so this tripwire can only follow one such site; "
        "`scripts/check_prototype_card_state.py` reads the rendered card instead."
    )
    env = dict(os.environ, PROTOS=str(PROTOS), CASES=json.dumps(CARD_STATUS_CASES))
    done = subprocess.run(["node", "-e", NODE_CARD_STATUS], capture_output=True, text=True,
                          timeout=120, env=env)
    assert done.returncode == 0, (
        f"shared.js would not execute under node, which this test depends on since review "
        f"finding C2:\n{done.stdout}\n{done.stderr}")
    statuses = json.loads(done.stdout.strip())
    assert statuses[0] == "off", (
        f"`cardStatus` answers {statuses[0]!r} for a muted card, so the class this test goes on "
        "to check is not the one the page puts there"
    )
    # A build where every case answered 'off' would also satisfy the line above.
    assert len(set(statuses)) >= 4, (
        f"`cardStatus` no longer separates the states it is asked about: {statuses}"
    )
    return "state-" + statuses[0]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_a_muted_prototype_card_is_not_struck_through():
    """Ask 25, answered *fix* on 2026-12-01.

    Muting a card removes its criterion from the region, which is the same meaning as unticking
    one in the criteria panel, and the prototypes are what later interface work gets copied
    from. The state is carried by the grey left border, the muted text and the badge; the line
    through the name said "gone" instead.
    """
    css = SHARED_CSS.read_text(encoding="utf-8")
    off = _muted_card_class()

    for selector, body in _css_rules(css, name="shared.css"):
        if not any(off in set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", part))
                   for part in re.split(r"[\s>+~]+", selector.strip()) if part):
            continue
        # Case-insensitively: CSS keywords are, and `LINE-THROUGH` got through the first version
        # of the ask-24a guard.
        assert "line-through" not in body.lower(), (
            f"`{selector}` strikes a muted criterion out. A struck-through name reads as "
            "unavailable, and this card is what a household clicks to bring the criterion "
            "back (ask 25)."
        )


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_a_muted_prototype_card_still_says_it_is_muted_and_stays_readable():
    """Deleting the strikethrough must not leave a muted card looking applied.

    Two things replace it, and both are load bearing: the card dims to `--muted`, and its left
    border goes from `--ok` to `--off`. A rule that removed either would leave the only
    difference in a button's label. How far it dims matters for the same reason as in ask 24a --
    un-muting starts with reading the card -- so the dimmed colour has to clear WCAG AA against
    the panel it sits on and the page behind it.

    `scripts/check_prototype_card_state.py` measures the rendered colour, which is the
    authority. This reads the declaration, so it cannot see `opacity`, specificity,
    `!important`, a runtime style, or the assembled class that fooled me in the first place.
    """
    css = SHARED_CSS.read_text(encoding="utf-8")
    variables = _css_variables(css, name="shared.css")
    off = _muted_card_class()

    colours: list[str] = []
    borders: list[str] = []
    for selector, body in _css_rules(css, name="shared.css"):
        compounds = [set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", part))
                     for part in re.split(r"[\s>+~]+", selector.strip()) if part]
        # The card itself, not a descendant of it: `.card.state-off` is where both live.
        if not compounds or not ({"card", off} <= compounds[-1]):
            continue
        # `(?<![\w-])` so `background-color` and `border-left-color` stop matching.
        colours += re.findall(r"(?<![\w-])color\s*:\s*([^;}]+)", body)
        borders += re.findall(r"border-left-color\s*:\s*([^;}]+)", body)

    assert colours, (
        f"nothing sets a text colour on `.card.{off}`, so a muted card reads exactly like an "
        "applied one apart from its border. The state has to be visible in more than one way."
    )
    assert borders, (
        f"nothing sets `border-left-color` on `.card.{off}`, so a muted card keeps the green "
        "stripe that means applied."
    )
    for raw in borders:
        assert _resolve_colour(raw, variables) != variables["ok"], (
            "a muted card's left border is the same colour as an applied one's"
        )
    for raw in colours:
        foreground = _resolve_colour(raw, variables)
        assert foreground != variables["ink"], (
            "a muted card's text is the same colour as an applied one's"
        )
        for background in (variables["panel"], variables["bg"]):
            ratio = _contrast(foreground, background)
            assert ratio >= 4.5, (
                f"a muted card is {foreground} on {background}, {ratio:.2f}:1. Dimmed past "
                "readable is the strikethrough problem again: the household cannot read the "
                "card it needs in order to un-mute it (ask 25)."
            )
# ---- ask 27: the OpenStreetMap credit belongs below the map, not on top of it ----------------
#
# A real pointer at the published footprint's south-east corner landed on the word
# `contributors`: MapLibre draws its attribution control inside the map pane, bottom-right, and
# the control takes the pointer. 0.609% of the pane at 1600x1000, 1.883% at 700 wide, every cell
# underneath unreadable (docs/experiments/s3-14-placement-rerun-headless.json). Owner decision
# 2026-12-01: *"27) render the credit in teh strip below the map"*.
#
# THIS IS THE TRIPWIRE, NOT THE GUARD. It reads three files as text and can see none of what
# matters: where the credit actually renders, whether a pointer reaches the map, whether the
# credit is legible, whether the link can be clicked. Those are measured by
# `scripts/check_credit_outside_the_map.py`, which drives a real browser over all three pages and
# hit-tests the pane on a 4-pixel lattice. What these catch is the cheap reintroduction, on every
# suite run, with no browser: `attributionControl: true` coming back, or the mount disappearing.

#: Every page that builds a MapLibre map, and the file that builds it. A new page with a map and
#: no entry here is the hole this table cannot see; the browser guard's `PAGES` is the other half.
MAP_PAGES = [
    (SPIKE / "index.html", SPIKE / "app.js", SPIKE / "styles.css"),
    (PROTOS / "address-first.html", SHARED_JS, SHARED_CSS),
    (PROTOS / "describe-it.html", SHARED_JS, SHARED_CSS),
]


def _js_code_lines(source: str) -> str:
    """`source` with whole-line and block comments dropped, so a substring test reads code.

    The ask-27 control changed `compact: false` to `compact: true` in the mount and the assertion
    below went on passing: the comment above it explains what `compact: false` is for, and `in`
    cannot tell an instruction from an explanation about one. The same shape as the brace hidden
    in a CSS comment, and as ledger 69.

    Deliberately line-based rather than a scanner. `shared.js` contains `/[&<>"\']/g` and
    `/[\u2019\u2018\'`]/g` -- regex literals holding both kinds of quote and a backtick -- and a
    string-aware stripper walks straight off the end of them.

    **Inline `/* ... */` spans are removed too, which the first version did not do.** Review
    finding F5: `AttributionControl({ compact: true }) /* compact: false */` kept the phrase on
    the code line, and so did a whole-line `/* compact: false */`. Neither was covered by the
    "trailing comment" caveat this docstring used to end on. Checked first: neither map script
    contains `/*` inside a string or a regex literal, so removing the spans cannot eat code here.

    What it still cannot see is a `//` comment trailing a line of code, which is why the authority
    for ask 27 is `scripts/check_credit_outside_the_map.py`, and why the assertions below now pair
    every required phrase with a forbidden one -- looking for the good value without ruling out
    the bad one is the shape that survived this mutation.
    """
    kept = []
    in_block = False
    for line in source.splitlines():
        bare = line.lstrip()
        if in_block:
            if "*/" in line:
                in_block = False
                bare = line.split("*/", 1)[1].lstrip()
            else:
                continue
        if bare.startswith("/*") and "*/" not in bare:
            in_block = True
            continue
        if bare.startswith("//") or bare.startswith("*"):
            continue
        kept.append(re.sub(r"/\*.*?\*/", " ", line))
    return "\n".join(kept)


def _markup_without_comments(markup: str) -> str:
    """`markup` with `<!-- ... -->` removed. HTML comments cannot nest, so this is exact."""
    return re.sub(r"<!--.*?-->", " ", markup, flags=re.S)


def test_no_page_asks_maplibre_to_draw_the_credit_inside_the_map():
    """`attributionControl: true` is the defect, spelled out in one option.

    MapLibre's default is to draw the control in a corner OF THE PANE, where it covers the map
    and takes the pointer. Each page turns it off and mounts the control into its own strip
    instead, so the credit still comes from the map's sources and still answers for the licence.
    """
    for _, script, _ in MAP_PAGES:
        source = _js_code_lines(script.read_text(encoding="utf-8"))
        assert "attributionControl: false" in source, (
            f"{script.name} does not turn MapLibre's in-pane attribution control off. Its "
            "default corner is over the map, and a pointer there never reaches the map (ask 27)."
        )
        assert "attributionControl: true" not in source, (
            f"{script.name} asks MapLibre to draw the credit inside the map pane again"
        )


def test_every_map_page_mounts_the_credit_into_a_strip_of_its_own():
    """The markup, the mount and the styling, which only mean anything together.

    A strip with no control in it is an empty box; a control with no strip to go in has nowhere
    to be; and a strip nothing styles is a bare line of text with no separation from the map. The
    browser guard judges the result -- this says the three parts are present.
    """
    for page, script, styles in MAP_PAGES:
        markup = _markup_without_comments(page.read_text(encoding="utf-8"))
        assert 'id="map-credit"' in markup, (
            f"{page.name} has no `#map-credit` strip for the credit to go in (ask 27)"
        )
        # Inside the wrapper that holds the map, so the two read as one component. A strip at the
        # far end of the document is not "the strip below the map".
        wrapper = re.search(r'<div class="mapwrap">(.*?)</div>\s*</div>', markup, re.S)
        assert wrapper and 'id="map-credit"' in wrapper.group(1), (
            f"{page.name} has a `#map-credit` but not inside `.mapwrap` beside the map"
        )
        source = _js_code_lines(script.read_text(encoding="utf-8"))
        assert "AttributionControl" in source and "map-credit" in source, (
            f"{script.name} does not mount MapLibre's AttributionControl into `#map-credit`, so "
            "turning the in-pane control off leaves the page with no credit at all -- which the "
            "tile licence does not allow"
        )
        assert "compact: false" in source, (
            f"{script.name} lets the credit collapse to a button. In the pane it rendered "
            "compact at every window size measured, and a credit behind an `i` is one more "
            "thing to find"
        )
        # **And the bad value ruled out, not just the good one present.** Finding F5: the mutation
        # left `compact: false` in a trailing comment and set `compact: true` in the code, and
        # this assertion passed. Why it matters beyond tidiness: the Tile Usage Policy asks for
        # attribution that is not hidden behind a toggle, and both pinned MapLibre versions drop
        # `maplibregl-compact-show` when the map is dragged.
        assert "compact: true" not in source, (
            f"{script.name} asks the credit to collapse behind an `i` button, so the credit a "
            "household is left with after panning the map is a button"
        )
        rules = [body for selector, body in _css_rules(styles.read_text(encoding="utf-8"),
                                                       name=styles.name)
                 if "#map-credit" in selector]
        assert rules, f"{styles.name} styles no `#map-credit`"
        assert any("background" in body for body in rules), (
            f"{styles.name} gives `#map-credit` no background, so the credit sits on whatever is "
            "behind it and the contrast it was measured at is not the contrast it has"
        )
# ---- the controls, and whether anything is wired to them ------------------------------------
#
# THIS IS THE TRIPWIRE, NOT THE GUARD. Whether a household can press these is a question about hit
# testing, `pointer-events`, and whatever is drawn over them, and it is answered by
# `scripts/press_the_controls_with_a_real_pointer.py`, which presses each control with a real
# browser input event and then reads the page's own surface. Ledger 71: `btn.click()` reaches the
# node directly and keeps passing while a household cannot press the button at all.

#: Each control and the function the page must attach to it, read as a pair so a handler that is
#: renamed in one place and not the other shows up here rather than in a browser run.
#: Each control's id in the markup, the name `app.js` holds it under, and the handler it must be
#: wired to. **The middle column is why this is a triple.** With only the id and the handler, the
#: listener could be attached to ANY element and all three assertions still held: rewriting
#: `el.btnClear.addEventListener('click', clearPolygon)` as `el.btnReset.addEventListener(...)`
#: left Clear with no handler and this test green. Review 2026-12-02, finding 6.
WIRED_CONTROLS = [
    ("btn-polygonize", "btnPolygonize", "polygonize"),
    ("btn-clear", "btnClear", "clearPolygon"),
    ("btn-bench", "btnBench", "autoBench"),
    ("btn-reset", "btnReset", "resetAll"),
]


def test_every_control_on_the_render_spike_is_wired_to_a_handler():
    """A button in the markup with nothing listening is a control that does nothing.

    The browser pass catches it too, by pressing the button and watching the page not change.
    This catches it in the suite, in a second, which is where a half-finished rename should be
    caught.
    """
    markup = SPIKE.joinpath("index.html").read_text(encoding="utf-8")
    source = _js_code_lines(APP.read_text(encoding="utf-8"))
    for control, held_as, handler in WIRED_CONTROLS:
        assert f'id="{control}"' in markup, f"{control} is gone from index.html"
        assert f"{held_as}.addEventListener('click', {handler})" in source, (
            f"nothing listens for a click on {control}: `app.js` has no "
            f"`{held_as}.addEventListener('click', {handler})`. A button with no handler is a "
            "control that does nothing, and the markup still shows it as something to press. "
            "The element is named here as well as the handler, because a listener attached to "
            "some other button satisfies both halves separately"
        )
        assert f"{held_as}:" in source or f"{held_as} =" in source, (
            f"`app.js` listens on `{held_as}` and never binds that name to an element, so the "
            f"listener for {control} is attached to nothing"
        )
        assert f"function {handler}" in source, (
            f"{control} is wired to `{handler}`, which `app.js` does not define"
        )


def test_every_criterion_slider_is_named_and_says_its_unit():
    """A tab stop that announces nothing is not a control for somebody using a screen reader.

    Nothing on this project pressed Tab until 2026-12-02, and the ten threshold sliders had no
    accessible name at all: the `<label>` beside each one belongs to the checkbox, and the slider
    had no label, no `aria-label`, no `aria-labelledby` and no `aria-valuetext`. A reader
    announced "slider, 20" -- no criterion, no unit, and a number whose meaning lives in a
    `<span>` nothing connected to it. `scripts/reach_the_controls_with_a_keyboard.py` measures it
    in a browser; this catches a half-finished edit in a second.
    """
    source = _js_code_lines(APP.read_text(encoding="utf-8"))
    assert 'type="range"' in source, "app.js no longer builds the criterion sliders"
    assert 'aria-labelledby="name-${i}"' in source, (
        "the criterion slider has no `aria-labelledby`, so its accessible name is empty and a "
        "keyboard user is told only that it is a slider"
    )
    assert 'id="name-${i}"' in source, (
        "the row's label has lost the id the slider's `aria-labelledby` points at, so the slider "
        "names an element that does not exist -- which is the same as having no name"
    )
    assert "aria-valuetext" in source, (
        "nothing sets `aria-valuetext` on the slider, so its value is announced as a bare number "
        "with no unit: `20`, not `20 minutes or less`"
    )
    assert "setAttribute('aria-valuetext'" in source, (
        "`aria-valuetext` is mentioned but never set, so it does not follow the slider"
    )


def _cdp_methods(source: str) -> set[str]:
    """Every DevTools method this file actually calls, read from the call sites.

    `ws.call("Input.dispatchMouseEvent", ...)` puts the method in the first argument, so an
    argument is checkable and a mention is not. **A token search could not tell the two apart**:
    the runner's own docstring says the words `Input.dispatchMouseEvent`, so deleting every
    dispatch call and keeping the docstring passed the old assertion. That is instance 72 in a
    tripwire written the day after instance 72. Review 2026-12-02, finding 7.
    """
    called = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and node.args:
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                called.add(first.value)
    return called


def _injected_js(source: str) -> str:
    """The JavaScript this file injects: its module-level `*_JS` string constants, joined.

    Same reason as above. `elementFromPoint` is inside injected JS rather than at a call site, so
    what is checkable is that it is in the JS, not that the word is in the file.
    """
    out = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            if any(isinstance(t, ast.Name) and t.id.endswith("_JS") for t in node.targets):
                out.append(node.value.value)
    return "\n".join(out)


def test_the_real_pointer_pass_over_the_controls_is_committed():
    """`CLAUDE.md`: what is needed to rebuild an artifact is committed beside it."""
    runner = SPIKE.parents[1] / "scripts" / "press_the_controls_with_a_real_pointer.py"
    assert runner.exists(), f"{runner.name} is gone and the controls have no browser pass"
    source = runner.read_text(encoding="utf-8")
    called = _cdp_methods(source)
    assert "Input.dispatchMouseEvent" in called, (
        "the runner no longer CALLS `Input.dispatchMouseEvent`; whatever it says about itself, "
        f"the DevTools methods it calls are {sorted(called)}"
    )
    assert "elementFromPoint" in _injected_js(source), (
        "the runner's injected JavaScript no longer asks the browser's own hit test what is at a "
        "control, so a press that missed cannot be told from a control that did nothing"
    )
