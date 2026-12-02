"""Reading a source file for what it DOES, rather than for what it says about itself.

A tripwire that asserts a token is in a file is fooled by the file's own documentation. The
ask-27 review found that in a JavaScript guard; the 2026-12-02 review found it again, finding 7,
in a Python one written the day after -- `assert "Input.dispatchMouseEvent" in source` passes on a
file whose docstring explains that it dispatches `Input.dispatchMouseEvent`.

So these two read the places where a token can only be operational: the first argument of a call,
and the body of an injected-JavaScript constant. Both parse rather than search.

Not a test module. It holds no tests and pytest does not collect it; it is imported by the test
modules that need it.
"""
from __future__ import annotations

import ast
import hashlib
import pathlib


def called_with_first_argument(source: str) -> set[str]:
    """Every string that this file passes as the FIRST argument of some call.

    `ws.call("Input.dispatchMouseEvent", {...})` puts the DevTools method there, so the method is
    checkable. A docstring cannot satisfy it.
    """
    called: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and node.args:
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                called.add(first.value)
    return called


def injected_js(source: str) -> str:
    """The JavaScript this file injects: its module-level `*_JS` string constants, joined.

    What is checkable about `elementFromPoint` is that it is in the JavaScript sent to the page,
    not that the word appears somewhere in the file.
    """
    out: list[str] = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            if any(isinstance(target, ast.Name) and target.id.endswith("_JS")
                   for target in node.targets):
                out.append(node.value.value)
    return "\n".join(out)


def digest(path: pathlib.Path) -> str:
    """The first twelve hex characters of a file's SHA-256, with line endings normalised.

    Normalised, because a checkout can change `\\r\\n` to `\\n` and back without changing a single
    thing about what the page does, and a digest that moves with the checkout is a tripwire that
    fires for the wrong reason.
    """
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:12]
