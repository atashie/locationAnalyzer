"""Every Python file in this project can be parsed.

`v2/scripts/shortlist_brandless_grocery.py` could not be, from 2026-11-18 to 2026-12-02. Commit
`0eaa8a5` inserted a five-line comment above one statement and dedented the statement with it,
from eight spaces to four:

    # ... the three-valued rule now lives in `locfinder.places.footprint` ...
    near = list(bidx.query(rec.geometry.buffer(NEAR_LOOK_M), predicate="intersects"))
        biggest_near = max((float(bld["footprint_m2"].iloc[h]) for h in near), default=0.0)

`IndentationError: unexpected indent`, for fourteen days, in a committed script that writes a
shortlist the owner reads. **Nothing in 1,900 tests noticed**, because nothing imports a script,
nothing runs one, and a file nobody loads cannot fail. It was found by accident, by a different
guard that happened to parse the whole directory for a different reason.

This is the cheapest possible check -- `ast.parse` over the tree, well under a second -- and it is
the whole class: a file that does not compile is broken whatever it was for, and no test of its
behaviour can be written until it does.

It does NOT establish that a script runs, or that its imports resolve, or that it does anything
useful. Importing every script would run module-level code, which in this project means loading
graphs and opening data files. Parsing is what can be had for free.
"""
from __future__ import annotations

import ast
import pathlib

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]

#: Everything written by hand in this project. `.venv` is somebody else's code and `__pycache__`
#: holds no source.
SEARCHED = ("scripts", "locfinder", "tests")
SKIP_PARTS = {".venv", "__pycache__", "node_modules", "site-packages"}


def python_files() -> list[pathlib.Path]:
    found = []
    for folder in SEARCHED:
        for path in sorted((V2 / folder).rglob("*.py")):
            if SKIP_PARTS & set(path.parts):
                continue
            found.append(path)
    return found


def test_the_search_finds_the_files_it_is_supposed_to():
    """A guard over an empty list passes. This is that guard's own control.

    With a typo in a folder name, `rglob` returns nothing and every parse check below is vacuous
    -- the shape of defect this whole module exists because of.
    """
    found = python_files()
    assert len(found) > 100, f"only {len(found)} Python files found: the search is wrong"
    names = {path.name for path in found}
    for expected in ("speeds.py", "suite_counts.py", "test_mode_symmetry.py"):
        assert expected in names, f"{expected} is not in the search, so the search is incomplete"


@pytest.mark.parametrize("path", python_files(), ids=lambda p: str(p.name))
def test_it_parses(path: pathlib.Path):
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as broken:
        raise AssertionError(
            f"{path.relative_to(V2)} does not parse: {broken.msg} at line {broken.lineno}. "
            "A file that does not compile is broken whatever it was for, and nothing else in "
            "this suite will tell you, because nothing imports it."
        ) from broken
