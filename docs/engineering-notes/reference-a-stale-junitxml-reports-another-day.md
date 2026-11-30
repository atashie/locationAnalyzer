---
title: "A stale junitxml reports another day's suite as today's, and uv run can silently miss pytest"
date: 2026-11-30
status: environment fact; the runner that prevents it is in this note
---

# What happened

On 2026-11-30, after a set of repairs, I ran:

```
uv run python -m pytest --junitxml=<scratchpad>/final.xml
```

It printed `exit=1` and the reader beside it printed `tests 1460 failures 0 errors 0 skipped 24`.
A suite with no failures and a non-zero exit is odd, so the log got read. Its entire contents:

```
...\cpython-3.13-windows-x86_64-none\python.exe: No module named pytest
```

**pytest never ran.** Two independent faults lined up:

1. **`uv run` resolved to a bare uv-managed interpreter** rather than the project venv at
   `v2/.venv`, and that interpreter has no pytest. The same command had worked four times earlier
   in the same session. Two concurrent `uv run` invocations had just finished in a background job,
   which is the only difference I can point at, so treat this as intermittent rather than
   explained.
2. **`final.xml` already existed, dated 14 November**, left in the same session scratchpad path by
   a session sixteen days earlier. Nothing wrote it that day, so the reader parsed the old file
   and reported a sixteen-day-old suite as the current one.

`1,460 tests, 0 failures` was a **true measurement of a different day**. The real figure for that
tree is 1,875.

# Why it nearly got reported

The reader asked the file what it contained. It never asked whether the file was *this run's*. A
junitxml path is an argument, not a result: pytest writes it on success, and on failure the path
keeps whatever was there. Any reader that opens it unconditionally will happily report history.

This is the same shape as the rest of the risk ledger. The number was real, the parsing was right,
and the sentence around it said something the number did not support.

# The rule

**Before reading any figure out of a junitxml, prove the file came from the run you just made.**
Delete the target first, record the start time, and refuse to read a file that is not newer than
it. And check the exit code against the contents: a zero-failure suite with a non-zero exit means
the run did not happen.

**Prefer the venv interpreter directly over `uv run` for the suite.** `v2/.venv/Scripts/python.exe
-m pytest` cannot resolve to an interpreter without pytest, so fault 1 becomes impossible rather
than unlikely.

# The runner

Kept here because a rule in prose has already failed to hold once in this project. Writes nothing
to the repo, reads nothing it did not produce.

```python
import pathlib, subprocess, time, xml.etree.ElementTree as ET

V2 = pathlib.Path(r"...\distanceFinder\v2")
PY = V2 / ".venv" / "Scripts" / "python.exe"

def run(xml: pathlib.Path) -> int:
    assert PY.exists(), f"no venv interpreter at {PY}"
    xml.unlink(missing_ok=True)                 # so a leftover cannot be mistaken for a result
    started = time.time()
    proc = subprocess.run([str(PY), "-m", "pytest", f"--junitxml={xml}"],
                          cwd=V2, capture_output=True, text=True)
    if not xml.exists():                        # pytest did not run at all
        print("NO XML WRITTEN:", (proc.stdout or "")[-2000:], (proc.stderr or "")[-800:])
        return 2
    assert xml.stat().st_mtime - started > -1.0, "the xml is older than the run -- stale file"
    a = (ET.parse(xml).getroot()).attrib        # or root[0].attrib for a <testsuites> wrapper
    print(f"exit={proc.returncode} tests {a['tests']} failures {a['failures']} "
          f"errors {a['errors']} skipped {a['skipped']}")
    return 0 if a["failures"] == "0" and a["errors"] == "0" else 1
```

# Related

* `pyproject.toml` sets `addopts = "-q"`, which is why a totals line needs `--junitxml` in the
  first place. That is the reason this path exists at all.
* The session scratchpad is **reused across sessions** at the same absolute path, so every generic
  filename in it (`final.xml`, `out.json`, `log.txt`) is a collision waiting to be read. Prefer a
  name with the date in it, and delete before writing regardless.
* `[[feedback-verify-the-shape-of-the-risk]]` instance 67.
