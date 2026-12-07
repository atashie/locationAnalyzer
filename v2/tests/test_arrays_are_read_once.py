"""No build step may read the same array twice inside one function.

Two reads of one path are two statements about two reads. The destination writer loaded
`own_triangle_grocery_walk.npy` once to CHECK the destination plane against it and once again,
sixty lines later, to STAMP the record's `surface_fingerprint`, so a surface replaced in between
produced a record binding the plane to a surface nothing had compared.
`scripts/control_destination_fingerprint_reads.py` runs that and shows the stamped digest is the
replacement's. Both individual reads were correct, which is why six reviews and an inspection
note did not close it: there is nothing wrong with either line.

**Measured before the rule was written.** Across `scripts/` and `locfinder/`, `np.load` of a
syntactically identical path twice in one function occurred in exactly ONE place -- the
destination writer -- so this guard costs no migration and names a defect rather than a style.
The same scan over text reads found eleven, every one of them a mutation control that reads a
file, mutates it and reads it back, which is that script's whole job. So the rule is about
ARRAYS, where a fingerprint binds, and it is not quietly extended to reads whose duplication is
deliberate.

What it does NOT establish: an array read once into two variables, a read in a helper called
twice, or two reads in two different functions of one build. The rule catches the shape that
actually occurred, which is the shape a reader of a 400-line build step cannot see.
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
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "load" and node.args):
                seen.setdefault(ast.dump(node.args[0]), []).append(node.lineno)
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
