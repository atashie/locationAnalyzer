# Review prompt: cleanup unit U7, ignore rules and stray files, 2026-12-11

Committed before the run. Sent unchanged to Codex and Antigravity. A small unit and a short
review.

## What you are reviewing

One commit on `v2-rethink`, `6b89f00`. It edits the root `.gitignore`, untracks and deletes one
LibreOffice lock file, and (outside git) deleted an empty folder `review32-i3g8fk_m/`. Plan items
G-1, G-3 and G-7 of `docs/plans/2026-12-11-repo-cleanup-audit.md`.

**The working tree has moved on.** Another session is part-way through the next unit and has
staged renames of the V1 files into `v1/`. Judge `6b89f00` from git objects
(`git show 6b89f00`, `git ls-tree -r 6b89f00`), and use the disk only to see which ignored and
untracked paths exist.

## Rules

Read-only. Change no file, stage nothing, make no commit, fetch nothing. Reply on stdout. You may
run read-only git commands, including `git check-ignore -v`, `git status --short --ignored` and
`git ls-files`. For every statement say whether you **executed** a check or only **read**.

## The claims to test

1. **No path's ignore status changed.** Fourteen rules were removed: `develop-eggs/`,
   `downloads/`, `eggs/`, `.eggs/`, `lib/`, `lib64/`, `parts/`, `sdist/`, `var/`, `wheels/`,
   `.installed.cfg`, `*.egg`, and a duplicate each of `dist/` and `__pycache__/`. For each
   removed rule: does any path on disk, in this folder or in the second working folder
   `../distancefinder-skills` if you can read it, match it and match no surviving rule? Remember
   that git on Windows matches case-insensitively, so `lib/` also matched `Lib/`, and that nested
   `.gitignore` files (`v2/.gitignore`, others) are separate. A directory inside an already
   ignored directory, such as a virtual environment, does not count.
2. **The two removed duplicates were exact duplicates**, with no negation rule between the two
   copies that would make order matter.
3. **`.streamlit/secrets.toml`** is new. The message says the proof of concept tried to ignore it
   through `distanceFinder/.gitignore.txt`. Is that so? Is any such secrets file tracked, now or
   in history (`git log --all --diff-filter=A --name-only -- '*secrets.toml'`)?
4. **`.~lock.*#`** is new. Does it match the lock file that was tracked, and would it match
   anything that should stay tracked?
5. **The lock file** `docs/experiments/audit/.~lock.triangle-grocery-walk-chapelhill-with-destinations.csv#`
   was "committed by mistake". Is it cited anywhere in the repository as evidence? What did it
   contain (`git show 6b89f00~1:<path>`): anything a record depends on?
6. **`build/` is kept**, with a comment. Is the comment true?
7. **`review32-i3g8fk_m/`** was deleted as empty. A committed report cites it
   (`docs/research/42-codex-review-pass41-counterexamples/REPORT.md:48`). Does that report depend
   on the folder existing?

## Also say

* Whether the commit touched anything else.
* Whether any rule that the plan said to change was left out, or any rule changed that the plan
  did not name. The plan's G-1 text is in the "U7" section.

## Reply format

A table of claims 1 to 7 (CONFIRMED, WRONG with the truth, or NOT CHECKED; one line of evidence;
executed or read), then findings most severe first with evidence, then what you did not check.
Keep it short.
