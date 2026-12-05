# Harness traps (tools/gx/harness.py)

- `gx.r16` is big-endian. Pointers such as `wListPointer` are little-endian in RAM: read two bytes and swap.
- `gx.call(label, regs=...)` accepts only A, F, B, C, D, E, HL, SP, PC.
- Hooks (`until_called`, `hook_register`) only on code labels that are call or jump targets. A hook on a data label
  patches the byte and perturbs the emulation.
- `step()` overshoots by one frame at 60 fps: do not assert exact frame counts.
- `$d000-$dfff` must be read in WRAM bank 1; `gx.mem`, `r8` and `w8` do it. Reading through the currently mapped bank
  can return palette bytes when a frame ended in colour code.
- The RNG reads `rDIV`: any CPU-cycle change elsewhere reshuffles the random outcomes of a deterministic test. Keep
  statistical checks loose, or seed `Random` and use `GX.timing_random_caller` so VBlank and NPC-walking calls are
  no-ops.
- Debug ROM traps: 7 badges, a party Pidgey that knows SURF, mons nicknamed after their species (set `wPartyMonNicks`
  when you change species), `EVENT_BEAT_ELITE_FOUR` set. Pallet's top-row grass triggers Oak: use Mt. Moon through
  `warp_door` for random encounters.
- Machines (TMs and HMs) live in the TM case: `gx.give_machine()`, `has_machine()`, `open_tm_case()`, not
  `give_item` (the bag migrates them on open).
- Party PP carries over between test battles: refill `wBattleMonPP` in long scenarios (a move with no PP means no turn).
- `screen_text` decodes "'s" as 2 characters: use `gx.tile()` or `box_borders_intact()` for column checks.
- Read hit counters before the press; loop-label hooks count iterations.
- Talking to an NPC: `call_async("DisplayTextID")` injects at an arbitrary point of the overworld loop and the map
  script can run before the text's battle. Use `GX.talk_to_object(index)` (the real loop) or face the sprite and press A.
- `win_battle` needs `wEnemyMonSpecies` cleared between two battles.
- Never run PyBoy on a ROM inside a checkout: copy it out.
- A "real Red" partner is a build of pret/master, never this repo's `master`.
- Do not edit `run_tests.sh` while it runs.
