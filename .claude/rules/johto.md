---
paths:
  - "data/johto/**"
  - "data/maps/johto/**"
  - "tools/gx/crystal_import/**"
  - ".claude/worktrees/*/data/johto/**"
  - ".claude/worktrees/*/data/maps/johto/**"
  - ".claude/worktrees/*/tools/gx/crystal_import/**"
---

# Johto data and the Crystal converter

- The maps come from a converter (docs/crystal-import.md, docs/johto-converter.md):
  `cd tools/gx && python3 -m crystal_import.r1`. Never hand-edit `data/maps/johto/r1/` (generated output; the
  permissions deny edits). Fix the converter or an overlay, then regenerate.
- Story overlays live in `data/johto/story/<Map>.asm` and use `;!` directives (`r1_story.py`). A directive whose
  anchor is missing aborts the converter: that is intended, fix the anchor.
- Story event flags are allocated from the top of the free event bits; the converter allocates from the bottom. Prefix
  event names per lot when several lots allocate at once, so merges do not collide.
- After every merge: re-run the converter and commit its output. A conflict in a generated file is resolved by
  regenerating, never by hand-merging.
- Lift first: the data comes from the Crystal reference clone (see `CLAUDE.local.md`); credit it in README and
  `CREDITS_FR`. Before a "like Crystal" fix, look at the reference capture (`tools/gx/crystal_shots.py`).
- The Johto docs (`docs/johto-*.md`, index in the `gx-map` skill) hold the as-built notes of each lot: read the lot's
  doc before changing its area, and update it in the same commit.
- Release notes, credits and the release page must not name Johto content (spoiler rule, see CLAUDE.md).
