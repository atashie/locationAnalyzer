"""Shared by assemble_spec.py (the nine options and the chosen day) and rain/assemble_rain_spec.py
(the three rain-day options): the research candidates, the hours normaliser and the stop builders.
Moved here verbatim so both specs are built by the same code; a copy would drift."""
import json, os, re

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(D, "research")
CAND = {}
for fn in sorted(os.listdir(R)):
    if fn.endswith(".json"):
        if fn.startswith("carried_over"):
            continue
        for c in json.load(open(os.path.join(R, fn), encoding="utf-8")):
            CAND.setdefault(c["key"], c)      # first file wins on a duplicate key

SUNSET = "17:30"   # Thomasville 17:35, inland SC/GA within a few minutes; labelled where used
SUNRISE = "07:00"
HHMM = re.compile(r"^\d{1,2}:\d{2}$")

def norm_fac(fc):
    """Research hours -> checkable fields. 'sunset'/'dusk'/'dark' become 17:30 and say so in
    the name; anything that cannot be made checkable stays without hours, which the tool
    reports as unknown rather than shut."""
    out = {k: fc[k] for k in ("name", "url", "status", "note", "destination") if fc.get(k)}
    out.setdefault("status", "standing")
    if fc.get("always"):
        out["always"] = True
        return out
    days = fc.get("days") or "daily"
    days = re.sub(r"\s*\d{4}-\d{2}-\d{2}", "", days).strip() or "daily"
    o, c = fc.get("open"), fc.get("close")
    if c == "24:00":
        c = "23:59"                          # midnight close; the tool wants a real clock time
    hint = " ".join(str(x) for x in (c, fc.get("note", ""), fc.get("name", ""))).lower()
    if o and not HHMM.match(str(o)) and re.search(r"dawn|sunrise", str(o).lower()):
        o, out["name"] = SUNRISE, out["name"] + " (from dawn)"
    if c and not HHMM.match(str(c)) and re.search(r"sunset|dusk|dark", str(c).lower()) and o == SUNRISE:
        pass
    if (not o) and re.search(r"dawn|sunrise", hint):
        o, out["name"] = SUNRISE, out["name"] + " (from dawn)"
    if c and not HHMM.match(str(c)) and re.search(r"sunset|dusk|dark", str(c).lower()):
        c, out["name"] = SUNSET, out["name"] + " (to sunset)"
    if o and not c and re.search(r"sunset|dusk|dark", hint):
        c, out["name"] = SUNSET, out["name"] + " (to sunset)"
    if o and c and HHMM.match(str(o)) and HHMM.match(str(c)):
        out.update({"days": days, "open": o, "close": c})
        if fc.get("last_entry") and HHMM.match(str(fc["last_entry"])):
            out["last_entry"] = fc["last_entry"]
    elif fc.get("note") is None:
        out["note"] = "hours not published"
    return out

def stop(key, role, dwell=None, name=None, facilities=None, keep=None, **over):
    # key is a candidate key, or the candidate itself when the caller must pick between files
    # that hold the same key (the rain research re-checked several first-pass candidates)
    c = key if isinstance(key, dict) else CAND[key]
    facs = facilities if facilities is not None else [norm_fac(f) for f in c.get("facilities", [])]
    if keep is not None:
        facs = [facs[i] for i in keep]
    s = {"name": name or c["name"], "where": c["where"], "lat": c["lat"], "lon": c["lon"],
         "dwell_min": dwell or c.get("suggested_dwell_min") or 30,
         "cost_usd": c.get("cost_usd"), "cost_note": c.get("cost_note", ""),
         "url": c["url"], "status": c.get("status", "standing"), "kind": c.get("kind", "outdoors"),
         "role": role, "kid_note": c.get("kid_notes", ""), "facilities": facs}
    s.update(over)
    if s["cost_usd"] is None:
        # The tool sums numbers. An unpublished price is carried as 0 plus an explicit flag,
        # and the page renders the option total with a "+" rather than as free.
        s["cost_usd"], s["cost_unpublished"] = 0, True
    return s

def lunch(anchor_key, name, where, food_keys, dwell=45, extra=()):
    """A lunch stop is a short list of places a few minutes apart, each with its own hours.
    It is routed to the first place that has coordinates."""
    facs, pts = [], []
    for k in food_keys:
        f = CAND[k]
        hrs = [norm_fac(x) for x in f.get("facilities", [])] or [{"name": f["name"]}]
        h = dict(hrs[0])
        h["name"] = f["name"]
        h.setdefault("url", f.get("url"))
        if f.get("kid_notes"):
            h["kid_note"] = f["kid_notes"]
        h["status"] = h.get("status", f.get("status", "standing"))
        if f.get("destination") or "destination" in json.dumps(f).lower():
            h["destination"] = True
        facs.append(h)
        if f.get("lat") and f.get("lon"):
            pts.append((f["lat"], f["lon"]))
    facs += list(extra)
    lat, lon = pts[0] if pts else (CAND[anchor_key]["lat"], CAND[anchor_key]["lon"])
    return {"name": name, "where": where, "lat": lat, "lon": lon, "dwell_min": dwell,
            "cost_usd": 0, "cost_note": "meals not costed", "url": facs[0].get("url"),
            "status": "standing", "kind": "food", "role": "lunch", "facilities": facs}
