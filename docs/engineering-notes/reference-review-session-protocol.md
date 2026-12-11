---
name: reference-review-session-protocol
description: "How reviews and coding are split between sessions from 2026-12-11: one review session orchestrates, coding sessions write the code, Codex and Antigravity do the reviewing"
metadata:
  type: reference
---

# The review session and the coding sessions, from 2026-12-11

Owner decision, 2026-12-11. Four questions were asked and answered in one exchange; the answers
are the protocol.

## Who does what

* **The review session** (Claude, the orchestrator) writes no product code. It hands tasks to the
  coding sessions, runs the reviews, judges the findings and commits **review documents only**.
* **Coding sessions** are separate Claude Code sessions the owner opens on this machine. They
  receive tasks and findings by cross-session message, and they make every code commit and every
  repair.
* **Codex and Antigravity** do the reviewing, both on every review. The review session is the
  final judge where they disagree, as on 2026-11-19 when one said revert and the other, which had
  executed the data, said do not.

## When a review runs

**Once per finished unit of work.** A coding session says a piece of work is done and names the
commit range; that range is reviewed once.

**Repairs get one follow-up check, not a new full pass.** Passes 49 to 54 each found more in the
previous pass's repairs than in the work repaired, and pass 54 judged the sequence
disproportionate. The follow-up check asks only whether each finding was repaired and whether the
repair broke something next to it.

## The record, in this order

Unchanged from the practice in `docs/reviews/`:

1. The prompt, committed **before** the run.
2. Each reviewer's raw reply, verbatim: `-codex-raw.md` and `-antigravity-raw.md`.
3. The judged findings, committed **before** any repair.
4. Only then are the findings sent to the coding session.

## What was left unreviewed on purpose

`bc1a739`, `8e36260` and `dc714e3` landed after the 2026-12-07 review and have had none. The owner
chose to wait for new work rather than review them first. If a later unit touches the same code,
the review of that unit should say whether it covered them.

## Running the reviewers

[[reference-codex-runtime-quirks]] holds the flags. Run its one-line smoke test for each reviewer
before the first review of a session rather than trusting what the note says is working.
