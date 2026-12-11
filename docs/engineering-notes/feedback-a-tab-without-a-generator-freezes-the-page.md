---
name: feedback-a-tab-without-a-generator-freezes-the-page
description: One tab of a published page was built outside git, so the next change had to be merged into a snapshot of the page rather than rebuilt; plus two research-pipeline traps the rain-day work hit - shadowed candidate keys and school-week trampoline hours
metadata:
  type: feedback
---

Learned 2026-11-22, adding a "Rain day" tab to the Chapel Hill → Thomasville page
(artifact `QDyg86k62rk8SUMWvhX6Br`, the long form `bc120a95-023a-4184-81da-b12cebebe9b9`).

## 1. A tab with no generator in git freezes the whole page

The live page had three tabs. Rebuilding with `build_page.py` gave two. The diff against the
live HTML was exactly the generator's output plus about 1,220 lines: "The grandparents' day"
(a Tesla following the family, charging plans and Supercharger tables) and its CSS and script.
It was published on 2026-11-18. No file in any branch, worktree or session directory produces
it; a search for "grandparents" across the repo and the machine found nothing.

**Consequence:** the page cannot be rebuilt, only edited. Re-running the generator and
publishing would have silently deleted a tab the family uses. The rain tab is therefore
*merged* into a committed snapshot of the page as published
(`examples/chapel-hill-thomasville/published-2026-11-18.html`) by `rain/build_rain_tab.py`.
That script asserts the three existing panels come out byte-identical, so a merge can add but
never quietly rewrite.

**How to apply:** before changing a published page, diff a fresh build against the live
version. Any lines the generator does not produce are a tab or section built elsewhere: keep
them by merging into a snapshot, and say in the commit and README that their source is missing.
The real fix is to recover or rewrite the missing generator. Until then every change to this
page goes through the merge.

## 2. First-file-wins candidate loading hid the re-checked research

`spec_helpers.CAND` loads every `research/*.json` in name order and keeps the **first** copy of
a key. The rain pass re-checked twenty first-pass candidates under the same keys
(`exhilarate_savannah`, `urban_air_macon`, `crg_atlanta`, …), and `rain_*` sorts after `lunch_*`
and `pit_*`. So the stale 2026-11-08 copies would have won. For Exhilarate that meant "no
operator site resolved, third-party hours only" instead of the operator's dated page for the
25th. Urban Air Macon was listed as "16:00 only" when its page now says 12:00–18:00 on
Thanksgiving Eve.

**How to apply:** when research is redone, read the new file by name (`rain/assemble_rain_spec.py`
does, through `rc(file, key)`) rather than through a merged key space. Re-run `assemble_spec.py`
afterwards and diff `spec.json`: it must stay byte-identical, which it did.

## 3. Trampoline parks keep school hours on weekdays, and holiday hours appear late

On 2026-11-08 every Urban Air on the route opened at 15:00–16:00 on Wednesdays, which ruled
them out at lunchtime. By 2026-11-22 several had posted Thanksgiving-break hours from
10:00–12:00, and the Sky Zones' booking widgets were selling 10:00 sessions instead of their
routine 11:00. A booking widget that sells a session on the date is the strongest evidence
available. "No holiday hours scheduled" a fortnight out is not a finding about the holiday.

## 4. Resolved 2026-11-23, by writing the generator rather than finding it

The family moved its plan to the coastal rain day, which moved every meeting time the
grandparents' tab was built around (lunch 11:35 -> 12:29, Jesup -> Waycross). A merge could not
carry that: the tab had to be recomputed. A last search of the machine's session transcripts for
"supercharge.info" found only later sessions, so `gp/build_gp.py` was written from the published
tab's own text: its stated car and battery rules, its page structure and CSS classes, and a
charging curve fitted to the nine charges it printed (residuals within 0.2 min).

Before pointing `build_page.py` at the new plan, its plan panel was diffed against the live "Our
day" tab: one sentence differed ("other tab" vs "last tab", a hand edit at publish time). The
generator was corrected and checked byte-identical before it rendered anything new. That diff is
the cheap test that a generator still describes what is published.
