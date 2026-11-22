#!/usr/bin/env python3
"""Assemble rain/spec.json: three days for a wet Wednesday, each built around one indoor stop
long enough to tire two boys out (about two hours), with short indoor or drizzle-tolerable stops
either side.

Asked for on 2026-11-22, three days out, with rain forecast along the whole route. The traveller
chose: the best three on any road; trampoline/ninja parks, climbing gyms and hands-on science;
the family's car only (the grandparents' tab is left alone); a tab of its own.

Candidates come from research/rain_{coastal,fall,atl}.json (2026-11-22, one pass per road, each
checked against the operator for the 25th where the operator publishes it). Several first-pass
candidates were re-checked in that pass under the same key, and spec_helpers.CAND keeps the
FIRST file's copy -- the older one -- so this script reads the rain files itself and names the
file every pick comes from. Stops the nine options already researched (lunch lists, South of
the Border, the Jesup platform) are copied from ../spec.json unchanged.

The three differ in kind, and each is labelled by what it is, not by rank:
  coast-play-centre  -- the road already chosen; one all-in-one indoor centre at Savannah
  fall-science       -- a hands-on science museum in Charlotte first thing, then a long run south
  atlanta-climbing   -- a real climbing gym, the least certain of the three, with a confirmed
                        trampoline park on the same road as the fallback
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.dirname(HERE)
sys.path.insert(0, EX)
from spec_helpers import norm_fac, stop  # noqa: E402

R = os.path.join(EX, "research")
RAIN = {}
for fn in ("rain_coastal.json", "rain_fall.json", "rain_atl.json"):
    for c in json.load(open(os.path.join(R, fn), encoding="utf-8")):
        RAIN[(fn, c["key"])] = c

def rc(fn, key):
    return RAIN[(fn, key)]

MAIN = json.load(open(os.path.join(EX, "spec.json"), encoding="utf-8"))
S = {}
def reuse(key, **over):
    s = dict(MAIN["stops"][key])
    s.update(over)
    return s

COAST = "coastal - I-95 then US-84"
FALL = "fall line - I-77, I-20, Fall Line Fwy, I-75"
ATL = "Atlanta - I-85 the whole way, then I-75"

# ---- coast: the road already chosen ----------------------------------------------------------
c = rc("rain_coastal.json", "bucees_florence")
S["bucees_florence"] = stop(c, "pit", 20, name="Buc-ee's Florence",
    facilities=[{"name": "Store, restrooms and fuel (open 24 h)", "always": True,
                 "url": c["url"], "status": "standing"}],
    kind="indoors", cost_usd=0, cost_note="Free to walk round; no play area",
    kid_note="A huge, bright store to walk the length of, clean restrooms, snacks. Indoors throughout.")

c = rc("rain_coastal.json", "exhilarate_savannah")
S["exhilarate"] = stop(c, "excursion", 120, name="Exhilarate - The Adventure Zone",
    facilities=[
        {"name": "Trampolines, ninja course, X-Climb bouldering and auto-belay walls",
         "days": "Wed", "open": "10:00", "close": "20:00", "status": "confirmed",
         "url": c["facilities"][0]["url"]},
        {"name": "Cafe", "days": "Mon-Thu", "open": "15:00", "close": "19:30", "status": "standing",
         "url": c["facilities"][2]["url"]}],
    kind="indoors", cost_usd=81.98,
    cost_note="2-hour passes (ages 3+) $24.99 each, supervisor passes $10 each, socks $3 each for four, "
              "from the operator's page for the 25th. $55.98 if adults do not need supervisor passes, "
              "which the page does not say",
    phone="912-299-3900",
    ask="confirm 10:00-20:00 on the 25th (the dated list also shows Thanksgiving open), and whether watching adults need the $10 pass",
    kid_note="35,000 sq ft: trampolines, a ninja course, 10 ft bouldering over an airbag, 16 ft auto-belay "
             "walls, a kids' corner. Both boys qualify (ages 3+). Waiver online. Backup ten minutes away: "
             "Sky Zone Savannah, sessions 10:00-18:00 on the 25th, $57.98 plus socks.")

S["lunch_richmond_hill"] = reuse("lunch_richmond_hill")
S["jesup_trains"] = reuse("jesup_trains",
    kid_note="Outdoors, 20 minutes, and the far south has the lowest chance of rain on the day. Skip it if it is pouring.")

# ---- fall line: science in Charlotte first ---------------------------------------------------
c = rc("rain_fall.json", "discovery_place_science")
S["discovery_place"] = stop(c, "excursion", 120, name="Discovery Place Science",
    facilities=[
        {"name": "Museum, three floors of hands-on science", "days": "Wed", "open": "09:00", "close": "16:00",
         "status": "confirmed",
         "url": rc("rain_atl.json", "discovery_place_science")["facilities"][0]["url"]},
        {"name": "Bean Sprouts Cafe (level 1)", "status": "unknown",
         "url": rc("rain_atl.json", "discovery_place_science")["facilities"][2]["url"],
         "note": "on the museum map; hours unpublished, and a second pass found no cafe listed"}],
    kind="indoors", cost_usd=88.8,
    cost_note="everyone pays: adults $24.70, children $19.70 for the 25th on the booking site "
              "(dynamic pricing, may rise; non-refundable). Parking deck $10 the first hour, 25% off for visitors",
    phone="704-286-8302", ask="is the cafe open on the 25th",
    kid_note="Physics demos, a maker studio with real tools, live animals, an indoor rainforest, stage shows. "
             "Snow Days (to 3 Jan) adds sock skating on a frictionless rink and an igloo to build: the most "
             "physical part. No climbing structure. KidScience is for 7 and under.")

S["lunch_columbia"] = reuse("lunch_columbia")
c = rc("rain_fall.json", "augusta_mall_play")
S["augusta_mall"] = stop(c, "pit", 30, name="Augusta Mall play area", kind="indoors",
    facilities=[dict(norm_fac(c["facilities"][0]), name="Mall and its play area")])
c = rc("rain_atl.json", "basspro_macon")
S["basspro_macon"] = stop(c, "pit", 20, name="Bass Pro Shops Macon", kind="indoors",
    facilities=[{"name": "Store, aquarium (special hours this week)", "days": "Wed", "open": "08:00",
                 "close": "21:00", "status": "confirmed", "url": c["facilities"][0].get("url") or c["url"]}])

# ---- Atlanta: a climbing gym -----------------------------------------------------------------
c = rc("rain_atl.json", "basspro_concord")
S["basspro_concord"] = stop(c, "pit", 20, name="Bass Pro Shops Concord", kind="indoors",
    facilities=[{"name": "Store, 23,000-gallon aquarium (special hours this week)", "days": "Wed",
                 "open": "08:00", "close": "21:00", "status": "confirmed",
                 "url": c["facilities"][0].get("url") or c["url"]}])

c = rc("rain_atl.json", "crg_atlanta")
S["crg_atlanta"] = stop(c, "excursion", 120, name="Central Rock Gym Atlanta",
    facilities=[{"name": "Climbing gym: auto-belays and bouldering", "days": "Wed", "open": "11:00",
                 "close": "22:00", "status": "standing", "url": c["url"]}],
    kind="indoors", phone="678-720-9882",
    ask="public hours on the 25th while the Thanksgiving camp runs, the day-pass price, the minimum age, and which building",
    cost_note="day-pass and rental prices are not published",
    kid_note="Under-13s climb with an adult who has done the auto-belay orientation and clips them in and out; "
             "auto-belay minimum 25 lb. A Thanksgiving camp (ages 6-14) runs 09:00-17:00 on 23-25 Nov, and the "
             "two operator pages disagree on whether it is in this building or the bouldering gym at 3176. "
             "Fallback on the same road: Altitude Lawrenceville trampolines, sessions from 10:00 on the 25th, "
             "$57.98 for both boys, with a Bass Pro climbing wall in the same mall.")

S["lunch_dunwoody"] = reuse("lunch_dunwoody")
# The run from Concord to Doraville measured 3h39 unbroken. Lavonia's exit 173 places were
# researched for the nine options; here they are a quarter-hour indoor restroom-and-snack stop.
S["lavonia_break"] = reuse("lunch_lavonia", role="pit", dwell_min=15,
    name="Restroom and snack stop, Lavonia (I-85 exit 173)", cost_note="snacks not costed")

O = {
    "coast-play-centre": {"label": "Coastal: trampolines, ninja and climbing walls in Savannah",
                          "corridor": COAST, "depart_h": 5.25,
                          "stops": ["bucees_florence", "exhilarate", "lunch_richmond_hill", "jesup_trains"]},
    "fall-science": {"label": "Fall line: hands-on science in Charlotte first thing",
                     "corridor": FALL, "depart_h": 6.8333,
                     "stops": ["discovery_place", "lunch_columbia", "augusta_mall", "basspro_macon"]},
    "atlanta-climbing": {"label": "Atlanta: a climbing gym at Doraville",
                         "corridor": ATL, "depart_h": 6.0833,
                         "stops": ["basspro_concord", "lavonia_break", "lunch_dunwoody", "crg_atlanta", "basspro_macon"]},
}

# Every link here is the operator URL the research recorded, never typed in: the first draft of
# this list carried six hand-typed URLs, four of them wrong.
CO, FA, AT = "rain_coastal.json", "rain_fall.json", "rain_atl.json"
CONSIDERED = [
    ("Adrenaline Monkey, Urban Air and Flight, North Charleston", (CO, "urban_air_north_charleston"),
     "all open from 09:00-10:00 on the 25th, but Charleston is a spur off I-95; Adrenaline Monkey is already an option on the comparison tab"),
    ("Sky Zone Savannah", (CO, "sky_zone_savannah"),
     "sessions 10:00-18:00 on the 25th; kept as Exhilarate's backup, ten minutes away"),
    ("Sky Zone Fayetteville and Florence", (CO, "sky_zone_florence_sc"),
     "open from 10:00 on the 25th, but both come early in the day, leaving nearly all the driving for after the play"),
    ("Sky Zone and Big Air, Augusta", (FA, "sky_zone_augusta"),
     "trampolines from 10:00 on the 25th, at lunchtime on the fall line; a fourth option, of the same kind as the coast's"),
    ("EdVenture, Columbia", (FA, "edventure_columbia"),
     "open on the 25th (Thanksgiving pop-ups), hours not confirmed; built for younger children, the 9-year-old at the top of its range"),
    ("Urban Air Columbia", (FA, "urban_air_columbia"), "Wednesday opening still 16:00, no holiday hours posted"),
    ("South Carolina State Museum", (FA, "sc_state_museum"), "closed on Wednesday 25 November, by its own notice"),
    ("Fernbank Museum, Atlanta", (AT, "fernbank"),
     "entry 10:00-16:00 on the 25th with an indoor climbing tree, but inside I-285 on surface streets, and the tree is built for ages 2-10"),
    ("Children's Museum of Atlanta", (AT, "childrens_museum_atlanta"), "closed on Wednesdays, and built for ages 2-8"),
    ("Big Air Greenville", (AT, "big_air_greenville"), "general jumping only from 13:00 on the 25th; mornings are toddler time"),
    ("Macon Rocks Climbing Gym", (FA, "macon_rocks"), "opens at noon, and its own pages disagree on the age for the auto-belays"),
    ("Inner Peaks South End, Charlotte", (FA, "inner_peaks_south_end"),
     "a 6-year-old climbs only with a parent who has done the orientation; Thanksgiving-eve hours unpublished"),
    ("Museum of Aviation, Warner Robins", (FA, "museum_of_aviation"),
     "free indoor hangars, but the fall-line and Atlanta days pass Warner Robins after its 17:00 close"),
    ("Recoil Trampoline Park, Valdosta", (CO, "recoil_valdosta"),
     "open 11:00-20:00 on the 25th, on US-84 near the end of the coast day: a last bounce if that day is running early"),
]

spec = {
    "origin": MAIN["origin"], "dest": MAIN["dest"],
    "stops": S, "options": O,
    "considered": [{"name": n, "url": rc(*src)["url"], "reason": r} for n, src, r in CONSIDERED],
    "rain": {
        "built": "2026-11-22",
        "branch": "skills",
        "headline": "Three indoor days, on three roads",
        "lede": ("Rain is forecast on every part of the route on Wednesday. Each of these is built "
                 "around one indoor stop long enough to tire the boys out, with short indoor stops either "
                 "side, and each leaves at an hour chosen so that nothing on it is reached before it opens."),
        "kinds": {
            "coast-play-centre": "the road you already chose, and an all-in-one indoor play centre on it",
            "fall-science": "a hands-on science museum first thing, then the long run south with short indoor stops",
            "atlanta-climbing": "a real climbing gym; the least certain of the three, so ring first",
        },
        "weather_note": ("A forecast three days out is a guide, not a fact. Thunderstorms matter more on the "
                         "road than at the stops: they slow driving, and every drive time here is free-flow."),
    },
}
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(os.path.join(HERE, "spec.json"), "a").write("\n")
print(f"{len(S)} stops, {len(O)} options -> rain/spec.json")
