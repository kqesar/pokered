# Battle rules: GEN 1 / MODERN

**Options → page 3 → REGLES COMBAT** (MODERNE / GEN 1) switches a group of battle mechanics between the
original Gen 1 behaviour and the modern games. It replaces the former SPECIAL SPLIT
row and uses the same bit (`wOptions2` bit 4, `BIT_GEN1_BATTLE_RULES`): **0 = MODERN**,
the default and the value in older saves, so saves that had the special split ON
get the modern rules.

| Rule | GEN 1 | MODERN |
|------|-------|--------|
| Special stat | one Special stat (the Sp. Atk column of the nature applies to it) | Sp. Atk / Sp. Def split ([special-split.md](special-split.md)) |
| Physical / special | by type (Fire, Water, Grass, Electric, Psychic, Ice, Dragon, Ghost, Fairy are special) | by move, Gen 4+ split (44 special moves) |
| Critical hits | from base Speed (up to ~25 %, high-crit moves ×8); Focus Energy *divides* the rate by 4 (bug) | 1/24, high-crit move 1/8, Focus Energy 1/2, both 100 % (Gen 6+ stages) |
| Accuracy 100 % | can miss (255/256) | never misses |
| Sleep | 1-7 turns, the wake-up turn is lost | 1-3 turns, moves on the wake-up turn; Rest: 2 turns |
| Freeze | until hit by a Fire move | 20 % chance to thaw out at the start of each turn, then moves |
| Paralysis | speed ×1/4 | speed ×1/2 (25 % full paralysis in both) |
| Poison | 1/16 per turn | 1/8 per turn (burn 1/16 and Toxic unchanged) |
| Catch formula | Gen 1 (status = flat bonus, HP/12 or HP/8) | Gen 3+ (HP ratio, ball ×1 / ×1.5 / ×2, status ×1.5 / ×2.5) |
| Counter | Normal / Fighting moves | physical moves |
| Weather (B9.13) | the four moves work, with the tick and every effect on moves ([weather.md](weather.md)); no ability | the same, plus the 15 weather abilities |
| Low Kick (B9.14) | power 50 and 30 % flinch | power by the target's weight (20 to 120), no flinch; HEAVY METAL / LIGHT METAL change the weight |
| Abilities, ATTRACTION's BENET and JOLI SOURIRE (B9.14) | no ability reads (the move ATTRACTION itself works) | abilities active, including the 16 of stage IV ([abilities.md](abilities.md#in-battle-b914-stage-iv)) |

Not tied to the option: the Gen 6+ type chart ([type-chart.md](type-chart.md)), the
latest move data, and since Batch 7 the **natures and EVs** ([natures.md](natures.md)) are always on. The GEN 1
rules only change what the split touches: the Special is one stat, so it takes the nature's Sp. Atk column and
the Sp. Def column goes unused (the Sp. Def is still computed, with its own EV). The status screen shows the
nature under both rule sets; only the level-up box keeps Gen 1's layout.

Link battles always use GEN 1: each Game Boy computes the battle locally, so two
different settings would desynchronise it. For the same reason a link battle never recomputes the partner's
stats from its EVs and nature: they are read from the struct it sent, so a nature cannot make the two
Game Boys disagree ([natures.md](natures.md#natures-in-the-stats)). Every rule asks `ModernRulesActive`
(`home/battle_rules.asm`), which returns "Gen 1" when `wLinkState` is
`LINK_STATE_BATTLING`.

## Where each rule lives

```mermaid
flowchart LR
    opt[wOptions2 bit 4] --> mra[ModernRulesActive<br/>home/battle_rules.asm]
    link[wLinkState = battling] --> mra
    mra --> core[engine/battle/core.asm hooks]
    mra --> eff[effects.asm: sleep counter<br/>heal.asm: Rest]
    mra --> ball[item_effects.asm: ItemUseBall]
    core --> br[engine/battle/battle_rules.asm<br/>IsSpecialAttack, ModernCriticalHitTest,<br/>ModernThawCheck, ModernPoisonExtraDamage,<br/>DropSpeedDueToParalysis]
    ball -->|callfar| mc[engine/items/modern_catch.asm<br/>ModernCatchCalc]
```

Each hook is a `call ModernRulesActive` / branch in the original routine, so the GEN 1
setting runs the original code unchanged.

| Rule | Hook (core.asm unless noted) | Modern code |
|------|------------------------------|-------------|
| Physical / special | `GetDamageVarsForPlayerAttack`, `...EnemyAttack` | `IsSpecialAttack` + `SpecialMoveFlags` (bit per move id, `data/moves/special_moves.asm`, `tools/gx/gen_move_split.py`) |
| Counter | `HandleCounterMove` | `IsSpecialAttack` (not special = physical) |
| Critical hits | `CriticalHitTest` | `ModernCriticalHitTest` (rates 11 / 32 / 128 out of 256) |
| Accuracy | `MoveHitTest.doAccuracyCheck` | scaled accuracy 255 → hit |
| Sleep | `SleepEffect` (effects.asm), `RestEffect` (heal.asm), `Check*StatusConditions` | counter 2-4 (Rest 3); a counter reaching 0 wakes the mon and goes on with its move |
| Freeze | `Check*StatusConditions` | `ModernThawCheck` (random < 52/256, "est dégelé!") |
| Move choice while asleep / frozen | `MainInBattleLoop`, `SelectEnemyMove` | allowed, since the mon may wake up or thaw out (Gen 2+) |
| Paralysis | `QuarterSpeedDueToParalysis` | `DropSpeedDueToParalysis` (shared by both settings) |
| Poison | `HandlePoisonBurnLeechSeed` | `ModernPoisonExtraDamage` applies a second 1/16 |
| Weather (B9.13) | `MainInBattleLoop` (tick), `CheckIf{Player,Enemy}NeedsToChargeUp`, `.scaleStats`, `AdjustDamageForMoveType`, `MoveHitTest`, `FreezeBurnParalyzeEffect` | `engine/battle/weather.asm`: the hooks work under both rule sets and in a link battle; only the abilities test `ModernRulesActive` (through `AbilityOfSide`) |
| Catch | `ItemUseBall` (bank 3) | `ModernCatchCalc` (own section) |
| Low Kick | `SetHappinessMovePower` (`happiness.asm`) | `LowKickPower` (`"Abilities IV"`), `GetSpeciesWeight` |
| Infatuation | `Check*StatusConditions`, after confusion (`HOOK_INFATUATION`) | `InfatuationCheck` (`"Abilities IV"`); the move works under both rule sets, only BENET and JOLI SOURIRE are MODERN |

### Sleep counter semantics

Gen 1 decrements the counter at the start of the mon's turn and wakes it up when it
reaches 0, losing that turn: a counter of *n* = *n* lost turns. With the modern rules
the mon moves on the turn the counter reaches 0, so a counter of *n* = *n − 1* lost
turns; the counter is therefore drawn in 2-4 (1-3 turns asleep, Gen 5+) and Rest
sets 3 (asleep 2 turns, moves on the 3rd, as in the modern games).

### Catch formula

```
a = (3 × MaxHP − 2 × HP) × CatchRate × Ball / (3 × MaxHP) × Status
```

- HP values above 255 are divided by 4 first (like the Gen 1 code), so every
  operation fits the game's 8-bit `Multiply` / `Divide`.
- a ≥ 255 → caught; the Master Ball skips the formula.
- Otherwise the capture probability is a / 256 (Gen 3-4 odds: four shake checks of
  probability (a / 255)^¼). **One random byte decides it**: the game's RNG (`Random`,
  built on `rDIV`) returns correlated values when called several times in a row, and
  four separate checks measured 4.3 % instead of 0.8 % for a = 2. The same byte gives
  the number of shakes shown on a failure: shake *k* if r < 256 × (a / 255)^(k/4),
  which has the same distribution as independent checks (`CatchShakeThresholds`,
  `tools/gx/gen_catch_table.py`, then two multiplications).
- Status multipliers follow Gen 5+ (sleep / freeze ×2.5).

### Critical hit damage

Only the rate changes. A critical hit still doubles the level in the damage formula
and ignores stat stages (Gen 1), instead of the modern ×1.5 that keeps favourable
stages: changing it would touch the stat scaling shared with the GEN 1 setting.

## The "used" text (B8.1)

`<mon> / lance <move>!` is printed by `engine/battle/used_move_text.asm`, in its own floating ROMX section
("Used Move Text", 60 bytes) instead of Battle Core. The two call sites in `core.asm` (`PlayerCanExecuteMove`,
`EnemyCanExecuteMove`) are `callfar DisplayUsedMoveText`; `PrintText` runs the `text_asm` routines in the bank
the `callfar` switched to. The routine still stores the move in `wPlayerUsedMove` / `wEnemyUsedMove` (Mirror Move
reads them, and Metronome / Mirror Move reload the move before the text is shown again).

The original game picked one of 5 sentence structures per move (`GetMoveGrammar`, `data/moves/grammar.asm`: the
Japanese "did / used / ..." verbs). In French all five were the same text (`UsedMove1Text` = `UsedMove2Text`,
`EndUsedMove1..5Text` all empty), so the table, the routine and `wMoveGrammar` are gone, and the text chain is
shorter: `<mon>` -> `lance ` -> `à la place:` (only when disobeying) -> the move name, the last far text ending
with `done`.

B8.2: "lance " and a 13-letter move name are 19 tiles. `UsedMoveText` looks for the terminator in the first 13
bytes of `wStringBuffer`; with none (a 13-letter name) it picks `_UsedMoveLongText`: `lance`, a `text_pause` (30 frames, or
until A / B), `<SCROLL>` (not `text_scroll`: the debug build maps `TX_SCROLL` to `_ContTextNoPause`, a char-mode routine), the name. The box scrolls by itself, with no button wait and no `▼`, so a used move never
needs an A press (the first version used `cont`, which waits for A: the review flagged it). The player sees `<mon>` /
`lance`, then `lance` / the name, on both sides, also through Metronome and Mirror Move. When the
mon disobeys, the name is already on its own line and nothing changes. Battle Core went from 35 to **262 bytes free**.

## Known limits

- The trainer AI does not know the per-move split yet (step G3).
- `wDamageMultipliers` keeps the last matching type pair for the "super effective"
  text (see [type-chart.md](type-chart.md)).
- Sleep Talk / Snore do not exist in Gen 1, so moving on the wake-up turn is the only
  way a sleeping mon acts.

## Tests

| Script | What it measures |
|--------|------------------|
| `tools/gx/tests/battle-rules/t12_battle_rules.py [N]` | unit tests: the stats chosen for physical / special moves, critical hit rates per stage, misses at 255 accuracy, paralysis speed, thaw rate, capture rates for six ball / HP / status cases (ROM routines called N times from the harness) |
| `tools/gx/tests/battle-rules/b81_used_move_text.py` | B8.1: the used-move box for every move, both sides, and the disobedience variant (text and `wPlayerUsedMove` / `wEnemyUsedMove`); real turns, Metronome and Mirror Move. With `GX_REF70_DIR` (a build of the `gx-7.0` tag) every tile map is compared with 7.0: identical for 2 x 191 moves (since B8.2: except the four 13-letter names, whose layout is new) |
| `tools/gx/tests/battle-rules/t12_battle_scenarios.py` | real battles, video `t12_battle_scenarios.mp4`: option screen, the enemy moves on its wake-up turn (modern) or not (Gen 1), poison 40 / 20 HP of 324, thawing out, a capture |

Measured (N = 1000): crits 0.048 / 0.138 / 0.505 / 1.000 (expected 0.042 / 0.125 /
0.5 / 1; Gen 1: 0.237 / 1.000 / 0.072 / 0.520), 0 misses in 2400 at accuracy 255
(Gen 1: 13), thaw 0.196 per turn, captures within ±0.02 of a / 256.
