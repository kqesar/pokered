# Held items in battle (Batch 9, step B9.5)

A Pokémon holds one item (byte 24 of its struct, [save-v5.md](save-v5.md)). B9.5 makes the item **do something in
battle**: 21 of the 24 items of [the plan's list](batch9-plan.md#the-list) act here (GRELOT ZEN and PIERRE STASE act outside
battle, B9.6; ECAILLE DRACO does nothing). It also decides **who holds what**: wild
Pokémon roll an item, bosses hold a fixed one, a caught Pokémon keeps its item, and an eaten berry is gone.

Plan and decisions: [batch9-plan.md](batch9-plan.md) (D3 rules, D6 bosses). Hook mechanism: [hooks.md](hooks.md).
Code: `engine/battle/held_items.asm`, `data/text/text_gx_items.asm`, `data/pokemon/wild_items.asm`,
`data/trainers/boss_items.asm`, `engine/pokemon/new_mon_item.asm`.

## Architecture

The Battle Core (bank `$0f`, pinned) only carries `gxhook HOOK_HELD_*` sites, 2 bytes each. Every routine lives in the
floating section `"Held Items"` and is reached through [`rst $30`](hooks.md). The item of each active Pokémon is cached at
send-out, so a hook reads one byte of WRAM instead of finding the party slot.

```mermaid
flowchart LR
    subgraph core [Battle Core, bank 0f]
      S1[LoadBattleMonFromParty]
      S2[LoadEnemyMonData]
      S3[MainInBattleLoop speed compare]
      S4[MoveHitTest, crit tests]
      S5[AdjustDamageForMoveType]
      S6[ApplyDamageTo...Pokemon]
      S7[after DisplayEffectiveness]
      S8[HandlePoisonBurnLeechSeed]
      S9[TryRunningFromBattle]
      S10[TrainerBattleVictory]
    end
    S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 -->|gxhook, 2 bytes| D[GXHookDispatch ROM0]
    D --> H[Held Items section<br/>HeldItemsActive first]
    H -->|wLinkState = battling| X[return at once: no effect]
    H --> C[(wBattleMonItem<br/>wEnemyMonItem<br/>wBattleGXFlags)]
    X2[experience.asm: OEUF CHANCE] -->|gxhook| D
```

- **Cache.** `HOOK_HELD_LOAD_PLAYER` (end of `LoadBattleMonFromParty`) copies the struct's item into `wBattleMonItem` and
  sets bit `BIT_BATTLE_AMULET_COIN` of `wBattleGXFlags` if it is PIECE RUNE (any Pokémon sent out in the battle counts: the
  flag is cleared by `InitBattleVariables`). `HOOK_HELD_LOAD_ENEMY` fills `wEnemyMonItem` (below). Both are reloaded at each
  send-out, so a switch changes the holder.
- **Side.** `hWhoseTurn` is the mover (0 player, 1 enemy). A routine that must name the other holder in a text flips
  `hWhoseTurn` for the print (`<USER>` follows it), then puts it back.
- **Defensive reads.** Items are compared by exact equality with a constant. A byte that is no held item (a hacked save, a
  future item) matches nothing and does nothing (review M4); `b95_battle_items.py` plays five junk bytes on both sides.
- **Registers.** The `held_hook` macro wraps a routine so that `af`, `bc`, `de` and `hl` come back as the site had them; the
  hooks that return something (`HeldAccuracy`, `HeldCritBonus`, `HeldCritGen1`, `HeldQuickClaw`, `HeldEscape`,
  `HeldLuckyEgg`) are written by hand and document what they keep in `constants/gx_hook_constants.asm`.
- **Randomness.** The draws (BANDEAU, ROCHE ROYALE, VIVE GRIFFE) go through `HOOK_BATTLE_RANDOM`, as in B9.2.

### No effect in a link battle, both rule sets otherwise

Every hook starts with `HeldItemsActive` (zero when `wLinkState` is `LINK_STATE_BATTLING`) and returns. Both Game Boys
therefore compute the same battle as in 8.0 (the cable protocol of B9.9 sends the item, the ball and the ability of each Pokémon, never their effect: [link-protocol.md](link-protocol.md)). Outside a link battle the items work under
GEN 1 **and** MODERN rules (D3), with the formula of the rule set where they differ:

| Hook | GEN 1 | MODERN |
|------|-------|--------|
| Critical stage items | the threshold `b` of `CriticalHitTest` doubles per stage, capped at 255 | `ModernCriticalHitTest` adds the stages to its stage |
| Physical / special for MASSE OS and POUDRE METAL | by move type | by move (`SpecialMoveFlags`) |

## The effects

| Item | Hook | What it does | Note |
|------|------|--------------|------|
| RESTES | end of turn | +1/16 max HP (floor, at least 1), only if hurt, once per turn | the holder's own turn |
| BAIE, BAIE DOREE | end of turn | at half HP or less: +10 / +30 HP, eaten | checked for both Pokémon after each mover, so a hit Pokémon eats at once |
| BAIE MIRACLE | end of turn | cures any status and confusion, eaten | the stats are recomputed as Crystal does (`CalculateModifiedStats`, then the player's badge boosts), not shifted: a shift is wrong after a stat move |
| BANDEAU | survive | a hit that would faint leaves 1 HP, 26/256 | text "protégé par" |
| VIVE GRIFFE | speed compare | 51/256: moves first inside its priority | both rolling cancels out |
| LENTILSCOPE | critical | +1 stage | |
| POING CHANCE, BATON | critical | +2 stages for CHANSEY, FARFETCH'D | |
| POUDRE CLAIRE | accuracy | the foe's accuracy x (1 - 1/16 - 1/32), 255 becomes 233 | |
| CEINTURE PRO | damage | x6/5 on a super-effective hit | after STAB and the type chart |
| PEAU METAL | damage | x6/5 for a Steel move | |
| ORBE VIE | damage, after damage | x13/10, then the holder loses 1/10 max HP | once per move (the last hit of a multi-hit move, or the KO; also with AMOUR FILIAL's second hit); none for SANS LIMITE when the move has a secondary effect it removed (Gen 5+), none for GARDE MAGIK |
| GRELOT COQUE | after damage | heals 1/8 of the damage dealt | once per move, from the damage of all the hits (Gen 4+) |
| ROCHE ROYALE | after damage | 26/256: the target flinches | not if the move can already flinch, not if the target fainted |
| BALLE LUMIERE | damage | x2 for PIKACHU, any move | stands for "Attack and Sp. Atk x2" |
| MASSE OS | damage | x2 for CUBONE and MAROWAK, physical moves | |
| POUDRE METAL | damage | /2 for a DITTO that is hit by a physical move | "not transformed" is implicit: a Transformed DITTO has another species |
| OEUF CHANCE | experience | x1.5 for the Pokémon that holds it | stacks after the alpha boost |
| PIECE RUNE | prize | x2 prize money if the holder was ever sent out | |
| BOULE FUMEE | escape | the holder's side always escapes a wild battle | |

Lot 14i adds Crystal's nine type boosters (x11/10 for a move of their type) and six single-status berries to the same hooks: [johto-items.md](johto-items.md#effects).

The damage multipliers are applied at the end of `AdjustDamageForMoveType`, **before** `RandomizeDamage`: the 217-255
roll comes after the item, as for the type chart. The exact factor is therefore only observable up to the roll's rounding
(`b95_battle_items.py` allows 3 points on a base of at least 30).

The texts use Crystal's French where a line exists (`RecoveredUsingText` for RESTES, the berries and BAIE MIRACLE,
`HungOnText`); VIVE GRIFFE has the plan's text, and GRELOT COQUE "NOM de / <USER> / rend des PV!". `<USER>` is up to 17 tiles
(a 10-letter enemy name and " ennemi": RHINOFEROS, FLORIZARRE, RHINASTOKE, TENTACRUEL, DRACOLOSSE), so it never shares a row with
a colon or a word, and `check_text.py` counts it (and `<TARGET>`) at 17 (review M1; four older `<TARGET>!` texts, kept identical to 8.0 for b92, are in `check_text_baseline.txt`).

### What is consumed, and what comes back

| Holder | Eaten berry |
|--------|-------------|
| the player's Pokémon | gone for good: the party struct is cleared too (Gen 2 rule, plan "Used-up items") |
| a trainer's Pokémon | gone from the enemy party for this battle; `ReadTrainer` rebuilds the party at the next fight |
| a wild Pokémon | gone from the cache: a capture then finds none |

## Who holds what

### Wild Pokémon

`HOOK_HELD_LOAD_ENEMY` runs at every wild send-out of a non-Transformed Pokémon. `WildHeldItems`
(`data/pokemon/wild_items.asm`, 2 bytes per species index, **generated by `tools/gx/gen_wild_items.py`**) holds a common
and a rare item:

```
one Random draw  d:   d < 128           -> the common item  (50 %)
                      128 <= d < 141    -> the rare item     (5 %)
                      otherwise         -> none
common == rare (RONFLEX, GOINFREX: RESTES, MEW: BAIE MIRACLE) -> always, no draw
```

The table is the plan's ([Wild holds](batch9-plan.md)), taken from PokeAPI `pokemon_items.csv` (commit `2829e849`) and
reduced to the items that exist in GX: 42 species. The rates (50 % / 5 %) are D5's Gen 3+ ones; Crystal's are 23 % / 2 %. A Transformed enemy (the DITTO of a catch) keeps what it had; a Pokémon
loaded outside a battle (a gift sent to a box) holds nothing. A catch keeps the item: `GetNewMonItem`
(`engine/pokemon/new_mon_item.asm`) returns `wEnemyMonItem` for `NEW_MON_CAUGHT`, whether the capture goes to the party
(`AddPartyMon`) or to a box (`SendNewMonToBox`: the box struct gets it). A berry eaten before the catch is not given back.

The two band widths are the constants `HELD_WILD_COMMON_RATE` and `HELD_WILD_RARE_RATE`. **B9.10 hand-off:** OEIL COMPOSE
on the lead is 60 % / 20 % under MODERN, which is cumulative thresholds 153 and 204: read the lead's ability in
`HeldWildRoll` and pick the constants.

### Bosses

**Lot 11.2:** the items below are the item field of the boss parties' records in `data/trainers/parties.asm`
([trainers.md](trainers.md)); `boss_items.asm`, its generator and `FindBossItem` are gone. `ReadTrainer` stages the item in
`wTrainerMonItem` and `GetNewMonItem` returns it for `NEW_MON_BOSS` and `NEW_MON_TRAINER`. As before (and as the next lines say for
the old table), the item is
in the enemy party struct before the battle and `HeldLoadEnemy` only copies it. D6 rules:

- first run of a gym leader: only the strongest Pokémon (highest level, the last on a tie) holds an item;
- the rival: nothing before the Silph Co. fight, then the strongest;
- Giovanni, the Elite Four, the Champion and every rematch: the whole team, never twice the same item in a party;
- species items first (PIKACHU BALLE LUMIERE, CUBONE and MAROWAK MASSE OS, CHANSEY POING CHANCE, FARFETCH'D BATON, DITTO
  POUDRE METAL, Steel types PEAU METAL, SNORLAX RESTES), then a fixed rotation.

164 Pokémon hold an item (152 before Jessie and James, B10.3: their 4 parties of 3 hold one each, by hand in `gen_boss_items.py`; MIAOUSS holds PIECE RUNE). (The ghost MAROWAK of the Pokémon Tower rolls MASSE OS like any wild MAROWAK: kept.) Any other trainer holds nothing, and a boss party with no record (a number without a row) gets 0.

### Mirror match (review N4)

The post-game mirror match copies the player's party: species, levels, moves and natures. **Decision: it copies the held
item too.** A mirror is meant to be the player's own build, so a LIFE_ORB or a FOCUS_BAND must face its twin (the match is
fair and the player cannot be surprised by an item they do not have). The alternative, copying nothing, makes the mirror
easier than the player's own team for any build that depends on an item. The enemy party is a throwaway copy: a berry eaten
in the fight never touches the player's party. `generated_trainers.asm` copies byte 24 together with the nature byte
(`ASSERT MON_ITEM == MON_NATURE + 1`); random trainers hold nothing.

## Budget (measured)

| Region | Before | After | Delta |
|--------|--------|-------|-------|
| Battle Core `$0f` | 773 free | 734 free | **-39** (14 sites; the plan allowed about -150) |
| ROM0 | 307 free | 307 free | 0 |
| `$15` (`experience.asm`) | | | +5 (a hook site and a call) |
| Floating ROMX | | | `"Held Items"` 2 061 B (the wild table is 392 of them); `"New Mon GX"` is 580 B (the boss table and `FindBossItem` are new in it) |
| WRAM | `wBattleMonItem`, `wEnemyMonItem`, `wBattleGXFlags` bit 4 (B9.3's bytes) | | 0 new |

## Tests

`tools/gx/tests/held-items/` (the debug ROM, copied out of the repository; shared scaffolding: `tools/gx/held_battle.py`,
which forces `BattleRandom` draws by the site that made them):

| Script | What it checks |
|--------|----------------|
| `b95_battle_items.py` | one scripted battle per item: both sides, wild and trainer, both rule sets. Damage items compare the same turn with and without the item (the other draws follow a fixed sequence); RESTES, berries, BAIE MIRACLE (status, Speed, Attack), BANDEAU and ROCHE ROYALE with forced draws; junk item bytes; the sites reach their hooks; BOULE FUMEE, PIECE RUNE and OEUF CHANCE through a real battle |
| `b95_unit_hooks.py` | each routine called alone (`gx.call`): accuracy, critical bonus and GEN 1 threshold, VIVE GRIFFE draws, escape, OEUF CHANCE per slot, PIECE RUNE flag and prize; and every hook inert in a link battle |
| `b95_wild_items.py` | table = the plan's; all 256 draws for five species give exactly 128 / 13 / 115; sure items; a real RONFLEX encounter; Transformed; a capture keeps the item (party and box) |
| `b9f_once_per_move.py` | final review: ORBE VIE and GRELOT COQUE act once per move (single hit, DOUBLE KICK, FURY ATTACK, TWINEEDLE, AMOUR FILIAL, KO on the first and on the last hit, both sides, wild and trainer); SANS LIMITE cancels the recoil of a move with a secondary effect |
| `b95_boss_items.py` | table rules (D6), `ReadTrainer` of every boss party twice, `FindBossItem` edge cases, a boss sent out, the mirror match copies the items |

A link battle cannot be played in the harness (a turn waits for the other Game Boy), so the "link off" guarantee is the
`HeldItemsActive` test of every hook, called one by one with items on both sides.

## Known limits (review nits, kept on purpose)

- **VIVE GRIFFE** rolls only for a side that uses a move (not after a switch or an item, not trapped, recharging, or asleep or
  frozen under GEN 1: `HeldWillMove`). A trainer AI that uses an item after the order is decided cannot be known there.
- **BANDEAU against an OHKO move** clears the OHKO text; it prints its own text before the HP bar moves (Crystal prints after).
- **ROCHE ROYALE** does not flinch through a substitute. It does not clear Hyper Beam recharge (a Gen 1 quirk of the game's own
  flinch effect).
- **Once per move** (`HeldMoveEnded`). The after-damage hook runs after every hit, and on the first hit the multi-hit state is not set
  yet (`AlwaysHappenSideEffects` comes later), so the routine asks whether the move will go on: a vanilla multi-hit move (two to five
  hits, DOUBLE KICK, TWINEEDLE by its number, as the first hit rewrites its effect byte) or a hit AMOUR FILIAL doubles
  (`ParentalBondWillDouble`). It ends on the last hit or on the KO. GRELOT COQUE adds the hits: the damage is rolled once, so
  `wDamage` times the hits so far, and AMOUR FILIAL's second hit is a quarter of the first, so `wDamage` x 5 (within 1 HP of
  the exact sum).
- **GRELOT COQUE** heals 1/8 of the damage dealt even if a substitute took the hit and had less left. **ORBE VIE** prints its recoil
  text for an Explosion user that is about to faint. **CEINTURE PRO** reads `wDamageMultipliers`, which keeps only the last
  matching type of a dual-type pair (a vanilla behaviour): a x2 and x1/2 pair can get the bonus, as the "super efficace" text does.
- **Caches in a link battle.** `wBattleMonItem` / `wEnemyMonItem` keep the last single-player battle's items there (no hook runs).
  B9.8 and B9.9 code must not read them in a link battle. Do not clear them in `InitBattleVariables`: `InitWildBattle` rolls the
  wild item before it.
- A damage above $ffff (an OHKO move scaled by an item) saturates at $ffff.
