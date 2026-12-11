"""Split the S3 resume note into a live note and a verbatim archive, and prove nothing was lost.

Cleanup unit U1 (docs/plans/2026-12-11-repo-cleanup-audit.md, D-11 and appendix A). Reads the note
as committed at SOURCE and writes:

* `docs/engineering-notes/project-phase1-s3-progress.md`: the lines that stay, in order, with one
  pointer line where each moved range used to be;
* `docs/engineering-notes/archive/project-phase1-s3-progress-history.md`: the moved ranges,
  verbatim and in order, each between a start marker and an end marker.

It then re-reads both files from disk and checks that every source line appears exactly once:
the kept lines, in order, in the live note; each moved range, exactly, between its markers. The
pointer lines, markers and archive header are the only additions. Run from the repository root:

    python docs/engineering-notes/archive/split_progress_note.py

It refuses to run unless the working copy of the note is the SOURCE version, so it can never split
a note that has since been edited by hand. After the split it can no longer run, by design; the
check it made is recorded in the commit that added it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SOURCE = "021fd89"
NOTE = "docs/engineering-notes/project-phase1-s3-progress.md"
ARCHIVE = "docs/engineering-notes/archive/project-phase1-s3-progress-history.md"
POINTER = "*(Moved to [the archive](archive/project-phase1-s3-progress-history.md): source lines "

# Appendix A of the audit plan: inclusive, 1-based line ranges of the SOURCE note.
MOVES: list[tuple[int, int, str]] = [
    (134, 155, "the 2026-11-30 code changes"),
    (386, 515, "current state, 2026-11-24 (superseded)"),
    (516, 733, "current state, 2026-11-19 (superseded)"),
    (734, 812, "an owner judgement on the review chain, since taken"),
    (813, 866, "verified state, 2026-11-16"),
    (867, 1080, "decisions the owner took, 2026-11-17 and 2026-11-18"),
    (1560, 1605, "the stale ledger summary"),
    (1651, 2414, "the finished queue items 0 to 3m"),
]

HEADER = [
    "---",
    "name: project-phase1-s3-progress-history",
    'description: "Superseded sections of the S3 resume note, moved verbatim on 2026-12-11; '
    'history only, not current state"',
    "metadata:",
    "  type: project",
    "---",
    "",
    "# S3 resume note: the superseded sections",
    "",
    f"Moved verbatim from `{NOTE}` as committed at `{SOURCE}`, by `split_progress_note.py` in this",
    "folder (cleanup unit U1). **Nothing here is current state.** Items in these sections found still",
    "in force are indexed in the live note, under \"Standing decisions, rules and open questions\",",
    "each naming its source line. That index was reviewed once and is not a guarantee: this file is",
    "the full record. Line numbers below are those of the source note.",
    "",
    "The text is unchanged, so its three relative links to `../experiments/...` were written for",
    "the folder above and do not resolve from here. Working links to the same three records:",
    "[s3-10](../../experiments/s3-10-drawn-pixel.json),",
    "[s3-11](../../experiments/s3-11-browser-placement.json),",
    "[s3-12](../../experiments/s3-12-what-the-page-says-at-the-walked-cell.json). `[[note]]` links",
    "name a note in `docs/engineering-notes/` and are unaffected.",
    "",
]


def start(a: int, b: int, what: str) -> str:
    return f"<!-- BEGIN source lines {a}-{b} at {SOURCE}: {what} -->"


def end(a: int, b: int) -> str:
    return f"<!-- END source lines {a}-{b} -->"


def read_lines(path: str) -> list[str]:
    return Path(path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def main() -> int:
    src = subprocess.run(
        ["git", "show", f"{SOURCE}:{NOTE}"], check=True, capture_output=True, text=True,
        encoding="utf-8",
    ).stdout.split("\n")
    if read_lines(NOTE) != src:
        print(f"refusing: {NOTE} differs from {SOURCE}; this splits only the unedited note")
        return 1
    if src[-1] != "":
        print("refusing: the source note does not end in a newline, so line counting is ambiguous")
        return 1
    n = len(src) - 1

    owner = [None] * (n + 1)
    for k, (a, b, _) in enumerate(MOVES):
        for i in range(a, b + 1):
            if owner[i] is not None:
                print(f"refusing: MOVES overlap at source line {i}")
                return 1
            owner[i] = k

    live: list[str] = []
    archive: list[str] = list(HEADER)
    i = 1
    while i <= n:
        k = owner[i]
        if k is None:
            live.append(src[i - 1])
            i += 1
            continue
        a, b, what = MOVES[k]
        live.append(f"{POINTER}{a}-{b}, {what}.)*")
        archive.append(start(a, b, what))
        archive.extend(src[a - 1 : b])
        archive.append(end(a, b))
        archive.append("")
        i = b + 1

    Path(NOTE).write_text("\n".join(live) + "\n", encoding="utf-8", newline="\n")
    Path(ARCHIVE).parent.mkdir(parents=True, exist_ok=True)
    Path(ARCHIVE).write_text("\n".join(archive) + "\n", encoding="utf-8", newline="\n")

    # Verify from disk, not from the lists that were written.
    got_live = read_lines(NOTE)[:-1]
    kept = [line for line in got_live if not line.startswith(POINTER)]
    want_kept = [src[i - 1] for i in range(1, n + 1) if owner[i] is None]
    assert kept == want_kept, "the live note lost, added or reordered a kept line"
    assert sum(line.startswith(POINTER) for line in got_live) == len(MOVES), "pointer count"

    got_archive = read_lines(ARCHIVE)
    assert got_archive[: len(HEADER)] == HEADER, "archive header"
    for a, b, what in MOVES:
        s = got_archive.index(start(a, b, what))
        e = got_archive.index(end(a, b))
        assert got_archive[s + 1 : e] == src[a - 1 : b], f"moved range {a}-{b} is not verbatim"

    moved = sum(b - a + 1 for a, b, _ in MOVES)
    assert len(kept) + moved == n, "kept + moved does not equal the source"
    print(f"source {n} lines = kept {len(kept)} + moved {moved}; {len(MOVES)} pointers; verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
