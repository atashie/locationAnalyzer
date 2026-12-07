"""The paste workflow must not delete a judgement somebody made.

`recover_brandless_by_name.py --emit` prints a `NAME_CONFIRMED_SUPERMARKETS` block for a person to
paste into `locfinder/places/grocery.py`. It printed the RAW derivation, so the **DOUBT** paragraph
added by hand to the ALDI entry on 2026-11-18 -- an owner-facing judgement about a store that may
have relocated in 2019 -- was absent from the block, and the documented workflow deleted it.

`test_grocery_definition.test_the_hand_added_doubt_on_the_aldi_entry_survives` pins the judgement
in the module. These tests pin the EMITTER: the block it prints carries what the module already
says, and anything the derivation would change is reported for a person to decide rather than
applied.
"""
from __future__ import annotations

import ast
import pathlib
import sys

import pytest

V2 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2 / "scripts"))

import recover_brandless_by_name as recover                     # noqa: E402
from locfinder.places.grocery import NAME_CONFIRMED_SUPERMARKETS as MODULE_TABLE   # noqa: E402

ALDI = "1630d1dc-61cd-4764-bc2b-2da3ebd2f5af"
#: What the derivation says about the ALDI record. The sentence the emitter used to print, with
#: no doubt attached. Taken from the module entry's first sentence so it stays the real one.
DERIVED_ALDI = MODULE_TABLE[ALDI].split("**DOUBT")[0].strip()


def parsed(lines: list[str]) -> dict[str, str]:
    """The dict the emitted block defines, read as Python rather than as text.

    `ast.literal_eval` on the braces is the reader's own test: a block that does not parse is a
    block that cannot be pasted, whatever it looks like.
    """
    text = "\n".join(lines)
    start = text.index("{")
    return ast.literal_eval(text[start:])


def test_the_block_keeps_a_judgement_the_derivation_does_not_know_about():
    """The defect, as a test. The derivation offers the bare sentence; the module holds the doubt."""
    accepted = {ALDI: DERIVED_ALDI}
    lines, report = recover.table_block(accepted, MODULE_TABLE)
    got = parsed(lines)
    assert "DOUBT" in got[ALDI], (
        "the emitted block dropped the hand-added doubt, so pasting it deletes a judgement")
    assert got[ALDI] == MODULE_TABLE[ALDI]
    assert ALDI in report["the_derivation_disagrees_with_the_module"], report


def test_pasting_the_block_over_an_unchanged_derivation_changes_nothing():
    """The module's own claim -- "a re-run emits exactly the ids already in the table" -- as a
    measurement over the real table rather than a sentence in a docstring."""
    lines, report = recover.table_block(dict(MODULE_TABLE), MODULE_TABLE)
    assert parsed(lines) == dict(MODULE_TABLE)
    assert report["carried_over"] == len(MODULE_TABLE)
    assert report["new"] == []
    assert report["the_derivation_disagrees_with_the_module"] == {}
    assert report["no_longer_proposed"] == []


def test_the_emitted_block_is_the_block_the_module_already_has():
    """Line for line against the committed table. The paste is a no-op.

    Stronger than "an equivalent dict": the same text, so a person who pastes it sees no diff and
    a person who sees a diff knows something really moved.

    **It is NOT a byte comparison, and the first version of this docstring and two commit messages
    called it one** (review 2026-12-07, F12). `read_text()` and `splitlines()` normalise and
    discard line endings, so a CRLF module and an LF block compare equal here -- which is what we
    want, since each file keeps its own endings, but it is a line comparison and must say so.

    The slice is also brittle rather than general: it ends at the first column-zero `}` after the
    declaration, so a value containing a newline followed by one would truncate it. Every value is
    a single-line string today and the comparison would fail loudly rather than silently if that
    changed.
    """
    source = (V2 / "locfinder" / "places" / "grocery.py").read_text(encoding="utf-8")
    opening = "NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {"
    begin = source.index(opening)
    end = source.index("\n}", begin) + len("\n}")
    in_the_module = source[begin:end].splitlines()
    lines, _report = recover.table_block(dict(MODULE_TABLE), MODULE_TABLE)
    assert lines == in_the_module, (
        "the emitted block no longer matches the committed table, so the documented paste "
        "workflow produces a diff that nobody intended")


def test_a_new_record_is_emitted_from_the_derivation():
    accepted = {ALDI: DERIVED_ALDI, "new-id": "Lidl -- name carries 'Lidl', corroborated by 1,200 m2"}
    lines, report = recover.table_block(accepted, MODULE_TABLE)
    got = parsed(lines)
    assert got["new-id"] == accepted["new-id"]
    assert report["new"] == ["new-id"]
    assert "DOUBT" in got[ALDI], "a new record must not cost the old ones their judgements"


def test_a_derivation_that_changed_is_reported_and_not_applied():
    """A changed sentence is evidence, not an instruction. The module text stays and the
    difference is printed with both readings, because deciding between them is a person's job."""
    moved = {ALDI: "ALDI -- the host building is now 2,000 m2"}
    lines, report = recover.table_block(moved, MODULE_TABLE)
    assert parsed(lines)[ALDI] == MODULE_TABLE[ALDI]
    disagreement = report["the_derivation_disagrees_with_the_module"][ALDI]
    assert disagreement["the_derivation_now_says"] == moved[ALDI]
    assert disagreement["the_module_says"] == MODULE_TABLE[ALDI]


def test_a_record_the_derivation_no_longer_proposes_is_kept_and_named():
    """A record that stops qualifying is a finding to look at, not a row to delete quietly.

    Removing a chain is a decision, the same way adding one is. So the id stays in the block and
    the report says the derivation no longer reaches it.
    """
    lines, report = recover.table_block({}, MODULE_TABLE)
    assert parsed(lines) == dict(MODULE_TABLE)
    assert sorted(report["no_longer_proposed"]) == sorted(MODULE_TABLE)


def test_a_sentence_with_a_quote_in_it_still_parses():
    """`print(f'"{why}",')` hands you broken Python the moment a sentence carries a double quote.

    Nothing in the table carries one today -- measured, 7 entries, none with a double quote or a
    backslash -- which is exactly why it would be found by a build failing at a paste, months
    from now, with the quote in evidence somebody had just written.
    """
    tricky = {"q": 'Sign reads "FOOD LION" over a 1,000 m2 host; path C:\\x',
              "u": "Carlie C\u2019s Iga -- the curly apostrophe is the record's own"}
    lines, _report = recover.table_block(tricky, {})
    got = parsed(lines)
    assert got == tricky
    # The apostrophe appears as itself rather than as `\\u2019`. **This is about the bytes in the
    # file, not about the string**: review 2026-12-07 F20a measured that
    # `ast.literal_eval(json.dumps(v, ensure_ascii=True)) == v`, so the escaped form parses to the
    # same character and the earlier explanation here -- that escaping would stop the table
    # matching the record -- confused source presentation with value. What it really buys is the
    # line-for-line match with the committed table, which does carry the character.
    assert "\u2019" in "\n".join(lines), (
        "the non-ASCII character was escaped, so the emitted block no longer matches the bytes of "
        "the committed table and the paste produces a diff nobody intended")


def test_a_key_that_looks_like_an_escape_cannot_overwrite_a_judgement():
    """Review 2026-12-07, F11. The merge preserved the text and the SERIALISATION lost it.

    Values went through `json.dumps` and keys were interpolated into quotes, so a module key of
    `\\x61` and a derived key of `a` emitted as two entries that Python parses as one -- and the
    derived value, being second, won. The report still said one entry was carried over. Today's
    keys are UUIDs and cannot do this; the function did not require that and did not check it.
    """
    lines, report = recover.table_block({"a": "Z derived"}, {r"\x61": "A hand DOUBT"})
    got = parsed(lines)
    assert got == {r"\x61": "A hand DOUBT", "a": "Z derived"}, got
    assert report["carried_over"] == 1


def test_the_emitter_refuses_a_value_that_cannot_be_written_as_source():
    """F13. A lone surrogate survives `ensure_ascii=False` and cannot be encoded as UTF-8, so the
    block could not become Python source at all. It is refused where it is built rather than at
    the paste."""
    with pytest.raises(SystemExit, match="cannot be written as UTF-8"):
        recover.table_block({"s": "a lone surrogate: \ud800"}, {})


def test_the_emitter_checks_its_own_output_and_the_check_can_fail():
    """The control on the self-check: handed a block that does not say what it means, it refuses.

    This is the shape the destination gate took the same morning -- the check travels with the
    thing it checks -- and it closes F11 and F13 as a class rather than patching each case.
    """
    lines, _report = recover.table_block({"a": "one"}, {})
    with pytest.raises(SystemExit, match="does not say what it means"):
        recover.check_the_block_says_what_it_means(lines, {"a": "something else"})
    # And it accepts the block it really did emit.
    recover.check_the_block_says_what_it_means(lines, {"a": "one"})


def test_the_block_declares_the_table_it_is_pasted_into():
    lines, _report = recover.table_block({"a": "x"}, {})
    assert lines[0] == "NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {"
    assert lines[-1] == "}"
