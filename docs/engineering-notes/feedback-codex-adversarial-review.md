---
name: feedback-codex-adversarial-review
description: Use Codex CLI as an adversarial reviewer after every major plan and every analyzed set of results
metadata:
  type: feedback
---

> **Superseded in part, 2026-12-11.** *When* reviews run, and *who* runs them, is now set by
> [[reference-review-session-protocol]]: a review session runs Codex and Antigravity once per
> finished unit of work, and repairs get one follow-up check. The reasons below for using a
> different model family as an adversary still hold.

Call Codex (installed: codex-cli, use the codex:rescue / codex:codex-rescue plugin)
as an adversarial reviewer after every major plan is drafted and after every set
of results lands and has been analyzed. Do this regularly, not just at the end.

**Why:** The user believes a different model family catches different errors and
explicitly asked for Codex as a "great partner ... in an adversarial review context."

**How to apply:** Frame Codex prompts adversarially (find holes, challenge
assumptions, verify claims). Record Codex findings alongside the reviewed artifact
and address or explicitly dismiss each one. See [[feedback-autonomous-work-style]].
