"""Recover the brandless chain stores from the NAME field, corroborated by a footprint.

**Owner decision 2026-11-18, third pass**, *"1-4) yes, proceed"*. The lead came out of
`shortlist_brandless_grocery.py`: **34 of the 272** unclassified brandless grocery records are
named after a chain that `SUPERMARKET_BRANDS` already holds, with an **empty `brand` field**. So
roughly an eighth of the "brandless" blocker is not a classification problem at all -- it is a
*brand-field* gap, and the answer is already in the tables.

**`chain_in_name` is a lookup, not a heuristic**, and `locfinder/places/grocery.py` now draws
that line explicitly. The service-point word list and the footprint screen are heuristics; the
third adversarial review corrected this docstring for claiming the discipline for all three. Only `SUPERMARKET_BRANDS` is consulted, so `Kroger Store` and `Wegmans` -- both real,
both trading in this metro, neither in the table -- match nothing until somebody edits the table.
Adding a chain stays a decision.

## Two screens, and each one exists because the data broke the rule without it

1. **The service-point screen.** Nine of the 34 are `Walmart Grocery Pickup and Delivery`, and
   several sit on the Supercenter's own ~20,000 m² footprint. **Every geometric signal says
   supermarket; only the name says collection bay.** `Weaver Street Market Administration` is the
   same shape -- an office, on the shop's own site, and the destination audit has already caught
   it being chosen as a household's destination. A household sent to a pickup bay has been sent to
   the wrong place.
2. **The footprint corroboration.** Five of the 34 -- `Food Lion` at 536 m², `ALDI` at 489,
   `Walmart` at 446, `Lowes Foods` at 256, `Lidl` at 224 -- have **no building over the floor
   anywhere within 120 m**. Whatever those records are (defunct stores, lockers, phantom rows), no
   supermarket stands there, and the name alone would have promoted all five into a published
   layer. So a name match is accepted only where a building big enough to be a supermarket is
   actually present.

The two screens catch different things and neither subsumes the other, which is why both are
applied and why the sheet reports which one fired.

## What it writes

A generated block for `NAME_CONFIRMED_SUPERMARKETS` in `locfinder/places/grocery.py`: a
**regenerable derivation**, kept apart from the hand-curated tables so a data refresh cannot
overwrite somebody's judgement.

**That separation did not hold, and the table it protects is the one it failed on.** A DOUBT
paragraph was added to the ALDI entry by hand on 2026-11-18 -- that 4241 Louisburg Rd may be a
store which relocated in 2019 -- and `--emit` printed the raw derivation, so the block carried the
one-line evidence sentence and nothing else. Run `--emit`, paste the block, as instructed, and a
judgement is gone. Separate tables cannot protect a judgement written inside a generated one.
So `table_block` MERGES: the module's own text wins for any id it already holds, a derivation that
disagrees is printed with both readings and applied to neither, and an id the derivation has
stopped proposing is kept and named. The emitted block for an unchanged derivation is byte for
byte the block already in the module, which a test asserts against the committed file.

**"Regenerable" was false when it was first written** and is true now. This script picks its
candidates by asking which records are still `unclassified`, so once its answers were in the table
it stopped seeing them -- 20 candidates where there should be 33 -- and `--emit` printed a table
WITHOUT them. Anyone following this paragraph as a workflow would have deleted the recovery. It now
asks `classify_grocery(rec, consult_name_table=False)`, so the records already in the table come
back as candidates instead of disappearing. **The sentence that used to end this paragraph -- "a
re-run emits exactly the ids already in the table" -- is false and was left standing through an
edit of the paragraph around it** (review 2026-12-07, F20b). It was true when it was written and
stopped being true the moment ask 23 made a new record reachable: today the emitted union is eight
ids and the table holds seven. A derivation that can propose something new is the point of the
script, so the claim was wrong to make in the first place.

Plus `docs/experiments/audit/grocery-name-recovery.csv` with every candidate and what happened to
it, blank `verdict` column.

**The candidate population moves with the tables, so the count is dated whenever it is written.**
34 of the 272 on 2026-11-18; **29, of which 8 accepted, on 2026-12-07**. Ask 23 put `Save-A-Lot`
into `SUPERMARKET_BRANDS` on 2026-11-30, which made two records reachable by name that were not
candidates before: one is corroborated by the 5,621 m2 building its point sits inside and is the
eighth acceptance, and one is refuted by the footprint screen on a neighbour's 1,796 m2 building.
The difference between 34 and 29 has NOT been attributed row by row.

**Licence.** This uses ODbL building footprints to corroborate a classification that feeds a
**published** layer. That use was authorised by the owner on 2026-11-18 and the Buildings row in
`docs/experiments/source-registry.md` was widened to say so: the published artifact is an
ODbL-derived database and is therefore share-alike. Footprints themselves are still never
republished, and the CC BY 4.0 rows still need their own attribution.

Run from `v2/`:
    python scripts/recover_brandless_by_name.py            # report + sheet
    python scripts/recover_brandless_by_name.py --emit     # also print the table block
"""
from __future__ import annotations

import argparse
import ast
import collections
import csv
import json
import sys
from pathlib import Path

import geopandas as gpd

V2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V2 / "spikes"))
sys.path.insert(0, str(V2))

from _common import ACCEPTED_PLACES, GRID  # noqa: E402
from locfinder.places.categories import select_target  # noqa: E402
from locfinder.places.footprint import (  # noqa: E402
    CORROBORATED,
    FLOOR_M2,
    NEAR_LOOK_M,
    NEIGHBOUR,
    SURVEY_LOOK_M,
    UNSURVEYED,
    corroboration,
    licenses_supermarket,
    why_not_corroborated,
)
from locfinder.places.grocery import (  # noqa: E402
    NAME_CONFIRMED_SUPERMARKETS,
    NAME_RECOVERY_REFUSED,
    chain_in_name,
    classify_grocery,
    names_a_service_point,
)

BUILDINGS = V2 / "data" / "triangle" / "overture_buildings_accepted.parquet"
AUDIT = V2.parent / "docs" / "experiments" / "audit"

# FLOOR_M2 and NEAR_LOOK_M used to be defined here AND in `shortlist_brandless_grocery.py`,
# with the same comment in both. Both copies implemented the rule the third adversarial review
# broke -- `max(area)` over a 120 m buffer, which let a neighbour's building corroborate a shop --
# so the rule and its two numbers now live in `locfinder.places.footprint` and both scripts import
# them. A stale claim is a class, not a line, and so is a defect.
#
# The old comment here also said 120 m "separated the five chain-named records with nothing near
# them from the two real Walmarts with displaced points". That second half is withdrawn: the
# building those two Wal Mart records stood near is EUROPA CENTER, 67 m and 81 m away.


def place_name(rec) -> str:
    try:
        return str(dict(rec.get("names")).get("primary") or "")
    except Exception:
        return ""


def table_block(accepted: dict[str, str], existing: dict[str, str]) -> tuple[list[str], dict]:
    """The block to paste, MERGED with the table it is pasted into, and what merging found.

    **The defect this replaces.** `--emit` printed the raw derivation, so the **DOUBT** paragraph
    added by hand to the ALDI entry on 2026-11-18 -- that 4241 Louisburg Rd may be a store which
    relocated in 2019 -- was not in the block, and the workflow this module documents deleted a
    judgement. Nobody had to make a mistake for that to happen: run `--emit`, paste the block, as
    instructed.

    So the derivation no longer decides what the table says about a record already in it:

    * An id in the module is emitted with **the module's own text**, whatever the derivation now
      says about it.
    * An id only the derivation has is emitted from the derivation. That is what this script is
      for.
    * A derivation that **disagrees** with the module is reported with both readings and applied
      to neither. A changed sentence is evidence about a record, not an instruction to overwrite
      what a person wrote about it.
    * An id the derivation **no longer proposes** stays in the block and is named. Removing a
      chain is a decision, the same way `SUPERMARKET_BRANDS` says adding one is; a record that
      stops qualifying is a finding to look at, not a row to drop while somebody pastes.

    Keys and values both go through `json.dumps`, not interpolated into quotes: a sentence
    carrying a double quote or a backslash makes the interpolated form print broken Python, which
    would be discovered at a paste, months later, in the evidence somebody had just written. And
    an interpolated KEY is how a block can preserve a judgement and lose it in the same breath --
    review 2026-12-07, F11, where `\x61` and `a` emitted as two entries that Python parses as one.

    `ensure_ascii=False` is a PRESENTATION choice and the first version of this docstring claimed
    it was a correctness one. It said the default escaping would stop the table matching the
    record it describes; measured, `ast.literal_eval(json.dumps(v, ensure_ascii=True)) == v`, so
    `"’"` parses to the same apostrophe as the character itself. What it really buys is that
    the emitted bytes match the committed file, which is what the line-for-line test compares.

    `check_the_block_says_what_it_means` then reads the block back and refuses unless it is the
    mapping it meant to be, because a serialisation defect is invisible in the merge logic.
    """
    merged: dict[str, str] = {}
    report: dict = {
        "carried_over": 0,
        "new": [],
        "the_derivation_disagrees_with_the_module": {},
        "no_longer_proposed": [],
    }
    for pid in sorted(set(accepted) | set(existing)):
        if pid in existing:
            merged[pid] = existing[pid]
            report["carried_over"] += 1
            if pid not in accepted:
                report["no_longer_proposed"].append(pid)
            elif accepted[pid] != existing[pid]:
                report["the_derivation_disagrees_with_the_module"][pid] = {
                    "the_module_says": existing[pid],
                    "the_derivation_now_says": accepted[pid],
                }
        else:
            merged[pid] = accepted[pid]
            report["new"].append(pid)

    lines = ["NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {"]
    for pid, why in sorted(merged.items(), key=lambda kv: kv[1]):
        # The KEY goes through the same serialiser as the value. Interpolated into quotes, a key
        # of `\x61` emitted beside a key of `a` as two entries Python parses as ONE, and the
        # second value won -- so the merge preserved a judgement and the serialisation lost it.
        # Review 2026-12-07, F11.
        lines.append(f"    {json.dumps(pid, ensure_ascii=False)}:")
        lines.append(f"        {json.dumps(why, ensure_ascii=False)},")
    lines.append("}")
    check_the_block_says_what_it_means(lines, merged)
    return lines, report


def check_the_block_says_what_it_means(lines: list[str], merged: dict[str, str]) -> None:
    """Read the emitted block back as Python and refuse unless it is the mapping it meant to be.

    **The check travels with the thing it checks**, which is the shape the destination gate took
    the same morning. Two review findings were serialisation defects a reader of the merge logic
    could not see -- an escaped key that collides with a plain one, and a lone surrogate that no
    UTF-8 file can hold -- and a self-check closes that class rather than patching each case as it
    is found. A paste is the one step nobody can undo by re-running something.
    """
    block = "\n".join(lines)
    try:
        block.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise SystemExit(
            f"this block cannot be written as UTF-8, so it could not become Python source at "
            f"all: {exc}. One of the sentences carries a character no file can hold -- a lone "
            "surrogate, usually from text that was decoded badly upstream. Fix the sentence")
    try:
        written = ast.literal_eval(block[block.index("{"):])
    except (SyntaxError, ValueError) as exc:
        raise SystemExit(
            f"this block is not valid Python, so pasting it would break the module: {exc}")
    if written != merged:
        lost = sorted(set(merged) - set(written))
        changed = sorted(k for k in set(merged) & set(written) if merged[k] != written[k])
        raise SystemExit(
            f"the emitted block does not say what it means: {len(lost)} id(s) disappear when it "
            f"is parsed and {len(changed)} change value. Missing: {lost[:3]}. Changed: "
            f"{changed[:3]}. Two ids that differ only by an escape sequence parse as one key, and "
            "the second one wins -- which is how a block can preserve a judgement and lose it in "
            "the same breath")


def gate(name: str, reached: int, found: int) -> None:
    """Every gate reports how often it was REACHED, not only what it caught; ledger 47."""
    if reached == 0:
        print(f"  [gate] {name}: NEVER REACHED (0 opportunities)")
        return
    print(f"  [gate] {name}: reached {reached}, fired {found} ({found / reached * 100:.1f}%)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--emit", action="store_true", help="print the table block for grocery.py")
    args = ap.parse_args()

    print("loading places and buildings ...")
    places = gpd.read_parquet(ACCEPTED_PLACES).to_crs(GRID.crs)
    bld = gpd.read_parquet(BUILDINGS).to_crs(GRID.crs)
    bld = bld[bld.geometry.notna() & bld.geometry.is_valid].reset_index(drop=True)
    bld["footprint_m2"] = bld.geometry.area
    bidx = bld.sindex

    grocery = select_target(places, "grocery")
    rows, accepted = [], {}
    reached = {"named": 0, "service": 0, "footprint": 0}
    fired = {"refused": 0, "service": 0, "footprint": 0, "neighbour": 0}

    for _, rec in grocery.iterrows():
        # `consult_name_table=False`: ask whether this record would be unclassified WITHOUT this
        # script's own previous answers. Otherwise every record already in the table is skipped
        # and `--emit` prints a table missing them -- 20 candidates instead of 33, measured.
        if classify_grocery(rec, consult_name_table=False) != "unclassified":
            continue
        name = place_name(rec)
        brand = chain_in_name(name)
        if brand is None:
            continue
        reached["named"] += 1
        pid = str(rec.get("id"))

        near = list(bidx.query(rec.geometry.buffer(NEAR_LOOK_M), predicate="intersects"))
        # See `SURVEY_LOOK_M`. This sheet recorded "No supermarket stands here, whatever this
        # record calls itself" for two Publix stores and a Walmart Supercenter whose nearest
        # building of ANY size is 203 m, 2.8 km and 10.6 km away. That was the instrument
        # asserting absence from missing data, and this is the question that separates the two.
        surveyed = bool(list(bidx.query(rec.geometry.buffer(SURVEY_LOOK_M),
                                        predicate="intersects")))
        geom = corroboration(rec.geometry, [bld.geometry.iloc[h] for h in near],
                             surveyed=surveyed)

        # The owner's refusals come FIRST, for the same reason `classify_grocery` consults
        # `NOT_A_WEEKLY_SHOP_SITES` before any table: a record ruled out on its identity cannot
        # be argued back in by a name or a footprint. Both screens below PASS this record.
        if pid in NAME_RECOVERY_REFUSED:
            fired["refused"] += 1
            outcome, why = "", (
                f"named for {brand}, and both screens below pass it, but this proposal was "
                f"EXAMINED AND REFUSED -- see NAME_RECOVERY_REFUSED: "
                f"{NAME_RECOVERY_REFUSED[pid]}"
            )
        elif names_a_service_point(name):
            reached["service"] += 1
            fired["service"] += 1
            outcome, why = "", (
                f"named for {brand}, but the name says this is a service point -- a collection "
                "bay, office or counter, not a shop. No geometry can tell these apart: several "
                "sit on the chain's own full-size footprint"
            )
        else:
            reached["service"] += 1
            reached["footprint"] += 1
            if not licenses_supermarket(geom):
                fired["footprint"] += 1
                if geom.verdict == NEIGHBOUR:
                    fired["neighbour"] += 1
                outcome = ""
                why = f"named for {brand}, but {why_not_corroborated(geom)}"
            else:
                outcome = "supermarket"
                why = (
                    f"name carries '{brand}', which is already in SUPERMARKET_BRANDS, while the "
                    f"Overture `brand` field is EMPTY. Corroborated by the "
                    f"{geom.host_m2:,.0f} m2 building the point SITS INSIDE."
                )
                accepted[pid] = f"{name} -- {why}"

        rows.append({
            "id": pid, "name": name, "chain_in_name": brand,
            "service_point": "yes" if names_a_service_point(name) else "",
            # Both areas, because the gap between them IS the finding: a record whose host is 0
            # and whose neighbour is 3,943 m2 was being accepted on the 3,943.
            "host_m2": f"{geom.host_m2:,.0f}" if geom.host_m2 else "",
            "biggest_within_120m": f"{geom.near_m2:,.0f}" if geom.near_m2 else "",
            "geometry": geom.verdict,
            "proposal": outcome, "evidence": why, "verdict": "", "notes": "",
        })

    rows.sort(key=lambda r: (r["proposal"] == "", r["name"]))
    out = (AUDIT / "grocery-name-recovery.csv").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"\n{reached['named']} unclassified brandless records carry a chain name")
    gate("the owner's refusal table", reached["named"], fired["refused"])
    gate("the service-point screen", reached["service"], fired["service"])
    gate("the footprint corroboration", reached["footprint"], fired["footprint"])
    gate("  of which: a NEIGHBOUR'S building", reached["footprint"], fired["neighbour"])
    print(f"\n  {len(accepted):>4} ACCEPTED as supermarkets")
    print(f"  {reached['named'] - len(accepted):>4} left unclassified, each with the reason")
    by_brand = collections.Counter(r["chain_in_name"] for r in rows if r["proposal"])
    print(f"  by chain: {dict(by_brand)}")
    print(f"\nwrote {out}")

    if args.emit:
        lines, merge = table_block(accepted, NAME_CONFIRMED_SUPERMARKETS)
        print("\n# ---- paste into locfinder/places/grocery.py ----")
        print("\n".join(lines))
        # Review 2026-12-07, F14. This line used to end "Nothing a person wrote is in the block
        # from this run", which says the OPPOSITE of what the repair does: the block carries the
        # hand-written ALDI doubt precisely because it was preserved. It also implied the four
        # categories partition, and they do not -- `carried_over` counts every id the module
        # holds, including the ones listed below as disagreeing or as no longer proposed.
        print(f"\n{merge['carried_over']} entr{'y' if merge['carried_over'] == 1 else 'ies'} kept "
              f"with the module's own wording, {len(merge['new'])} new from this derivation. "
              "Nothing a person wrote has been replaced. The counts below overlap: an entry kept "
              "can also be one the derivation now disagrees with, or one it no longer proposes.")
        for pid in merge["new"]:
            print(f"  NEW                {pid}")
        for pid, both in merge["the_derivation_disagrees_with_the_module"].items():
            print(f"  DISAGREES          {pid}: the module's text is KEPT and the derivation is "
                  "not applied. This is yours to decide.")
            print(f"    the module says  : {both['the_module_says']}")
            print(f"    it now derives   : {both['the_derivation_now_says']}")
        for pid in merge["no_longer_proposed"]:
            print(f"  NO LONGER PROPOSED {pid}: kept in the block, because removing a chain is a "
                  "decision and not a side effect of a re-run.")


if __name__ == "__main__":
    main()
