# Chapel Hill, NC → Thomasville, GA — Wednesday 25 November 2026

A worked example of `planning-route-stops`: a family of four with boys aged 6 and 9, driving
the day before Thanksgiving. Nine itineraries, three on each of three genuinely different
corridors, each built around one substantial active stop near lunchtime with short run-around
stops either side, and lunch as a short list of nearby places rather than one restaurant.

The page has two tabs. **Our day** is the itinerary the traveller settled on, and
**All nine, compared** is the comparison they chose it from. The chosen day is a tenth measured
option rather than a note on the ninth, because it drops a stop from one of them: that moves the
legs either side of the gap, the detour, the arrival, the daylight and the cost together, and a
page that recomputes all of them cannot quietly keep one of them stale.

Published artifact: https://claude.ai/code/artifact/bc120a95-023a-4184-81da-b12cebebe9b9

Source of that page: `github.com/atashie/locationAnalyzer`, branch `master` *(until `v2-rethink`
is merged into `master`, the current source is on `v2-rethink` and `skills`; the page's footer
says `master` and is left until then)*, at
`skills/planning-route-stops/examples/chapel-hill-thomasville/`. The page states this in its own
provenance footer, so the artifact URL on its own is enough to find this directory — which was
not true of the first version, and a session on another machine stalled on exactly that.

## What is here, and why each file matters

| File | Regenerable? | What it holds |
|---|---|---|
| `research/*.json` | **No** | Every candidate the 2026-11-08 search found, in the research brief's schema: 230 entries (about 120 activity stops and 107 lunch places) across the three corridors, each with coordinates, hours as fields, prices, status labels and operator URLs. Six passes: a lunchtime-excursion pass per corridor and a pit-stop pass per stretch of road. `carried_over_stops.keep.json` holds the stops checked in the first pass. |
| `assemble_spec.py` | **No** | Picks from `research/`, normalises hours ("to sunset" becomes 17:30 and says so in the facility name), groups lunch places into "pick one" stops, defines the nine options, the chosen day under `plan`, and the "considered and left out" list, and writes `spec.json`. Re-picking costs no research. |
| `spec.json` | Yes, from the two above | 38 stops with a `role` each (`pit`, `excursion`, `lunch`), 81 facility schedules, 10 options with their own departure hours (nine on offer plus the chosen day), a `plan` block naming the chosen option and why a stop came off it, 16 considered-and-left-out entries. |
| `build_page.py` | **No** | The page generator. Reads the two JSON files below and emits `route-options.html` — switcher, baked SVG basemap, per-option timelines, leg-rhythm strips, totals. |
| `experiments.json` | **No** | Corridor baselines measured bare (coastal, fall line, Atlanta, Jacksonville) plus rejected candidates. These are measurements, not derivations — nothing else records them. |
| `measured.json` | Yes, with network | Output of `itinerary_compare.py`. Legs, detours, arrival clocks, hours verdicts, route geometry. The tenth option was measured on its own and merged; see below for when that is allowed. |
| `basemap.json` | Yes, with network | Output of `basemap.py`. State outlines and interstate centrelines, simplified and bakeable. |

`research/`, `assemble_spec.py`, `build_page.py` and `experiments.json` are the ones that cannot be
recovered by re-running anything. The other two are committed so the example rebuilds with **no network at
all** — which is also what lets `doccheck.py` verify the prose against real figures anywhere.

Deliberately not committed (see `.gitignore`): `states_raw.json` (3.6 MB) and
`motorways_raw.json` (10.6 MB) upstream fetches, the `.route-cache/` directory, and the
generated `route-options.html`.

## Rebuilding

Offline, from exactly what is committed:

```bash
python build_page.py            # -> route-options.html, ~179 KB
```

Re-picking stops or options, then re-measuring against live routing (needs network; responses are
cached in `.route-cache/`, so only a changed route sends a request). On a machine with no cache
this re-measures all ten options, which is the honest thing to do and costs eleven requests:

```bash
python assemble_spec.py
python ../../itinerary_compare.py --spec spec.json \
    --date 2026-11-25 --utc-offset -5 --out measured.json
python build_page.py
```

Rebuilding the basemap (needs Census TIGERweb and an Overpass mirror; the Overpass query takes
about a minute and the mirrors rate-limit, so the raw fetches are cached locally once pulled):

```bash
cp ../../basemap.py . && python basemap.py
```

## Updating the published artifact

The page is already live at the URL above. To change it, **republish to that same URL** — pass
it as `url` to the Artifact tool. Publishing without it creates a *second* artifact rather than
updating the first, and whoever has the old link keeps seeing the old page.

The tool refuses to publish over an artifact this conversation has not read, so the sequence
from a fresh session is: read the existing artifact by its URL, rebuild locally, then publish
to that URL. Keep the favicon off the republish; an artifact keeps the icon it has, and a
changed icon reads to a viewer as a different page.

### Measuring one option without re-measuring the rest

The tenth option was added on a machine with no route cache, so re-running the whole spec would
have re-measured the nine committed options as well. It was measured on its own instead -- a
one-option spec through the same `itinerary_compare.py`, same costing, same date -- and merged
into `measured.json`. That is only legitimate if the instrument has not moved under you, so two
things were checked before the merge and both have to hold:

- the **direct baseline** came back at 31314.019 s against the committed 31314.058 s: 39 ms
  apart on 8h42, or 1.2 ppm;
- the **three legs the new option shares** with the one it came from (origin to South of the
  Border to the mound to lunch) came back identical to the millisecond.

The merged option's `detour_s` is then recomputed against the *committed* direct, not the new
run's, so every "added" figure on the page is measured against one baseline. If either check
fails, the merge is not available: re-measure the whole spec and say that you did.

## The live page has four tabs, and every one now has a generator

**Do not publish `route-options.html` to the live URL.** It holds two tabs; the live page holds
four. What gets published is `route-options-published.html`, built by merging into the snapshot
`published-2026-11-18.html`:

| Tab | Built by | Since |
|---|---|---|
| Our day | `build_page.py --data rain`, from the `plan` in `rain/spec.json` (the coastal rain day) | 2026-11-23; before that, the dry-weather plan in `spec.json` |
| The grandparents' day | `gp/build_gp.py` | 2026-11-23; the 2026-11-18 version had no generator in git |
| Rain day | `build_page.py --data rain`, lifted by `rain/build_rain_tab.py` | 2026-11-22 |
| All nine, compared | the snapshot, byte for byte (`build_page.py` on `spec.json` produces the same panel) | 2026-11-18 |

`rain/build_rain_tab.py` runs both generators and does the merge, and fails if the comparison tab
moves by a byte, if the plan or grandparents' panel is not exactly what its generator wrote, or
if any rain-day stop is reached before it opens.

**The grandparents' tab** (`gp/`) keeps the 2026-11-18 tab's car and battery rules (Model Y Long
Range assumed, 78 kWh at 290 Wh a mile, 100% at home, never below 15%, 20% at the door, charge to
the next stretch's need in 5% steps, at most 95%, 3 min to plug in). Its charging curve was not
recoverable, so `CURVE` is fitted to the nine charges that tab printed; the build fails if any is
off by more than half a minute (the fit is within 0.2). `sites-2026-11-23.json` is the
supercharge.info list for the region as read that day; re-fetch it and re-run to update. Each
option is routed as one multi-point request; `measured-gp.json` holds the legs and the derived
schedule.

```bash
python rain/assemble_rain_spec.py                       # rain/spec.json from research/rain_*.json
python ../../itinerary_compare.py --spec rain/spec.json \
    --date 2026-11-25 --utc-offset -5 --out rain/measured.json
python rain/build_rain_tab.py                           # -> route-options-published.html
```

`build_rain_tab.py` runs `build_page.py --data rain` so the three rain options are rendered by
the same code as the nine. It then lifts out that comparison panel, renames its ids, and inserts
it as the third tab into `published-2026-11-18.html`, a snapshot of the live page before the
rain tab. It asserts that the other three panels come out byte-identical, that ids are unique,
that every tab controls a panel, and that each big indoor stop is open for most of its halt.
The rain options' "added" figures are measured against their own run's direct baseline,
31314.019 s, which is 39 ms from the committed one.

| File | Regenerable? | What it holds |
|---|---|---|
| `research/rain_{coastal,fall,atl}.json` | **No** | The 2026-11-22 indoor search, one pass per road, 75 candidates with hours for the 25th where the operator publishes them |
| `rain/assemble_rain_spec.py` | **No** | The three picks and the considered-and-left-out list. It reads the rain files by name, because `spec_helpers.CAND` keeps the *first* copy of a key and the older copies would win |
| `rain/forecast-2026-11-22.json` | **No** | The NWS forecast the options were built against, with its fetch time |
| `rain/build_rain_tab.py` | **No** | The merge, its checks, and the rain tab's intro and weather sections |
| `published-2026-11-18.html` | **No** | The live page as it stood before the rain tab: the only copy of the grandparents' tab |
| `rain/spec.json`, `rain/measured.json` | Yes | As for the nine |

`spec_helpers.py` holds the hours normaliser and stop builders that both assemblers use. It was
moved out of `assemble_spec.py` verbatim, and `spec.json` was checked byte-identical afterwards.

## Changing the trip

Edit `assemble_spec.py`, not `spec.json` (which it overwrites). Everything that describes the
journey is chosen there:

- **A stop's hours** — edit its `facilities` entries. Each takes `open`/`close` as `HH:MM`,
  `days` (`daily`, `Mon-Thu`, `Mon,Fri-Sun`), optionally `last_entry`, or `always: true` for
  something with no fixed hours. Hours are local to the stop; add `utc_offset` if it sits in a
  different zone from the origin.
- **A departure time** — each option carries its own `depart_h`, because corridors want
  different start times: one built on a 24-hour forecourt rewards 04:45, one built on
  attractions that open at 09:00 punishes it.
- **A new option** — add a key naming what distinguishes it, never its rank. The tool refuses
  `recommended`, `best` and friends. Keep to three per corridor.
- **A stop's role** — `pit` (short run-around), `excursion` (the one big active stop) or
  `lunch` (a list of places as facilities). The page's prose is computed from roles.
- **The chosen day** — `PLAN` in `assemble_spec.py`: the option it is, the option it came
  from, the stop dropped and why, a one-line `lede`, and one note per stop. The tab states the
  plan rather than the case for it, so `why` is recorded but not printed, and no stop that is
  not on the day is named. Keep clock times and durations out of that prose: they are measured
  and rendered, and a re-measure must move them without anyone editing a sentence. Dropping a
  different stop means a new measurement, not an edit to the figures.

Editing dwell times or hours costs **no routing requests** — the cache is keyed on coordinates
and costing, so only a changed route re-measures.

## Verifying a change

```bash
python ../../selftest.py                 # 42 invariants, no network
python ../../doccheck.py .               # prose vs code, using this example's figures
```

## Caveats carried by this example

Most opening times are **published routines not checked against the date**. Four stops are
checked against the operator for 25 November and labelled `confirmed`: Adrenaline Monkey and
Treetop Quest Dunwoody (booking systems), Stone Mountain Park (its daily calendar) and Crowders
Mountain State Park (holiday list). Drive times are **free-flow**: the engine has no traffic model,
and the coastal options put 262 miles of southbound I-95 through the Carolinas on one of the
heaviest travel days of the year. There is no traffic layer and deliberately so.

All nine options on offer arrive at or after the 17:35 sunset: a two-hour stop plus lunch and two
short stops on a 9-10 hour drive does that, and the page says so per option rather than hiding it.
The chosen day is the exception, and only because it drops the two-hour stop.

The traveller asked for "Flying Rabbit Adventures (Dunwoody)": Flying Rabbit is in Greenville, SC
and closed Mon-Thu, so the Dunwoody aerial park, Treetop Quest, is the one used.

Where research passes disagreed, the operator's page was re-read and wins: Amerson River Park's
November hours (07:00-18:00), South of the Border's 24 h pumps and 07:00 Pantry, and the
Okefenokee tower (closed). Beyond those, spot checks of two or three citations per pass matched their sources.
