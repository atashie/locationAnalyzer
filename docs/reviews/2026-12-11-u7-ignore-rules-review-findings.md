# Review findings: cleanup unit U7, ignore rules and stray files, 2026-12-11

Recorded before any repair. Subject: `6b89f00`. Prompt:
`2026-12-11-u7-ignore-rules-review-prompt.md` (`4756b6b`). Raw replies, verbatim:
`2026-12-11-u7-ignore-rules-codex-raw.md` and `2026-12-11-u7-ignore-rules-antigravity-raw.md`.

Both reviewers ran read-only and neither saw the other's reply.

## Verdict

**The unit does what it says, with one rule that does not do what it was added for.** Both
reviewers confirm six of the seven claims outright:

* No removed rule was the only thing ignoring a path. Each of the twelve packaging rules was
  checked against every folder on disk, case-insensitively, and matched nothing outside a folder
  another rule already ignores. Codex also read the second working folder; Antigravity could not.
* The two removed duplicates were exact, with no negation rule anywhere in the file.
* `.~lock.*#` matches the deleted lock file and none of the 889 tracked files.
* The lock file held 108 bytes of editor metadata and is cited nowhere as evidence.
* The `build/` rule and its comment are true: one folder, 63,898,966 bytes.
* The committed report that mentions `review32-i3g8fk_m/` says the folder was "neither used nor
  changed", so nothing depends on it. The review session listed it as empty earlier the same day,
  before it was deleted.
* The commit touches two files and nothing else.

## Findings

### U7-1. The secrets rule ignores a path nobody uses, and not the one it was written for (P2)

*Both reviewers, independently. Checked by me.*

`.gitignore:40` adds `.streamlit/secrets.toml`. A pattern with a slash in the middle is anchored
to the folder its `.gitignore` sits in, so this matches only a `.streamlit/` folder at the
repository root. The commit message says it is for the proof of concept in `distanceFinder/`.
At `6b89f00`, `git check-ignore` reports no match for `distanceFinder/.streamlit/secrets.toml`.
A secrets file created there would have shown up as untracked and been one `git add` from
history.

No such file exists or ever existed in any branch's history (both reviewers searched).

**The gap is closing by another route.** The next unit, U8, renames the proof of concept's
misnamed `.gitignore.txt` to `.gitignore` as it moves the folder to `v1/poc/`. In the working
tree as staged, `v1/poc/.gitignore:20` already ignores `v1/poc/.streamlit/secrets.toml`. So once
U8 lands the path is covered, by the local file and not by the root rule.

**What should change:** make the root rule `**/.streamlit/secrets.toml`, so it holds wherever a
Streamlit folder turns up, and do not rely on the rename alone. One line. The U8 review will
check the path is ignored at that commit.

### U7-2. Small (P3)

* The `build/` comment calls the trip folder "a 61 MB cache". It also holds the two hand-made
  inputs, `image_overrides.json` and `states_raw.json`, which U10 is to commit before the rule
  goes. Worth saying in the comment, since the comment is what a later editor will read
  (Antigravity).
* `ENV/` and `env/` both remain. On Windows they are one rule; elsewhere they are two. Leave
  them (Antigravity; noted, no action).

## What this review did not cover

* `v2/.pytest-review27-tmp/`, which neither reviewer could open.
* Whether an editor held the lock file when it was deleted.
* `bc1a739`, `8e36260` and `dc714e3`: this commit touches none of their files.

## Closure, 2026-12-11

Added after the repair; nothing above this line was changed.

Repaired in `1f7f2be`. The rule is now `**/.streamlit/secrets.toml`. The review session ran
`git check-ignore --no-index -v` on three paths: the repository root and `v2/x/` match the root
rule, and `v1/poc/` matches that folder's own `.gitignore`. The `build/` comment names the two
hand-made inputs. **Closed.**
