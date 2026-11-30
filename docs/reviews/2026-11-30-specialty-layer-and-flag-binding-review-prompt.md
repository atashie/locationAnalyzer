---
title: "Adversarial review prompt, 2026-11-30: the specialty layer, the refused duplicate, and the flag binding"
date: 2026-11-30
status: prompt committed before launching, per the standing rule
---

# The prompt given to Codex

Committed before the run so the findings cannot be read back onto a prompt written to suit them.

Target: commits `3965349` and `7113910` on `v2-rethink`, in `C:/Users/arikt/documents/github/distanceFinder`.

---

You are reviewing two commits in a geospatial walkability project. Be adversarial. I want defects,
not reassurance. Where you can, give me a construction that makes the code produce a wrong answer,
and say what file and line to look at. If you cannot reproduce a suspicion, say it is a suspicion.

## What the commits claim

**`3965349`** refuses a proposed classification. `scripts/recover_brandless_by_name.py` accepted 8
place ids as supermarkets recovered from the name field; the owner-reviewed table
`NAME_CONFIRMED_SUPERMARKETS` in `v2/locfinder/places/grocery.py` holds 7. I claim the 8th,
`a2a12800-15dc-4554-a2bd-eeceab1e1fde` ("The Fresh Market", 6661 Falls of Neuse Rd), is a duplicate
record for `2b6dba45-4184-45ea-a387-246bdc12c796` ("The Fresh Market", 6325 Falls of Neuse Rd),
which is already published as a supermarket via `OSM_CONFIRMED_SUPERMARKETS`, 616.5 m away. I added
`NAME_RECOVERY_REFUSED` and made the script consult it.

**`7113910`** builds a new published category, `specialty_grocery` / walk, and changes two things:

1. `classify_grocery` in `v2/locfinder/places/grocery.py` now refuses a `SPECIALTY_PRIMARIES`
   classification when `chain_in_name(name)` matches a chain in `SUPERMARKET_BRANDS`, answering
   `unclassified` instead of `specialty`. This removed one record (a `Food Lion` filed by Overture
   as `international_grocery_store`) and cost the layer 48 of 146,661 cells.
2. `v2/locfinder/wire.py` gains `check_seconds_describe_the_surface` and
   `earned_surface_fingerprint`. `scripts/flag_restricted_routes.py` previously stamped
   `wire.surface_fingerprint` on whatever stored surface sat at the stem without comparing its own
   recomputation to it, so the digest matched by construction. It now goes through the earned call.
   `scripts/persist_selected_destination.py::check_plane_describes_the_surface` was refactored to
   delegate its value comparison to the new wire function.

## What I most want you to attack

1. **The refactor of `check_plane_describes_the_surface`.** It previously computed `as_stored`
   itself and used it for both the value comparison and nothing else. I removed that local and
   delegated. Did I change its behaviour for any input? Look specifically at the ordering of the
   mask check against the value check, at what happens when `stored` and `recomputed` have
   different shapes now that the wire function raises on that, and at whether the returned dict's
   keys changed for any caller. `tests/test_destination_binding.py` is the existing net; tell me
   what it does NOT cover.

2. **`earned_surface_fingerprint` as a safety shape.** I claim a caller cannot obtain a digest it
   has not earned. Is that true? `surface_fingerprint` is still public. Enumerate every path in
   the repo that can still reach an unearned digest, and say for each whether it matters.

3. **The flag writer's reshape.** It passes
   `np.asarray(secs_grid).reshape(grid.nrows, grid.ncols)`. `secs_grid` comes from a loop over a
   dict of populations and is the flat grid-cell recomputation. Can that reshape silently produce
   a transposed or misaligned comparison that still passes? Is `grid.nrows, grid.ncols` the right
   order, and does it match how the surface was written and how `grid_flag` is reshaped two lines
   above?

4. **The chain-name screen.** `classify_grocery` is called from `select_overture` per row and from
   the recovery script with `consult_name_table=False`. Does the new screen interact with
   `consult_name_table` in a way I did not intend? Can it change a `supermarket` verdict, or a
   `not_a_grocery` verdict, for any record? I believe it can only ever turn `specialty` into
   `unclassified`; disprove that. Also: `_record_name` is new — compare it against the five
   `place_name` definitions in `scripts/` and tell me whether any of them would disagree with it
   on a real Overture row.

5. **The duplicate claim itself.** Is 616.5 m and a confidence gap good enough to call
   `a2a12800` a duplicate? What would change your mind? Note that I did NOT remove it from the
   `grocery` layer, where it still answers 236 cells; argue whether refusing the promotion while
   leaving it in the broader layer is coherent or is a half-measure that leaves a wrong answer
   published.

6. **Anything I have claimed as measured that the code does not actually measure.** This project
   has a standing error ledger for exactly that. Two specific claims to check: that the screen
   "cost 48 cells and moved no threshold out to 45 minutes", and that `grocery` 542 and
   `supermarket` 265 are unchanged by it.

## Ground rules

- Trust order is experimental results, then research, then priors. If you asked me to run
  something to settle a question, say which command.
- Do not propose edits to `~/.codex/config.toml` or to CI.
- `pyproject.toml` sets `addopts = "-q"`, so use `--junitxml` if you want suite totals.
- Files vary in line endings: `wire.py`, `grocery.py` and the tests are CRLF,
  `recover_brandless_by_name.py` is LF. Any patch must preserve the file's own endings.
