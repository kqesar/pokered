# Weather (Batch 9, B9.13)

Four weathers (rain, sun, sand, snow), set by four moves under both rule sets and by three abilities under MODERN rules,
lasting five turns, with an end-of-turn tick. The design and its decisions (W1-W9) are in
[batch9-abilities-complete.md](batch9-abilities-complete.md#weather-b913); this page is what was built.

| Move | Weather | Number |
|------|---------|--------|
| DANSE PLUIE (Rain Dance) | rain | `$C1` |
| ZENITH (Sunny Day) | sun | `$C2` |
| TEMPETESABLE (Sandstorm) | sand | `$C3` |
| CHUTE NEIGE (Snowscape) | snow | `$C4` |

All the code is `engine/battle/weather.asm`, in the floating `"Held Items"` section (with `abilities.asm` and `held_items.asm`),
and its texts `data/text/text_gx_weather.asm`. The Battle Core only carries `gxhook HOOK_WEATHER_*` sites.

## Rule sets

| What | GEN 1 rules | MODERN rules | Cable (two 9.0) |
|------|-------------|--------------|-----------------|
| the four moves, the tick, sand damage, Fire / Water, SOLARBEAM, THUNDER / BLIZZARD, freeze, Rock / Ice stats | yes | yes | yes |
| setter, doubler, heal and loss abilities, CIEL GRIS, FEUILLE GARDE, VOILE SABLE, RIDEAU NEIGE, FORCE SABLE, FORCE SOLEIL | no | yes | no |

A move is content (like Hidden Power and the held items), so a weather move that did nothing under GEN 1 rules would be a
dead move. The abilities are MODERN only because `AbilityOfSide` answers 0 when abilities are off (GEN 1 rules, link
battle): no weather routine tests the rule set itself except where it reads a stat or a type. Weather has to work in a link
battle, which held-item hooks do not, so it has its own hooks (`HOOK_WEATHER_*`, ids `$C0`-`$CA`) instead of riding on
`HOOK_HELD_*`.

Nothing in weather draws a random number except one case: a Speed tie at the tick or at a double entry (and a tie after a
Speed doubler, MODERN only: abilities are off over the cable). It uses the turn order's link rule
(`hSerialConnectionStatus` decides which Game Boy reads the draw the other way round), so the two Game Boys of a cable
battle stay in step. The other way a cable battle can drift is state set by a hook that only one of the two load paths of
the same Pokémon reaches: see the arrived bits below.

## State

`wBattleWeather` is one byte of the reserved WRAM0 block (B9.3 declared it). It is cleared by `InitBattleVariables`.

| Bits | Meaning |
|------|---------|
| 0-2 | `WEATHER_NONE`, `_RAIN`, `_SUN`, `_SAND`, `_SNOW` |
| 3-5 | turns left (0-7) |
| 6 | tick pending: set at the start of a turn, cleared by the tick |
| 7 | SOLARBEAM skipped its charge this turn: the text is printed at the damage step (set in the damage step, read in the same move, cleared by the next tick at the latest) |

`wBattleGXFlags3` bits 0 and 1 (`BIT_BATTLE3_PLAYER_ARRIVED`, `BIT_BATTLE3_ENEMY_ARRIVED`) mark a side whose Pokémon came in
while the tick was pending: it takes no part in this tick, and a setter that came in that way gets one turn more. The byte
is cleared by `InitBattleVariables`, the bits at the start of each turn (before `MegaTurnStart`, so a Mega setter never reads
last turn's bit). It is a byte of its own because B9.10 (ANALYSTE, DELESTAGE...) and B9.14 need the free bits of
`wBattleGXFlags` and `wBattleGXFlags2`; the byte after it, `wBattleGXFlags4`, is reserved for B9.14.

Who sets a bit: the load hooks, `HOOK_WEATHER_LOADED_PLAYER` at the end of `LoadBattleMonFromParty` and
`HOOK_WEATHER_LOADED_ENEMY` at the end of both `LoadEnemyMonData` (single player) and `LoadEnemyMonFromParty` (link). The
invariant that keeps two Game Boys in step: every weather hook is reached by both load paths of the same Pokémon
(`LoadBattleMonFromParty` on its owner's Game Boy, `LoadEnemyMonFromParty` on the partner's). The enemy hook skips the bit
while `wFirstMonsNotOutYet` is set: the trainer AI's voluntary switch (`SwitchEnemyMon`) is not a replacement after a faint.

Every reader asks `GetEffectiveWeather`, which is `WEATHER_NONE` while either side's ability is CIEL GRIS. The tick reads the
raw byte, so the counter keeps running under a CIEL GRIS.

```mermaid
stateDiagram-v2
    [*] --> None
    None --> Active: move (both rule sets) or setter ability (MODERN)<br/>5 turns (6 for a setter that came in after a faint)
    Active --> Active: another weather: replaced, 5 turns again
    Active --> Active: the same weather by move: "Mais échoue!" (no animation)<br/>by ability: nothing
    Active --> Active: tick, turns - 1 > 0: "continues" text, animation, effects
    Active --> None: tick, turns - 1 = 0: "ends" text, no effect
    Active --> None: the battle ends (cleared at the next battle start)
```

The turn on which a move sets the weather already ticks, so a move gives **four** ticks with effects after the cast turn (the
cast turn's own tick prints "continues"), and the fifth tick prints the "ends" text. A setter ability that enters between turns
follows the same count; one that came in after a faint gets one more turn, because the tick of that turn is over. Test:
`b913_weather_moves.py` plays each move for six turns.

## The turn tick

Gen 1's loop has no end of turn: poison and Leech Seed run after each Pokémon's own move. The weather needs one place that
every turn reaches, including a turn cut short by a faint: the top of `MainInBattleLoop`, after its two "HP is 0" checks.

```mermaid
flowchart TD
    A[MainInBattleLoop: the two HP 0 checks] -->|a Pokemon at 0 HP| F[faint paths, replacement sent out<br/>WeatherLoaded* sets its 'arrived' bit if the tick is pending] --> A
    A --> T{"gxhook HOOK_WEATHER_TICK<br/>bit 6 set?"}
    T -->|no| Menu[battle menu]
    T -->|yes| K["clear bit 6, turns - 1<br/>0 left: 'ends' text, stop<br/>else 'continues' + the move's animation,<br/>then in Speed order, for each side that is alive and did not arrive this turn:<br/>sand 1/16, CUVETTE, CORPS GEL, PEAU SECHE, FORCE SOLEIL, HYDRATATION"]
    K -->|carry: a Pokemon fainted| A
    K --> Menu
    Menu --> S["WeatherTurnStart (replaces the call of MegaTurnStart):<br/>clear the two 'arrived' bits, MegaTurnStart, set bit 6"]
    S --> M[the moves, turn order] --> A
```

- **One tick per turn.** `WeatherTurnStart` runs once both moves are chosen (a switch, an item or a failed escape included).
  A cancelled menu loops back with the bit already clear. A Mega Evolution of the same turn happens first, so a Mega setter
  starts its weather before the tick is pending and gets its full count.
- **A faint during the tick** returns carry and the site jumps back to the top of the loop: the existing HP checks run the usual
  faint paths (EXP, replacement, victory, black-out), nothing new to write. A double KO takes the same path.
- **After the tick** `ReadPlayerMonCurHPAndStatus` copies the battle struct to the party struct, so sand, heals and the
  HYDRATATION cure survive a run, a switch, a Potion or the end of the battle (the loop's own copy runs before the tick).
- **Order** is Speed, with CHLOROPHYLLE, GLISSADE and BAIGNE SABLE doubling it in their weather (`WeatherEnemyFirst`); a tie
  is drawn 50/50.
- **Count.** Five turns with the cast turn counted: four ticks with effects, the fifth prints the "ends" text, as in Gen 3-9.
  The cast turn's own tick prints "continues".
- **Sand among the residuals.** In GX poison, burn, Leech Seed and RESTES run after each Pokémon's own move, the weather at
  the end of the turn. Crystal does the same for poison, burn and Leech Seed; it differs for RESTES, which comes after the
  weather there (`HandleBetweenTurnEffects`: Future Sight, weather, wrap, Perish Song, Leftovers) and before it here. A
  deliberate choice: the heal is not part of the weather.
- **Cosmetic deviation.** After a faint, the replacement is out before the "continues" text, not after as in the latest games.
  The damage and the count are exact.

## What a weather does

| Effect | Rain | Sun | Sand | Snow |
|--------|------|-----|------|------|
| Water moves | x1.5 | x0.5 | | |
| Fire moves | x0.5 | x1.5 | | |
| SOLARBEAM | x0.5 | no charge turn | x0.5 | x0.5 |
| THUNDER | never misses | accuracy 50 % instead of 70 % (x5/7 after the stages) | | |
| BLIZZARD | | | | never misses |
| freezing | | impossible | | |
| tick | | | 1/16 to all but Rock, Ground, Steel, a Pokémon underground (CREUSER) and the abilities VOILE SABLE, BAIGNE SABLE, FORCE SABLE, ENVELOPE (ENVELOCAPE), GARDE MAGIK | none (Gen 9) |
| stat | | | Rock: special defence x1.5 (the Special under GEN 1 rules) | Ice: Defense x1.5 |

Where each one is applied (every site is one `gxhook`):

| Hook | Site | What |
|------|------|------|
| `HOOK_WEATHER_DAMAGE` | `AdjustDamageForMoveType`, before `HOOK_HELD_DAMAGE` | `wDamage` x3/2 or x1/2 (`HeldMulDamage`), SOLARBEAM x1/2, FORCE SABLE x13/10 |
| `HOOK_WEATHER_ACCURACY` | `MoveHitTest`, after `HOOK_HELD_ACCURACY` | carry = never misses (the roll is skipped, after the Fly / Dig test); THUNDER in the sun scales `b` by 5/7 (`WeatherScaleE`: the base becomes 50 instead of 70 after the stages; a +2 accuracy stage, capped at 255 by `CalcHitChance`, gives 71 % where the games give 83 %); VOILE SABLE and RIDEAU NEIGE of the target x0.8 |
| `HOOK_WEATHER_STATS` | `.scaleStats` of `GetDamageVarsFor{Player,Enemy}Attack` | bc (defender) x3/2 for Rock / Ice; FORCE SOLEIL copies the special attack x3/2 into `hProduct + 2` and returns hl there; capped at 1023 (10 bits) |
| `HOOK_WEATHER_CHARGE` | `CheckIf{Player,Enemy}NeedsToChargeUp` | carry = SOLARBEAM in the sun: the site goes to `...CanExecuteMove`, sets bit 7, the text comes at the damage step so it prints after "X lance LANCE-SOLEIL!" |
| `HOOK_WEATHER_FREEZE` | `.freeze1`, `.freeze2` of `FreezeBurnParalyzeEffect` | carry = no freezing in the sun |

The weather modifies the stat or the damage like the latest games (stat for Rock / Ice, damage for Fire / Water), not both.
FORCE SOLEIL is a stat boost, so it multiplies the special attack before the formula's 10-bit scaling.

## The abilities (MODERN)

The 15 abilities of stage III (97-111, `ABILITIES_STAGE` 3):

| Ability | Effect |
|---------|--------|
| SECHERESSE, CRACHIN, SABLE VOLANT | on entry: sun, rain, sand for five turns; a weather that is already on stays untouched (Gen 6+); at the battle start the faster side acts first, so the slower setter's weather stays |
| CIEL GRIS | on entry: "Les effets de la météo s'effacent."; while it is out the weather has no effect, for both sides |
| CHLOROPHYLLE, GLISSADE, BAIGNE SABLE | Speed x2 in the sun, rain, sand: the tick order, the entry order and the turn order |
| CUVETTE | rain: heals 1/16 at the tick |
| CORPS GEL | snow: heals 1/16 |
| PEAU SECHE | rain: heals 1/8; sun: loses 1/8 (the sand hurts it as usual) |
| FORCE SOLEIL | sun: special attack x1.5, loses 1/8 at the tick |
| HYDRATATION | rain: the status is cured at the tick |
| FEUILLE GARDE | sun: no status effect (sleep, poison, burn, paralysis), Rest fails |
| VOILE SABLE | sand: the foe's accuracy x0.8; no sand damage |
| RIDEAU NEIGE | snow: the foe's accuracy x0.8 |
| FORCE SABLE | sand: Rock, Ground and Steel moves x1.3; no sand damage |

The setters work by entry (`AbilityEntryEffect` calls `WeatherEntryAbility`), by a send-out after a faint (the arrived bit adds
one turn: the tick of that turn is over), by CALQUE and by the Mega Evolutions that change the ability (DRACAUFEU Y SECHERESSE,
TYRANOCIF SABLE VOLANT; `AbilityMega_` goes through `AbilityEntry`). There is no snow setter in the list: snow comes from
CHUTE NEIGE only (as in the design, W1).

The Speed doublers are a case of `AbilityEffectiveSpeed` (B9.10's routine for PIED VELOCE and DELESTAGE), so one comparison of both
sides' effective Speeds serves every ability: `HeldQuickClaw`'s "no claw decides" path calls `AbilitySpeedOrder` (1 the player first,
2 the enemy, 0 the Battle Core's stat comparison when no ability changed a Speed), a tie of the effective Speeds is drawn by
`WeatherEnemyFirst`; `WeatherSpeedOf` (the tick order, the double entry) calls `AbilityEffectiveSpeed` too. Chaining two routines that
each compare one side's factor against the other's raw Speed would order CHLOROPHYLLE against DELESTAGE wrongly (120 against 200
instead of 240 against 200).

FEUILLE GARDE is conditional on the sun, so it is not a row of `AbilityEffectRules`: `AbilityCanInflict`, `AbilityEffectBlocked`
and the Rest path ask `WeatherSunActive`.

## Texts

French, from Crystal FR where it exists (each line is 18 tiles or fewer, `make check`); the snow lines are GX's.

| When | Text |
|------|------|
| rain starts, continues, ends | "Une forte pluie / commence!", "La pluie continue / de tomber.", "La pluie s'est / arrêtée." |
| sun | "Le soleil brille!", "Les rayons sont / puissants.", "Les rayons / disparaissent." |
| sand | "Une TEMPETE de / SABLE se prépare!", "La TEMPETE de / SABLE fait rage.", "La TEMPETE de / SABLE se calme." |
| snow | "Il commence à / neiger!", "La neige continue / de tomber.", "La neige s'est / arrêtée." |
| sand damage | "La TEMPETE de / SABLE touche / <USER>" (no "!": 18 tiles before the arrow with the longest name) |
| FORCE SOLEIL, PEAU SECHE loss | "<USER> / perd des PV!" |
| CIEL GRIS | the announce, then "Les effets de la / météo s'effacent." |
| SOLARBEAM in the sun | "<USER> / rayonne!" (the charge text of the move: the hit follows at once) |
| the same weather again | "Mais échoue!" |

The "continues" text is followed by the move's animation on the player's side, in the colours of its type (the palette is
read from the last move of the side of `hWhoseTurn`, so `WeatherPlayAnimation` writes `wPlayerMoveType` for the call and puts
it back). With animations off the engine plays none.

## The trainer AI

`HOOK_WEATHER_AI` adds to layer 4's score for the move (`trainer_ai.asm`, after `AISmartMoveAdjustment`): +10 (useless) for a
weather move whose weather is already on, +1 for a Fire move in the rain or a Water move in the sun, -1 for SOLARBEAM in the
sun, THUNDER in the rain, BLIZZARD in the snow. `WEATHER_EFFECT` is also stepped over in layer 3's type-effectiveness pass
(the type of a weather move is not an effectiveness) and neutral in the status-move pass of layer 4. The AI does not plan
weather for its team.

## Hook sites and cost

| Item | Cost |
|------|------|
| Battle Core (`$0f`) | 686 -> 651 bytes free (-35, measured on the tree with B9.8, B9.9 and B9.12): the sites in `core.asm` (tick, two charge sites, two stats sites, damage, accuracy, two loads); the `MegaTurnStart` call became the `WeatherTurnStart` call (same size) |
| ROM0 | 302 free, unchanged |
| `"Held Items"` section | now `$1eab` bytes (the stage III data and descriptions are built since `ABILITIES_STAGE` is 3) |
| Battle Core (`$0f`), review fixes | 651 -> 649 bytes free: `HOOK_WEATHER_LOADED_ENEMY` on `LoadEnemyMonFromParty` (2 bytes) |
| WRAM | `wBattleWeather` (declared by B9.3), `wBattleGXFlags3` (and `wBattleGXFlags4`, reserved for B9.14), 2 of the 5 free bytes after `wBattleWeather` |

## Deviations and choices

- **SOLARBEAM text.** Crystal prints nothing when the sun skips the charge. GX reuses the charge text ("rayonne!") after the
  move's name so that the skip is visible.
- **Confusion self-hit in the snow** (known, accepted). The self-hit copies the user's Defense into the foe's slot, so
  `HOOK_WEATHER_STATS` checks the foe's type for Ice: a non-Ice Pokémon confused in snow against an Ice foe gets Defense x1.5
  against itself, and the reverse. Skipping it would cost Battle Core bytes for a case with no real effect.
- **FEUILLE GARDE** has its own checks rather than rows in `AbilityEffectRules`.
- **No weather animation on the field**, no HUD icon (Crystal has none).

## Tests

`tools/gx/tests/weather/`, with `tools/gx/weather_battle.py` (`WeatherRun`, the ability runner plus the weather byte):

| Test | What |
|------|------|
| `b913_weather_moves.py` | each move, each side, wild and trainer, both rule sets; the same weather fails, another replaces; the duration; `InitBattleVariables` |
| `b913_weather_damage.py` | whole turns (Fire / Water, Rock and Ice stats, SOLARBEAM, freeze) and the hook routines one by one with exact values |
| `b913_weather_abilities.py` | the setters, the tick effects and immunities, the Speed doublers, FEUILLE GARDE, CIEL GRIS |
| `b913_tick_faint.py` | a faint by a move and by the sand, the replacement, the end of a wild battle, a cancelled menu, a double KO |
| `b913_review_fixes.py` | the review fixes: both Game Boys' view of a replacement after a faint (same bit, same HP), the sync of the tick's effects to the party struct, the AI's switch, `wBattleGXFlags3`, the stale bit before a Mega setter, the drawn tie, THUNDER in the sun |
| `b913_gen1_link.py` | the routines with `wLinkState` battling: moves and effects on moves work, abilities do nothing, the tie rule of the two clocks |
| `b913_texts.py` | contact sheets in `~/Images/pokemon-gx-tests/b913/` (look at them) |
| `trainer-ai/b913_ai_weather.py` | `WeatherAI` and the choice of the move |

What is not scripted: a full Colosseum replay against a scripted partner (`b99_link_battle.py`'s partner plays no weather
move, and its replay is not frame-exact with a second emulator). Instead the two load paths of the same Pokémon are run one
after the other on one emulator (`b913_review_fixes.py`), together with the routines called with `wLinkState` battling
(`b913_gen1_link.py`). The invariant they check: every weather hook is reached by both load paths of the same Pokémon
(`LoadBattleMonFromParty` on one Game Boy, `LoadEnemyMonFromParty` on the other).
