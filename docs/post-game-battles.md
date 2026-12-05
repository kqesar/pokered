# Post-game battles

Roadmap step G8. Two NPCs in the **Indigo Plateau lobby** (PLATEAU INDIGO) offer extra battles once the
player has entered the Hall of Fame (`EVENT_BEAT_ELITE_FOUR`); before that they send
the player to the League.

| NPC | Battle |
|-----|--------|
| Battle maniac (the FAN DE COMBAT, Cooltrainer sprite, 14, 9) | a **random trainer**: Cooltrainer ♂ / ♀, Black Belt or Psychic, with 6 different species drawn from `RandomTrainerPool` (every species that does not evolve, legendaries excluded: 88 species), at the level of the player's best Pokémon minus 0-3 |
| Prof. Oak (PROF. CHEN, 2, 10) | the **mirror match**: Oak uses the player's party, same species, levels and moves |

Both can be repeated as often as wanted; prize money follows the levels as usual.

## How it works

```mermaid
flowchart LR
    npc[lobby NPC text_asm] -->|wTrainerClass = class + wCurOpponent = marker,<br/>wTrainerNo = RANDOM / MIRROR| ow[overworld loop starts the battle]
    ow --> rt[ReadTrainer]
    rt -->|wTrainerNo >= $f0| gen[ReadGeneratedTrainer<br/>engine/battle/generated_trainers.asm]
    gen -->|AddPartyMon x 6| fin[ReadTrainer.FinishUp: prize money]
```

- Trainer numbers `$f0` (`RANDOM_TRAINER_NO`) and `$f1` (`MIRROR_TRAINER_NO`) are never
  used by a class's party list, so `ReadTrainer` sends them to the generator before it
  looks at the class data. Any class can use them.
- Random parties re-draw a species already in the team; the pool comes from
  `tools/gx/gen_random_pool.py` (re-run it if species or evolutions change).
- The mirror copies the moves and their PP into the enemy structs after
  `AddPartyMon`; DVs stay the trainer default, as for every trainer. The **nature** is the player's Pokémon's,
  copied after `AddPartyMon` gave the copy a trainer's hash nature ([natures.md](natures.md#natures-in-the-stats)); the EVs stay 0.
- These battles have no trainer header, so `EndTrainerBattle` never runs: the lobby's
  map script clears `BIT_PRINT_END_BATTLE_TEXT` / `BIT_TALKED_TO_TRAINER` once the
  player is back on the map.
- The trainer AI applies: Cooltrainers and Oak use the smart layers ([trainer-ai.md](trainer-ai.md)).

## Test

`tools/gx/tests/post-game-battles/g8_post_game_battles.py` (video): two random trainers (6 different pool
species at levels 97-100 for a level-100 party, flags cleared afterwards) and the
mirror match (same species, levels and moves).

## After the Johto League (Lot 16a)

The seven gym leaders' rematch (B5.12) needs the **Johto** League in the debug ROM (`CheckKantoRematch`; the release keeps the Kanto League until Lot 16), and Giovanni's
rematch, which starts his departure, still comes after the Kanto League: [johto-league.md](johto-league.md#the-other-seven-kanto-leaders).
