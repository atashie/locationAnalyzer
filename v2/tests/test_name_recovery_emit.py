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
    """Byte for byte, line for line, against the committed table. The paste is a no-op.

    This is the strongest form of the claim: not "an equivalent dict" but the same text, so a
    person who pastes it sees no diff and a person who sees a diff knows something really moved.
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
    assert "\u2019" in "\n".join(lines), (
        "the non-ASCII character was escaped, so the pasted table stops matching the record")


def test_the_block_declares_the_table_it_is_pasted_into():
    lines, _report = recover.table_block({"a": "x"}, {})
    assert lines[0] == "NAME_CONFIRMED_SUPERMARKETS: dict[str, str] = {"
    assert lines[-1] == "}"
