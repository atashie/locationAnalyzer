"""No build step may read the same array twice inside one function.

Two reads of one path are two statements about two reads. The destination writer loaded
`own_triangle_grocery_walk.npy` once to CHECK the destination plane against it and once again,
sixty lines later, to STAMP the record's `surface_fingerprint`, so a surface replaced in between
produced a record binding the plane to a surface nothing had compared.
`scripts/control_destination_fingerprint_reads.py` runs that and shows the stamped digest is the
replacement's. Both individual reads were correct, which is why six reviews and an inspection
note did not close it: there is nothing wrong with either line.

**Measured before the rule was written, and the measurement was wrong twice.** Across `scripts/`
and `locfinder/`, `np.load` of a syntactically identical path twice in one function occurred in
exactly ONE place -- the destination writer -- and that part holds: this guard costs no migration
and names a defect rather than a style.

The claim about TEXT reads did not hold, and review 2026-12-07 F8 took it apart.

* The figure was wrong. "Eleven" was a count of printed PAIRS; a function reading one path three
  times printed two lines. Recounted with one scope per function, the way this file reads them:
  **10 groups across 7 files and 9 scopes** at `1f71ddd`.
* **The conclusion was worse.** "Every one of them a mutation control, which is that script's
  whole job" was contradicted by my own repair in the same commit: one of the ten was
  `export_published_layers.load_route_flag`, parsing one build record twice, and I fixed it two
  files away while quoting it as evidence that such duplicates are deliberate. Nine of the ten
  are mutation controls. The tenth was the defect.

The rule is still about ARRAYS, which is where a fingerprint binds, but that is now a scope
decision rather than a conclusion drawn from a count that included a defect.

What it does NOT establish: an array read once into two variables, a read in a helper called
twice, or two reads in two different functions of one build. A **fourth** hole was unlisted until
the same review found it -- a keyword `np.load(file=p)` and a bare imported `load(p)`, both now
read by `path_read_by`. A list of limits is read as the boundary, so a list that is missing one is
worse than no list at all.
"""
from __future__ import annotations

import ast
import pathlib

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
SEARCHED = ("scripts", "locfinder")

#: The control that reproduces the defect has to contain the defect. It calls the repaired gate,
#: throws its digest away and takes its own from a second read -- which is the old shape, and the
#: only file allowed to hold it.
MAY_READ_AN_ARRAY_TWICE = {pathlib.Path("scripts/control_destination_fingerprint_reads.py")}


def python_files() -> list[pathlib.Path]:
    found: list[pathlib.Path] = []
    for folder in SEARCHED:
        for path in sorted((V2 / folder).rglob("*.py")):
            if any(part in ("__pycache__", ".venv") for part in path.parts):
                continue
            found.append(path)
    return found


#: `np.load`'s first parameter. A keyword call reads the same file and looks nothing like a
#: positional one, which was the guard's fourth hole -- review 2026-12-07, F7.
PATH_KEYWORD = "file"


def path_read_by(node: ast.AST) -> str | None:
    """The path expression a `load` call reads, or `None` if this call is not one.

    **Read by what the call CALLS**, not by the shape of its arguments. Three forms are the same
    read and the first version of this guard saw only one of them:

    * `np.load(p)` -- an attribute call with a positional path;
    * `np.load(file=p)` -- the same function, by keyword, since numpy's parameter is named `file`;
    * `load(p)` -- `load` imported from numpy, which is not an attribute call at all.

    A keyword that is not the path, `mmap_mode` for instance, says nothing about which file is
    read and is ignored.
    """
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    named = (func.attr if isinstance(func, ast.Attribute)
             else func.id if isinstance(func, ast.Name) else None)
    if named != "load":
        return None
    if node.args:
        return ast.dump(node.args[0])
    for keyword in node.keywords:
        if keyword.arg == PATH_KEYWORD:
            return ast.dump(keyword.value)
    return None


def double_reads(source: str) -> dict[str, list[int]]:
    """`{function: [line, line]}` for every array read twice from the same path expression.

    Read by AST. The argument is compared as a parsed node rather than as text, so `np.load(p)`
    and `np.load( p )` are the same read, and a path named in a comment is not a read at all.
    Nested functions are walked with their parent, because a closure reading the file its
    enclosing function already read is the same mistake.
    """
    tree = ast.parse(source)
    out: dict[str, list[int]] = {}
    for fn in [n for n in ast.walk(tree)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        seen: dict[str, list[int]] = {}
        for node in ast.walk(fn):
            path = path_read_by(node)
            if path is not None:
                seen.setdefault(path, []).append(node.lineno)
        for lines in seen.values():
            if len(lines) > 1:
                out.setdefault(fn.name, []).extend(sorted(lines))
    return out


@pytest.mark.parametrize("path", python_files(), ids=lambda p: p.relative_to(V2).as_posix())
def test_no_build_step_reads_the_same_array_twice(path: pathlib.Path) -> None:
    relative = path.relative_to(V2)
    found = double_reads(path.read_text(encoding="utf-8"))
    if relative in MAY_READ_AN_ARRAY_TWICE:
        assert found, (
            f"{relative.as_posix()} is excused from this rule because it reproduces the defect, "
            "and it no longer contains one. Either the control has been rewritten -- in which "
            "case take it off the list -- or it has stopped controlling anything")
        return
    assert found == {}, (
        f"{relative.as_posix()} reads the same array twice: {found}. Read it once and pass the "
        "array. Two reads are two statements about two reads, and nothing in the file connects "
        "them")


def test_the_search_finds_the_files_it_is_supposed_to() -> None:
    """A guard over an empty list passes. This is the same control the parse test carries."""
    files = python_files()
    assert len(files) > 100, f"only {len(files)} files searched"
    names = {p.relative_to(V2).as_posix() for p in files}
    for expected in ("scripts/persist_selected_destination.py",
                     "scripts/export_published_layers.py",
                     "locfinder/wire.py"):
        assert expected in names, f"{expected} was not searched"


def test_the_rule_catches_the_shape_it_was_written_for() -> None:
    """The control on the guard: the destination writer's own former lines, as source."""
    had = (
        "import numpy as np\n"
        "def main():\n"
        "    gate(ordinals, np.load(LAYERS / f'{STEM}.npy'), recomputed)\n"
        "    digest = fingerprint(np.load(LAYERS / f'{STEM}.npy'), np.load(REASON))\n"
    )
    assert double_reads(had) == {"main": [3, 4]}, double_reads(had)

    has = (
        "import numpy as np\n"
        "def main():\n"
        "    stored = np.load(LAYERS / f'{STEM}.npy')\n"
        "    digest, report = gate(ordinals, stored, reason, recomputed)\n"
    )
    assert double_reads(has) == {}

    # **Review 2026-12-07, F7: the fourth hole, which this file listed three of and implied was
    # the boundary.** `np.load`'s first parameter is named `file`, so a keyword call reads the
    # same path twice while matching nothing that looks at positional arguments -- and a `load`
    # imported from numpy is not an attribute call at all.
    keyword = ("def build():\n"
               "    checked = np.load(file=P)\n"
               "    stamped = np.load(file=P)\n")
    assert double_reads(keyword) == {"build": [2, 3]}, double_reads(keyword)

    bare = ("from numpy import load\n"
            "def build():\n"
            "    a = load(P)\n"
            "    b = load(P)\n")
    assert double_reads(bare) == {"build": [3, 4]}, double_reads(bare)

    # A keyword call and a positional one are the same read, so they count together.
    mixed = ("def build():\n"
             "    a = np.load(P)\n"
             "    b = np.load(file=P)\n")
    assert double_reads(mixed) == {"build": [2, 3]}, double_reads(mixed)

    # And a DIFFERENT keyword argument is not the path: `mmap_mode` says nothing about which file
    # is read, so two calls that share it and nothing else are not a double read.
    unrelated = ("def build():\n"
                 "    a = np.load(P, mmap_mode='r')\n"
                 "    b = np.load(Q, mmap_mode='r')\n")
    assert double_reads(unrelated) == {}, double_reads(unrelated)

    # A second read in a DIFFERENT function is not what this rule claims to catch, and saying so
    # here stops the claim drifting upward in a later reading.
    elsewhere = (
        "def a():\n    return np.load(P)\n"
        "def b():\n    return np.load(P)\n"
    )
    assert double_reads(elsewhere) == {}

    # Nor is one read bound to two names.
    aliased = "def a():\n    x = np.load(P)\n    y = x\n    return x, y\n"
    assert double_reads(aliased) == {}

    # And a closure is walked with its parent, because the mistake is the same there.
    nested = (
        "def outer():\n"
        "    first = np.load(P)\n"
        "    def inner():\n        return np.load(P)\n"
        "    return first, inner()\n"
    )
    assert double_reads(nested) == {"outer": [2, 4]}, double_reads(nested)
