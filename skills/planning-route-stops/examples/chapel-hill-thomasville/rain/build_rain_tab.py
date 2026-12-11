#!/usr/bin/env python3
"""Build the "Rain day" tab and merge it into the published page.

The published page (artifact bc120a95, "Three Roads South") has a tab that no committed
generator produces: "The grandparents' day" was built on 2026-11-18 outside this directory and
its generator never reached git. So the page cannot be rebuilt from build_page.py alone. The
snapshot of it as published, ../published-2026-11-18.html, is the base, and this script adds
one tab to it without touching the other three:

  1. run ../build_page.py on the rain options (rain/spec.json + rain/measured.json), which
     renders them with exactly the machinery that renders the nine;
  2. lift out that page's comparison panel and its switcher script, and rename their ids
     (panel-compare -> panel-rain, tl-head -> rtl-head, btn- -> rbtn-) so they cannot collide
     with the nine-option panel already on the page;
  3. replace the two sections that would only repeat the comparison tab (the bare corridors and
     the traffic note) with a rain-specific intro and a weather section built from the saved
     NWS forecast;
  4. insert the tab third, so "the reason is in the last tab" on the Our day map still points
     at the comparison tab;
  5. assert the merged page is well formed: unique ids, every tab controls a panel that exists,
     the three original panels byte-identical to the snapshot.

Since 2026-11-23 it also replaces two of those three panels, and the snapshot is now the source
of only the page's frame and the "All nine" tab:

  0a. "Our day" is the plan panel of the same build_page.py run, because rain/spec.json names
      the family's plan (the coastal rain day). The same code rendered the old plan, and was
      checked byte-identical to the live tab before it was pointed at the new one;
  0b. "The grandparents' day" is gp/build_gp.py's output, a generator written on 2026-11-23 to
      replace the one that never reached git. Its switcher script replaces the old one.

    python rain/assemble_rain_spec.py
    python ../../itinerary_compare.py --spec rain/spec.json --date 2026-11-25 --utc-offset -5 \\
        --out rain/measured.json          # run from the example directory, so the cache is shared
    python rain/build_rain_tab.py         # -> route-options-published.html
"""
import collections, html, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.dirname(HERE)
BASE = os.path.join(EX, "published-2026-11-18.html")
GEN = os.path.join(HERE, "rain-generated.html")          # build_page.py output, not committed
OUT = os.path.join(EX, "route-options-published.html")   # what gets published, not committed
NL = "\n"

SPEC = json.load(open(os.path.join(HERE, "spec.json"), encoding="utf-8"))
M = json.load(open(os.path.join(HERE, "measured.json"), encoding="utf-8"))
FC = json.load(open(os.path.join(HERE, "forecast-2026-11-22.json"), encoding="utf-8"))
# the family's plan is measured as its own option; it is the first tab, not a rain option
ORDER = [k for k in M["options"] if k != SPEC.get("plan", {}).get("option")]
NUMWORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
N_OPT = NUMWORD[len(ORDER)]

r = subprocess.run([sys.executable, os.path.join(EX, "build_page.py"), "--data", HERE, "--out", GEN],
                   capture_output=True, text=True)
if r.returncode:
    raise SystemExit("build_page.py failed on the rain options:\n" + r.stderr)
print(r.stdout.strip())
gen = io.open(GEN, encoding="utf-8").read()
base = io.open(BASE, encoding="utf-8").read()
SNAPSHOT = base

# ---- 0. the family's plan and the grandparents' tab (2026-11-23) ------------------------------
r = subprocess.run([sys.executable, os.path.join(EX, "gp", "build_gp.py")], capture_output=True, text=True)
if r.returncode:
    raise SystemExit("gp/build_gp.py failed:\n" + r.stdout + r.stderr)
print(r.stdout.strip())

def panel_span(doc, pid):
    a = doc.index(f'  <div class="panel" id="{pid}"')
    return a, doc.index('  <div class="panel" id="', a + 10)

a_, b_ = panel_span(gen, "panel-plan")
NEW_PLAN = gen[a_:b_]
assert "The day we are taking" in NEW_PLAN and SPEC["plan"]["lede"].split(",")[0] in NEW_PLAN
a_, b_ = panel_span(base, "panel-plan")
base = base[:a_] + NEW_PLAN + base[b_:]
NEW_GP = io.open(os.path.join(EX, "gp", "gp-panel.html"), encoding="utf-8").read().rstrip() + NL + NL
a_, b_ = panel_span(base, "panel-gp")
base = base[:a_] + NEW_GP + base[b_:]
GP_JS = io.open(os.path.join(EX, "gp", "gp-script.js"), encoding="utf-8").read().rstrip()
a_ = base.index('(function(){\n  var ORDER = ["lunch-only"')
b_ = base.index("})();", a_) + len("})();")
base = base[:a_] + GP_JS + base[b_:]

# ---- 1. lift the panel and its script out of the generated page ------------------------------
i0 = gen.index('  <div class="panel" id="panel-compare"')
i1 = gen.index('  <div class="prov">')
panel = gen[i0:i1].rstrip() + NL
s0 = gen.index("(function(){", gen.index("<script>"))
s1 = gen.index("})();", s0) + len("})();")
script = gen[s0:s1]

def section(title):
    return re.compile(r'\s*<section class="note">\s*<h2>' + re.escape(title) + r'</h2>.*?</section>',
                      re.S)

for t in ("The corridors, measured bare", "Why there is no traffic layer"):
    panel, n = section(t).subn("", panel)
    assert n == 1, f"expected one '{t}' section in the generated panel, found {n}"

REN = [('id="panel-compare"', 'id="panel-rain"'), ('aria-labelledby="tab-compare"', 'aria-labelledby="tab-rain"'),
       ('id="tl-head"', 'id="rtl-head"'), ('id="btn-', 'id="rbtn-'),
       ('aria-label="Choose an itinerary"', 'aria-label="Choose a rain-day itinerary"')]
REN.append(("<strong>No traffic layer</strong> &mdash; see below.",
            "<strong>No traffic layer</strong> &mdash; the reason is on the comparison tab."))
for a, b in REN:
    assert a in panel, a
    panel = panel.replace(a, b)

# The nine's "how every option is built" paragraph promises a short stop in the afternoon and a
# big stop timed for its opening or for lunch. Neither holds for every rain day (the fall-line
# day plays after lunch and goes straight on), so the rain tab states its own shape.
_built = re.compile(r'(<h2>How every option is built</h2>\s*)<p>.*?</p>', re.S)
_deps = sorted(o["depart"] for o in M["options"].values())
panel, n = _built.subn(lambda m_: m_.group(1) + (
    "<p>Each option has <strong>one substantial indoor stop</strong> of about two hours, lunch "
    "from a short list of nearby places, and short indoor stops around them. Each leaves early "
    "enough to arrive in daylight as far as the big stop allows, and late enough that nothing on "
    f'it is reached before it opens: anywhere from <span class="n">{_deps[0]}</span> to '
    f'<span class="n">{_deps[-1]}</span>.</p>'), panel)
assert n == 1, "the 'How every option is built' paragraph was not found in the generated panel"
for a, b in [('"panel-compare"', '"panel-rain"'), ('"tl-head"', '"rtl-head"'), ('"btn-"', '"rbtn-"')]:
    assert a in script, a
    script = script.replace(a, b)
script = script.replace("var CMP =", "var RAIN =").replace("CMP.", "RAIN.").replace("(CMP", "(RAIN")
assert "CMP" not in script
script = ("  // The rain-day panel: the same switcher as the nine, scoped to its own panel and ids.\n"
          + script)

# ---- 2. the intro and the weather section, from the spec and the saved forecast --------------
INTRO = SPEC["rain"]
def esc(s):
    return html.escape(s, quote=False)

def pop_row(place):
    p = FC["places"][place]["periods"][0]
    return (f'<tr><th scope="row">{esc(place)}</th><td class="n">{p["pop"]}%</td>'
            f'<td>{esc(p["short"])}</td><td class="n">{p["temp_f"]}&deg;F</td></tr>')

wx_rows = NL.join("          " + pop_row(p) for p in FC["places"])
fetched = FC["fetched_utc"].replace("T", " ").replace("Z", " UTC")
pops = {p: FC["places"][p]["periods"][0]["pop"] for p in FC["places"]}
thunder = [p.split(",")[0] for p in FC["places"]
           if "thunder" in FC["places"][p]["periods"][0]["short"].lower()]

def names(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]

def hm(sec):
    m = int(round(sec / 60.0))
    return f"{m // 60}h{m % 60:02d}"

def big_stop(k):
    for row in M["options"][k]["schedule"]:
        if SPEC["stops"][row["stop"]]["role"] == "excursion":
            return row
    raise SystemExit(f"{k} has no big stop")

def differ_li(k):
    o, b = M["options"][k], big_stop(k)
    name = SPEC["stops"][b["stop"]]["name"]
    late = "after sunset" if o["after_sunset"] else "before sunset"
    lunch = next(r["arrive"] for r in o["schedule"] if SPEC["stops"][r["stop"]]["role"] == "lunch")
    return (f'<strong>{esc(o["label"].split(": ", 1)[0])}</strong> &mdash; {esc(INTRO["kinds"][k])}. '
            f'Leave <span class="n">{o["depart"]}</span>; {esc(name)} at <span class="n">{b["arrive"]}</span> '
            f'for <span class="n">{b["dwell_min"]:.0f} min</span>; lunch at <span class="n">{lunch}</span>; '
            f'in at <span class="n">{o["arrive"]}</span>, {late}; '
            f'longest drive without a stop <span class="n">{hm(max(o["legs_s"]))}</span>.')

intro_html = NL.join([
    '  <section class="note plan-top rain-top">',
    '    <p class="eyebrow">If it rains</p>',
    f'    <h2 class="plan-h">{esc(INTRO["headline"])}</h2>',
    f'    <p class="plan-why">{esc(INTRO["lede"])}</p>',
    '    <ul>',
    *[f'      <li>{differ_li(k)}</li>' for k in ORDER],
    '    </ul>',
    '  </section>',
    ''])

weather_html = NL.join([
    '    <section class="note">',
    '      <h2>The forecast these were built against</h2>',
    f'      <p>National Weather Service daytime forecast for Wednesday, read {esc(fetched)}, three days out.'
    f' Every point on all three roads has rain in it; thunderstorms are forecast at {names(thunder)}.'
    f' Highest chance {max(pops.values())}%, lowest {min(pops.values())}%.</p>',
    '      <div class="scroll"><table class="wx">',
    '        <thead><tr><th>Place</th><th>Chance</th><th>Forecast</th><th>High</th></tr></thead>',
    '        <tbody>',
    wx_rows,
    '        </tbody>',
    '      </table></div>',
    f'      <p>{INTRO["weather_note"]}</p>',
    '    </section>'])

# the weather section goes where the two removed ones were: first in the closing columns
cols_at = panel.index('  <div class="cols">')
cols_at = panel.index(NL, cols_at) + 1
panel = panel[:cols_at] + weather_html + NL + panel[cols_at:]
open_end = panel.index(NL) + 1
panel = panel[:open_end] + NL + intro_html + panel[open_end:]

# ---- 3. merge -------------------------------------------------------------------------------
out = base
css = NL.join([
    "  /* rain-day tab (rain/build_rain_tab.py): group colour by corridor, not by position */",
    "  .grp.g-coastal .grp-h{color:var(--c-coastal)}",
    "  .grp.g-fall .grp-h{color:var(--c-fall)}",
    "  .grp.g-atl .grp-h{color:var(--c-atl)}",
    "  .rain-top{border-left-color:var(--c-gp)}",
    "  table.wx{min-width:30rem}",
    ""])
k = out.index("  @media (prefers-reduced-motion:reduce)")
out = out[:k] + css + out[k:]

tab_compare = ('    <button class="tab" role="tab" id="tab-compare"')
k = out.index(tab_compare)
out = out[:k] + ('    <button class="tab" role="tab" id="tab-rain" aria-selected="false" tabindex="-1"\n'
                 '            aria-controls="panel-rain">Rain day</button>\n') + out[k:]

k = out.index('  <div class="panel" id="panel-compare"')
out = out[:k] + panel + NL + out[k:]

k = out.index("(function(){\n  var tabs")
out = out[:k] + script + NL + NL + out[k:]

old_lede = ("The nine options the family&rsquo;s day was chosen from are the third.</strong></p>")
assert old_lede in out
out = out.replace(old_lede, (
    "The third is for rain: " + N_OPT + " days built around an indoor stop, and the family&rsquo;s day "
    "is the coastal one of them. The fourth is the nine dry-weather options the first plan was chosen "
    "from.</strong></p>"))

prov_k = out.index("  </div>\n</div>\n\n<script>")
out = out[:prov_k] + NL.join([
    "    <p><strong>Our day</strong> &mdash; since " + esc(SPEC["plan"]["decided"]) + ", the coastal rain day, rendered",
    "      by <span class=\"n\">build_page.py</span> from the plan in <span class=\"n\">rain/spec.json</span>; it replaces the",
    "      dry-weather plan of 2026-11-15. Exhilarate&rsquo;s hours for the 25th are confirmed with the operator.</p>",
    "    <p><strong>Rain day</strong> &mdash; added " + esc(SPEC["rain"]["built"]) + ". The three options are",
    "      measured and rendered by the same tools as the nine. Spec, measurements, forecast and",
    "      builder are in <span class=\"n\">rain/</span> beside the files above, on branch",
    "      <span class=\"n\">" + esc(SPEC["rain"]["branch"]) + "</span>. The grandparents&rsquo; tab had no generator in",
    "      git until 2026-11-23; it is now built by <span class=\"n\">gp/build_gp.py</span>, and the page by",
    "      merging into a snapshot of the 2026-11-18 page: <span class=\"n\">python rain/build_rain_tab.py</span>.</p>",
    ""]) + out[prov_k:]

# ---- 4. checks ------------------------------------------------------------------------------
ids = re.findall(r'\sid="([^"]+)"', out)
dup = [i for i, n in collections.Counter(ids).items() if n > 1]
assert not dup, f"duplicate ids in merged page: {dup}"
tabs = re.findall(r'<button class="tab"[^>]*aria-controls="([^"]+)"', out)
assert tabs == ["panel-plan", "panel-gp", "panel-rain", "panel-compare"], tabs
for t in tabs:
    assert f'id="{t}"' in out, t
for pid in ("panel-plan", "panel-gp", "panel-compare"):       # untouched, byte for byte
    def grab(doc):
        a = doc.index(f'<div class="panel" id="{pid}"')
        b = doc.index('<div class="panel" id="', a + 10) if pid != "panel-compare" else doc.index('<div class="prov">', a)
        return doc[a:b]
    if pid == "panel-gp":
        assert grab(base) == grab(out).replace(panel + NL, ""), pid
    else:
        assert grab(base) == grab(out), pid
# the new plan and grandparents' panels are exactly what their generators wrote, and the
# comparison of the nine is still the snapshot's, byte for byte
def grab_(doc, pid):
    a, b = panel_span(doc, pid)
    return doc[a:b]
assert grab_(out, "panel-plan") == NEW_PLAN
assert grab_(out, "panel-gp").startswith(NEW_GP.rstrip())
assert out[out.index('  <div class="panel" id="panel-compare"'):out.index('<div class="prov">')] == \
    SNAPSHOT[SNAPSHOT.index('  <div class="panel" id="panel-compare"'):SNAPSHOT.index('<div class="prov">')]
assert '"lunch-only"' not in out and "Wayne County Railfan" not in grab_(out, "panel-plan")
for k_ in ORDER:
    assert f'data-opt="{k_}"' in panel and f'id="rbtn-{k_}"' in panel, k_
    assert f'id="btn-{k_}"' not in out, k_
assert out.count("<script>") == 1 and out.count("</script>") == 1
# Two defects this tab shipped in draft, each caught by reading the page, now caught here:
# a singular count rendered "one options sit", and a pointer to a section this tab removes.
assert not re.search(r"one (options|stops) sit", out), "singular count rendered as plural"
assert "see below" not in panel, "the rain tab points at a section it does not have"
# Every div opened in the panel is closed in it, or the comparison tab would nest inside it.
assert panel.count("<div") == panel.count("</div>"), (panel.count("<div"), panel.count("</div>"))
# Nothing twice on one route: not the same stop, and not two branches of the same chain (the
# traveller rejected a morning with Krispy Kreme at Rock Hill and again at Augusta). A chain is
# the stop's name up to its town, compared on the first two words.
for k_ in ORDER:
    st = M["options"][k_]["stops"]
    assert len(st) == len(set(st)), f"{k_} visits a stop twice: {st}"
    brands = [" ".join(SPEC["stops"][x]["name"].lower().split()[:2]) for x in st]
    dup = {b_ for b_ in brands if brands.count(b_) > 1}
    assert not dup, f"{k_} stops at the same chain twice: {dup}"

# Every stop on every option is open when it is reached: the tab says each day leaves "late enough
# that nothing on it is reached before it opens", and a 04:00 start (2026-11-23) first broke that at
# two Cracker Barrels and two lunches. A stop whose hours are unknown is reported, not passed.
for k_ in ORDER:
    for row in M["options"][k_]["schedule"]:
        if row["hours"]["rollup"] != "open-on-arrival":
            raise SystemExit(f"{k_}: {row['stop']} reached at {row['arrive']} is {row['hours']['rollup']} "
                             f"({[(f['name'], f['verdict']) for f in row['hours']['facilities']]})")

# A rain option is built around its big indoor stop: if no facility there gives most of the halt,
# the option is wrong, not merely annotated. Unknown hours are not a pass -- they are reported.
for k_ in ORDER:
    for row in M["options"][k_]["schedule"]:
        if SPEC["stops"][row["stop"]]["role"] != "excursion":
            continue
        facs = row["hours"]["facilities"]
        best = max((f.get("usable_min") or 0) for f in facs if f["verdict"] in ("open", "opens", "always"))\
            if any(f["verdict"] in ("open", "opens", "always") for f in facs) else 0
        if best < 0.75 * row["dwell_min"]:
            raise SystemExit(f"{k_}: big stop {row['stop']} at {row['arrive']} gives only {best} of "
                             f"{row['dwell_min']:.0f} min ({[(f['name'], f['verdict']) for f in facs]})")
        print(f"  {k_}: {row['stop']} at {row['arrive']}, {best} of {row['dwell_min']:.0f} min usable")

io.open(OUT, "w", encoding="utf-8", newline="").write(out)
print(f"wrote {OUT}  ({len(out)/1024:.1f} KB; base {len(base)/1024:.1f} KB)")
