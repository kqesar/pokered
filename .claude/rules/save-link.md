---
paths:
  - "constants/**"
  - "ram/**"
  - "engine/link/**"
  - "engine/menus/save*"
  - "data/events/**"
  - "docs/save-*"
  - "docs/link-protocol.md"
  - ".claude/worktrees/*/constants/**"
  - ".claude/worktrees/*/ram/**"
  - ".claude/worktrees/*/engine/link/**"
  - ".claude/worktrees/*/engine/menus/save*"
  - ".claude/worktrees/*/data/events/**"
---

# Saves, ids and link compatibility

- A save stores toggles, event flags, trainer flags, item / move / species ids, sprite and picture ids of map
  objects, and map ids by index. Never insert in the middle of such a list: append after the last published entry.
  Never reuse a flag for a new meaning (a replaced trainer keeps or explicitly retires his flag).
- Every change to such a list comes with a test that every id of the published release keeps its value (compare
  against the release's constants / `.sym`).
- Save stamp rule (docs/save-v6-plan.md): the first release that writes anything an older release cannot read stamps
  a new save version, through an identity migration. Check the current version in docs/save-*.md before touching it.
- Test with real saves written by published release ROMs: build the ROM from its record `<X>/release.json` (releases
  folder named in `CLAUDE.local.md`, outside the repo) out of tree, play to the changed places, then CONTINUE with the
  new build. CONTINUE refreshes ROM-derived map fields; still stand inside and around every changed map, object or
  script.
- Link compatibility (docs/link-protocol.md): keep the side channel and the versioned blocks, and never break the
  published releases or vanilla peers. Test against the real older release ROMs and against pret/master Red / Blue /
  Yellow, never this repo's `master`.
- WRAM and SRAM layout changes are save changes: justify them in the doc and measure the room afterwards.
