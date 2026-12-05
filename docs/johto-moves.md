# The 70 Gen 2 moves (Lot 13c)

Lot 13c turns the 70 move constants of 13a (`SKETCH` `$101` ... `BEAT_UP` `$146`, [moves16.md](moves16.md)) into moves: a data row, a French name,
flags, an animation and an effect each, in the release ROM as well as the debug one (the `ESSAI01-70` clone rows are gone). The conventions of
9-bit moves are [moves16.md](moves16.md)'s; this page is what the moves *do*, and why the engine is shaped as it is.

```mermaid
flowchart LR
    G["tools/gx/gen_johto_moves.py<br/>(PokeAPI csv + the plan's French names)"] --> R["data/moves/new_moves.asm<br/>new_names.asm, new_flags.asm,<br/>new_special_flags.asm"]
    R --> T["NewMoves, NewMoveNames,<br/>NewMoveFlags, NewSpecialMoveFlags"]
    E["_JumpMoveEffect (Battle Core)<br/>effect >= FIRST_JOHTO_EFFECT"] -->|"HOOK_J_EFFECT"| D["JohtoEffectHook<br/>(engine/battle/johto_moves.asm)"]
    D --> H["43 effect handlers"]
    C["Battle Core: 25 hook sites<br/>(priority, hit test, damage, end of turn, entry...)"] --> K["engine/battle/johto_move_hooks.asm"]
    K --> S["wPlayerMoveState / wEnemyMoveState<br/>14 B per side (MS_*)"]
    H --> S
    A["trainer AI layer 4"] -->|"HOOK_J_AI"| I["engine/battle/johto_ai.asm"]
```

## Data

- **Rows.** Power, type, accuracy and PP are the **latest games'** (PokeAPI `moves.csv`), as GX did for the Kanto moves ([battle-rules.md](battle-rules.md)); 16 of the 70
  differ from Crystal's table (`b13c_rows` pins this: every difference is in the PokeAPI table). A move whose power is worked out in battle holds 1, like RETURN (the info box
  shows `---`): FLAIL, REVERSAL, MAGNITUDE, PRESENT, MIRROR COAT. BEAT UP holds Crystal's 10 (the power of each of its hits).
- **Effects.** An existing effect when the Gen 1 engine behaves the same way (BONE RUSH, GIGA DRAIN, WHIRLPOOL, SWEET SCENT...); otherwise a new one
  (`constants/move_effect_constants.asm`, `$57-$82`). The side effects take the **nearest chance GX has**: ICY WIND 33 % speed (the latest games: 100 %), SACRED FIRE 30 % burn (50 %),
  ROCK SMASH 33 % Defense (50 %), TWISTER 10 % flinch (20 %), SPARK 30 %. New chances where none fits: MUD-SLAP 100 %, OCTAZOOKA 50 % (accuracy -1), ZAP CANNON and DYNAMICPUNCH 100 %,
  STEEL WING and ANCIENTPOWER 10 %.
- **Animations.** The first byte of a row is an existing animation: the engine plays Gen 1 animations (sub-animations and frame blocks), Crystal's are another format, so each move borrows the
  closest GX one (MACH PUNCH: COMET PUNCH, PROTECT: BARRIER, SPIKES: SPIKE CANNON...; the table is `MOVES` in `gen_johto_moves.asm`). **Deviation:** no Crystal animation is lifted.
- **Names.** The plan's table (`pokecrystal-mobile-fra`), at most 12 letters. GX shows no move descriptions anywhere (the info box has type, power, accuracy, PP and the category), so none were written.
- **Flags.** `NewMoveFlags` (contact, sound, punch...) and `NewSpecialMoveFlags` (the Gen 4 split) from PokeAPI. The abilities read them (`AbilityMoveFlags` / `IvMoveFlags` with the move 0: "the move of
  `hWhoseTurn`, if it has a high bit"). MAGIC BOUNCE does not bounce a new move (its text and replay name a Kanto id).

## State of the lingering effects

`wGXMoveBattleState`, 28 B of W1's transient range (cleared at the start of every battle by `InitBattleVariables`), 14 B per side:
flags (protected, enduring, Destiny Bond, identified, nightmare, cursed, trapped, locked on), Protect count, Perish count, Encore (turns, move, bit), Rollout hits, Fury Cutter hits,
Safeguard turns, Spikes layers, Future Sight (turns, 16-bit damage), misc bits (came in this turn, has moved, the last Fury Cutter hit). `HOOK_J_ENTRY` clears a Pokemon's own part when it
comes in; the side's Safeguard, Spikes and the Future Sight it cast stay.

## The hooks (25 sites in the Battle Core, all `gxhook`: 2 bytes)

| Hook | Site | What it does |
|---|---|---|
| `J_EFFECT` | `_JumpMoveEffect` | dispatch of the 43 new effects |
| `J_EFFECT_PRE` | `JumpMoveEffect` | RUNE PROTECT stops the foe's sleep / poison / paralysis / burn / freeze / confusion (and their side effects) |
| `J_TURN` | top of `MainInBattleLoop` | PROTECT / ENDURE last one turn; the "has moved", "went" and "came in" bits are cleared |
| `J_PRIORITY` | after the moves are chosen | replaces the QUICK ATTACK / COUNTER tests: +1 MACH PUNCH, +2 EXTREMESPEED, +3 PROTECT / DETECT / ENDURE, -1 COUNTER, MIRROR COAT, VITAL THROW |
| `J_USED_MOVE` | `DisplayUsedMoveText` | the mover has acted; MAGNITUDE and PRESENT draw their power (once per use, below); in a link battle the partner's PP are lowered; DESTINY BOND ends with the next move; the Protect count and the Fury Cutter run end with another move |
| `J_MOVE_LOAD` | `SetHappinessMovePower` | FLAIL / REVERSAL (HP bar pixels), FURY CUTTER (40, 80, 160), ROLLOUT (30 doubling, capped at 255), PURSUIT x2 on a foe that came in this turn. MAGNITUDE and PRESENT keep the row's power 1: the load runs on every FIGHT-menu cursor step |
| `J_HIT_TEST` | `MoveHitTest` | PROTECT (miss), SNORE awake (miss), the MAGNITUDE line |
| `J_LOCK_ON` | `MoveHitTest`, just before the accuracy roll | LOCK-ON / MIND READER: the roll is skipped, once (the tests before it all ran: DREAM EATER still needs a sleeper) |
| `J_MISS_TEXT`, `J_EVASION`, `J_TYPE_CHART`, `J_CRIT` | miss text, `CalcHitChance`, `AdjustDamageForMoveType`, `CriticalHitTest` | "s'ABRITE", CLAIRVOYANCE (no evasion above +0, a Ghost type loses its immunity to Normal / Fighting), AEROBLAST and COUP-CROIX are high-critical |
| `J_SURVIVE` | `ApplyDamageTo*Pokemon` | ENDURE, FALSE SWIPE leave 1 HP (the site passes the defender: a confused Pokemon's self-hit is nobody's ENDURE) |
| `J_FAINT_BOND` | after a hit | a target with DESTINY BOND that faints takes the attacker |
| `J_MULTI_HIT` | the multi-hit loop | TRIPLE KICK's second and third hits deal 2x and 3x |
| `J_COUNTER` | `HandleCounterMove` | MIRROR COAT |
| `J_CALL_MOVE` | the Metronome step | SLEEP TALK |
| `J_SLEEP_MOVE`, `J_THAW` | the sleep / frozen checks | SNORE and SLEEP TALK work asleep, FLAME WHEEL and SACRED FIRE melt the user (**MODERN rules only**: under GEN 1 rules a sleeping or frozen Pokemon chooses no move) |
| `J_END_TURN` | `HandlePoisonBurnLeechSeed` | the "went" bit (and a Protect count that restarts when the Pokemon did not move), NIGHTMARE, the Ghost CURSE, PERISH SONG, PRESCIENCE, the counts of SAFEGUARD and ENCORE |
| `J_ENTRY` | `SendOutMon`, `EnemySendOutFirstMon` | the newcomer's state, the trap it held ends, PICOTS hurt it |
| `J_SELECT` | after the move is chosen | ENCORE puts the last move back |
| `J_TRAP`, `J_ESCAPE` | the party menu, the AI's switch, `TryRunningFromBattle` | REGARD NOIR / TOILE |
| `J_AI` | trainer AI layer 4 | the rating of the new moves (`johto_ai.asm`: useless / encouraged) |

ROLLOUT locks its next turn with `CHARGING_UP` (the menu is skipped and the same move runs, as a charged move's second turn); a miss or a paralysis ends it.

## Deviations and simplifications

- **TRIPLE KICK** tests its accuracy once (the multi-hit loop of Gen 1 does), not before every hit; its hits deal 1x, 2x and 3x the first one's damage. **BEAT UP** hits once for each
  healthy member of the user's party (no status, not fainted) with the **user's** stats (Crystal used each member's).
- **PURSUIT**: Crystal hits the Pokemon that switches out before it goes; the Gen 1 flow switches first, so it is doubled on the Pokemon that has just come in (this turn).
- **FUTURE SIGHT** works out its damage when it is cast (typed, with the random factor) and the foe takes it at the end of the user's third turn, whatever stands in the way (no PROTECT, substitute or type check at the hit).
- **PROTECT / DETECT / ENDURE** share Crystal's chance (halves each consecutive use) and fail when the foe went first (its turn is over, it moved or not) or when the user has a substitute; the count restarts when the Pokemon did not move. DESTINY BOND ends with the user's next move.
- **SPIKES** stack to 3 layers (1/8, about 1/6, 1/4), Flying types and LEVITATION are immune; RAPID SPIN clears them with the trapping move and Leech Seed.
- **MORNING SUN / SYNTHESIS / MOONLIGHT** follow the weather (1/2; 2/3 in the sun; 1/4 in rain, sand, snow), not the time of day.
- **CADEAU** heals a quarter of the target's HP in its healing case (the effect of the row is swapped for `PRESENT_HEAL_EFFECT` when the draw says so).
- **BATON PASS** hands over the stat stages, confusion, Leech Seed and Focus Energy (not the Perish count, Curse or Mean Look). The player chooses in the party menu; the AI takes its next Pokemon.
  Trapping (MEAN LOOK, SPIDER WEB) does not stop it on either side (Gen 2); a PIEGE SABLE-type ability still holds the AI's pass (MODERN rules only). It fails against a wild
  Pokemon or an enemy with no other healthy Pokemon (a wild battle has no roster: `wEnemyPartyCount` and `wEnemyMons` still hold the last trainer's or the last link partner's,
  so `JEnemyPartyCount` answers 0 there; BEAT UP hits once and HEAL BELL heals only the active Pokemon, for the same reason). In a link battle the passer sends the index it chose
  with one `LinkBattleExchangeData` after its party menu, and the partner runs the same exchange before `SwitchEnemyMon` (which sends out the index it receives): the way Crystal
  does it (`BatonPass_LinkPlayerSwitch` / `BatonPass_LinkEnemySwitch`).
- **SKETCH** has Crystal's three guards: it fails in a link battle, for a transformed user and against a substitute. It writes into the slot that holds SKETCH, which is not the slot used
  when BLABLA DODO or Mirror Move called it.
- **MAGNITUDE and PRESENT** draw when the move is used (`JDrawMovePower`, from `J_USED_MOVE`), never when it is loaded: both Game Boys run `J_USED_MOVE` for every move used, in the same
  order, whereas the FIGHT menu loads the move on each cursor step on one side only, and a draw per load would move the link's shared random index (`wLinkBattleRandomNumberListIndex`).
  The loaded power stays 1 (`---` in the info box). PEAU FEERIQUE / PEAU CELESTE, which act on the load, raise the drawn PRESENT power by 6/5 the same way.
- **ENCORE and SPITE** read the foe's PP. In a link battle each Game Boy only lowers its own Pokemon's PP, so `J_USED_MOVE` lowers the partner's too on its turn (battle copy and party
  struct, with `DecrementPP`'s exclusions, nothing below 0): both sides then read the same PP. SPITE lowers the foe's party struct as well (the enemy's in a link battle, never a transformed one).
- **LOCK-ON / MIND READER** spare the accuracy roll and nothing else (`HOOK_J_LOCK_ON`).
- **Abilities and the new side effects.** `AbilityEffectRules` and the ECRAN POUDRE list have rows for ZAP CANNON (ECHAUFFEMENT), DYNAMICPUNCH, SWAGGER (TEMPO PERSO), SNORE's flinch
  (ATTENTION), MUD-SLAP and OCTAZOOKA (REGARD VIF, CORPS SAIN, LUMIATTIRANCE). RUNE PROTECT stops SWAGGER too. PERISH SONG is stopped by a foe's ANTI-BRUIT (the whole move, as every sound
  move) and spares a user that has it. PRESENT's healing case rolls the hit test (PROTECT, accuracy). SWAGGER on an Attack at +6 says it fails and still confuses.
- **ENCORE** forces the move at selection time (the menu still opens: it is overridden), and the same turn when the foe has not moved yet.
- METRONOME still draws among the Kanto and GX ids; MAGIC BOUNCE does not bounce a new move.
- **Far calls lose `a`, `b`, `c` and `hl` going in and `a`, `b`, `c` coming out** (`Bankswitch` loads `bc` before it jumps): the stat recalculation (`JCalcStat`), the HP bar pixels
  (`JHPBarPixels`) and the stat names were lifted into this section, `ReloadMoveDataFar` takes its move from `wNamedObjectIndex`, and a routine called with `callfar` is read through memory.

## Link

The extension block advertises the highest move above `$FF` as `LAST_NEW_MOVE - $FF` = `$47` in every build now (`LINK_LAST_MOVE_HI`, `engine/link/link_gx.asm`), so two 13c builds trade and
battle with the new moves (the refusal of 11.5 applies only to a partner that advertises less). Every random draw of the effects is `BattleRandom`, which the link synchronises, **provided
both Game Boys draw at the same moments**. Three things once broke that, and the 13c review fixed them (the two-Game-Boy proof is `b116_link_pair 11-11`, run with three move sets):
a draw made by a move *load* (the FIGHT menu loads on one side only: MAGNITUDE, PRESENT), a choice only one side knew (BATON PASS: the passer now sends its index), and the foe's PP, which
each side tracked differently (ENCORE, SPITE: the partner's PP are lowered too). SKETCH fails in a link battle, since it rewrites a move list that the partner only sees as the enemy's copy.

## Battle stack

The battle stack is `$df00-$dfff` (256 B) and the rule is at least 32 B free. Measured in real turns (`b13c_moves_stack`): the deepest new path is the **enemy's BATON PASS into a Pokemon
with IMPOSTEUR: 217 B used, 39 free** (the player's BATON PASS through the party menu and the trainer AI's withdrawal are below it). The entry hook is reached at 57 B on that path against 37 B on the AI's
withdrawal; the 10 B of passed state held on the stack by `BatonPassEffect` are the whole difference between the two. The figures quoted at 13c (157 B / 99 free) belonged to shallower paths (a turn of TRIPLE PIED measures 99 B used, 157 free); the test measured the enemy's BATON PASS through `gx.call` from the menu, not in a real turn, which hid this case.
No cheap depth reduction exists: the passed state has no free WRAM to live in (the transient range is full), and the stack is the transient place.

## Tests

`tools/gx/tests/moves16/`: `b13c_rows` (no emulator: every row against the source, Crystal and PokeAPI; names, flags), `b13c_effects_a` (priority, power, side effects, both sides),
`b13c_effects_b` (the status moves and the lingering hooks, both sides), `b13c_effects_c` (the multi-turn and multi-hit moves), `b13c_moves_stack` (the battle stack at the deepest new paths, the enemy's BATON PASS into IMPOSTEUR included), `b13cfix_review` (one regression test per finding of the review, with its repro).
`b115a-f` were ported from the clone rows to the real moves (`M(k)` is still `$100 + k`, so the low-byte collisions they test are intact: REVERSAL has CUT's, ROCK SMASH has COUNTER's).
