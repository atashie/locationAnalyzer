#!/usr/bin/env python3
"""The grandparents' tab: their Tesla, following the family's day.

Written 2026-11-23. The first version of this tab (published 2026-11-18) was built outside git
and its generator was never recovered (docs/engineering-notes/
feedback-a-tab-without-a-generator-freezes-the-page.md). This is its replacement, rebuilt
against the family's new plan -- the coastal rain day -- and committed so the tab can be
regenerated rather than hand-merged.

What it keeps from the 2026-11-18 tab, because the traveller had already seen and accepted it:
the car (2026 Model Y, trim unknown, Long Range assumed, 78 kWh usable at 290 Wh a mile), the
battery rules (leave at 100%, never arrive below 15%, never at the door below 20%, charge to what
the next stretch needs rounded up to 5% and never past 95%, 3 minutes a stop to park and plug
in), the page structure and its CSS classes, and supercharge.info as the charger list.

What it cannot keep: the charging-time curve. The old tab printed its charges but not its
curve, so CURVE below is fitted to the nine charges it printed (CALIBRATION), and the build
fails if any of them is reproduced worse than half a minute.

Inputs: ../rain/spec.json and ../rain/measured.json (the family's day is the spec's plan
option), ../measured.json (only for the map projection, so this map matches the old one), the
2026-11-18 snapshot (only for the baked basemap), and sites-2026-11-23.json (supercharge.info,
filtered to the region). Routing is the skill's own itinerary_compare._post, same engine and
cache as every other figure on the page.

Outputs: gp-panel.html and gp-script.js, merged into the page by ../rain/build_rain_tab.py, and
measured-gp.json, the legs and derived schedule for every option.

Nothing here names a winner. The options differ in how much of the day the grandparents spend
with the family and how late they can leave; the traveller weighs that.
"""
import html, io, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.dirname(HERE)
SK = os.path.dirname(os.path.dirname(EX))
sys.path.insert(0, SK)
import itinerary_compare as ic  # noqa: E402

ic._CACHE_DIR = os.path.join(EX, ".route-cache")
NL = "\n"

SPEC = json.load(open(os.path.join(EX, "rain", "spec.json"), encoding="utf-8"))
MEAS = json.load(open(os.path.join(EX, "rain", "measured.json"), encoding="utf-8"))
MAIN = json.load(open(os.path.join(EX, "measured.json"), encoding="utf-8"))
SITES_DOC = json.load(open(os.path.join(HERE, "sites-2026-11-23.json"), encoding="utf-8"))
SITES = {s["id"]: s for s in SITES_DOC["sites"]}
SNAP = io.open(os.path.join(EX, "published-2026-11-18.html"), encoding="utf-8").read()

FAM_K = SPEC["plan"]["option"]
FAM = MEAS["options"][FAM_K]
STOPS = SPEC["stops"]
ORIGIN, DEST = MEAS["origin"], MEAS["dest"]

# ---- the car ---------------------------------------------------------------------------------
USABLE_KWH = 78.0
WH_PER_MI = 290.0
PCT_PER_MI = WH_PER_MI / (USABLE_KWH * 1000.0) * 100.0
START, FLOOR, DOOR, CAP, STEP, PLUG_MIN = 100, 15, 20, 95, 5, 3

# minutes per 1% of battery, by band; fitted with a monotone non-negative least-squares fit to
# CALIBRATION (charging only slows as the battery fills)
CURVE = [(0, 20, 0.230), (20, 40, 0.239), (40, 70, 0.409), (70, 80, 0.574), (80, 90, 0.744),
         (90, 100, 1.733)]
# (from %, to %, minutes excluding the 3-minute plug-in) as printed on the 2026-11-18 tab, plus
# its stated "10%-80% in 25 min"
CALIBRATION = [(24, 75, 19), (24, 70, 16), (19, 95, 39), (16, 95, 40), (16, 75, 21), (19, 40, 5),
               (19, 84, 26), (15, 95, 40), (10, 80, 25)]


def charge_min(a, b):
    if b <= a:
        return 0.0
    return sum(max(0.0, min(b, hi) - max(a, lo)) * r for lo, hi, r in CURVE)


def soc_after(a, minutes):
    """What a charge from a% reaches in this many minutes (plug-in excluded), capped at 100."""
    s, left = a, minutes
    for lo, hi, r in CURVE:
        if s >= hi:
            continue
        take = min((hi - max(s, lo)) * r, left)
        s += take / r
        left -= take
        if left <= 1e-9:
            break
    return min(s, 100.0)


for a, b, t in CALIBRATION:
    assert abs(charge_min(a, b) - t) <= 0.5, ("curve misses a 2026-11-18 charge", a, b, t, charge_min(a, b))
assert abs(soc_after(24, charge_min(24, 75)) - 75) < 1e-6


def ceil5(x):
    return int(math.ceil(x / STEP - 1e-9) * STEP)


# ---- clocks ----------------------------------------------------------------------------------
def clock(h):
    m = int(round(h * 60))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def hm_short(min_):
    m = int(round(min_))
    return f"{m // 60}:{m % 60:02d}"


def mins(min_):
    m = int(round(min_))
    return f"{m // 60}h{m % 60:02d}" if m >= 60 else f"{m} min"


def esc(s):
    return html.escape(str(s), quote=False)


NUMWORD = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}

# ---- the family's day, as the plan measured it -------------------------------------------------
FDEP = FAM["depart_h"]
fam_at = {}      # stop -> (arrive_h, leave_h)
for row in FAM["schedule"]:
    fam_at[row["stop"]] = (row["arrive_h"], row["arrive_h"] + row["dwell_min"] / 60.0)
FARR = FAM["arrive_h"]


def stop_name(k):
    return STOPS[k]["name"]


# ---- the route, for charger positions ----------------------------------------------------------
R_MI = 3958.8
LA0 = 32.5


def xy(la, lo):
    return (math.radians(lo) * math.cos(math.radians(LA0)) * R_MI, math.radians(la) * R_MI)


GEOM = FAM["geometry"]
_P = [xy(a, b) for a, b in GEOM]
_cum = [0.0]
for p, q in zip(_P, _P[1:]):
    _cum.append(_cum[-1] + math.dist(p, q))
# the simplified geometry is a little short of the routed length; route miles are scaled to it
MI_SCALE = FAM["miles"] / _cum[-1]


def along(la, lo):
    """(miles off the route, miles along it from the origin)"""
    q = xy(la, lo)
    best = (1e9, 0.0)
    for i, (a, b) in enumerate(zip(_P, _P[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / L2))
        d = math.dist(q, (a[0] + t * dx, a[1] + t * dy))
        if d < best[0]:
            best = (d, (_cum[i] + t * math.sqrt(L2)) * MI_SCALE)
    return best


NEAR_MI = 3.0
STATUS = {"OPEN": "open", "PLAN": "planned, not open", "CONSTRUCTION": "under construction",
          "VOTING": "proposed", "PERMIT": "permit filed", "CLOSED_PERM": "closed for good",
          "CLOSED_TEMP": "closed for now", "EXPANDING": "open"}
ROUTE_SITES = []
for s in SITES.values():
    off, mi = along(s["gps"]["latitude"], s["gps"]["longitude"])
    if off <= NEAR_MI:
        ROUTE_SITES.append(dict(s, off_mi=off, route_mi=mi))
ROUTE_SITES.sort(key=lambda s: s["route_mi"])
OPEN_SITES = [s for s in ROUTE_SITES if s["status"] in ("OPEN", "EXPANDING")]
gaps = [(b["route_mi"] - a["route_mi"], a, b) for a, b in zip(OPEN_SITES, OPEN_SITES[1:])]
GAP_MI, GAP_A, GAP_B = max(gaps, key=lambda g: g[0])


def site_by_loc(loc):
    for s in ROUTE_SITES:
        if s.get("locationId") == loc:
            return s
    raise SystemExit(f"supercharge.info site {loc!r} is not within {NEAR_MI} mi of the family's route")


def tesla_url(s):
    return f"https://www.tesla.com/findus/location/supercharger/{s['locationId']}"


def plugshare_url(s):
    return f"https://www.plugshare.com/location/{s['plugshareId']}" if s.get("plugshareId") else None


def stalls_txt(s):
    st = s.get("stalls") or {}
    parts = [f"{n}&times;{k.upper()}" for k, n in st.items() if n and k.lower().startswith("v")]
    return f'<span class="n">{s.get("stallCount") or "?"}</span> stalls' + (f' ({", ".join(parts)})' if parts else "")


def site_place(s):
    a = s["address"]
    return f'{a["street"]}, {a["city"]}' + (f' at {s["facilityName"]}' if s.get("facilityName") else "")


# ---- the options -------------------------------------------------------------------------------
# Each is a sequence of what the grandparents do. Keys say what distinguishes the option.
#   ("charge", site, during)  -- plug in; `during` names the family stop it overlaps, if any
#   ("meet", stop, mode)      -- be with the family; mode "with" leaves when they leave,
#                                "early" leaves as late as the next meeting allows
# Departure: "with-family" leaves with them; "latest" is the latest five-minute start that
# reaches the first meeting at least SLACK_MIN minutes before the family.
SLACK_MIN = 5
BUCEES = site_by_loc("FlorenceSCSupercharger22")
MANNING = site_by_loc("19330")
RHILL = site_by_loc("27253")

OPTIONS = {
    "all-day": {
        "label": "Leave with the family, charge at breakfast and before lunch",
        "depart": "with-family",
        "plan": [("charge", BUCEES, "bucees_florence"), ("meet", "exhilarate", "early"),
                 ("charge", RHILL, None), ("meet", "lunch_richmond_hill", "with"),
                 ("meet", "okefenokee_heritage", "with")],
    },
    "join-at-lunch": {
        "label": "Leave later, meet at lunch and drive in together",
        "depart": "latest",
        "plan": [("charge", MANNING, None), ("charge", RHILL, None),
                 ("meet", "lunch_richmond_hill", "with"), ("meet", "okefenokee_heritage", "with")],
    },
    "join-at-waycross": {
        "label": "Leave latest, meet at the museum and drive in together",
        "depart": "latest",
        "plan": [("charge", MANNING, None), ("charge", RHILL, None),
                 ("meet", "okefenokee_heritage", "with")],
    },
}
ORDER = list(OPTIONS)


def point_of(step):
    kind, what, _ = step
    if kind == "charge":
        return (what["gps"]["latitude"], what["gps"]["longitude"])
    return (STOPS[what]["lat"], STOPS[what]["lon"])


def measure(key):
    pts = [(ORIGIN["lat"], ORIGIN["lon"])] + [point_of(s) for s in OPTIONS[key]["plan"]] + \
          [(DEST["lat"], DEST["lon"])]
    trip = ic._post(pts, "auto")["trip"]
    legs = [{"min": l["summary"]["time"] / 60.0, "mi": l["summary"]["length"], "shape": l["shape"]}
            for l in trip["legs"]]
    assert len(legs) == len(pts) - 1
    return legs


def need_from(plan, legs, i):
    """SoC wanted on leaving step i: the miles to the next charge (or the door) plus its reserve."""
    mi = 0.0
    for j in range(i + 1, len(plan) + 1):
        mi += legs[j]["mi"]
        if j == len(plan):
            return mi * PCT_PER_MI + DOOR, "door"
        if plan[j][0] == "charge":
            return mi * PCT_PER_MI + FLOOR, "charge"
    raise AssertionError


def simulate(key, legs, depart_h, kwh=USABLE_KWH):
    """Walk the day forward. Returns rows, or raises ValueError if the battery rules fail."""
    pct = WH_PER_MI / (kwh * 1000.0) * 100.0
    plan = OPTIONS[key]["plan"]
    t, soc, rows = depart_h, float(START), []
    for i, step in enumerate(plan):
        kind, what, extra = step
        t += legs[i]["min"] / 60.0
        soc -= legs[i]["mi"] * pct
        if soc < FLOOR - 1e-9:
            raise ValueError(f"{key}: arrives at step {i} with {soc:.0f}%")
        row = {"kind": kind, "arrive_h": t, "soc_in": soc, "leg_min": legs[i]["min"], "leg_mi": legs[i]["mi"]}
        if kind == "charge":
            mi_next = 0.0
            for j in range(i + 1, len(plan) + 1):
                mi_next += legs[j]["mi"]
                if j == len(plan) or plan[j][0] == "charge":
                    reserve = DOOR if j == len(plan) else FLOOR
                    break
            target = ceil5(mi_next * pct + reserve)
            if target > CAP:
                raise ValueError(f"{key}: needs {target}% leaving {what['name']}")
            target = max(target, ceil5(soc))
            cm = charge_min(soc, target) + PLUG_MIN
            leave = t + cm / 60.0
            fam = fam_at.get(extra) if extra else None
            if fam and fam[1] > leave:            # charged before the family is ready: wait for them
                leave = fam[1]
            row.update(site=what, target=target, charge_min=cm, leave_h=leave, during=extra)
            soc = float(target)
            t = leave
        else:
            fa, fl = fam_at[what]
            if t > fa + 1e-9 and mode_is_first_meet(plan, i):
                pass                               # reported as late; the caller checks
            start = max(t, fa)
            row.update(stop=what, fam_arrive=fa, fam_leave=fl, mode=extra)
            if extra == "with":
                leave = fl
            else:                                  # leave as late as the next meeting allows
                leave = latest_leave(key, plan, legs, i, soc, pct)
                leave = min(fl, math.floor(leave * 12 + 1e-9) / 12.0)
                if leave < start:
                    raise ValueError(f"{key}: no time at {what}")
            row.update(together_from=start, leave_h=leave)
            t = leave
        rows.append(row)
    t += legs[-1]["min"] / 60.0
    soc -= legs[-1]["mi"] * pct
    if soc < DOOR - 1e-9:
        raise ValueError(f"{key}: at the door with {soc:.0f}%")
    rows.append({"kind": "dest", "arrive_h": t, "soc_in": soc, "leg_min": legs[-1]["min"], "leg_mi": legs[-1]["mi"]})
    return rows


def mode_is_first_meet(plan, i):
    return all(p[0] != "meet" for p in plan[:i])


def latest_leave(key, plan, legs, i, soc, pct):
    """From meeting i, the latest departure that still reaches the next meeting SLACK_MIN early."""
    t_need, s = 0.0, soc
    j = i + 1
    while plan[j][0] != "meet":
        t_need += legs[j]["min"]
        s -= legs[j]["mi"] * pct
        mi_next = 0.0
        for k in range(j + 1, len(plan) + 1):
            mi_next += legs[k]["mi"]
            if k == len(plan) or plan[k][0] == "charge":
                reserve = DOOR if k == len(plan) else FLOOR
                break
        tgt = max(ceil5(mi_next * pct + reserve), ceil5(s))
        t_need += charge_min(s, tgt) + PLUG_MIN
        s = tgt
        j += 1
    t_need += legs[j]["min"]
    return fam_at[plan[j][1]][0] - (t_need + SLACK_MIN) / 60.0


def first_meet_ok(rows):
    for r in rows:
        if r["kind"] == "charge" and r.get("during"):
            return True
        if r["kind"] == "meet":
            return r["arrive_h"] <= r["fam_arrive"] - SLACK_MIN / 60.0 + 1e-9
    return True


RESULT = {}
for k in ORDER:
    legs = measure(k)
    if OPTIONS[k]["depart"] == "with-family":
        dep = FDEP
        rows = simulate(k, legs, dep)
    else:
        dep = math.floor(FDEP * 12) / 12.0
        best = None
        while dep < 12:                       # step forward in five minutes until it stops working
            try:
                rows = simulate(k, legs, dep)
            except ValueError:
                break
            if not first_meet_ok(rows):
                break
            best = (dep, rows)
            dep += 5 / 60.0
        assert best, f"{k}: no departure works"
        dep, rows = best
    RESULT[k] = {"depart_h": dep, "rows": rows, "legs": legs}

# ---- derived per option -------------------------------------------------------------------------
def together_min(rows):
    out = []
    for r in rows:
        if r["kind"] == "meet":
            out.append((r["stop"], (r["leave_h"] - r["together_from"]) * 60))
        elif r["kind"] == "charge" and r.get("during"):
            fa, fl = fam_at[r["during"]]
            ov = (min(fl, r["leave_h"]) - max(fa, r["arrive_h"])) * 60
            if ov > 0:
                out.append((r["during"], ov))
    return out


def in_together(rows):
    last = [r for r in rows if r["kind"] != "dest"][-1]
    return last["kind"] == "meet" and last["mode"] == "with" and abs(last["leave_h"] - fam_at[last["stop"]][1]) < 1e-6


for k, R in RESULT.items():
    rows = R["rows"]
    R["arrive_h"] = rows[-1]["arrive_h"]
    R["charges"] = [r for r in rows if r["kind"] == "charge"]
    R["charge_total"] = sum(r["charge_min"] for r in R["charges"])
    R["together"] = together_min(rows)
    R["in_together"] = in_together(rows)
    R["lowest"] = min(r["soc_in"] for r in rows)
    R["door"] = rows[-1]["soc_in"]
    # the same plan on a smaller battery: does it still work?
    R["works_at"] = {}
    for kwh in (70.0, 60.0):
        try:
            simulate(k, R["legs"], R["depart_h"], kwh)
            R["works_at"][kwh] = True
        except ValueError:
            R["works_at"][kwh] = False

# fallbacks: the nearest open site either side of each charge, by route miles, with the battery
# the car would have on reaching it from this charger's arrival
def fallbacks(site, soc_in):
    i = [s["id"] for s in OPEN_SITES].index(site["id"])
    out = []
    for j, word in ((i - 1, "back"), (i + 1, "on")):
        if 0 <= j < len(OPEN_SITES):
            o = OPEN_SITES[j]
            d = abs(o["route_mi"] - site["route_mi"])
            out.append((o, word, d, soc_in - d * PCT_PER_MI))
    return out


# the way home: the nearest open sites to the door, routed
# (the three nearest open sites in a straight line, plus the last open one on the road home)
home = []
KX0 = math.cos(math.radians(DEST["lat"]))
_cands = sorted((x for x in SITES.values() if x["status"] == "OPEN"),
                key=lambda s: (s["gps"]["latitude"] - DEST["lat"]) ** 2
                + ((s["gps"]["longitude"] - DEST["lon"]) * KX0) ** 2)[:3]
_cands.append(OPEN_SITES[-1])
for s in _cands:
    if any(h[0]["id"] == s["id"] for h in home):
        continue
    trip = ic._post([(DEST["lat"], DEST["lon"]), (s["gps"]["latitude"], s["gps"]["longitude"])], "auto")["trip"]
    home.append((s, trip["summary"]["length"]))
home.sort(key=lambda h: h[1])
nearest_home = home[0]
toward_home = next(h for h in home if h[0]["id"] == OPEN_SITES[-1]["id"])

# ---- the map (the 2026-11-18 projection, so the baked basemap lines up) ------------------------
bb = MAIN["bbox"]
PAD = 0.45
bb = {"min_lat": bb["min_lat"] - PAD, "max_lat": bb["max_lat"] + PAD,
      "min_lon": bb["min_lon"] - PAD, "max_lon": bb["max_lon"] + PAD}
KX = math.cos(math.radians((bb["min_lat"] + bb["max_lat"]) / 2))
SCALE = (1000.0 - 70.0) / (bb["max_lat"] - bb["min_lat"])
VW = (bb["max_lon"] - bb["min_lon"]) * KX * SCALE + 70.0


def proj(la, lo):
    return (lo - bb["min_lon"]) * KX * SCALE + 35.0, (bb["max_lat"] - la) * SCALE + 35.0


ox, oy = proj(ORIGIN["lat"], ORIGIN["lon"])
assert abs(ox - 752.9) < 0.11 and abs(oy - 127.5) < 0.11, ("projection moved", ox, oy)
assert abs(VW - 859) < 1, VW


def path(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in (proj(a, b) for a, b in pts))


def gp_geom(legs):
    pts = []
    for l in legs:
        pts += ic.decode_polyline6(l["shape"])
    out = ic.rdp(pts, 0.0064, KX)
    return out


snap_gp = SNAP[SNAP.index('<div class="panel" id="panel-gp"'):SNAP.index('<div class="panel" id="panel-compare"')]
base_groups = snap_gp[snap_gp.index('    <g class="base-states">'):snap_gp.index('      <path class="route fam"')]
for nm in ("base-states", "base-roads", "base-road-labels", "base-cities"):
    assert f'<g class="{nm}">' in base_groups, nm

for k, R in RESULT.items():
    g = gp_geom(R["legs"])
    for la, lo in g:
        x, y = proj(la, lo)
        assert -5 <= x <= VW + 5 and -5 <= y <= 1005, (k, la, lo)
    R["geom"] = g

svg = [f'<svg class="map" viewBox="0 0 {VW:.0f} 1000" role="img" aria-label="Map of the family&#8217;s '
       f'route with the grandparents&#8217; route over it, every Supercharger along it, and the '
       f'charging and meeting stops of the selected option">', base_groups.rstrip(),
       f'      <path class="route fam" d="{path(GEOM)}" />']
for k in ORDER:
    svg.append(f'      <path class="route gp" data-gopt="{k}" d="{path(RESULT[k]["geom"])}" />')
svg.append('      <g class="sc-all">')
for s in ROUTE_SITES:
    x, y = proj(s["gps"]["latitude"], s["gps"]["longitude"])
    cls = '' if s in OPEN_SITES else ' class="not-open"'
    svg.append(f'        <rect{cls} x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10"/>')
svg.append('      </g>')
for k in ORDER:
    svg.append(f'      <g class="markers gmarkers" data-gopt="{k}" hidden>')
    for n, r in enumerate([r for r in RESULT[k]["rows"] if r["kind"] != "dest"], 1):
        if r["kind"] == "charge":
            x, y = proj(r["site"]["gps"]["latitude"], r["site"]["gps"]["longitude"])
            both = ' class="both"' if r.get("during") else ''
            svg.append(f'        <g class="gmk"><rect{both} x="{x-14:.1f}" y="{y-14:.1f}" width="28" height="28" rx="3"/>'
                       f'<text x="{x:.1f}" y="{y+5:.1f}">{n}</text></g>')
        else:
            x, y = proj(STOPS[r["stop"]]["lat"], STOPS[r["stop"]]["lon"])
            svg.append(f'        <g class="gmk"><circle cx="{x:.1f}" cy="{y:.1f}" r="14"/>'
                       f'<text x="{x:.1f}" y="{y+5:.1f}">{n}</text></g>')
    svg.append('      </g>')
dx_, dy_ = proj(DEST["lat"], DEST["lon"])
svg += ['        <g class="endpt">',
        f'          <circle cx="{ox:.1f}" cy="{oy:.1f}" r="9"/>',
        f'          <text x="{ox-255:.1f}" y="{oy+4:.1f}">Chapel Hill</text>',
        f'          <circle cx="{dx_:.1f}" cy="{dy_:.1f}" r="9"/>',
        f'          <text x="{dx_+18:.1f}" y="{dy_+4:.1f}">Thomasville</text>',
        '        </g>', '      </svg>']

# ---- the timeline per option --------------------------------------------------------------------
def soc_bar(a, b):
    return (f'<span class="soc"><span class="soc-bar"><i style="width:{a:.1f}%"></i>'
            f'<b style="left:{a:.1f}%;width:{b-a:.1f}%"></b></span>'
            f'<span class="n">{a:.0f}%&rarr;{b:.0f}%</span></span>')


def site_link(s):
    return f'<a href="{tesla_url(s)}">{esc(s["name"])}</a>'


def timeline(k):
    R = RESULT[k]
    rows = R["rows"]
    out = [f'      <ol class="tl gtl" data-gopt="{k}" hidden>',
           f'        <li class="leg"><span class="n drive">{hm_short(rows[0]["leg_min"])}</span>'
           f'<span class="leg-txt">leave {esc(ORIGIN["name"])} at {clock(R["depart_h"])}, charged to {START}%</span></li>']
    with_fam = False
    for n, r in enumerate(rows[:-1], 1):
        if n > 1:
            out.append(f'        <li class="leg"><span class="n drive">{hm_short(r["leg_min"])}</span>'
                       f'<span class="leg-txt">drive{", with the family" if with_fam else ""} &middot; '
                       f'<span class="n">{r["leg_mi"]:.0f}</span> mi</span></li>')
        body = []
        if r["kind"] == "charge":
            s = r["site"]
            meet = f', with the family at {esc(stop_name(r["during"]))}' if r.get("during") else ''
            body.append(f'            <p class="halt-name"><span class="gnum k-{"meet_charge" if r.get("during") else "charge"}">{n}</span> '
                        f'Charge at {site_link(s)}{meet}</p>')
            body.append(f'            <p class="halt-where">{esc(site_place(s))} &middot; {stalls_txt(s)}, up to '
                        f'<span class="n">{s.get("powerKilowatt") or "?"}</span> kW</p>')
            body.append(f'            <p>{soc_bar(r["soc_in"], r["target"])} &middot; charging '
                        f'<span class="n">{r["charge_min"]:.0f} min</span></p>')
            if r.get("during"):
                fa, fl = fam_at[r["during"]]
                late = (r["leave_h"] - fl) * 60
                body.append(f'            <p class="fam-row">The family is here <span class="n">{clock(fa)}&ndash;{clock(fl)}</span>'
                            + (f'; you leave <span class="n">{late:.0f} min</span> after them.' if late >= 0.5 else '.') + '</p>')
            fb = fallbacks(s, r["soc_in"])
            parts = []
            for o, word, d, soc in fb:
                if soc < 5:
                    parts.append(f'{site_link(o)} is out of reach from here (<span class="n">{d:.0f}</span> mi {word})')
                else:
                    parts.append(f'{site_link(o)}, <span class="n">{d:.0f}</span> mi {word}, arriving with <span class="n">{soc:.0f}%</span>')
            body.append(f'            <p class="bk">If every stall is taken: {"; ".join(parts)}. Check the Tesla app before you get here.</p>')
            with_fam = False
        else:
            ahead = (r["fam_arrive"] - r["arrive_h"]) * 60
            fa, fl = r["fam_arrive"], r["fam_leave"]
            rel = (f'; you arrive <span class="n">{ahead:.0f} min</span> ahead' if ahead >= 0.5 else
                   f'; you arrive <span class="n">{-ahead:.0f} min</span> after them' if ahead <= -0.5 else '')
            body.append(f'            <p class="halt-name"><span class="gnum k-meet">{n}</span> Meet the family: {esc(stop_name(r["stop"]))}</p>')
            body.append(f'            <p class="fam-row">The family is here <span class="n">{clock(fa)}&ndash;{clock(fl)}</span>{rel}.</p>')
            tog = (r["leave_h"] - r["together_from"]) * 60
            how = "then drive on with them" if r["mode"] == "with" else f'you leave at <span class="n">{clock(r["leave_h"])}</span> to charge'
            body.append(f'            <p><span class="tog">{tog:.0f} min together</span> &middot; {how} &middot; battery '
                        f'<span class="n">{r["soc_in"] - 0:.0f}%</span></p>')
            with_fam = r["mode"] == "with"
        out += ['        <li class="halt">', f'          <span class="n clock">{clock(r["arrive_h"])}</span>',
                '          <div class="halt-body">'] + body + ['          </div>', '        </li>']
    last = rows[-1]
    out.append(f'        <li class="leg"><span class="n drive">{hm_short(last["leg_min"])}</span>'
               f'<span class="leg-txt">drive{", with the family" if with_fam else ""} &middot; '
               f'<span class="n">{last["leg_mi"]:.0f}</span> mi</span></li>')
    diff = (last["arrive_h"] - FARR) * 60
    when = ("together with the family" if R["in_together"] else
            f'{abs(diff):.0f} min {"after" if diff > 0 else "before"} the family')
    out += ['        <li class="halt arrive">', f'          <span class="n clock">{clock(last["arrive_h"])}</span>',
            '          <div class="halt-body">', f'            <p class="halt-name">{esc(DEST["name"])}</p>',
            f'            <p class="halt-where">{when} &middot; battery <span class="n">{last["soc_in"]:.0f}%</span> at the door</p>',
            '          </div>', '        </li>', '      </ol>']
    return NL.join(out)


# ---- both cars on one clock --------------------------------------------------------------------
T0 = math.floor(min(min(R["depart_h"] for R in RESULT.values()), FDEP))
T1 = math.ceil(max(max(R["arrive_h"] for R in RESULT.values()), FARR))
SPAN = T1 - T0


def seg(cls, a, b):
    return f'<span class="seg {cls}" style="left:{(a-T0)/SPAN*100:.3f}%;width:{(b-a)/SPAN*100:.3f}%"></span>' if b > a else ''


def fam_lane():
    t, out = FDEP, []
    for row, leg in zip(FAM["schedule"], FAM["legs_s"]):
        out.append(seg("drive", t, row["arrive_h"]))
        out.append(seg("stop", row["arrive_h"], row["arrive_h"] + row["dwell_min"] / 60))
        t = row["arrive_h"] + row["dwell_min"] / 60
    out.append(seg("drive", t, FARR))
    return "".join(out)


def gp_lane(k):
    R = RESULT[k]
    t, out, behind = R["depart_h"], [], False
    for r in R["rows"]:
        out.append(seg("withdrive" if behind else "drive", t, r["arrive_h"]))
        if r["kind"] == "charge":
            if r.get("during"):
                fa, fl = fam_at[r["during"]]
                out.append(seg("charge", r["arrive_h"], r["leave_h"]))
            else:
                out.append(seg("charge", r["arrive_h"], r["leave_h"]))
            behind = False
            t = r["leave_h"]
        elif r["kind"] == "meet":
            out.append(seg("stop", r["arrive_h"], r["together_from"]))
            out.append(seg("with", r["together_from"], r["leave_h"]))
            behind = r["mode"] == "with"
            t = r["leave_h"]
    return "".join(out)


axis = "".join(f'<span style="left:{(h-T0)/SPAN*100:.3f}%">{h:02d}:00</span>' for h in range(T0 + 1, T1, 2))
lanes = [f'      <div class="lane-set" data-gopt="{k}">'
         f'<span class="lane-name">{esc(OPTIONS[k]["label"])}<span>family, then grandparents</span></span>'
         f'<span class="lane">{fam_lane()}</span><span class="lane">{gp_lane(k)}</span></div>' for k in ORDER]
lanes.append(f'      <div class="lane-set"><span class="lane-axis">{axis}</span></div>')

# ---- the comparison table ----------------------------------------------------------------------
def trow(k):
    R = RESULT[k]
    tg = R["together"]
    return NL.join([f'        <tr data-gopt="{k}">', f'          <th scope="row">{esc(OPTIONS[k]["label"])}</th>',
                    f'          <td class="n">{clock(R["depart_h"])}</td>', f'          <td class="n">{clock(R["arrive_h"])}</td>',
                    f'          <td class="n">{len(R["charges"])} &middot; {R["charge_total"]:.0f} min</td>',
                    f'          <td class="n">{len(tg)} &middot; {sum(m for _, m in tg):.0f} min</td>',
                    f'          <td>{"yes" if R["in_together"] else "no"}</td>',
                    f'          <td class="n">{R["lowest"]:.0f}%</td>', f'          <td class="n">{R["door"]:.0f}%</td>',
                    '        </tr>'])


# ---- every Supercharger along the way ---------------------------------------------------------
used = {}
for k in ORDER:
    for r in RESULT[k]["charges"]:
        used[r["site"]["id"]] = used.get(r["site"]["id"], 0) + 1


def srow(s):
    st = STATUS.get(s["status"], s["status"].lower())
    links = f'<a href="{tesla_url(s)}">Tesla</a>' + (f' &middot; <a href="{plugshare_url(s)}">PlugShare</a>' if plugshare_url(s) else '')
    u = used.get(s["id"])
    ut = (f'in {NUMWORD[u]} option{"s" if u > 1 else ""}' if u else '')
    return NL.join(['        <tr>', f'          <td class="n">{s["route_mi"]:.0f}</td>',
                    f'          <th scope="row">{esc(s["name"])}</th>',
                    f'          <td>{esc(s["address"]["street"])}{", " + esc(s["facilityName"]) if s.get("facilityName") else ""}</td>',
                    f'          <td class="n">{s.get("stallCount") or "&ndash;"}</td>',
                    f'          <td class="n">{s.get("powerKilowatt") or "&ndash;"}</td>',
                    f'          <td class="n">{s["off_mi"]:.1f}</td>', f'          <td>{st}</td>', f'          <td>{ut}</td>',
                    f'          <td>{links}</td>', '        </tr>'])


not_open = [s for s in ROUTE_SITES if s not in OPEN_SITES]

# ---- prose, every figure derived ----------------------------------------------------------------
n_ch = sorted({len(R["charges"]) for R in RESULT.values()})
TIMES = {1: "once", 2: "twice"}
ch_txt = (TIMES.get(n_ch[0], f"{NUMWORD[n_ch[0]]} times") if n_ch[-1] == n_ch[0]
          else f"{NUMWORD[n_ch[0]]} or {NUMWORD[n_ch[-1]]} times")
lede = (f'Same door, same day, in a 2026 Tesla Model Y Long Range. Every option charges {ch_txt}, '
        f'because from {esc(GAP_A["address"]["city"])} to {esc(GAP_B["address"]["city"])} there are '
        f'<span class="n">{GAP_MI:.0f}</span> miles of the family&rsquo;s route with no open Supercharger on them. '
        f'The options differ in how much of the day you spend with the family, and how late you can leave home.')


def opt_meta(k):
    R = RESULT[k]
    where = [stop_name(s).split(",")[0] for s, _ in R["together"]]
    w = (", ".join(where[:-1]) + " and " + where[-1]) if len(where) > 1 else where[0]
    return (f'          <span class="opt-meta"><span class="n">{clock(R["depart_h"])}</span>&ndash;<span class="n">{clock(R["arrive_h"])}</span>'
            f' &middot; charging <span class="n">{R["charge_total"]:.0f} min</span></span>' + NL +
            f'          <span class="opt-meta">with the family at {esc(w)}{", and in together" if R["in_together"] else ""}</span>')


btns = NL.join(f'        <button class="opt gopt" role="radio" aria-checked="false" data-gopt="{k}" id="gbtn-{k}">' + NL +
               f'          <span class="opt-name">{esc(OPTIONS[k]["label"])}</span>' + NL + opt_meta(k) + NL + '        </button>'
               for k in ORDER)

latest = max(ORDER, key=lambda k: RESULT[k]["depart_h"])
works = {kwh: [k for k in ORDER if RESULT[k]["works_at"][kwh]] for kwh in (70.0, 60.0)}


def trim_sentence(kwh):
    w = works[kwh]
    if not w:
        return f'If it is a Standard with about {kwh:.0f} kWh usable, none of the {NUMWORD[len(ORDER)]} plans work as written.'
    if len(w) == len(ORDER):
        return f'If it is a Standard with about {kwh:.0f} kWh usable, all {NUMWORD[len(ORDER)]} still work, with longer charges.'
    return (f'If it is a Standard with about {kwh:.0f} kWh usable, only {", ".join("<em>" + esc(OPTIONS[k]["label"].lower()) + "</em>" for k in w)} '
            f'still works as written.')


if not works[70.0] and not works[60.0]:
    trim_txt = (f'If it is a Standard, with about 60 to 70 kWh usable, none of the {NUMWORD[len(ORDER)]} plans work as '
                f'written: a smaller battery reaches the first charger with too little and needs a different set of '
                f'charging stops, not just longer ones.')
else:
    trim_txt = f'{trim_sentence(70.0)} {trim_sentence(60.0)}'
range_mi = USABLE_KWH * 1000 / WH_PER_MI
home_pct = nearest_home[1] * PCT_PER_MI
toward_pct = toward_home[1] * PCT_PER_MI
doors = sorted(RESULT[k]["door"] for k in ORDER)
dest_site = [s for s in ROUTE_SITES if s["address"]["city"] == DEST["name"].split(",")[0]]
dest_txt = (f'{esc(DEST["name"].split(",")[0])}&rsquo;s own Supercharger is {STATUS.get(dest_site[0]["status"], "not open")}. '
            if dest_site else '')

panel = NL.join([
    '  <div class="panel" id="panel-gp" role="tabpanel" aria-labelledby="tab-gp" hidden>',
    '  <section class="note gp-top">',
    '    <p class="eyebrow">The grandparents&rsquo; day</p>',
    '    <h2 class="plan-h">Following in the Tesla</h2>',
    f'    <p class="plan-why">{lede}</p>',
    '  </section>', '',
    '  <div class="gp-switch" role="radiogroup" aria-label="Choose a day for the grandparents">', btns, '  </div>', '',
    '  <div class="split">', '    <div class="mapcard">', NL.join(svg),
    '      <p class="key">',
    '        <span><i style="background:var(--c-coastal);opacity:.45"></i>the family</span>',
    '        <span><i style="background:var(--c-gp)"></i>the grandparents</span>',
    '        <span><i style="background:var(--c-gp);height:.6rem;width:.6rem"></i>charge</span>',
    '        <span><i style="background:var(--accent);height:.6rem;width:.6rem;border-radius:50%"></i>meet</span>',
    '      </p>',
    f'      <p class="maplegend">The two routes are the same road for almost all of the day, so the map is for finding the stops, '
    f'not for comparing routes. Small squares are the <span class="n">{len(OPEN_SITES)}</span> open Superchargers within '
    f'<span class="n">{NEAR_MI:.0f}</span> miles of the route; dashed ones are not open.</p>',
    '    </div>', '', '    <div>', '      <h2 id="gtl-head" class="ui" style="margin-bottom:.6rem">&mdash;</h2>',
    NL.join(timeline(k) for k in ORDER), '    </div>', '  </div>', '',
    '  <section class="note">', '    <h2>Both cars, on one clock</h2>',
    '    <p>The top bar in each pair is the family&rsquo;s day; the bottom is the grandparents&rsquo;. Green is time together.</p>',
    '    <p class="lkey"><span><i style="background:var(--ghost)"></i>driving</span><span><i style="background:var(--accent)"></i>stopped / together</span>'
    '<span><i style="background:var(--c-gp)"></i>charging</span><span><i style="background:repeating-linear-gradient(90deg,var(--accent-dim),var(--accent-dim) 4px,var(--ghost) 4px,var(--ghost) 8px)"></i>driving behind the family</span></p>',
    '    <div class="lanes">', NL.join(lanes), '    </div>', '  </section>', '',
    '  <section class="note">', f'    <h2>All {NUMWORD[len(ORDER)]}, side by side</h2>', '    <div class="scroll">', '      <table>',
    '        <thead><tr><th>Option</th><th>Leave</th><th>Arrive</th><th>Charges&nbsp;&middot;&nbsp;time</th>'
    '<th>Stops&nbsp;together&nbsp;&middot;&nbsp;minutes</th><th>In&nbsp;together</th><th>Lowest&nbsp;battery</th><th>At&nbsp;the&nbsp;door</th></tr></thead>',
    '        <tbody>', NL.join(trow(k) for k in ORDER), '        </tbody>', '      </table>', '    </div>',
    f'    <p>&ldquo;Together&rdquo; counts minutes stopped in the same place, not minutes driving one behind the other. '
    f'Charging minutes include <span class="n">{PLUG_MIN}</span> min a stop for parking and plugging in, and assume a free stall. '
    f'None of the {NUMWORD[len(ORDER)]} changes the family&rsquo;s day.</p>',
    '  </section>', '',
    '  <section class="note">', '    <h2>How late can they leave?</h2>',
    f'    <p>The latest start here is <span class="n">{clock(RESULT[latest]["depart_h"])}</span>: <em>{esc(OPTIONS[latest]["label"].lower())}</em>. '
    f'Start times are the latest five-minute start that reaches the first meeting at least <span class="n">{SLACK_MIN} min</span> '
    f'before the family; that margin is all there is for a queue at a charger.</p>',
    '  </section>', '',
    '  <section class="note">', '    <h2>Every Supercharger along the way</h2>',
    f'    <p>Every Tesla Supercharger within <span class="n">{NEAR_MI:.0f}</span> miles of the family&rsquo;s route, in order down the road: '
    f'<span class="n">{len(OPEN_SITES)}</span> open and <span class="n">{len(not_open)}</span> that are not. The longest stretch with none open runs from '
    f'{esc(GAP_A["name"])} to {esc(GAP_B["name"])}, <span class="n">{GAP_MI:.0f}</span> miles. Miles are measured along the route from {esc(ORIGIN["name"])}.</p>',
    '    <div class="scroll">', '      <table>',
    '        <thead><tr><th>Mile</th><th>Site</th><th>Where</th><th>Stalls</th><th>kW</th><th>Off&nbsp;route,&nbsp;mi</th><th>Status</th><th>Used</th><th>Links</th></tr></thead>',
    '        <tbody>', NL.join(srow(s) for s in ROUTE_SITES), '        </tbody>', '      </table>', '    </div>',
    f'    <p>The list is from <a href="https://supercharge.info/">supercharge.info</a>, a community tracker, read on '
    f'{esc(SITES_DOC["fetched"])}. Tesla&rsquo;s own pages refuse automated requests, so none of these was checked against Tesla. '
    f'The Tesla app is the place to check on the day.</p>',
    '  </section>', '',
    '  <div class="cols">',
    '    <section class="note">', '      <h2>The car</h2>', '      <ul>',
    f'        <li>The car is a 2026 Tesla Model Y (confirmed). The trim is not known, so the Long Range is assumed. '
    f'{trim_txt} Tesla does not publish usable capacity; estimates for the Standard run from about 60 to 70 kWh.</li>',
    f'        <li>About <span class="n">{range_mi:.0f}</span> miles from full to empty at highway speed (<span class="n">{USABLE_KWH:.0f}</span> kWh usable at '
    f'<span class="n">{WH_PER_MI:.0f}</span> Wh a mile), a little under the EPA figure on purpose.</li>',
    f'        <li>Leave home at <span class="n">{START}%</span>. Never arrive anywhere below <span class="n">{FLOOR}%</span>, or at the door below <span class="n">{DOOR}%</span>.</li>',
    f'        <li>Each charge adds what the next stretch needs, rounded up to the next <span class="n">{STEP}%</span>, and never past <span class="n">{CAP}%</span>. '
    f'A 10%&ndash;80% charge works out at <span class="n">{charge_min(10, 80):.0f} min</span> on this model. Tesla publishes miles added in fifteen minutes, '
    f'not a time like this, and real charges can run slower.</li>',
    '      </ul>', '    </section>', '',
    '    <section class="note">', '      <h2>The drive home starts low</h2>',
    f'      <p>{dest_txt}The nearest open one is <a href="{tesla_url(nearest_home[0])}">{esc(nearest_home[0]["name"])}</a>, '
    f'<span class="n">{nearest_home[1]:.0f}</span> miles away, about <span class="n">{home_pct:.0f}%</span> of the battery. '
    + (f'On the way home to {esc(ORIGIN["name"].split(",")[0])}, the nearest is <a href="{tesla_url(toward_home[0])}">{esc(toward_home[0]["name"])}</a>, '
       f'<span class="n">{toward_home[1]:.0f}</span> miles, about <span class="n">{toward_pct:.0f}%</span>. '
       if toward_home[0]["id"] != nearest_home[0]["id"] else '')
    + f'Every option arrives with <span class="n">{doors[0]:.0f}%</span>&ndash;<span class="n">{doors[-1]:.0f}%</span>, enough for either with little to spare.</p>',
    '      <p>Ask your hosts if the car can be plugged in overnight. A normal outdoor outlet is enough over a few days.</p>',
    '    </section>', '',
    '    <section class="note">', '      <h2>What I could not check</h2>', '      <ul>',
    '        <li><strong>Queues for a stall.</strong> This is the day before Thanksgiving. Every charging time assumes a free stall, '
    'and each charge names the nearest site either side in case there isn&rsquo;t one.</li>',
    '        <li><strong>The real car.</strong> Battery figures are a model, not a measurement. The car&rsquo;s own trip planner will give better numbers on the day.</li>',
    '        <li><strong>The charging curve.</strong> It is fitted to the charges the first version of this tab printed, not to a published Tesla curve.</li>',
    '        <li><strong>Drive times are free-flow</strong>, as on the family&rsquo;s tab, and a delay will not hit both cars equally. A queue at a charger '
    'or slow traffic for the grandparents comes straight out of the time together; how many minutes ahead each plan arrives at a meeting is the slack it has.</li>',
    '        <li><strong>Roadworks on I&#8209;95.</strong> South Carolina is widening I&#8209;95 in Jasper County, from the Georgia line north, and the work is under way '
    '(<a href="https://www.enr.com/articles/61209-work-begins-on-i-95-improvements-in-south-carolina">ENR</a>). Both cars drive it, so allow for delays there.</li>',
    '        <li><strong>Which trim.</strong> See above: it changes the charging stops, not just the minutes.</li>',
    '      </ul>', '    </section>', '  </div>', '  </div>'])

labels = {k: OPTIONS[k]["label"] for k in ORDER}
script_src = snap_gp_script = None
SCRIPT = SNAP[SNAP.index("<script>"):SNAP.index("</script>")]
a = SCRIPT.index('(function(){\n  var ORDER = ["lunch-only"')
b = SCRIPT.index("})();", a) + len("})();")
old = SCRIPT[a:b]
new = re.sub(r'var ORDER = \[.*?\];', 'var ORDER = ' + json.dumps(ORDER) + ';', old, count=1)
new = re.sub(r'var LABELS = \{.*?\};', 'var LABELS = ' + json.dumps(labels) + ';', new, count=1)
assert new != old and "lunch-only" not in new

# ---- checks ------------------------------------------------------------------------------------
for k in ORDER:
    R = RESULT[k]
    for r in R["rows"]:
        if r["kind"] == "meet":
            assert r["arrive_h"] <= r["fam_leave"], (k, r["stop"], "arrives after the family has gone")
    assert R["lowest"] >= FLOOR - 1e-9 and R["door"] >= DOOR - 1e-9, k
    # the family's day is not touched: every meeting's family window is the plan's
    for s_, (fa, fl) in fam_at.items():
        assert abs(fa - next(x["arrive_h"] for x in FAM["schedule"] if x["stop"] == s_)) < 1e-9
assert panel.count("<div") == panel.count("</div>"), (panel.count("<div"), panel.count("</div>"))
# a Python None or NaN printed into the page (the prose's own "None of the three" is allowed)
assert not re.search(r"NaN|None(?! of)", panel), re.search(r".{80}(NaN|None(?! of)).{40}", panel).group(0)

io.open(os.path.join(HERE, "gp-panel.html"), "w", encoding="utf-8", newline="").write(panel + NL)
io.open(os.path.join(HERE, "gp-script.js"), "w", encoding="utf-8", newline="").write(new + NL)
dump = {k: {"label": OPTIONS[k]["label"], "depart": clock(R["depart_h"]), "arrive": clock(R["arrive_h"]),
            "legs": [{"min": round(l["min"], 2), "mi": round(l["mi"], 2)} for l in R["legs"]],
            "rows": [{kk: (vv["name"] if isinstance(vv, dict) else (clock(vv) if kk.endswith("_h") else (round(vv, 2) if isinstance(vv, float) else vv)))
                      for kk, vv in r.items()} for r in R["rows"]],
            "charge_total_min": round(R["charge_total"], 1), "together": [(s, round(m, 1)) for s, m in R["together"]],
            "in_together": R["in_together"], "lowest_pct": round(R["lowest"], 1), "door_pct": round(R["door"], 1),
            "works_at_kwh": {str(int(kk)): v for kk, v in R["works_at"].items()}}
        for k, R in RESULT.items()}
dump["_model"] = {"usable_kwh": USABLE_KWH, "wh_per_mi": WH_PER_MI, "curve_min_per_pct": CURVE,
                  "family_option": FAM_K, "gap": [GAP_A["name"], GAP_B["name"], round(GAP_MI, 1)],
                  "home": [(h[0]["name"], round(h[1], 1)) for h in home]}
json.dump(dump, open(os.path.join(HERE, "measured-gp.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for k in ORDER:
    R = RESULT[k]
    print(f"{k:18} {clock(R['depart_h'])} -> {clock(R['arrive_h'])}  charges {len(R['charges'])} / {R['charge_total']:.0f} min  "
          f"together {[(s, round(m)) for s, m in R['together']]}  in together {R['in_together']}  low {R['lowest']:.0f}%  door {R['door']:.0f}%  "
          f"70kWh {R['works_at'][70.0]} 60kWh {R['works_at'][60.0]}")
print(f"routing: {ic._CACHE_STATS['miss']} sent, {ic._CACHE_STATS['hit']} cached; {len(OPEN_SITES)} open sites, gap {GAP_MI:.0f} mi")
