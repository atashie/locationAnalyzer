# Skills

Personal Claude Code skills, version-controlled here. The current copy is on branches `skills`
and `v2-rethink` (merged 2026-12-11); `master` holds an older copy until `v2-rethink` is merged
into it.

**On the owner's machine the loaded copy is the `skills` branch**, checked out in
`../distancefinder-skills` (see "Working on this repo"). Since the merge, `v2-rethink` has been
ahead of it in documentation only. To bring the loaded copy level:
`git -C ../distancefinder-skills merge --ff-only v2-rethink`.

| Skill | What it is for |
|---|---|
| `planning-route-stops` | Choosing where to stop along a journey. Holds provenance, recomputation and verification status in place; does not teach travel knowledge. Ships two measuring tools, a self-test, a doc checker and a complete worked trip. |

## Which repository this is

```bash
git clone https://github.com/atashie/locationAnalyzer.git
```

Path `skills/` (see above for which branch). **The repo is `locationAnalyzer`.** Nothing else on the
account is, however much it looks like it:

| Looks like the right place | What it actually is |
|---|---|
| `atashie/distanceFinder` | A separate repo holding a small Streamlit location PoC. No skills, no trips. |
| `v1/poc/` inside *this* repo (`distanceFinder/` at the root until 2026-12-11) | The same PoC, kept for history. Six files, also not the skill. |
| `atashie/cc-skills` | A genuine Claude Code plugin repo — but it carries `html-review-comments` and nothing else. |

A local checkout of this repo is usually named `distancefinder`, and the app calls itself
Distance Finder, so the collision is easy to walk into. It has been walked into: a session on a
second machine pulled `distanceFinder`, found a Streamlit app, reported the route work missing
and declined to touch the published page. It was on `master` here the whole time.

If you have only a published page and need its source, the page says so in its own footer —
every page this skill generates names the repo and path that built it.

## Setting up on a new machine

Claude Code only sees a skill at `~/.claude/skills/<name>`. Link that path into this checkout,
so the files Claude loads and the files git tracks are the same bytes — then editing either
path edits both, and `git status` tells the truth about what Claude is actually running.

**Windows** (no admin needed; `mklink /J` makes a directory junction):

```
cmd /c mklink /J "%USERPROFILE%\.claude\skills\planning-route-stops" ^
  "<repo>\skills\planning-route-stops"
```

**macOS / Linux:**

```bash
ln -s "<repo>/skills/planning-route-stops" ~/.claude/skills/planning-route-stops
```

Replace `<repo>` with wherever you cloned. Then confirm the link resolved and the skill is
intact. Both checks are self-contained and need no network:

```bash
python ~/.claude/skills/planning-route-stops/selftest.py     # expect 42/42 pass
python ~/.claude/skills/planning-route-stops/doccheck.py \
       ~/.claude/skills/planning-route-stops/examples/chapel-hill-thomasville
                                                             # expect "prose and code agree"
```

`selftest.py` checks the measuring tools' invariants — every case in it is a defect that once
reached a published page. `doccheck.py` checks the skill's prose against its own code and
against the worked example's real figures, so the documentation cannot drift silently.

## Worked example

`planning-route-stops/examples/chapel-hill-thomasville/` is a complete trip — nine itineraries
across three corridors, the day the traveller chose from them, 230 researched candidates, a
baked basemap — and it **rebuilds offline from what is committed**:

```bash
cd skills/planning-route-stops/examples/chapel-hill-thomasville
python build_page.py            # -> route-options.html
```

Its own README covers re-measuring against live routing, editing the trip, and **updating the
already-published artifact rather than creating a second one**. Read it before building a new
trip: the spec format is much easier to copy than to infer.

## Working on this repo

A git worktree keeps the junction stable while the main checkout's branch changes underneath.
On the owner's machine it is on branch `skills`, because `master` does not yet hold the current
skill; once `v2-rethink` is merged into `master`, the worktree can track `master` again:

```bash
git worktree add ../distancefinder-skills skills    # today
git worktree add ../distancefinder-skills master    # after v2-rethink is merged into master
```

That is how this was developed — the junction points into the worktree, so switching the main
tree to a feature branch never makes the skill vanish from under Claude.

After changing a tool run `selftest.py`; after changing prose run `doccheck.py`. Add a case to
the self-test whenever you fix something: a fix without a failing test beside it is a fix that
comes back.
