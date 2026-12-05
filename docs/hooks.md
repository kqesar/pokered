# Hooks: `rst $30` (Batch 9, B9.1)

Batch 9 inserts about 60 calls into code that sits in full banks, mostly the Battle Core (bank `$0f`, pinned,
239 bytes of room at 8.0). A `callfar` costs 8 bytes at each site, and it clobbers `a`, `b`, `c` and `hl`. A plain
`call` costs 3 bytes, but only reaches code in the same bank or in ROM0. The hook is a 2-byte far call that keeps
every register:

```asm
	gxhook HOOK_FIND_BOSS_NATURE ; rst $30 / db HOOK_FIND_BOSS_NATURE
	jr c, .found                 ; the hook's flags come back
```

The hook's routine can live in any bank. The table of hook ids lives in one floating ROMX section, so adding a hook
never touches ROM0.

| Part | File | Size |
|------|------|------|
| Vector `rst30` at `$0030`: `jp GXHookDispatch` | `home/header.asm`, `layout.link` | 3 bytes |
| `GXHookDispatch` | `home/gx_hook.asm`, section `"GX Hook Dispatch"` (floating ROM0) | 66 bytes |
| `GXHookTable`, 3 bytes per id (bank, address), `GXHookNone` | `engine/gx/hooks.asm`, section `"GX Hooks"` (floating ROMX) | 3 x (last id + 1) + 1 |
| Hook ids and the step blocks | `constants/gx_hook_constants.asm` | - |
| P1 block `$48-$4f`: three stubs of HOME code moved to ROMX (`UnpackSprite`, `DisplayChooseQuantityMenu`, `PrintListMenuEntries`) | `home/uncompress.asm`, `home/list_menu.asm`, [home-budget.md](home-budget.md) | 3 bytes per stub |
| `gxhook` (site) and `hook_target` (table) macros | `macros/gx_hook.asm` | 2 bytes per site |
| Johto events hooks (12.3, debug only): `HOOK_GX_MAP_LOADED`, `_TILES`, `_CONNECTION`, `_HIDDEN`, `_BGEVENT` (ids after `HOOK_GX_SCRIPT_TALK` in the `$f8` block) | `engine/gx/johto_events.asm`, [script-vm.md](script-vm.md#lot-123-the-full-vm-and-the-events-of-a-johto-map-as-built) | 2 bytes per site |
| Debug-only test hooks | `engine/gx/hook_tests.asm` (banks `$7c`-`$7e`), `GXHookTestSite0` (ROM0) | debug build only |

## How it works

```mermaid
sequenceDiagram
    participant S as Site (any bank)<br/>rst $30 / db id
    participant D as GXHookDispatch (ROM0)
    participant T as GXHookTable (bank "GX Hooks")
    participant H as Hook routine (its own bank)
    S->>D: rst $30 pushes the address of the id byte
    D->>D: push af (bank slot), call .dispatch (return slot), push af, af, hl, de
    D->>D: store hLoadedROMBank in the bank slot; read the id (caller's bank still mapped); return address + 1
    D->>T: SetRomBank(BANK(GXHookTable)); read bank, address of entry id
    D->>D: write the address into the stack slot; SetRomBank(hook bank)
    D->>H: pop de, hl, af; ret into the hook (registers as at the site)
    H-->>D: ret to .return, with the hook's a, f, bc, de, hl
    D->>D: push hl, af; SetRomBank(the stored caller bank); pop af, hl; inc sp x 2 (keeps f)
    D-->>S: ret after the id byte
```

The stack while the dispatcher sets up the call, from `sp` up:

| Offset | Content |
|--------|---------|
| +0 | `de` at the site |
| +2 | `hl` at the site |
| +4 | `af` at the site |
| +6 | the hook's address (the `ret` that enters the hook pops it) |
| +8 | `.return` (pushed by `call .dispatch`, where the hook's `ret` goes) |
| +10 | the caller's ROM bank, in the high byte |
| +12 | the site's return address, moved past the id byte |

Design choices, and why:

- **Everything on the stack, nothing in RAM.** A hook may call another hook (abilities that trigger items, for example),
  and nested calls just stack another frame. RAM temporaries would also cost bytes of the 14 reserved WRAM0 bytes.
  The `ret` trick enters the hook with every register as it was at the site. A `jp hl` would need `hl`.
- **`bc` is never touched.** The dispatcher works with `a`, `de` and `hl` only, and restores them before it enters
  the hook. On the way back it saves the hook's `hl` and `af` around the bank switch. It drops the bank slot with
  two `inc sp` because `add sp, 2` would change the flags. `sp` is odd between the two `inc sp`: an interrupt there is
  harmless, because the byte it overwrites at `sp - 1` is already consumed.
- **Bank switches go through `SetRomBank`.** It writes `hLoadedROMBank` before `rROMB`. `InterruptWrapper` and
  `VBlank` save `hLoadedROMBank` on entry and map it again on exit. So an interrupt that comes between the two
  writes, or anywhere else, puts back the bank that is being switched to. The test lands an interrupt on every
  instruction of the dispatch to prove it.
- **`SVBK` (`rWBK`) is never touched.** This avoids the WRAM bank-1 trap: interrupt handlers run with WRAM bank 1
  and the current `sp`. That makes the dispatcher safe, not every site: see "While `rWBK` is not 1" below.
- **The id is read before any switch,** from the caller's own bank. That bank is mapped because the caller runs
  there, or the site is in ROM0.
- **Unknown ids fail the build.** Ids skipped between two table entries point to `GXHookNone`, a `ret`. A site whose
  id has no `hook_target` line would run `GXHookNone` in the debug ROM (the table is padded up to the test ids)
  and read past the table in the release ROM. So `hook_target` defines a label `GXHookEntry_<id>` at its entry, and
  `gxhook` carries an `ASSERT GXHookEntry_<id> == GXHookTable + 3 * <id>`. The assert is checked at link time and
  costs no ROM byte: a missing line (forgotten, or lost in a merge) is an `Undefined symbol GXHookEntry_HOOK_X`
  error, for an id past the end and for an id inside the table alike. `tooling/b91_hook_dispatch.py` proves it on a
  small source, and also fails when a `HOOK_*` constant has no `hook_target` line.

## Contract

A site gives the hook `a`, `f`, `bc`, `de` and `hl` exactly as they are at the site. It gets back the hook's `a`, `f`,
`bc`, `de` and `hl`. The ROM bank that was mapped at the site (`hLoadedROMBank`) is mapped again, and `sp` is as
before. What a given hook returns or clobbers is that hook's own contract. Write it in the comment of its
`HOOK_*` constant and of its routine. For example, `HOOK_FIND_BOSS_NATURE` returns `a` and carry, keeps `de` and
clobbers `bc` and `hl`.

The hook routine:
- starts with its own bank mapped;
- may switch banks, call `farcall` / `Bankswitch` or run other hooks: the dispatcher puts the caller's bank back
  whatever the hook left mapped;
- returns with a plain `ret` to the dispatcher's `.return`. It never pops its own return address, and never `jp`s into
  code that unwinds its caller's frame (a moved move effect entered by `jp hl` may end in `jp PrintText`, which is
  fine: balanced push/pop and tail calls only);
- returns with the `rWBK` (`SVBK`) and `rVBK` it found: its own return address is on the stack of the mapped WRAM bank;
- can use the stack freely, like any routine. It must not read the site's stack frame, because the dispatcher's
  frame sits on top of it. The stack is 256 bytes (`$df00`-`$dfff`): a hook level keeps 6 bytes while it runs, and the
  dispatch itself needs 16 at its peak. Hooks that trigger hooks nest. `gx.stack_paint()` / `gx.stack_depth()`
  measure the deepest point of a scripted battle (see [tooling.md](tooling.md#stack-low-water-mark)).

Where a site may **not** go:
- **Code that writes `rROMB` without `hLoadedROMBank`.** The dispatcher saves `hLoadedROMBank`, which is wrong
  there. A scan of every `ld [rROMB], a` in `home/`, `engine/` and `color/` finds these routines (the colour hack,
  all in `color/refreshmaps.asm`):

  | Routine | How it is reached |
  |---------|-------------------|
  | `LoadMapVramAndColors` (`_LoadMapVramAndColors`) | `call` from `home/overworld.asm`, with the LCD off. It is not used through `rst $00` |
  | `RefreshWindow` | `AutoBgMapTransfer`, in VBlank |
  | `WindowTransferBgRowsAndColors` | `TransferBgRows`, a `jp` from `VBlankCopyBgMap`, in VBlank |

  `_ColorOverworldSprite` is not in the list: it switches through `SetRomBank`, so hooks are safe there.
  (`home/hidden_events.asm` also wrote `rROMB` first, a one-instruction race that is fixed: `hLoadedROMBank` first.)
- **While `rWBK` is not 1.** The dispatcher never touches `SVBK`, but a site in a window with another WRAM bank
  mapped has two problems: the dispatcher pushes up to 16 bytes into `$dfxx` of that bank, and the hook reads every
  `$d000`-`$dfff` variable (party, battle, most of the GX state) from the wrong bank. GX code keeps those windows
  free of pushes already (`status_screen_gx.asm`, `list_menu_info.asm`, `mega_evolution.asm`, `hatch.asm`,
  `evolution.asm`, `shiny.asm`, `night_screen.asm`, `battle_transitions.asm`, all of `color/`): put no site there.
- **Between a VRAM, OAM or palette wait and its write.** One dispatch is 182 M-cycles, about 0.8 of a scanline in
  double speed. It overruns any HBlank (43-102 double-speed M-cycles) and takes about 8 % of VBlank (2 280 M-cycles).
  A site that sits between a `STAT` mode wait and the write it protects makes that write land in a locked mode.
- **In the copies that borrow `sp`** (`home/vcopy.asm`, `color/refreshmaps.asm`): they run in VBlank, where the
  handler rule below already applies, and the dispatcher would push over the data they point `sp` at.
- **In the link byte-exchange loops** (`Serial_ExchangeByte(s)`). The serial interrupt still answers, so a hook would
  not break the protocol, but there is no reason to slow the loop.
- **Interrupt handlers.** It would work, but no hook needs it, and it adds about 180 M-cycles to a handler.
- **A hook routine in ROM0.** It works: `BANK()` is 0, which maps bank 1 on the MBC3, and that does not matter for
  ROM0 code. But a plain `call` is cheaper.

## Adding a hook

1. In `constants/gx_hook_constants.asm`, add `const HOOK_<NAME>` at the end of **your step's block**, after its
   `const_next`. Add a comment that gives the routine and what it returns.
2. In `engine/gx/hooks.asm`, add `hook_target HOOK_<NAME>, <Routine>` under your step's comment, in id order.
3. At the site, write `gxhook HOOK_<NAME>`.
4. The routine can go in any section. A new floating section is fine.

Several sites can share one id when they run the same routine.

Each Batch 9 step owns a block of ids, so steps that run in parallel append on different lines of both files and
merge without a conflict:

| Ids | Step |
|-----|------|
| `$00`-`$07` | B9.1 (`HOOK_FIND_BOSS_NATURE`) |
| `$08`-`$0f` | B9.2 Battle Core room |
| `$10`-`$17` | B9.3 save v5, items (`HOOK_INIT_MON_GX_BYTES`, `HOOK_NEW_MON_ABILITY_SLOT`, `HOOK_MIGRATE_TO_V5`) |
| `$18`-`$1f` | B9.4 ability data |
| `$20`-`$3f` | B9.5 items in battle |
| `$40`-`$4f` | B9.6 items outside battle |
| `$50`-`$57` | B9.7 ball, page 3 |
| `$58`-`$97` | B9.8 abilities I (`$58`-`$69`; `$6a` is Lot 13c's `HOOK_ABILITY_MOVE_PRIORITY`, stage V) |
| `$98`-`$9f` | B9.9 cable |
| `$a0`-`$b7` | B9.10 abilities II (nine used: `$a0`-`$a8`) |
| `$b8`-`$bf` | B9.12 (no hook site, ids reserved) |
| `$c0`-`$cf` | B9.13 weather (`HOOK_WEATHER_*`, `$c0`-`$ca`) |
| `$d0`-`$df` | B9.14 abilities IV |
| `$e0`-`$ef` | B10 Johto (`HOOK_SAVED_MAP_STASH`, `HOOK_SAVED_MAP_PLACE`: CONTINUE, see below; `$e2`-`$e6` the debug region hooks of 10.5b; `$e9`-`$ee` the T1 renderer of 12.2, [t1-renderer.md](t1-renderer.md)) |
| `$f0`-`$ff` | debug-build tests |

A block that overflows into the next one does not assemble, because `const_next` cannot go backwards. Move the next
`const_next` up in that case. Nothing depends on the numeric value of an id.

## Cost

| | Bytes at the site | Other bytes | M-cycles per call (dispatch only) | Registers |
|---|---|---|---|---|
| `call` (same bank or ROM0) | 3 | 0 | 10 (`call` + `ret`) | all kept |
| `callfar` / `farcall` | 8 | 0 | about 55 | `a`, `b`, `c`, `hl` lost on the way in (`c` too: `Bankswitch` loads `bc`); `a`, `b`, `c` lost on the way out |
| `gxhook` | 2 | 3 in the table (ROMX) | 182 | all passed and returned |

The 182 M-cycles count every instruction on the path: vector, dispatcher, three `SetRomBank` and the return to the site (186 with the hook's own `ret`). The
game runs in CGB double speed, where a frame is 35 112 M-cycles, so one hook costs about 0.5 % of a frame. The
battle engine runs a few dozen hook sites per turn at most, while it waits on text and animations, so the cost is
invisible. Do not put a hook in a per-tile or per-sprite loop: hook the routine that contains the loop.

## Room in the banks Batch 9 hooks (measured)

The plan listed "free bytes per bank" from the map and found several tight banks (`$1d`: 3 bytes, `$3d`: 8 bytes).
For a **floating** section, those bytes are not its limit. `rgblink` places floating sections after the pinned
ones, wherever they fit, and moves them on the next link when they grow (see [tooling.md](tooling.md#rom-space-report--toolsgxbank_spacepy)).
This was checked on `b90be901`: 300 bytes added to `"Happiness"` (bank `$3d`) and to `"Natures"` (bank `$1d`) linked
without error, and the two sections moved to banks `$3a` and `$21`. The real limits are:
- the **room of pinned banks** (`layout.link`): 16 KiB minus their pinned sections;
- for a floating section, 16 KiB minus the section itself;
- ROM0.

| Bank (plan) | Files Batch 9 hooks | Section | Pinned? | Room for growth, before B9.1 | After B9.1 |
|------|------|---------|---------|------|------|
| `$0f` | `core.asm`, `effects.asm` | Battle Core | yes | 239 | 239 (773 after B9.2, see [Users](#users)) |
| `$03` | `add_mon.asm`, `item_effects.asm` | bank3 | yes | 1 419 | 1 419 |
| `$04` | `status_screen.asm`, `start_sub_menus.asm`, `party_menu.asm`, `end_of_battle.asm` | Battle Engine 1 | yes | 1 340 | 1 340 |
| `$0e` | `evos_moves.asm`, `trainer_ai.asm` | Battle Engine 7 | yes | 2 271 | 2 271 |
| `$14` | `init_battle_variables.asm`, `prize_menu.asm` | Battle Engine 8, Hidden Events 2 | yes | 5 582 | 5 582 |
| `$15` | `experience.asm` | Battle Engine 9 | yes | 4 622 | 4 622 |
| `$1a` | `decrement_pp.asm` | Battle Engine 11 | yes | 1 | 1 (not hooked: Pressure hooks the caller in the Battle Core) |
| `$0b` | `breeding.asm` | Breeding Data | floating | 16 384 - 4 111 | unchanged |
| `$14` | `mega_evolution.asm` | Mega Evolution | floating | 16 384 - 1 789 | unchanged |
| `$1d` | `natures.asm`, `link_gx.asm` | Natures | floating | 16 384 - 2 440 | 16 384 - 1 968 |
| `$25` | `bills_pc.asm` | Bill's PC | floating | 16 384 - 1 281 | unchanged |
| `$32` | `status_screen_gx.asm` | Status Screen GX | floating | 16 384 - 537 | unchanged |
| `$3d` | `happiness.asm` | Happiness | floating | 16 384 - 643 | unchanged |

Every bank that Batch 9 hooks has 16 or more bytes of room, except the Battle Core, which B9.2 handles. The
dispatcher's ROM0 cost is the only fixed cost. ROM0 goes from 376 free bytes to 307 in the release build: 69 bytes,
the vector and the dispatcher.

**Lot 11.2:** `BossNatures` and `boss_items.asm` no longer exist; `FindBossNature` (still `HOOK_FIND_BOSS_NATURE`) returns the nature that
`ReadTrainer` staged in `wTrainerMonNature` ([trainers.md](trainers.md)). The paragraph below is the B9.1 history.

What moved anyway:
- **`FindBossNature` and `BossNatures`** left `"Natures"` for a new floating section, `"Boss Data"`
  (`engine/pokemon/boss_data.asm`, `data/trainers/boss_natures.asm`, 471 bytes). `WriteNewMonNature` reaches it
  through `HOOK_FIND_BOSS_NATURE`. Room was not the reason. The move gives the hook a real user that every trainer
  battle exercises (`natures/b85_boss_natures.py`, `post-game-battles/`). It also gives B9.5's `boss_items.asm` its
  section: the lookups read their tables with plain loads, so the tables must share the section with them.
- **Nothing left `"Happiness"`.** Its bank is not a limit, so moving a routine would only cost a hook.

## Users

One line per hook id. Each step adds its own lines.

| Id | Hook | Routine (section) | Sites | Contract |
|----|------|-------------------|-------|----------|
| `$00` | `HOOK_FIND_BOSS_NATURE` | `FindBossNature` (`"Boss Data"`) | `WriteNewMonNature` | `a`, carry = the boss nature; keeps `de` |
| `$08` | `HOOK_BIDE_EFFECT` | `BideEffect_` (`"Battle Effects GX"`) | stub `BideEffect` (Battle Core) | none (clobbers all) |
| `$09` | `HOOK_SWITCH_AND_TELEPORT_EFFECT` | `SwitchAndTeleportEffect_` | stub `SwitchAndTeleportEffect` | none |
| `$0a` | `HOOK_MIMIC_EFFECT` | `MimicEffect_` | stub `MimicEffect` | none |
| `$0b` | `HOOK_DISABLE_EFFECT` | `DisableEffect_` | stub `DisableEffect` | none |
| `$0c` | `HOOK_BATTLE_RANDOM` | `BattleRandom` (Battle Core) | the 6 draws of `effects_gx.asm` | `a` = the draw; keeps `bc`, `de`, `hl`, like a `call` |
| `$20` | `HOOK_HELD_LOAD_PLAYER` | `HeldLoadPlayer` (`"Held Items"`) | end of `LoadBattleMonFromParty` | keeps all |
| `$21` | `HOOK_HELD_LOAD_ENEMY` | `HeldLoadEnemy` (`"Held Items"`) | end of `LoadEnemyMonData` | keeps all |
| `$22` | `HOOK_HELD_END_TURN` | `HeldEndTurn` (`"Held Items"`) | `HandlePoisonBurnLeechSeed`, after the leech seed | keeps all |
| `$23` | `HOOK_HELD_SURVIVE_ENEMY` | `HeldSurviveEnemy` (`"Held Items"`) | `ApplyDamageToEnemyPokemon`, after the substitute test | keeps all; may lower `wDamage` |
| `$24` | `HOOK_HELD_SURVIVE_PLAYER` | `HeldSurvivePlayer` (`"Held Items"`) | `ApplyDamageToPlayerPokemon`, same | same |
| `$25` | `HOOK_HELD_DAMAGE` | `HeldDamage` (`"Held Items"`) | end of `AdjustDamageForMoveType` | keeps all; scales `wDamage` |
| `$26` | `HOOK_HELD_AFTER_DAMAGE` | `HeldAfterDamage` (`"Held Items"`) | after each `DisplayEffectiveness` (2 sites) | keeps all |
| `$27` | `HOOK_HELD_ACCURACY` | `HeldAccuracy` (`"Held Items"`) | `MoveHitTest.doAccuracyCheck` | `b` = the accuracy in and out; keeps the others |
| `$28` | `HOOK_HELD_CRIT_BONUS` | `HeldCritBonus` (`"Held Items"`) | `ModernCriticalHitTest.gotStage` | `a` = stages to add (0-2); keeps `bc`, `de`, `hl` |
| `$29` | `HOOK_HELD_CRIT_GEN1` | `HeldCritGen1` (`"Held Items"`) | `CriticalHitTest`, after the high-critical doubling | `b` = threshold in and out; keeps the others |
| `$2a` | `HOOK_HELD_QUICK_CLAW` | `HeldQuickClaw` (`"Held Items"`) | `MainInBattleLoop.compareSpeed` | `a` = 0 none, 1 player first, 2 enemy first; keeps `bc`, `de`, `hl` |
| `$2b` | `HOOK_HELD_ESCAPE` | `HeldEscape` (`"Held Items"`) | `TryRunningFromBattle`, wild branch | carry = escapes; keeps all but `a` |
| `$2c` | `HOOK_HELD_LUCKY_EGG` | `HeldLuckyEgg` (`"Held Items"`) | `GainExperience` (`experience.asm`, bank `$15`) | carry = the Pokémon holds OEUF CHANCE; keeps `bc`, `de`, `hl` |
| `$2d` | `HOOK_HELD_PRIZE` | `HeldPrize` (`"Held Items"`) | `TrainerBattleVictory` | keeps all |
| `$58` | `HOOK_ABILITY_ENTRY_PLAYER` | `AbilityEntryPlayer` (`"Held Items"`) | end of `SendOutMon` | keeps all; also the enemy's entry ability when it is pending (battle start) |
| `$59` | `HOOK_ABILITY_ENTRY_ENEMY` | `AbilityEntryEnemy` | `EnemySendOutFirstMon`, after the HUD | keeps all; waits while the player's Pokémon is not out |
| `$5a` | `HOOK_ABILITY_HIT_TEST` | `AbilityHitTest` | start of `MoveHitTest` | carry = the move missed (an ability stopped it, text printed); keeps all but `a` |
| `$5b` | `HOOK_ABILITY_MISS_TEXT` | `AbilityMissText` | start of `PrintMoveFailureText` | carry = an ability already said why: the site returns; keeps all but `a` |
| `$5c` | `HOOK_ABILITY_EVASION` | `AbilityEvasion` | `CalcHitChance`, after `c = 14 - evasion` | `c` in and out; keeps the others |
| `$5d` | `HOOK_ABILITY_CRIT` | `AbilityCritBlock` | start of `ModernCriticalHitTest` | carry = no critical hit: the site returns; keeps all but `a` |
| `$5e` | `HOOK_ABILITY_RESIDUAL` | `AbilityResidual` | `HandlePoisonBurnLeechSeed`, after `.playersTurn` | carry = skip the damage; keeps `hl`, `de` |
| `$5f` | `HOOK_ABILITY_WITHDRAW` | `AbilityWithdrawPlayer` | start of `SwitchPlayerMon` | keeps all |
| `$60` | `HOOK_ABILITY_ESCAPE` | `AbilityEscape` | `TryRunningFromBattle`, wild branch, after `HOOK_HELD_ESCAPE` (BOULE FUMEE, then FUITE, then the trap) | `a` = 0 nothing, 1 escapes, 2 trapped (`.cantEscapeNoTurn`: back to the menu, the turn is kept); keeps `hl`, `de` |
| `$61` | `HOOK_ABILITY_TRAP` | `AbilityTrap` | `PartyMenuOrRockOrRun.notAlreadyOut` | carry = trapped (text printed): the site deselects the Pokémon; keeps all but `a` |
| `$62` | `HOOK_ABILITY_PP` | `AbilityPressure` | `PlayerCanExecuteMove`, after `DecrementPP` | keeps all |
| `$63` | `HOOK_ABILITY_EFFECT_PRE` | `AbilityEffectPre` | `JumpMoveEffect`, before the effect | carry = skip the effect; else `bc` = the snapshot |
| `$64` | `HOOK_ABILITY_EFFECT_POST` | `AbilityEffectPost` | `JumpMoveEffect`, after the effect | `bc` = the snapshot; keeps all |
| `$65` | `HOOK_ABILITY_MOVE_LOAD` | `AbilityMoveLoad` | end of `SetHappinessMovePower` (the move loader) | keeps all |
| `$66` | `HOOK_ABILITY_MEGA` | `AbilityMega` | end of `MegaEvolvePlayer` / `MegaEvolveEnemy` | `hWhoseTurn` = the side; keeps all |
| `$67` | `HOOK_ABILITY_AI` | `AbilityAI` | trainer AI `AISmartMoveAdjustment`: `.typeCheck` and the start of `.statusMove` | carry = the move is useless against the player's ability; keeps all but `a` |
| `$68` | `HOOK_ABILITY_AI_WITHDRAW` | `AbilityWithdrawEnemy` | `SwitchEnemyMon`, after the roster copy | carry = the enemy is trapped (no text); keeps all but `a` |
| `$50` | `HOOK_STATUS_PAGE3` | `StatusScreenPage3Hook` (`"Abilities"`) | `StatusScreen2`, in place of its last button wait | none (clobbers all); shows page 3 on A ([status-page3.md](status-page3.md)) |
| `$51` | `HOOK_EGG_BALL` | `GetEggBall` (`"New Mon GX"`) | `InheritEggBall` (`breeding.asm`, `CreateEgg`); B9.10 | `a` = parent's byte 25 in, the egg's ball code out; keeps `bc`, `de`, `hl` |
| `$a0` | `HOOK_ABILITY_TURN_START` | `AbilityTurnStart` (`"Held Items"`) | start of `MegaTurnStart` | keeps all; clears the "has moved" and "took a critical hit" bits |
| `$a1` | `HOOK_ABILITY_FLINCH` | `AbilityFlinch` | `CheckPlayerStatusConditions` and `CheckEnemyStatusConditions`, after `FlinchedText` | keeps all; `hWhoseTurn` = the Pokémon that flinched |
| `$a2` | `HOOK_ABILITY_TYPE_CHART` | `AbilityTypeChart` | `AdjustDamageForMoveType`, after the STAB bonus, before the chart | `d`, `e` = the defender's types in and out; keeps all but `d`, `e` |
| `$a3` | `HOOK_ABILITY_LEECH_SEED` | `AbilityLeechSeed` | `HandlePoisonBurnLeechSeed`, after the seeded Pokémon lost its HP | carry = skip the seeder's heal (`jr c, .notLeechSeeded`); keeps all but `a` |
| `$a4` | `HOOK_ABILITY_SIDE_RANDOM` | `AbilitySideRandom` | six `call BattleRandom` of `effects.asm` (the chance of a side effect) | `a` = the draw, halved for SERENITE; keeps `bc`, `de`, `hl`. It calls `HOOK_BATTLE_RANDOM` itself (a nested hook) |
| `$a5` | `HOOK_ABILITY_WILD_NATURE` | `AbilityWildNature` (`"Abilities"`) | `PickEnemyMonDVsAndNature`, after `RandomNature` | `a` = the nature in and out; keeps `bc`, `de`, `hl` |
| `$a6` | `HOOK_ABILITY_EGG_CYCLE` | `AbilityEggCycle` | `HappinessStep`, in place of `farjp EggStep` | carry = an egg is due, as `EggStep` |
| `$a7` | `HOOK_ABILITY_AFTER_BATTLE` | `AbilityAfterBattle` | `EndOfBattle`, after the win test | keeps all |
| `$a8` | `HOOK_EGG_ABILITY` | `GetEggAbilitySlot` | `InheritEggAbility` (`breeding.asm`, `CreateEgg`) | `a` = the parent's slot (bits 5-6), `b` = the egg's species in; `a` = the egg's slot out; keeps `bc`, `de`, `hl` |
| `$d0` | `HOOK_ATTRACT_EFFECT` | `AttractEffect_` (`"Abilities IV"`) | stub `AttractEffect` (`effects.asm`) | none (clobbers all) |
| `$d1` | `HOOK_INFATUATION` | `InfatuationCheck` | `Check*StatusConditions` (2 sites), before the Disable and paralysis tests | carry = the love paralyses the mover (the site jumps to the full-paralysis exit) |
| `$d2` | `HOOK_LOW_KICK` | `LowKickPower` | `SetHappinessMovePower`, `.lowKick` | `hl` = the power byte; MODERN rules only; clobbers all |
| `$d3` | `HOOK_STATS_IV` | `StatsHookIV` | `GetDamageVarsFor*Attack`, `.scaleStats` (2 sites) | `hl` = offensive stat, `bc` = defensive stat in and out; keeps `de` |
| `$d4` | `HOOK_INFILTRATOR` | `InfiltratorCheck` | substitute tests of `ApplyDamageTo*Pokemon` (2), Mist tests of `MoveHitTest` (2) | carry = the attacker has INFILTRATION; keeps all but `a`, `f` |
| `$d5` | `HOOK_PARENTAL_BOND` | `ParentalBond` | `ExecutePlayerMove` / `ExecuteEnemyMove`, after `HandleBuildingRage` | AMOUR FILIAL arms the second hit; clobbers all |
| `$d6` | `HOOK_GET_GENDER` | `GetGender` (`"Breeding Data"`) | thunk for code of other banks | `a` = species, `hl` = DVs: carry = genderless, else z female / nz male |
| `$d7` | `HOOK_ABILITY_GAS` | `AbilityGasHook` | `AbilityOfSide` (`abilities.asm`) | `a` = the ability, `hl` = its cache byte in; `a` = 0 out under the foe's GAZ INHIBIT.; keeps `bc`, `de` |
| `$d8` | `HOOK_ABILITY_ENTRY_IV` | `AbilityEntryIVHook` | top of `AbilityEntryEffect` | `a` = the ability: FOUILLE, PREDICTION, ANTICIPATION, IMPOSTEUR, GAZ INHIBIT.; keeps all |
| `$d9` | `HOOK_ABILITY_PRE_STAGE_I` | `AbilityEffectPre` | thunk used by `AbilityEffectPreIV` | the B9.8 routine behind the stage IV wrapper |
| `$da` | `HOOK_ABILITY_ENTRY_RERUN` | `AbilityEntry` | thunk used by `GasCheck` | `a` = a side: its entry ability runs again; clobbers all |
| `$db` | `HOOK_SPECIES_WEIGHT` | `GetSpeciesWeight` (bank `$10`) | thunk for `"Abilities IV"` | `b` = species, `c` = Mega form: `hl` = weight in 0.1 kg; keeps `bc` |
| `$dc` | `HOOK_STATUS_TYPE_IMMUNE` | `ModernStatusTypeImmune` (Battle Core) | `ParalyzeEffect_` (`paralyze.asm`, another bank) | `a` = `1 << PSN` or `1 << PAR`: carry = MODERN rules and the target (the side that is not `hWhoseTurn`) is Steel / Electric; keeps all but `a` |
| `$e0` | `HOOK_SAVED_MAP_STASH` | `SavedMapStash` (`"Saved Map"`) | `LoadMapHeader`, where a map loaded from a save used to return | `b` = the tileset byte (bit 7: from a save): an unknown map, or a map without warps whose size changed or whose saved cell is outside it, goes to warp 1 of the last blackout town; keeps the saved size, header and NPCs aside; clobbers all |
| `$e9` | `HOOK_T1_MAPVIEW` | `JohtoT1MapView` (`"Johto T1"`) | `LoadCurrentMapView`, `.copyToVisibleAreaBuffer` | `hl` = the view: a Crystal-format map copies it itself (bank bit stripped, attributes to WRAM bank 2), carry; else no carry; clobbers all |
| `$ea` | `HOOK_T1_ROW` | `JohtoT1RowAttr` | `CopyToRedrawRowOrColumnSrcTiles`, end | the exposed row's attributes; keeps all |
| `$eb` | `HOOK_T1_COLUMN` | `JohtoT1ColumnAttr` | `ScheduleColumnRedrawHelper`, end | the exposed column's attributes; keeps all |
| `$ec` | `HOOK_T1_TILES` | `JohtoT1Tiles` | `LoadTilesetTilePatternData`, end (LCD off) | the VRAM bank 1 half and the roof of a Crystal-format tileset; keeps all |
| `$ed` | `HOOK_T1_SCREEN` | `JohtoT1ScreenAttr` | `CopyScreenTileBufferToVRAM`, start | the screen's attributes (text cells included) precomputed outside VBlank; keeps all |
| `$ee` | `HOOK_T1_RELOAD` | `JohtoT1Reload` | `CheckMapConnections` `.loadNewMap`, after `LoadTileBlockMap` | a connection of a Crystal-format map reloads the tiles (new tileset) or redraws the view; clobbers all |
| `$e1` | `HOOK_SAVED_MAP_PLACE` | `SavedMapPlace` (`"Saved Map"`) | `LoadMapHeader`, `.finishUp`, before `LoadTilesetHeader` | `hl` = the `def_warps_to` table (kept): the saved cell stays (always when the header is the saved one), or the player goes to warp 1; keeps `hl`, clobbers the rest |

**B9.2, the Battle Core room.** The four effects left the Battle Core for the floating section
`"Battle Effects GX"` (`engine/battle/effects_gx.asm`). `MoveEffectPointerTable` still points at their old
labels, which are now 3-byte stubs: `gxhook HOOK_*`, then `ret`. The moved code is the original code, except for
how it reaches the Battle Core:

- `BattleRandom` returns its draw in `a`, which a `callfar` would lose (`Bankswitch` returns the bank in `a`). So
  the moved code draws through `HOOK_BATTLE_RANDOM`, a hook whose routine is in the bank the site left. Later
  steps can use it the same way from any bank.
- Routines that take no register and return nothing in a register (`MoveHitTest`, `ReadPlayerMonCurHPAndStatus`,
  `MoveSelectionMenu`, `PlayCurrentMoveAnimation`, `PlayCurrentMoveAnimation2`, the "but it failed" printers) are
  reached with `callfar` / `jpfar`. These clobber `a`, `b`, `c` and `hl`, which are never live at those points.
- `PlayBattleAnimation` and `PlayBattleAnimation2` take the animation in `a`. Their first instruction writes it to
  `wAnimationID`. The moved code writes it itself, then far-calls the rest (`PlayBattleAnimationGotID`,
  `PlayBattleAnimation2.gotID`).
- `PrintText` reads the text header in the mapped bank. Texts that only these effects use moved with them
  (`IsUnaffectedText` among them). Texts shared with the Battle Core stay there, printed by their Battle Core
  routine through `jpfar`.

The effects are a few hundred cycles slower (one hook, a few far calls). That does not change behaviour: the
battle draws through `BattleRandom`, which does not depend on the cycle count in a link battle, and the draws
of a single-player battle already vary with timing. `battle-rules/b92_moved_effects.py` checks this against the
8.0 build.

**B9.5, held items in battle.** Fourteen sites in the Battle Core (`core.asm`, `battle_rules.asm`) and one in
`experience.asm`; all routines in the floating section `"Held Items"` ([held-items.md](held-items.md)). Each routine
starts with `HeldItemsActive`, so the sites cost nothing in a link battle but their 2 bytes. The Battle Core went from 773
to 734 bytes free (-39). A hook that has to return a value to a site that used a register for something else documents it
in `constants/gx_hook_constants.asm` (for example `HOOK_HELD_CRIT_BONUS` returns 0 in `a` when no item applies, because the
site adds it to `b`). One thing to remember when a hook routine calls another bank's code: a ROMX routine cannot switch the
bank it runs in, and `callfar` loads `hl`: `HeldMoveIsSpecial` reads `SpecialMoveFlags` with `GetFarByte` instead of calling
`IsSpecialAttack`.

**B9.8, abilities in battle.** Seventeen ids (`$58`-`$68`). All the routines are in `"Held Items"` (`engine/battle/abilities.asm`,
[abilities.md](abilities.md#in-battle-b98-stage-i)); each hook starts with `ModernRulesActive` (the `ability_hook` macro), so a
GEN 1 or link battle costs the sites' 2 bytes only. The Battle Core went from 736 to 687 bytes free (-49). The sites that held
items already hook (damage, accuracy, after damage, end of turn, survive, the send-out loads) call the ability routine from the
same code, which saved a site each. Three sites needed their return value used differently from a plain `ret c`:
`HOOK_ABILITY_HIT_TEST` jumps to `.moveMissed`, `HOOK_ABILITY_ESCAPE` decrements `a` twice (the branch lives in
`TryRunningFromBattle`), and `HOOK_ABILITY_RESIDUAL` jumps to `.notLeechSeeded`.

**B9.10, abilities II and the field effects.** Nine ids (`$a0`-`$a8`), same rules as B9.8's (the battle ones start with
`ModernRulesActive`). The Battle Core went from 686 to 682 bytes free (-4): the type chart (2), the two flinch sites (4), the leech
seed (4, a `jr c` after the hook), and the six side-effect draws of `effects.asm` (a `gxhook` is 2 bytes for the `call`'s 3). Two
things to remember. `HOOK_ABILITY_SIDE_RANDOM` is the one hook that calls another hook: the draw goes through `HOOK_BATTLE_RANDOM`
from the ability section, so a test that replaces `BattleRandom` tells the held-item draws from the core's by the site that called it
(`held_battle.py` excludes `AbilitySideRandom`'s). And `AbilitySpeedOrder` is no hook: it is called by `HeldQuickClaw`, the routine of
`HOOK_HELD_QUICK_CLAW`, so the speed order costs no Battle Core byte. Page: [abilities.md](abilities.md#stage-ii-b910).

**B9.13, weather.** Eleven ids (`$c0`-`$ca`), routines in `engine/battle/weather.asm` (the `"Held Items"` section,
[weather.md](weather.md)). Unlike the item and ability hooks they do **not** start with `HeldItemsActive` /
`ModernRulesActive`: the weather moves and what a weather does to a move work under both rule sets and in a link battle, so
the sites cost real cycles there too and each routine tests the rule set itself where it reads an ability (`AbilityOfSide`
returns 0 when abilities are off). Three sites return carry to the Battle Core and skip code: `HOOK_WEATHER_TICK` (back to
the top of `MainInBattleLoop`), `HOOK_WEATHER_CHARGE` (to `...CanExecuteMove`) and `HOOK_WEATHER_FREEZE` / `_ACCURACY` (`ret c`).
`HOOK_WEATHER_STATS` takes `hl` and `bc` and returns both, with `de` kept; `HOOK_WEATHER_AI` returns a signed adjustment in
`a`. The speed order uses no hook of its own: `HeldQuickClaw`'s no-claw path calls `AbilitySpeedOrder`, which compares both sides'
effective Speeds (`AbilityEffectiveSpeed`: the weather doublers, PIED VELOCE, DELESTAGE), and the turn start
`callfar WeatherTurnStart` replaced the `callfar MegaTurnStart` of `MainInBattleLoop`. The Battle Core went from 686 to 651
bytes free (-35).
**B9.14, attraction, weight and the last abilities.** Twelve ids (`$d0`-`$db`, four of the block's sixteen left). The code is in the
new floating section `"Abilities IV"` and **six existing hook ids are retargeted** in `engine/gx/hooks.asm` to wrappers in it that handle
stage IV and then forward to the B9.8 routine with `callfar` / `jpfar`: `HOOK_ABILITY_ENTRY_PLAYER` (`AbilityEntryPlayerIV`) and
`_ENEMY` (`AbilityEntryEnemyIV`, which also runs the gas bookkeeping), `HOOK_ABILITY_EVASION` (`AbilityEvasionIV`),
`HOOK_ABILITY_EFFECT_PRE` (`AbilityEffectPreIV`, the bounce), `HOOK_ABILITY_AI` (`AbilityAIIV`) and `HOOK_HELD_AFTER_DAMAGE`
(`AfterDamageIV`, JOLI SOURIRE). A merge that retargets one of them again must keep that chain. The thunks (`HOOK_GET_GENDER`,
`HOOK_ABILITY_PRE_STAGE_I`, `HOOK_ABILITY_ENTRY_RERUN`, `HOOK_SPECIES_WEIGHT`) exist because a ROMX routine cannot switch banks
under itself and `callfar` loses `a`: a hook keeps every register. The Battle Core went from 686 to 644 bytes free (-42).

## Tests

`tools/gx/tests/tooling/b91_hook_dispatch.py`:
- **Vectors.** `$0030` jumps to the dispatcher. `$0028` belongs to `IsPartyMonEgg`, so `rst $28` is not free.
  `$0038`-`$003f` are still pad bytes, which the test checks so that no floating ROM0 section lands on the crash
  vector.
- **Table.** Each entry matches its routine's bank and address, in id order. Skipped ids point to `GXHookNone`.
  Every `HOOK_*` constant has an entry.
- **Registers.** Sites in ROM0 and in bank `$7d` call a hook in bank `$7e`. The hook gets `a`, `f`, `bc`, `de` and
  `hl` as at the site. The site gets the hook's values back, with carry and zero both ways, its bank
  (`hLoadedROMBank` and the bank actually mapped) and its stack.
- **Nested.** A hook in bank `$7c` runs another hook. Each level finds its own bank on return.
- **Interrupts.** A timer interrupt lands on every instruction of the vector, the dispatcher and `SetRomBank`,
  single and nested. Its handler goes through `InterruptWrapper`, which maps `hLoadedROMBank` again on exit. The
  test arms the timer at the site (a `DIV` reset gives a known phase) and sweeps the overflow in steps of 4
  M-cycles. It also enters the site after 0 to 3 `nop`s, so every M-cycle is reached. A hook on `Timer` reads
  the interrupted PC, and the test requires the union of those PCs to cover all 54 instructions (1 + 50 + 3). Registers,
  flags and banks must match the run without an interrupt: 1 424 runs. A mutant that writes `rROMB` before
  `hLoadedROMBank` crashes in this sweep. No PyBoy hook may sit on the dispatch path during the sweep: PyBoy's
  hooks are breakpoints that it steps over, and an interrupt taken during that step wedged the emulator.
- **Link-time guard.** A small source with the real macros: a site whose id has no `hook_target` line fails to link
  (id past the end, and id inside the table); the complete table links. The normal debug and release builds link
  with the assert in every site.
- **Stack.** `ReadTrainer` through the hook, measured with `gx.stack_paint()` / `gx.stack_depth()`: under 96 bytes.
- **Release build.** `ReadTrainer` of BROCK 2 goes through the hook to `FindBossNature`, once per Pokémon, and
  writes the table's natures.
