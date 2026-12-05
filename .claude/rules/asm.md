---
paths:
  - "**/*.asm"
  - ".claude/worktrees/*/**/*.asm"
---

# Assembly traps (GX)

- `farcall` / `callfar` clobber a, b, c and hl (they keep de). Reload what you need after the call.
- Hooks: `gxhook HOOK_*` (an `rst $30`, 2 bytes per site, docs/hooks.md). Ids live in
  `constants/gx_hook_constants.asm`; an unknown id crashes the release ROM. No hook site while WRAMX is not bank 1,
  nor between a VRAM-ready wait and its write.
- `Random` also runs from VBlank: a routine that calls it must tolerate being interrupted by another caller, and tests
  with frame-timed draws need `GX.timing_random_caller`.
- WRAM bank-1 trap: interrupt handlers run on bank 1 with the current SP. Never deep-stack while another WRAM bank
  is mapped.
- Battle stack margin is small: the rule is at least 32 bytes free of `$df00-$dfff`. Measure with
  `tools/gx/stack_merged.py` (deepest entry / bounce paths in real turns; exit 1 below the rule) and never deepen a
  battle path without re-measuring.
- ROM0 floors (300 / 390 / 470, enforced by tests) are never lowered: move code to ROMX behind a hook or a stub
  (docs/home-budget.md). Measure room (`make check`, `tools/gx/bank_space.py`) before relying on a quoted figure.
- SRAM: enable and select the bank only around the access, close SRAM afterwards; the RTC latch has its own
  discipline (docs/day-night.md).
- 16-bit species: the high byte is passed in a register or `wCurSpeciesHi` and consumed-and-cleared by the first
  helper that reads it (docs/species16.md). Moves are 9-bit ids (docs/moves16.md). Follow those conventions exactly.
- Do not insert into an indexed table: append (see `save-link.md`).
- After touching text or a menu, run `make check`; after touching code, build both ROMs.
