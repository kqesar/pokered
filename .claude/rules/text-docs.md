---
paths:
  - "text/**"
  - "data/text/**"
  - "docs/**"
  - "**/*.md"
  - ".claude/worktrees/*/text/**"
  - ".claude/worktrees/*/data/text/**"
  - ".claude/worktrees/*/docs/**"
---

# In-game text and docs

- A text box line is at most 18 tiles (17 on the bottom row before a button wait: the blinking arrow takes the last
  column). `tools/gx/check_text.py` (run by `make check`) enforces it; the build has to report 0 too-wide lines.
  Known findings of the original game live in `tools/gx/check_text_baseline.txt` with their reason.
- A character missing from the charmap fails the build: map it, do not work around it.
- French text comes from official sources first: the pokecrystal-mobile-fra and pokeyellow-fr clones (see
  `CLAUDE.local.md`). Do not machine-translate or invent wording when an official line exists. Proper names and
  accents follow docs/french.md.
- Docs are English and explain the why, with "as built" notes (what was measured, what deviated) in the plan doc of the
  step and its status column updated. Mermaid when a diagram clarifies a mechanism.
- README credits and `CREDITS_FR` in `tools/gx/release/make_release.py` stay in step (a test checks it).
- Release notes and credits follow the spoiler rule (CLAUDE.md): no Johto content named.
- A doc found wrong while working is corrected in the same commit and named in the report (here correcting replaces
  the user rule's "report and propose").
