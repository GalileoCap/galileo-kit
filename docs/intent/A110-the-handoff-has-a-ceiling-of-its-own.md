---
id: A110
from: [O8, O12]
source: owner
status: decided 2026-11-26
kind: check
implemented_by: [plugins/session-kit/rulebook/session_rulebook.py, global/CLAUDE.md, plugins/session-kit/skills/handoff/SKILL.md]
proven_by: [plugins/session-kit/rulebook/test_session_rulebook.py]
supersedes: []
---

# A110 The handoff has a ceiling of its own

Asked 2026-11-26 by the owner, from tagents' `lane1`: "CLAUDE.local.md should not count toward the rulebooks budget, but it should still have a ceiling".

`session-rulebook` counts `CLAUDE.local.md`, with the files it imports, as a third group, `handoff`, against its own ceiling: 800 words, or `local` under `rulebook` in `.claude/claude-kit.json`. The rules' budget counts the rest. A file both groups would read is counted once, under the rules.

## Context

`A28` counted the handoff with the rules, because every turn loads it. In tagents' `lane1` on 2026-11-26 a handoff of 604 words took the rules to 4,505 of 4,500, and the lane's proof failed on the session's state. A rule then competed with the length of a handoff for the same words, and a long handoff could hide a rulebook that had grown.

## Consequences

A project's rules' budget gains the handoff's words. Where the owner wants the old total held, the `rules` budget comes down by the handoff's ceiling. The handoff skill names the ceiling beside its eighty lines.
