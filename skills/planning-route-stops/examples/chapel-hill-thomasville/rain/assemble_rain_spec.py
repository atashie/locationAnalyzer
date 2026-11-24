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
  fall-late-play     -- an early start with short indoor stops, and the big play stop in Macon in
                        the afternoon (replaced fall-science on 2026-11-22: the traveller did not want
                        the day's one big activity first thing, nor a 06:50 start)
  atlanta-climbing   -- a real climbing gym, the least certain of the three, with a confirmed
                        trampoline park on the same road as the fallback

2026-11-23: all three leave at about 04:00 (they left at 05:00-05:15). An hour earlier is not a
shift of the clock: the Cracker Barrels at Rock Hill and Gastonia open at 07:00 and would be
reached around 06:30, and the Augusta and Dunwoody lunches before 11:00. So the fall line takes
breakfast at Lizard's Thicket in Columbia (06:00) after a 24 h Love's, and has lunch beside the
park in Macon; the Atlanta day has breakfast further down I-85, at Gaffney. The coast day keeps
its stops and lengthens the Buc-ee's halt into breakfast so Exhilarate is not reached before
10:00. A departure moves off 04:00 only where the first stop that keeps hours needs it.

2026-11-23, later: the traveller chose the coast and dropped the Jesup railfan platform -- seeing
a train there is luck. Three short stops on the last leg were measured against no stop at all
(Laura S. Walker State Park, the Homerville playground, the Okefenokee Heritage Center); the
traveller picked the Heritage Center, indoors in Waycross.

2026-11-23, later still: that coastal rain day became the family's plan for the day -- the first
tab of the page, replacing the sunny-day plan chosen on 2026-11-15. It is measured as its own
option, "coast-rain-day", with the same stops as coast-play-centre, because build_page.py keeps
the plan out of the comparison: the rain tab still shows all three, and the plan tab is rendered
by the same code that rendered the old plan.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.dirname(HERE)
sys.path.insert(0, EX)
from spec_helpers import norm_fac, stop, lunch  # noqa: E402

R = os.path.join(EX, "research")
RAIN = {}
for fn in ("rain_coastal.json", "rain_fall.json", "rain_atl.json", "pit_coastal.json"):
    for c in json.load(open(os.path.join(R, fn), encoding="utf-8")):
        RAIN[(fn, c["key"])] = c

for fn in ("early_fall.json", "early_atl.json",           # 2026-11-22, second pass: stops open early
           "lunch_fall.json"):                            # 2026-11-08: Lizard's Thicket, Nu-Way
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
S["bucees_florence"] = stop(c, "pit", 30, name="Buc-ee's Florence",
    facilities=[{"name": "Store, restrooms and fuel (open 24 h)", "always": True,
                 "url": c["url"], "status": "standing"}],
    kind="indoors", cost_usd=0, cost_note="Free to walk round; no play area",
    kid_note="Breakfast from the hot counter, a huge, bright store to walk the length of, clean restrooms. "
             "Indoors throughout.")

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
c = rc("rain_coastal.json", "okefenokee_heritage_center")
S["okefenokee_heritage"] = stop(c, "pit", 30, name="Okefenokee Heritage Center", kind="indoors",
    facilities=[{"name": "Museum, including the Okefenokee Chief Train Museum", "days": "Tue-Fri",
                 "open": "09:00", "close": "16:00", "status": "standing", "url": c["url"],
                 "note": "operator page; a third-party guide says 09:00-14:00, and holiday closures are not published"}],
    phone="912-285-4260",
    ask="open until 16:00 on Wednesday the 25th (a travel guide says 14:00), and what the train museum has for children",
    kid_note="A small regional museum in Waycross, indoors. Its exhibits include the Okefenokee Chief "
             "Train Museum; the operator does not say what children can touch or board. Southern Forest "
             "World next door, with a model pine to climb inside, closes before this stop is reached.")

# ---- fall line: science in Charlotte first ---------------------------------------------------
c = rc("rain_fall.json", "urban_air_macon")
S["urban_air_macon"] = stop(c, "excursion", 120, name="Urban Air Adventure Park Macon",
    facilities=[{"name": "Open play: trampolines, warrior course, climbing walls, Leap of Faith (Thanksgiving Eve hours)",
                 "days": "Wed", "open": "12:00", "close": "18:00", "status": "confirmed", "url": c["url"]}],
    kind="indoors", cost_usd=49.96,
    cost_note="Unlimited Play $19.99 for each boy plus required socks $4.99 each, before tax; a parent ticket is "
              "$9.99 if an adult plays, and whether watching adults pay is not stated",
    phone="478-273-8783", ask="do watching adults pay, and is there food on site on the 25th",
    kid_note="Normally opens at 16:00 on weekdays; the 12:00-18:00 is its posted Thanksgiving Eve schedule. "
             "Fallback half an hour on down I-75: Big Air Warner Robins, sessions from 10:00 on the 25th, "
             "an all-day pass $26 a child, 14 rock walls and a ropes course.")
# Lunch is beside the park in Macon. On the 06:05 version (published 2026-11-22 as v18) lunch was
# in downtown Augusta, because Bass Pro Concord's 08:00 opening fixed the start; leaving at 05:00
# and stopping for breakfast instead puts Augusta mid-morning and Macon at lunchtime.

# ---- Atlanta: a climbing gym -----------------------------------------------------------------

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
    name="Restroom and snack stop, Lavonia (I-85 exit 173)", cost_note="snacks not costed",
    where="Lavonia, GA - I-85 exit 173")

# ---- leaving at 05:00 (revision of 2026-11-22) ------------------------------------------------
# The traveller: leave at 05:00 or earlier so the boys sleep the first two hours; drive past Bass
# Pro Concord; a small stop can be as simple as a big gas station if nothing else is open.
EF, EA = "early_fall.json", "early_atl.json"
# Krispy Kreme twice in one morning was the first 05:00 draft; the traveller rejected it: nothing
# twice on one route, and Krispy Kreme is a B-grade stop, fine once as a short treat at most. A
# variant with one Krispy Kreme (Augusta) and lunch beside the park measured 18:28 but put lunch at
# 13:12; Love's plus lunch in Augusta measured 18:42 with lunch at 11:05, and is the one used. Cracker Barrel's store pages render only
# in a browser: Rock Hill's was read there on 2026-11-22 and shows Wed 07:00-21:00.
c = rc(EF, "early_cb_rock_hill")
S["cb_rock_hill"] = stop(c, "pit", 55, name="Cracker Barrel Rock Hill", kind="indoors", cost_usd=0,
    url="https://www.crackerbarrel.com/locations/states/sc/rock-hill/160",
    facilities=[{"name": "Restaurant and country store", "days": "Wed", "open": "07:00", "close": "21:00",
                 "status": "standing", "url": "https://www.crackerbarrel.com/locations/states/sc/rock-hill/160"}],
    phone="803-327-6141", cost_note="breakfast not costed",
    kid_note="Breakfast, the country store to wander, rocking chairs and checkers by the fire.")
c = rc(EF, "early_loves_lexington")
S["loves_lexington"] = stop(c, "pit", 20, name="Love's Travel Stop Lexington", kind="indoors", cost_usd=0,
    keep=[0, 1], cost_note="free to walk round",
    kid_note="A big truck stop: restrooms, a shop and a McDonald's inside. Just a leg-stretch.")
S["lunch_augusta"] = lunch("mellow_mushroom_broad", "Lunch in downtown Augusta",
    "Broad St, Augusta, GA - I-20 exit 200", ["mellow_mushroom_broad", "boll_weevil", "farmhaus_burger", "nacho_mamas"], dwell=45)
# Leaving at 04:00 (revision of 2026-11-23). Rock Hill's Cracker Barrel opens at 07:00 and Augusta's
# lunch places at 11:00, and both would be reached early; the morning is rebuilt from places open
# at that hour, and lunch moves beside the park, where Urban Air opens at 12:00.
c = rc(EF, "early_loves_fort_mill")
S["loves_fort_mill"] = stop(c, "pit", 15, name="Love's Travel Stop Fort Mill", kind="indoors", cost_usd=0,
    keep=[0, 1], cost_note="free to walk round",
    kid_note="Restrooms, a shop and a Subway, all 24 hours. A wake-up stop just over the state line.")
c = rc("lunch_fall.json", "lizards_thicket_broad_river")
S["lizards_breakfast"] = stop(c, "pit", 45, name="Breakfast at Lizard's Thicket, Columbia", kind="indoors",
    cost_usd=0, cost_note="breakfast not costed",
    kid_note="A Columbia meat-and-three that serves breakfast; the 06:00 opening is the chain's own "
             "statement, and this branch's hours are not checked. Fast, sit-down, family-friendly.")
c = rc(EF, "early_kk_augusta")
S["kk_augusta"] = stop(c, "pit", 15, name="Krispy Kreme Augusta", kind="indoors", cost_usd=0,
    cost_note="doughnuts not costed",
    kid_note="The one doughnut stop of the day, indoors.")
S["lunch_by_park"] = lunch("nuway_northside", "Lunch beside the park, Macon",
    "Northside Dr / Riverside Dr, Macon, GA - I-75 exit 171", ["nuway_northside", "early_cb_macon_riverside"],
    dwell=40)
# Gastonia's Cracker Barrel opens at 07:00 and a 04:00 start reaches it at about 06:30; Gaffney's,
# further down I-85, opens at the same hour and is reached after it (revision of 2026-11-23).
c = rc(EA, "early_cracker_barrel_gaffney")
S["cb_gaffney"] = stop(c, "pit", 55, name="Cracker Barrel Gaffney", kind="indoors", cost_usd=0,
    cost_note="breakfast not costed",
    kid_note="Breakfast, the country store to wander, rocking chairs and checkers by the fire.")
c = rc(EA, "early_bucees_warner_robins")
S["bucees_warner_robins"] = stop(c, "pit", 25, name="Buc-ee's Warner Robins", kind="indoors", cost_usd=0,
    cost_note="free to walk round",
    kid_note="A huge, bright store to walk round: jerky bar, fudge, hot BBQ. Buc-ee's says all its stores are "
             "open 24 hours; this store's own page lists no hours, so it is marked unknown.")

O = {
    "coast-play-centre": {"label": "Coastal: trampolines, ninja and climbing walls in Savannah",
                          "corridor": COAST, "depart_h": 4.0,
                          "stops": ["bucees_florence", "exhilarate", "lunch_richmond_hill", "okefenokee_heritage"]},
    "fall-late-play": {"label": "Fall line: an indoor adventure park in Macon after lunch",
                       "corridor": FALL, "depart_h": 4.0,
                       "stops": ["loves_fort_mill", "lizards_breakfast", "kk_augusta", "lunch_by_park",
                                 "urban_air_macon"]},
    "atlanta-climbing": {"label": "Atlanta: a climbing gym at Doraville",
                         # 04:00 reaches Gaffney's 07:00 opening a minute early; 04:05 does not
                         "corridor": ATL, "depart_h": 4 + 5 / 60,
                         "stops": ["cb_gaffney", "lavonia_break", "lunch_dunwoody", "crg_atlanta", "bucees_warner_robins"]},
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
    ("Discovery Place Science, Charlotte", (FA, "discovery_place_science"),
     "hands-on science, open 09:00-16:00 on the 25th, but it comes two hours in, which puts the day's one big activity first thing; it was the fall-line option until you swapped it out"),
    ("Big Air and Xtreme Air, Warner Robins", (FA, "big_air_warner_robins"),
     "both selling sessions on the 25th, half an hour past Macon; Big Air is Urban Air's fallback"),
    ("Bass Pro Shops Concord and Macon", (AT, "basspro_concord"),
     "aquarium stores open from 08:00 that week, which held the inland days to a 06:05 start; dropped so both can leave before dawn"),
    ("Cracker Barrel Rock Hill and Gastonia", (EA, "early_cracker_barrel_gastonia"),
     "breakfast on the inland days until they moved to a 04:00 start; both open at 07:00 and would be reached about half an hour before"),
    ("Love's Travel Stop Lexington", (EF, "early_loves_lexington"),
     "a 24 h stop past Columbia on the fall line; it would be a second Love's on a morning that starts at Fort Mill's"),
    ("Krispy Kreme Rock Hill", (EF, "early_kk_rock_hill"),
     "open from 06:00; one Krispy Kreme a day at most, and Augusta's is the one used"),
    ("Cracker Barrel Grovetown", (EF, "early_cb_grovetown"),
     "near Augusta, but its hours are unknown, and breakfast is already taken in Columbia"),
    ("Tanger Outlets Commerce", (EA, "early_tanger_commerce"),
     "open 10:00-20:00 on the 25th, but an open-air centre to cross in the rain; the Lavonia stop is quicker"),
    ("Augusta Mall play area", (FA, "augusta_mall_play"),
     "free and open from 11:00 on the 25th, but too late in the morning for a day that leaves before dawn"),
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
     "free indoor hangars, but both inland days come down I-75 near or after its 17:00 close"),
    ("Wayne County railfan platform, Jesup", ("pit_coastal.json", "jesup_railfan_platform"),
     "the coast day's last stop until you dropped it: seeing a train there is luck"),
    ("Southern Forest World, Waycross", (CO, "southern_forest_world"),
     "a model pine to climb inside and a fire tower, next door to the Heritage Center, but it closes at 14:00, before the coast day reaches Waycross"),
    ("Laura S. Walker State Park", ("pit_coastal.json", "laura_s_walker_sp"),
     "playground and lake near Waycross, outdoors; nine miles off US-84, which puts the arrival at sunset"),
    ("Homerville-Clinch County Recreation Park", ("pit_coastal.json", "homerville_clinch_rec_park"),
     "a free playground a mile off US-84 that splits the last leg evenly, but no hours or restrooms are published"),
    ("Recoil Trampoline Park, Valdosta", (CO, "recoil_valdosta"),
     "open 11:00-20:00 on the 25th, on US-84 near the end of the coast day: a last bounce if that day is running early"),
]

# The family's plan for the day (2026-11-23). The same stops as coast-play-centre, measured as its
# own option so the comparison keeps all three; see the docstring.
O["coast-rain-day"] = dict(O["coast-play-centre"],
    label="Coastal: trampolines in Savannah, lunch at Richmond Hill, a museum at Waycross")
PLAN = {
    "option": "coast-rain-day",
    "from": "coast-play-centre",
    "decided": "2026-11-23",
    "why": "rain is forecast along the whole route; the coast is the road already chosen, and "
           "Exhilarate is one indoor stop that has trampolines, a ninja course and climbing walls",
    # As in assemble_spec.PLAN: no clock time and no duration in this prose. They are measured
    # and rendered, and a re-measure must be able to move them without anyone editing a sentence.
    "lede": "Down I-95 to Savannah, then west on US-84, with four stops: breakfast at Buc-ee's in "
            "Florence, trampolines, a ninja course and climbing walls at Exhilarate, lunch at "
            "Richmond Hill, and a small museum at Waycross. Every stop is indoors.",
    "spend_it": "Exhilarate is where to spend it.",
    "notes": {
        "bucees_florence": "Breakfast, restrooms and fuel, all under one roof and open around the "
                           "clock. With the early start the boys should sleep most of the way here.",
        "exhilarate": "The day's big stop. Its hours on the 25th are confirmed on its own page. "
                      "Sign the waivers online the night before.",
        "lunch_richmond_hill": "Four places within a few minutes of exit 87. Three of them publish "
                               "hours I could check against your arrival; the supermarket does not. "
                               "Pick on the day.",
        "okefenokee_heritage": "A short indoor stop to break the last leg. Ring ahead: one guide "
                               "gives it an earlier closing time than its own page does.",
    },
}

spec = {
    "origin": MAIN["origin"], "dest": MAIN["dest"], "plan": PLAN,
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
            "fall-late-play": "short indoor stops through the morning, and the big play stop in the afternoon, after lunch",
            "atlanta-climbing": "a real climbing gym; the least certain of the three, so ring first",
        },
        "weather_note": ("A forecast three days out is a guide, not a fact. Thunderstorms matter more on the "
                         "road than at the stops: they slow driving, and every drive time here is free-flow."),
    },
}
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(os.path.join(HERE, "spec.json"), "a").write("\n")
print(f"{len(S)} stops, {len(O)} options -> rain/spec.json")
