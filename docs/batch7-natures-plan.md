# Batch 7 — Natures and modern EVs (plan)

Status: **validated by the user (decisions of 2026-11-29; Q2, Q4, Q5 answered, the other open questions follow
the recommendation); built through B7.7.** This page is the design and the reasoning; what the code does today,
and where it differs from this plan, is [natures.md](natures.md). The decisions and the status table are in [next-batch-plan.md](next-batch-plan.md#batch-7-validated-2026-11-29)
(step B7.0), where the status of each step is kept up to date. Origin: round-1 proposals #9 (natures) and #12 (modern EVs), "Natures: 3 options"
table, **option b** chosen by the user on 2026-11-29: the Stat Exp (5 × 2 bytes per Pokémon) become
Gen 3-style EVs (1 byte per stat), and a freed byte holds a nature drawn at random.

Linked from [next-batch-plan.md](next-batch-plan.md) and [next-ideas.md](next-ideas.md).

Read with: [special-split.md](special-split.md) (Sp. Atk / Sp. Def share the Special DV and stat
exp today), [status-screen.md](status-screen.md) (DV panel), [happiness.md](happiness.md#version-scheme)
(save versions, `UpgradeGXSave`), [breeding.md](breeding.md) (save v3 extension block, eggs),
[mega-evolution.md](mega-evolution.md) (`CalcStat` on the form's base stats).

## Decisions

| Topic | Choice | Who |
|-------|--------|-----|
| Natures | option b: stored nature byte, room made by modern EVs; save v4 with migration | **user, 2026-11-29** |
| The natures | exactly the **25 natures of the modern games**, official French names, Gen 3+ effects (+10 % / −10 %, 5 neutral); no invented nature | **user, 2026-11-29** |
| Order | Batch 7 comes **after the whole of Batch 6** (B6.6 breeding, B6.7 hatching, B6.8 follower, B6.9). The migration therefore covers eggs and both Day Care slots, and the Everstone nature inheritance is added to breeding inside Batch 7 (B7.7) | **user, 2026-11-29** |
| Number of EVs | 6 (HP, Atk, Def, Spe, SpA, SpD), 1 byte each, caps 252 per stat / 510 total | proposed, [Q1](#9-open-questions) |
| EV display | DV panel becomes a DV / EV panel with the total | **user, 2026-11-29** |
| Nature display | last row of the stats box on page 1, raised stat label in red, lowered in blue | proposed, [Q3](#9-open-questions) |
| Vitamins | +10 EVs, cap 252 per stat (Gen 8+), within 510; new ZINC for Sp. Def | **user, 2026-11-29** |
| Existing Pokémon | EVs converted so that every stat keeps its stat-exp bonus exactly; nature derived from DVs + OT ID | **user, 2026-11-29** |
| Trainer Pokémon | 0 EVs (as 0 stat exp today), nature from a deterministic hash of the trainer and slot | proposed, [Q6](#9-open-questions) |
| Everstone | PIERRE STASE given by the Day Care woman; the player picks which parent "holds" it at deposit; the egg always takes that parent's nature (Gen 6+ odds) | proposed, [Q7](#9-open-questions) |
| Link cable | Gen 1 wire format for the structs plus a GX side channel: lossless between v4 games, correct stat exp for Red / Blue / Yellow and older GX | proposed, [Q8](#9-open-questions) |
| Balance | modern EVs give the team fewer bonus stat points than Gen 1 stat exp (about +127 vs +378 at level 100) while trainers are unchanged: **accepted** as in the modern games, no compensation | **user, 2026-11-29** |
| Save safety | v4 file written at once after the migration (party first); main checksum keyed so older builds refuse a v4 file | proposed, [Q9](#9-open-questions), [Q10](#9-open-questions) |

---

## 1. Goal and player-visible result

Every Pokémon gets one of the 25 natures and trains its six stats separately, as in the games since
Ruby / Sapphire:

- **Natures.** Wild, gift, starter, traded, hatched: a random nature, shown on the status screen. A
  non-neutral nature raises one stat by 10 % and lowers another by 10 %; HP is never affected.
- **EVs.** Each defeated Pokémon gives its species' **EV yield** (1 to 3 points, in one to three
  stats) to every Pokémon that gains experience from it. A stat holds 0-252 EVs, a Pokémon 510 in
  total. 4 EVs = 1 stat point at level 100, as before (the stat-exp bonus already had that scale).
- **Vitamins** (PV PLUS, PROTEINE, FER, CARBONE, CALCIUM, new **ZINC**) add 10 EVs each.
- **Old saves** load: each Pokémon keeps its stats exactly (before the nature) and gets a nature.
- **Breeding** (Batch 6): an egg gets a random nature; with the **PIERRE STASE** (Everstone), the
  nature of the parent that "holds" it.

### Status screen, page 1 (MODERNE rules)

```
 ┌───────┐              ♀★     row 0: gender / shiny (B6.2)
 │       │ BULBIZARRE           row 1: name,
 │ (pic) │      :L50            level, HP bar,
 │       │ PV ██████            status: unchanged
 │       │    123/150
 │№.001  │ STATUT/OK
┌────────┐ ┌──────────┐
│        │ │TYPE1/    │
│FOR  120│ │ PLANTE   │         TIMIDE (+VIT, -FOR): FOR label in blue
│DEF   95│ │TYPE2/    │
│VIT  140│ │ POISON   │         VIT label in red
│A.SP  70│ │№ID/      │         the other labels and values: unchanged
│D.SP  80│ │ 12345    │
│        │ │DO/       │
│TIMIDE  │ │ RED      │         new: the nature, row 16 of the stats box
└────────┘ └──────────┘
```

- The nature sits in the free last row of the stats box (8 columns; the longest French names have
  7 letters), next to the stats it changes.
- **Colours** follow Sword / Shield and Scarlet / Violet: the label of the raised stat in red, the
  lowered one in blue; nothing for a neutral nature. On CGB this costs two BG palettes (text colour
  red / blue on the box background) and a few entries of the status screen palette map
  (`SetPal_StatusScreen`, `W2_TilesetPaletteMap`).
- **GEN 1 rules** layout: today 4 stats on two rows each fill the box. Proposed: the same
  single-row layout as MODERNE (4 rows), which frees row 16 for the nature
  ([Q3](#9-open-questions)). The SPE row takes the Sp. Atk colour (Gen 1's Special is computed
  as Sp. Atk); a Sp. Def change is not visible in that mode.
- Names in **capitals without accents**, as every label of the French ROM ([french.md](french.md):
  no upper-case accents). Mixed case (`Timide`, `Assuré`) is possible with the existing lower-case
  accents, but clashes with the other labels.

### DV / EV panel (SELECT on page 1)

```
┌──────────────────┐
│      DV    EV    │
│ PV   11     4    │
│ FOR   9     0    │
│ DEF  14   252    │
│ VIT   5     0    │
│ A.SP  7   252    │
│ D.SP  7     2    │
│ TOTAL     510    │
└──────────────────┘
```

The panel keeps its frame (rows 8-17). One Special DV, so A.SP and D.SP show the same DV. The user
removed the raw stat exp from this panel in Batch 3 (0-65 535 numbers, of no use); EVs are another
matter: 0-252 values that a player trains on purpose and that every modern guide quotes. Showing
them is the proposal; DVs only, as today, is the alternative ([Q2](#9-open-questions)). The
palette map entries of the coloured labels must be reset while the panel covers them, and set
again when the boxes come back.

### The 25 natures

Index = the Gen 3+ internal order (personality mod 25 in the official games; also the order Poké
Transporter uses). Raised stat = index / 5, lowered = index mod 5, in the order Atk, Def, Spe,
SpA, SpD; equal means neutral. Names checked on [Poképédia](https://www.pokepedia.fr/Nature).

| # | French (screen) | French | English | + | − |
|---|-----------------|--------|---------|---|---|
| 0 | HARDI | Hardi | Hardy | — | — |
| 1 | SOLO | Solo | Lonely | FOR | DEF |
| 2 | BRAVE | Brave | Brave | FOR | VIT |
| 3 | RIGIDE | Rigide | Adamant | FOR | A.SP |
| 4 | MAUVAIS | Mauvais | Naughty | FOR | D.SP |
| 5 | ASSURE | Assuré | Bold | DEF | FOR |
| 6 | DOCILE | Docile | Docile | — | — |
| 7 | RELAX | Relax | Relaxed | DEF | VIT |
| 8 | MALIN | Malin | Impish | DEF | A.SP |
| 9 | LACHE | Lâche | Lax | DEF | D.SP |
| 10 | TIMIDE | Timide | Timid | VIT | FOR |
| 11 | PRESSE | Pressé | Hasty | VIT | DEF |
| 12 | SERIEUX | Sérieux | Serious | — | — |
| 13 | JOVIAL | Jovial | Jolly | VIT | A.SP |
| 14 | NAIF | Naïf | Naive | VIT | D.SP |
| 15 | MODESTE | Modeste | Modest | A.SP | FOR |
| 16 | DOUX | Doux | Mild | A.SP | DEF |
| 17 | DISCRET | Discret | Quiet | A.SP | VIT |
| 18 | PUDIQUE | Pudique | Bashful | — | — |
| 19 | FOUFOU | Foufou | Rash | A.SP | D.SP |
| 20 | CALME | Calme | Calm | D.SP | FOR |
| 21 | GENTIL | Gentil | Gentle | D.SP | DEF |
| 22 | MALPOLI | Malpoli | Sassy | D.SP | VIT |
| 23 | PRUDENT | Prudent | Careful | D.SP | A.SP |
| 24 | BIZARRE | Bizarre | Quirky | — | — |

---

## 2. Data layout

### Struct change

Only the 10 stat-exp bytes change. Everything else keeps its offset, and the box (33 bytes) and
party (44 bytes) structs keep their size: the SRAM layout, the PC, the Day Care, the trades, the
Hall of Fame and every copy routine stay as they are. That is the whole point of option b.

| Offset | v3 (today) | v4 (Batch 7) | Constant |
|--------|------------|--------------|----------|
| 0-16 | species … experience | unchanged | |
| 17 | HP stat exp (high) | HP EV | `MON_EVS` = `MON_HP_EV` |
| 18 | HP stat exp (low) | Attack EV | `MON_ATK_EV` |
| 19 | Attack stat exp (high) | Defense EV | `MON_DEF_EV` |
| 20 | Attack stat exp (low) | Speed EV | `MON_SPE_EV` |
| 21 | Defense stat exp (high) | Sp. Atk EV | `MON_SPA_EV` |
| 22 | Defense stat exp (low) | Sp. Def EV | `MON_SPDEF_EV` |
| 23 | Speed stat exp (high) | **nature byte** | `MON_NATURE` |
| 24-26 | Speed (low), Special stat exp | **reserved, 0** | `MON_GX_RESERVED` |
| 27-28 | DVs | unchanged | `MON_DVS` |
| 29-32 | PP | unchanged | |
| 33-43 | party only: level, stats | unchanged | |

The base pointer that `CalcStat` takes stays at struct + 16 (`MON_EVS - 1`, today
`MON_HP_EXP - 1`), so the pointer arithmetic of its callers does not change. The old names
(`MON_HP_EXP` … `MON_SPC_EXP`, `\1HPExp` … `\1SpecialExp` in `macros/ram.asm`) are **removed, not
aliased**: every reader then fails to assemble and gets reviewed.

### 5 or 6 EVs

| Criterion | 5 EVs (one Special) | 6 EVs (Sp. Atk and Sp. Def apart) |
|-----------|---------------------|-----------------------------------|
| Bytes left after the nature | 4 | 3, plus 2 spare bits of the nature byte |
| Fit with the GX Special split | the Gen 2 model of today: one DV, one stat exp for both | the DV stays shared (Gen 2), the training is split; `CalcSpDef` reads its own EV |
| EV yields | the modern Sp. Atk and Sp. Def yields must be merged (Alakazam: 3 SpA; Tentacool: 1 SpD) | used as published |
| 510 total | ambiguous: a Special EV raises two stats, so it must count twice or the cap means more than in the games | as in the games |
| Vitamins | CALCIUM raises both | CALCIUM = Sp. Atk, new ZINC = Sp. Def, as since Gen 3 |
| GEN 1 rules option | the Special EV feeds the Special stat | the Sp. Atk EV feeds the Special stat; the Sp. Def EV has no effect in that mode |
| Guides (Bulbapedia, Serebii, Poképédia) | do not apply as is | apply as is |

**Recommendation: 6.** It is what "the modern version" means for a player, it costs one byte of the
four, and the shared Special DV (DVs, not IVs, stay Gen 2) is the only trace of Gen 2 left.

### Nature byte

| Bits | Content |
|------|---------|
| 0-4 | nature, 0-24 (`NATURE_MASK` = `%00011111`) |
| 5-6 | reserved, 0 (a mint flag, an ability slot later) |
| 7 | **v4 marker**, always 1 (`BIT_NATURE_V4`) |

The marker lets the migration recognise a struct it has already converted (see
[5.4](#54-idempotency-the-v4-test)); every reader masks with `NATURE_MASK`. Without it, a v3 Pokémon
that never fought (all stat exp at 0) would look like a v4 Hardy one.

### Reserved bytes (24-26)

Not used in this batch and **must stay 0** (the v4 test and the link side channel rely on it).
Candidates, not decided: held item (#13, 1 byte), Poké Ball it was caught in plus ability slot
(#14; 5 + 2 bits in 1 byte), Pokérus or the stat nature of a mint (1 byte).

### WRAM

- `wEnemyMonNature` (1 byte): the nature of the enemy battle mon, read by `CalcStat` for the wild /
  trainer battle mon (which has no struct with a nature) and copied into a caught Pokémon. It goes
  into the padding of `wMiscBattleData` (the `ds 3` after `wLoadedMonSpDef`), cleared by
  `InitBattleVariables` before `LoadEnemyMonData`. Exposure to check in review: `_GivePokemon`
  calls `LoadEnemyMonData` outside battle (gift with a full party), where `wMiscBattleData` is a
  union member of overworld scratch data; `wEnemyMonSpDef`, next to it, is already written there
  today.
- WRAM0: 0 of the 4 free bytes.

---

## 3. Formulas

### 3.1 Stats

Gen 1's formula keeps its DV term (DVs 0-15, doubled: 0-30, close to Gen 3's IVs 0-31); the
stat-exp term is replaced by the EV term and the nature is applied as in Gen 3
([pokeemerald `CALC_STAT` and `ModifyStatByNature`](https://github.com/pret/pokeemerald/blob/master/src/pokemon.c)):

```
HP    = floor(((Base + DV) × 2 + floor(EV / 4)) × L / 100) + L + 10
other = floor(((Base + DV) × 2 + floor(EV / 4)) × L / 100) + 5
        × 1.1 → floor(other × 11 / 10)   raised stat
        × 0.9 → floor(other ×  9 / 10)   lowered stat
then the 999 cap, as today
```

- `floor(s × 11 / 10)` equals pokeemerald's `s × 110 / 100` for every s. On the Game Boy it is the
  existing `Multiply` (×11 or ×9) and `Divide` (÷10) on `hMultiplicand`, as `CalcStat` already does
  for the level.
- The nature applies after the +5 and before the cap. The cap is never reached by a natured stat:
  the highest non-HP base in GX is 230 (Mega Steelix / Aggron Def), (230 + 15) × 2 + 63 + 5 = 558
  at level 100, 613 with +10 %.
- `floor(EV / 4)` is 0-63, exactly the range of today's `ceil(sqrt(stat exp)) / 4` (the loop stops
  at 255, `255 / 4` = 63). A stat with 252 EVs equals the same stat with maximum stat exp.
- The Special DV feeds Sp. Atk and Sp. Def; the Sp. Atk EV feeds the stored Special stat (Sp. Atk),
  the Sp. Def EV feeds the derived Sp. Def.

### 3.2 `CalcStat` contract

`CalcStat` and `CalcStats` (285 bytes of Home today, `home/move_mon.asm`) move to a ROMX section
"Stats", behind two `homecall` stubs (step B7.2): about 250 bytes of ROM0 come back, and the new
code (EV read, nature, Sp. Def) costs nothing there. `CalcStat` only reads WRAM / HRAM and calls
`Multiply` / `Divide`, so running it from a ROMX bank is safe.

```
; c = stat: STAT_HEALTH (1) .. STAT_SPECIAL (5, Sp. Atk), STAT_SP_DEF (6, new)
; b = STATCALC_ENEMY (0): no EVs, nature = [wEnemyMonNature]
;     STATCALC_STRUCT (1): EV = [hl + c], nature = [hl + MON_NATURE - (MON_EVS - 1)]
; hl = struct + MON_EVS - 1; DVs at hl + MON_DVS - (MON_EVS - 1) (as today)
; c = 6: base = [wMonHBaseSpecial] (CalcSpDef swaps the base Sp. Def in, as today),
;        DV = Special DV, EV = Sp. Def EV, nature column Sp. Def
; out: hMultiplicand + 1 .. + 2 = the stat; bc, de, hl kept
```

The values of `b` stay 0 / 1, the meaning is renamed. Every caller, checked in B7.3 / B7.4:

| Caller | b today | b in v4 | Note |
|--------|---------|---------|------|
| `_AddPartyMon`, HP at creation (`add_mon.asm`) | 0 | 0 | HP ignores the nature; the EVs are not written yet |
| `_AddPartyMon` `.calcFreshStats` | 0 | **1** | EVs zeroed and nature written just before: gifts, trades, trainer mons |
| `CreateEgg` (`engine/pokemon/breeding.asm:515-518`, after `AddPartyMon`) | 0 | **1** | `ld bc, MON_HP_EXP - 1` / `ld b, 0` / `call CalcStats`: with b = 0 the egg would take the nature of a stale `wEnemyMonNature`. `AddPartyMon` has already written the egg's nature (random) and zeroed EVs; the Everstone (B7.7) rewrites the nature **before** this call. `MON_HP_EXP` disappears in v4: the line becomes `MON_EVS - 1` |
| `HatchMakeMon` (`engine/pokemon/hatch.asm:519-522`) | 0 | **1** | same three lines: the hatchling keeps the egg's nature (read from the struct), its stats come from the DVs the egg carries; `MON_HP_EXP` goes the same way |
| `_MoveMon` box → party | 1 | 1 | |
| status screen, box / Day Care mon (`status_screen.asm`) | 1 | 1 | `wLoadedMon` holds the nature |
| evolution (`evos_moves.asm`) | 1 | 1 | |
| vitamins, Rare Candy (`item_effects.asm`) | 1 | 1 | |
| level up (`battle/experience.asm`) | 1 | 1 | |
| `LoadEnemyMonData` (`core.asm`) | 0 | 0 | wild and trainer battle mon; `wEnemyMonNature` is set just before (3.5) |
| `GetEnemyMonStat`, critical hit (`core.asm`) | 0 | 0 | its trick copies the DVs into `wLoadedMonSpeedExp`, which is now the nature byte of `wLoadedMon`: replaced by `hl = wEnemyMonDVs - (MON_DVS - (MON_EVS - 1))`, as `LoadEnemyMonSpDef` does (8 bytes of Battle Core saved) |
| `CalcSpDef` (`special_split.asm`) | caller's | caller's, **c = 6** | `LoadBattleMonSpDef` 1, `LoadEnemyMonSpDef` 0 wild / 1 trainer, `CalcLoadedMonSpDef` 1 |
| Mega stats (`mega_evolution.asm`) | TRUE | 1; Sp. Def with c = 6 | the form's base stats with the mon's EVs and nature |

### 3.3 EV gain

- **Yields**: `EVYields`, new table `data/pokemon/ev_yields.asm`, generated by
  `tools/gx/gen_ev_yields.py` from PokeAPI's `pokemon_stats.csv` (`effort` column, latest values, like
  the rest of the hack). 2 bits per stat (yields are 0-3), 2 bytes per species, Pokédex order,
  193 entries: **386 bytes**. Byte 0 = HP, Atk, Def, Spe (2 bits each, high first); byte 1 = SpA,
  SpD, then 4 zero bits.
- **Where**: `GainExperience` (`engine/battle/experience.asm`, bank `$15`) replaces its
  `.gainStatExpLoop` (about 33 bytes) with `callfar GainEVs`. Pitfall: the code after the loop
  reads the OT ID from `de` (`MON_OTID - (MON_DVS - 1)`), so `de` must still point at
  `MON_DVS - 1` on return.
- **Species**: `wEnemyMonSpecies2`, the species before Transform and Mega Evolution (a transformed
  Ditto gives Ditto's yield; a Mega gives its base species', which equals the form's yield for
  almost every Mega).
- **Who**: every Pokémon that gains experience gets the **full** yield (Gen 3+: EVs are not split
  between participants, unlike Gen 1 stat exp); the EXP. SHARE option's recipients get the full yield
  too (Gen 6+), although their experience is halved ([quality-of-life.md](quality-of-life.md)). The
  yield is read from the table, not from `wEnemyMonBaseStats`, which `DivideExpDataByNumMonsGainingExp`
  and `ExpShareGiveExp` divide: nothing else to change there.
- **Caps**: in the order HP, Atk, Def, Spe, SpA, SpD, gain = min(yield, 252 − EV, 510 − total). A
  level 100 Pokémon still gains EVs. No gain in link battles (`GainExperience` already returns).

### 3.4 Vitamins

| Item | Stat | Effect |
|------|------|--------|
| PV PLUS, PROTEINE, FER, CARBONE | HP, Atk, Def, Spe | +10 EVs |
| CALCIUM | Sp. Atk (the Special stat in GEN 1 rules) | +10 EVs |
| **ZINC** (new, ¥9800, Celadon Dept. Store 5F with the others) | Sp. Def | +10 EVs |

Gain = min(10, 252 − EV, 510 − total); 0 gives "Ca ne marche pas." as today. **Cap 252**, as since
Sword / Shield ([Bulbapedia, Vitamin](https://bulbapedia.bulbagarden.net/wiki/Vitamin)), rather
than 100 (Gen 3-7): Gen 1 vitamins stopped at 25 600 stat exp, worth `ceil(sqrt(25600))` = 160
EV-equivalents, so a cap of 100 would make them weaker than they are today. The stat names of
`VitaminStats` need a sixth entry (A.SP / D.SP: check `STAT_NAME_LENGTH`).

### 3.5 Enemy Pokémon

- **Wild**: 0 EVs (modern wild Pokémon have none), random nature. `LoadEnemyMonData` picks the DVs
  through a `callfar RollWildMonDVs`; it becomes `callfar PickEnemyMonDVsAndNature` for both the
  wild and the trainer case: wild → today's roll (alpha, Shiny Charm) and a random nature; trainer →
  the fixed DVs and the nature of `wEnemyMons[wWhichPokemon]`. Both land in `wEnemyMonDVs` /
  `wEnemyMonNature`. The trainer DV constants and their test leave Battle Core (about 10 bytes
  saved, the bank has 19 bytes of room).
- **Trainers**: 0 EVs, nature from the hash of [4.2](#42-hashes); same team, same natures at every
  rematch.
- **Link battle**: the partner's stats are read from its structs (`LoadEnemyMonFromParty`,
  `GetEnemyMonStat`), never recomputed: natures cannot desynchronise the two Game Boys.
- **Megas**: the form's base stats with the mon's EVs and nature; HP still unchanged.

### 3.6 Gameplay impact

Gen 1 stat exp raises all five stats at once; modern EVs share 510 points. At level 100:

| Training | Gen 1 stat exp | Modern EVs |
|----------|----------------|------------|
| maximum | +63 in each of 6 stats (Sp. Def included), +378 points | +63 in two stats, +1 in a third: +127 points |
| about 100 KOs | about 7 000 stat exp per stat → +21 in each, +126 points | about 200 EVs in 1-3 stats → +50 points |

Plus the nature: +10 % / −10 % on two stats, about zero on average. The player's team ends a little
weaker in total but more specialised; trainers are unchanged (0 stat exp today, 0 EVs tomorrow). The
vitamin cap of 252 and the full EVs of the EXP. SHARE soften it. Migrated Pokémon lose nothing
([5.1](#51-stat-exp-to-evs)).

---

## 4. Nature generation

```mermaid
flowchart LR
    W["wild encounter<br/>LoadEnemyMonData"] -->|"PickEnemyMonDVsAndNature<br/>random"| E[(wEnemyMonNature)]
    E -->|"capture: _AddPartyMon,<br/>SendNewMonToBox"| S[(struct byte 23)]
    G["gift, starter, fossil,<br/>in-game trade"] -->|"_AddPartyMon<br/>random"| S
    Egg["egg, CreateEgg (B6.6)"] -->|"random, or the<br/>Everstone parent's (B7.7)"| S
    T["trainer party<br/>_AddPartyMon enemy"] -->|"TrainerNatureHash"| S
    S -->|"trainer battle mon"| E
    L["cable trade<br/>(link decode)"] -->|"sent nature (GX v4)<br/>or DerivedNature"| S
    M["old save<br/>UpgradeGXSave v4"] -->|DerivedNature| S
```

### 4.1 Sources

| Source | Code | Nature |
|--------|------|--------|
| Wild: grass, water, fishing, static encounters, Safari Zone, alphas | `PickEnemyMonDVsAndNature` (called by `LoadEnemyMonData`) | uniform random; drawn again with the DVs when the mon is loaded twice (SILPH SCOPE in the Pokémon Tower) |
| Caught Pokémon | `_AddPartyMon .copyEnemyMonData`, `SendNewMonToBox` | copied from `wEnemyMonNature`: the one fought |
| Gift with a full party | `_GivePokemon` → `LoadEnemyMonData` → `SendNewMonToBox` | random (the wild path, as the DVs today) |
| Gift to the party, starter, fossils, in-game trades, Magikarp | `_AddPartyMon`, player branch | uniform random, like the DVs; a soft reset gives another, as in the games |
| Egg | B6.6 `CreateEgg`, which calls `_AddPartyMon` | random; the Everstone overrides it (B7.7) |
| Hatching | B6.7 | kept from the egg |
| Trainer, random trainer hall | `_AddPartyMon`, enemy branch | `TrainerNatureHash` |
| Mirror match | `generated_trainers.asm` | copied from the player's Pokémon, with its moves |
| Cable trade | link decode ([6](#6-link-cable)) | sent (GX v4 partner) or `DerivedNature` |
| Existing Pokémon | migration ([5](#5-save-v4-migration)) | `DerivedNature` |

- **Uniform draw**: `Random` again while ≥ 250, then mod 25 (plain mod 25 of a byte favours natures
  0-5 by 11 / 256 against 10 / 256).
- **Shinies**: the Gen 2 rule stays (shiny from the DVs, [shiny.md](shiny.md)); the nature is drawn
  apart, so a shiny can have any nature. Gender stays derived from the DVs, also independent.
- **Alphas**: random nature, as in Legends: Arceus; nothing forces a "good" one.
- **In-game trades**: random, like their DVs (the modern games fix it; a 10-byte table would do the
  same if wanted).

### 4.2 Hashes

Two deterministic functions, with a Python model in the tests:

```
xorshift16(x):  x ^= x << 7;  x ^= x >> 9;  x ^= x << 8      (16-bit, invertible)

DerivedNature(mon)       = xorshift16(DVs XOR swap_bytes(OT ID)) mod 25
TrainerNatureHash(slot)  = xorshift16(((class << 8) | trainer_no)
                                      XOR ((species << 8) | (slot × 37))) mod 25
```

- `DerivedNature` reads only the DVs and the OT ID, which never change in a Pokémon's life (not
  its experience, not its species): a Pokémon gets the same nature from the migration, after a reset
  before saving, and each time it comes back from a Red / Blue / Yellow game by cable.
- Poké Transporter's rule for the Virtual Console games (nature = experience mod 25, see
  [Sources](#sources)) was considered and rejected: every Pokémon caught at the same level of the
  same growth rate and never used would get the same nature (all the level 5 ones of a box: 135
  experience → TIMIDE).
- The 16-bit mod 25 uses `Divide` (bias 11 / 65 536, negligible).

### 4.3 Everstone (B7.7)

Gen 1 has no held item. The Mega stones already set the GX convention: the item only has to be in
the bag. Rules by generation ([Poképédia, Nature](https://www.pokepedia.fr/Nature);
[pokeemerald `daycare.c`](https://github.com/pret/pokeemerald/blob/master/src/daycare.c)):

| Version | Who passes the nature | Odds |
|---------|-----------------------|------|
| Emerald | the mother or the Ditto holding it | 1 / 2 |
| HeartGold / SoulSilver | either parent holding it | 1 / 2 |
| Black 2 / White 2, Gen 6+ | either parent holding it | always |

Proposed (modern rule within the Gen 1 constraint):

- **Item**: PIERRE STASE (`EVERSTONE`, a key item, 12 characters), given once by the Day Care old
  woman (B6.5's NPC) the first time she is met with the stone not yet given (new bit
  `BIT_BREED_EVERSTONE_GIVEN`, bit 5 of `sGXBreedFlags`).
- **Holding**: at a deposit (either slot) with the PIERRE STASE in the bag and not already
  assigned, the Day Care man (slot 1) or woman (slot 2) asks "Lui confier la PIERRE STASE?"
  (wording to check with the text linter). YES sets `BIT_BREED_EVERSTONE_SLOT1` or `_SLOT2`
  (bits 3-4 of `sGXBreedFlags`; bits 3-5 are 0 in a v3 block). The stone stays in the bag (it
  cannot be tossed); withdrawing the holder clears the bit.
- **Egg**: `CreateEgg` (B6.6, at hand-over) → if a slot in use holds the stone, the egg takes that
  parent's nature (with its v4 marker), always.
- A power cut can leave the bit with a slot whose Pokémon changed: the new Pokémon then "holds" it.
  Harmless, documented.
- The Gen 2 Everstone also blocks evolution; with a bag-only stone it does not (B cancels an
  evolution already).

Emerald exactly (mother / Ditto, 1 / 2, no prompt) is the cheaper alternative ([Q7](#9-open-questions)).

---

## 5. Save v4 migration

`GX_SAVE_VERSION` becomes 4. As for versions 1-3 ([happiness.md](happiness.md#version-scheme)),
`UpgradeGXSave` gets a step that runs only for the versions below 4, after the steps 1-3.

### 5.1 Stat exp to EVs

```
EV = min(252, ceil(sqrt(stat exp)))        ceil(sqrt(0)) = 0
Sp. Atk EV = Sp. Def EV = the Special stat exp's value (both stats use it today)
```

This keeps **every stat bonus exactly**. Today's loop computes `b = min(255, ceil(sqrt(x)))` (and 1
for x = 0), then `floor(b / 4)`:

| Stat exp x | Today's b | floor(b / 4) | EV | floor(EV / 4) |
|------------|-----------|--------------|----|---------------|
| 0 | 1 | 0 | 0 | 0 |
| 1 … 63 504 (252²) | ceil(sqrt(x)) | same | same b | same |
| 63 505 … 65 535 | 253 … 255 | 63 | 252 | 63 |

So, before the nature, every stat of every migrated Pokémon is unchanged (an exhaustive test over
the 65 536 values checks it). `ceil(sqrt)` is a binary search (8 rounds of `Multiply`), not the old
linear loop: 240 box Pokémon × 5 values stay well under a second.

**Above 510 in total**: a heavily trained Gen 1 Pokémon converts to up to 6 × 252 = 1 512 EVs. The
values are **kept** (its stats do not drop); it simply gains no more EVs and no vitamin works on it
while its total is ≥ 510. Scaling down to 510 would lower the stats of the player's best Pokémon
([Q11](#9-open-questions)).

### 5.2 Natures of existing Pokémon

`DerivedNature` (DVs + OT ID). With the nature applied (B7.4), the stored party stats are
recomputed by the step: Attack, Defense, Speed and Special move by ±10 % at most; max HP is unchanged
(the HP EV keeps its bonus, the nature never touches HP), so the current HP is left as is; eggs and
fainted Pokémon keep their 0 HP. Box Pokémon have no stored stats. The alternative is neutral natures
only for migrated Pokémon, stats untouched ([Q5](#9-open-questions)).

### 5.3 Where structs live

| Location | Storage | Step |
|----------|---------|------|
| Party | `wPartyMons`, loaded from `sPartyData` | converted in WRAM (count ≤ 6), stats recomputed |
| Current box | `wBoxMons`, loaded from `sCurBoxData` | converted in WRAM (count ≤ 20) |
| Day Care slot 1 | `wDayCareMon` (main data) | converted if `wDayCareInUse` |
| Day Care slot 2 (B6.5) | `sGXExtSaved`, SRAM bank 1 | version 3 only (below 3 the block is reset by step 3); only if the saved copy's checksum is right (else `LoadGXExtData` clears it anyway, and converting would bless a damaged block); converted in SRAM, then `SealGXExtSaved`. `LoadGXExtData` copies it to the play copy right after |
| 12 PC boxes | `sBox1`-`sBox12`, SRAM banks 2-3 | converted in place if `BIT_HAS_CHANGED_BOXES` (before that the SRAM boxes are blank), skipping a box whose count is above 20, then `RecalcBoxChecksums`. The SRAM copy of the current box is converted too (it is stale but valid) |
| Eggs (B6.4-B6.7) | any of the above | same conversion: stat exp 0 → EVs 0, nature derived; HP 0 and the hatch counter (happiness byte) untouched |
| Hall of Fame | `sHallOfFame` | nothing: a record is species, level and nickname (`HOF_MON`, 16 bytes), no struct |
| Enemy party, link and trade buffers | WRAM | not saved |

### 5.4 Idempotency: the v4 test

Steps 1-3 were idempotent by nature (set 70, rename an English name, clear a block). This one is
not: converting a struct twice reads EVs as stat exp. And the SRAM boxes and the Day Care slot 2 are
converted **in SRAM at load**, while the version byte only reaches the file at the next save. A
reset in between reloads version 3 over already converted boxes.

So each struct says what it is. **A struct is v4** if its nature byte is in `$80-$98` (marker +
0-24) **and** bytes 24-26 are 0. The step converts only the structs that are not v4. A v3 struct
passes the test only with Speed stat exp in 32 768-38 912 (a multiple of 256) **and** Special stat
exp 0: impossible in play, since every battle gives Special stat exp (every species has a base
Special above 0, and the shared base stats never drop to 0 after the division between participants)
and CARBONE stops at 25 600. The test is used **only** by the migration, never on a v4 save.

### 5.5 The migration save

The step returns carry when it ran; `TryLoadSaveFile`, after `LoadGXExtData`, then writes the file
at once with `SaveMigratedGame`: **party first**, then the main data and current box, then the
extension block. `TryLoadSaveFile` runs when the main menu appears, before CONTINUE / NEW GAME, so
the file is v4 from that moment (B5.6 already writes the file at CONTINUE for a pre-Batch 5 save).

```mermaid
sequenceDiagram
    participant M as MainMenu
    participant L as TryLoadSaveFile
    participant U as UpgradeGXSave
    participant S as SRAM
    M->>L: a save exists
    L->>S: LoadMainData, box, party (checksum: standard or v4 key)
    L->>U: version 3 or older
    U->>U: steps 1-3 if needed
    U->>S: v4 step: SRAM boxes and Day Care slot 2 in place,<br/>only structs that fail the v4 test, checksums rewritten
    U->>U: v4 step in WRAM: party, current box, Day Care slot 1,<br/>party stats recomputed; version = 4
    U-->>L: carry: migrated
    L->>S: LoadGXExtData (saved copy to play copy)
    L->>S: SaveMigratedGame: party, then main + box, then block (v4 key)
    L-->>M: CONTINUE available
```

Why the party first. `SaveGameData` writes the main data (with the version byte), then the party,
each followed by the main checksum over the whole of `sGameData`. In the usual order a power cut
between the two leaves **version 4 with a v3 party**, a valid file that the next load would read
as v4: garbage EVs and natures. In the order "party first", a cut leaves version 3 with a v4 party;
the next load runs the step again and the v4 test skips the party. Since nothing was played between
the load and this save, the order cannot duplicate or lose a Pokémon (the reason why the normal
order stays as it is, see [breeding.md](breeding.md#limits-1)).

| Power cut | File | Next load |
|-----------|------|-----------|
| during the SRAM box conversion | v3, boxes partly converted | step again, converted structs skipped, checksums rewritten |
| before the migration save | v3 file, SRAM boxes and slot 2 already v4 | step again (same result) |
| during a copy (party, main) | checksum wrong | "file destroyed", as a cut during any Gen 1 save (no backup copy in Gen 1); one more save event of a few milliseconds |
| after the party, before the main data | version 3, v4 party | step again, party skipped |
| after the main data, before the block | version 4, block as converted at load | v4 save, nothing to do |

Alternative ([Q9](#9-open-questions)): no migration save, and a v4 test of the party at every load
(it would have to stay correct forever, including once the reserved bytes get used).

### 5.6 Checksum key and downgrade

An older build cannot be changed, and it would load a v4 file normally: its `UpgradeGXSave` ignores a
higher version, and its `CalcStat` would read EVs and natures as stat exp at the next level up (EV
pairs as 16-bit values). Proposed guard ([Q10](#9-open-questions)): from version 4 the main checksum
is stored XOR a constant (`GX_V4_CHECKSUM_KEY`, nonzero).

- The v4 build accepts the standard and the keyed checksum (old files load; a damaged file passes 2
  times in 256 instead of 1). It writes the keyed one.
- An older build (and Pokémon Stadium, which reads the cartridge's SRAM) sees a wrong checksum:
  "file destroyed", no CONTINUE. The file is untouched unless the player saves a new game over it,
  which asks first.
- The v4 build refuses a version above 4 (a future build's file) through the same path.
- The box checksums and the extension block keep their formula.
- Tools that write saves (`save_tools.py`, `make_old_save.py`, `make_v2_save.py`) learn the key.

### 5.7 Tests of the format

Fixtures: `b54ff977.sav` (v0), a crafted v1, `v2_205ed4d4.sav` (v2), and a new **v3 fixture** made from
the B6.9 build by `make_v3_save.py` (in a scratch copy): eggs in the party and in boxes of both SRAM
banks, both Day Care slots in use, a Hall of Fame, stat exp at 0, 1, 63 504, 63 505, 65 535 and
random values, a Pokémon above 510 after conversion.

---

## 6. Link cable

The Cable Club sends the live party (`wSerialPlayerDataBlock`: name, species, the six party structs,
OT names, nicknames), then a 200-byte patch list (`wSerialPartyMonsPatchList`: offsets of the `$FE`
bytes, which mean "no data" on the wire). A partner reads bytes 17-26 as stat exp.

| Option | Red / Blue / Yellow, GX v3 and older, Gen 2 Time Capsule | GX v4 ↔ GX v4 | Cost |
|--------|-----------------------------------------------------------|---------------|------|
| **A. Gen 1 wire format + GX side channel** | correct stat exp; the nature and the Sp. Def EV stay on our side | lossless | M-L, about 450 bytes of ROMX, no WRAM |
| B. native v4, partner without the GX mark refused | refused after the exchange, before any trade | lossless | S |
| C. Gen 1 wire format only | correct | nature replaced by `DerivedNature`, Sp. Def EV by the Sp. Atk one | S-M |

Sending v4 bytes as they are is not an option: a Red cartridge would read an HP EV of 0 and an
Attack EV of 252 as 252 HP stat exp, and the Defense / Speed EVs as Attack stat exp.

**Recommendation: A.**

```mermaid
sequenceDiagram
    participant A as GX v4 (us)
    participant B as partner
    A->>A: EncodeLinkParty: bytes 17-26 = EV² (HP, Atk, Def, Spe, SpA),<br/>side channel = Sp. Def EV, nature byte, reserved bytes
    A->>A: $FE patch list as today, side channel after its 2nd terminator
    A->>B: random numbers, then the party block (Gen 1 format)
    B->>A: its party block
    A->>B: patch list + side channel
    B->>A: its patch list (+ side channel if GX v4)
    A->>A: unpatch both parties as today
    A->>A: DecodeLinkParty(our party, our side channel): back to v4, exact
    A->>A: DecodeLinkParty(enemy party, its side channel or none)
```

- **Encoding.** `EV²` fits 16 bits (252² = 63 504) and `ceil(sqrt(EV²)) = EV`: the five EVs come
  back exactly. A square is never `$FE` in its high byte and never 254 mod 256 in its low byte (a
  square is 0 or 1 mod 4), not that it matters: the patch list handles `$FE` as today. The stored
  stats (offsets 34-43) are sent as they are, nature included: the partner battles with them.
- **Side channel.** A magic (3 bytes, none of `$00`, `$FD`, `$FE`, `$FF`), a format version (4), then 5
  bytes per Pokémon (Sp. Def EV, nature byte, 3 reserved bytes), then a 7-bit sum: 35 bytes at a fixed
  offset of `wSerialPartyMonsPatchList` (bytes 150-184), after the two lists. Red / Blue / Yellow,
  older GX and Crystal's Time Capsule stop reading at the second terminator. The payload holds no
  `$FE` (EVs ≤ 252, nature `$80-$98`, reserved 0; to revisit when the reserved bytes are used). If
  the two lists ever reach byte 150 (about 145 `$FE` bytes in the party block), they overwrite the
  start of the side channel (written first) and the receiver finds no valid channel and derives.
- **Decoding.** The receiver searches for the magic **after the second terminator** (the received
  block can be shifted by a few bytes, which is why the game already skips leading
  `$00` / `$FD` / `$FE`). Magic, version and sum right: EVs from the squares, the rest from the side
  channel. Otherwise (vanilla, older GX, damage): the [5.1](#51-stat-exp-to-evs) conversion and
  `DerivedNature`, the same routine as the migration. **The received stats are never recomputed**
  (in a battle the partner uses its own; recomputing ours with a derived nature would desynchronise
  the two Game Boys); a traded Pokémon gets its nature's effect at its next recalculation (level up,
  evolution, PC withdrawal).
- **Our own party** is converted in place before the exchange (the live party is what is sent) and
  restored from our own side channel after it: no buffer, byte-for-byte identical. The party is
  never saved while in Gen 1 format (the Cable Club saves after the trade, once it is decoded).
- **Battles.** Link battles keep the Gen 1 rules (`ModernRulesActive`), the stats come from the
  structs, Sp. Def is not used: no desynchronisation. No EV gain in link battles.
- **Time Capsule.** Gen 1 has none. Crystal's Time Capsule speaks the Gen 1 protocol, so it is the
  vanilla case; it already refuses the species and moves beyond Gen 1 (unchanged).
- **Bonus.** The side channel tells a GX v4 partner apart, which [happiness.md](happiness.md) says is
  impossible today: keeping the happiness between two GX games (proposal #3) becomes possible, as a
  follow-up.
- **Tests.** PyBoy has no link cable. The harness gets a **scripted partner**: hooks on
  `Serial_SyncAndExchangeNybble` / `Serial_ExchangeBytes` that write a Python-built partner block
  into the receive buffer (a Red / Blue party in Gen 1 format, or a GX v4 block with its side
  channel). A two-instance bridge (two PyBoy machines driven byte by byte) is optional, to decide
  after the scripted partner.

---

## 7. Steps

### How to resume

Same as Batches 4-6: the first step whose status is not **done** is the next one. One commit per
step, with its docs (in English), its tests in `tools/gx/tests/<doc>/` (the new page `natures.md` →
`tools/gx/tests/natures/`; save tests in `save-compat/`, screens in `status-screen/`, Everstone in
`breeding/`) and its status updated in the table. Before each commit: `make check` and the full suite
(`GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch> GX_VIDEO=0 tools/gx/run_tests.sh`). One agent per
step (Sonnet, effort high); the risky steps get an Opus `xhigh` review before the commit. Nothing is
pushed. Between B7.3 and B7.6 the cable link with a non-v4 partner is wrong: no delivery in between.

```mermaid
flowchart LR
    B69["B6.9<br/>(Batch 6 done)"] --> B70["B7.0 plan, v3 fixture"]
    B70 --> B71["B7.1 data"] --> B73
    B70 --> B72["B7.2 CalcStat to ROMX"] --> B73["B7.3 save v4, EVs"]
    B73 --> B74["B7.4 natures in stats"] --> B75["B7.5 status screen"]
    B73 --> B76["B7.6 link cable"]
    B73 --> B77["B7.7 Everstone"]
    B75 --> B78["B7.8 docs, review, delivery"]
    B76 --> B78
    B77 --> B78
```

| # | Step | Size | Risk | Review | Status |
|---|------|------|------|--------|--------|
| B7.0 | This plan validated, Batch 7 section in `next-batch-plan.md`, `make_v3_save.py` and the v3 fixture from the B6.9 build | S | none | | **done** |
| B7.1 | Data: EV yields, nature tables and names, ZINC and PIERRE STASE items (no effect yet) | S-M | none | | **done** |
| B7.2 | `CalcStat` / `CalcStats` to ROMX, `CeilSqrt16`, no behaviour change | S | low | | **done** |
| B7.3 | Save v4: struct, EVs, EV gain, vitamins and ZINC, natures stored (no stat effect yet), migration, migration save, checksum key | L | **high** | Opus xhigh | **done**, reviewed (the findings are fixed; [natures.md](natures.md#after-the-opus-review-of-b73)) |
| B7.4 | Natures in the stats: `CalcStat` modes, enemy paths, Sp. Def EV, Megas, trainer hash, mirror match, party recomputed at migration | M | medium-high | Opus xhigh | **done**, reviewed, fixes done ([natures.md](natures.md#natures-in-the-stats)) |
| B7.5 | Status screen: nature, colours, DV / EV panel, GEN 1 layout, GX guide text | M | low (visual) | review sheet | **done** ([natures.md](natures.md#status-screen)) |
| B7.6 | Link cable: wire format, side channel, scripted partner | M-L | **high** | Opus xhigh | **done**, Opus review pending ([natures.md](natures.md#link-cable-b76)) |
| B7.7 | Everstone: the stone, the holder, `CreateEgg` | M | medium | Opus high | **done**, reviewed, fixes done ([natures.md](natures.md#everstone)) |
| B7.8 | Docs, Opus review of the whole diff, full suite, old-save run, delivery | M | — | Opus xhigh | **done**: docs, Opus review (fixes in), full suite (173 scripts green), delivery as release 7.0 ([release.md](release.md)); the old-save run was covered by the `save-compat/` fixtures, not by a copy of the real save |

### B7.0 Plan and fixture

- Copy the decisions and the table into `next-batch-plan.md`.
- `tools/gx/tests/save-compat/make_v3_save.py`: builds the B6.9 commit in a scratch copy, plays a
  scripted session and writes `fixtures/v3_<sha>.sav` with the content of [5.7](#57-tests-of-the-format).
  The fixture is the reference of every migration test.

### B7.1 Data

**Files:** `tools/gx/gen_ev_yields.py` (re-runnable, writes only its file, `python -I`) →
`data/pokemon/ev_yields.asm`; `data/pokemon/natures.asm` (`NatureStatEffects`: 25 bytes,
`(raised << 4) | lowered`; `NatureNames`: 25 × 8 bytes, fixed length); `constants/nature_constants.asm`
(`NUM_NATURES`, `NATURE_MASK`, `BIT_NATURE_V4`, `NUM_EVS`, `MAX_EV` 252, `MAX_TOTAL_EVS` 510,
`VITAMIN_EVS` 10); items `ZINC` and `EVERSTONE` appended after `SALAMENCITE` (the floor constants
move, nothing saved uses them; every table indexed by item id grows: names, prices, use pointers,
key-item bits), `EVERSTONE` a key item.

**Tests** (`natures/b71_data.py`, no emulator): ROM bytes equal the sources; with `GX_POKEAPI=<dir>`,
the yields equal PokeAPI's through an independent unpacking; known species (Alakazam 3 SpA,
Machop 1 Atk, Blissey 3 HP, Gengar 3 SpA, Tentacool 1 SpD); every yield sum is 1-3; the 25 effects
follow index / 5 and mod 5; the names are the table of [1](#the-25-natures), fit 8 tiles and pass the
text linter; item names fit 12 characters, ZINC costs 9800.

**As built (B7.1).** Section `"Nature Data"` of `main.asm` (floating ROMX, 611 bytes: `NatureStatEffects` 25,
`NatureNames` 200, `EVYields` 386), `constants/nature_constants.asm` (nature constants named as in the games,
`NATURE_STAT_*`, `NATURE_NAME_LENGTH`, `STAT_SP_DEF` = 6). `ev_yields.asm` is generated from PokeAPI's
`pokemon_stats.csv` pinned at commit `2829e849` of 2026-07-05 (`POKEAPI_REF` in the script; the output does not
depend on the day it is run): `python -I tools/gx/gen_ev_yields.py <csv dir>` downloads the CSV into the folder if
missing. The yields: 70 species give 1 EV, 83 give 2, 40 give 3. `ZINC` ($77, ¥9 800, not a key item) and `EVERSTONE`
($78, key item, price 0) are appended after `SALAMENCITE`; the use pointers of both are `UnusableItem` until B7.3,
the mart list is untouched (ZINC reaches the shelves in B7.3). The elevator floor ids moved up by two with them
(they come right after `NUM_ITEMS`; nothing saved uses them). No behaviour change: ROM0 and every pinned bank are
as before (100 bytes free in ROM0, the 5 `make check` warnings unchanged).

### B7.2 `CalcStat` to ROMX

**Files:** `home/move_mon.asm` (stubs), new `engine/pokemon/stats.asm` (section "Stats"), `main.asm`;
`CeilSqrt16` (binary search) for B7.3 and B7.6.

**Tests:** `natures/b72_calcstat_golden.py`: before / after golden values for every species at
levels 1, 5, 50, 100 with random DVs and stat exp (party, box via the status screen, wild and
trainer battle mons, Sp. Def, a Mega), all identical; registers kept; `CeilSqrt16` over 0-65 535
against Python; `bank_space.py` shows the ROM0 gain.

**As built (B7.2).** Section `"Stats"` of `main.asm` (floating ROMX, `engine/pokemon/stats.asm`): `_CalcStats`,
`_CalcStat` (the old code, byte for byte; `_CalcStats` calls `_CalcStat` directly, no second bank switch) and
`CeilSqrt16`. `home/move_mon.asm` keeps two `homecall` stubs, `CalcStats` and `CalcStat` (20 bytes each), so no
caller changes. Register contract of the stubs: everything the routines kept (`CalcStat`: bc, de, hl; `CalcStats`:
hl and b, c = 5, de advanced by 10), but `a` and the flags come back as the caller had them (the old code returned
`a` = 5; no caller reads it, checked for the 14 call sites). **ROM0: 100 -> 345 bytes free
(245 freed).** The section is 336 bytes (the moved code 285, `CeilSqrt16` 51) and landed in bank `$0b`, which had the room.
`CeilSqrt16`: in `hl` = x, out `a` = ceil(sqrt(x)), 0 for 0 and 255 for every x above
65 025 (255 squared); keeps bc, de, hl; clobbers `hMultiplicand`, `hMultiplier` and `hProduct` (it calls `Multiply`
8 times). Nothing calls it yet: B7.3 (conversion) and B7.6 (link decoding) do, and cap the result at 252.

### B7.3 Save v4 and EVs

**Files:**
- `constants/pokemon_data_constants.asm`, `macros/ram.asm`: the new fields, old names removed.
- `engine/pokemon/stats.asm`: EV read (`floor(EV / 4)`), c = 6 (nature not applied yet).
- `engine/pokemon/add_mon.asm`: EVs 0, nature (random, hash, or `wEnemyMonNature`) with the marker,
  `.calcFreshStats` with b = 1.
- `engine/pokemon/breeding.asm` (`CreateEgg`, `CalcStats` call at ~515) and `engine/pokemon/hatch.asm`
  (`HatchMakeMon`, ~519): `MON_HP_EXP - 1` becomes `MON_EVS - 1` and **b = 1** (see the caller table of
  [3.2](#32-calcstat-contract); the build breaks on `MON_HP_EXP` otherwise, and b = 0 would give the egg a
  stale enemy nature).
- `engine/items/item_effects.asm`: `SendNewMonToBox` (EVs 0, nature from `wEnemyMonNature`),
  vitamins and ZINC.
- `engine/battle/wild_dvs.asm` (`PickEnemyMonDVsAndNature`), `engine/battle/core.asm` (one
  `callfar` instead of the DV choice, `GetEnemyMonStat` base), `ram/wram.asm` (`wEnemyMonNature`).
- `engine/battle/experience.asm` + new `engine/pokemon/ev_gain.asm`.
- `engine/pokemon/happiness.asm` (`UpgradeGXSave` step 4), new `engine/pokemon/save_v4.asm`
  (conversion, v4 test, `DerivedNature`), `engine/menus/save.asm` (`SaveMigratedGame`, checksum
  key, version guard), `constants/ram_constants.asm` (`GX_SAVE_VERSION` 4).
- `data/items/marts.asm` (ZINC at Celadon 5F, 1 byte of Home), `generated_trainers.asm`.
- Harness: `set_evs`, `evs`, `nature`, `assert_v4_structs()` (every struct of every location passes
  the v4 test), checksum key in `save_tools.py`.

**Tests:**
- `save-compat/b73_layout.py` (static): offsets, sizes 33 / 44, SRAM addresses unmoved, old labels
  gone.
- `natures/b73_struct_audit.py` (static, like `b64_reader_audit.py`): every source file that
  writes or reads `MON_EVS` … `MON_GX_RESERVED` or the `*EV` / `*Nature` labels is in a reviewed
  list; `CreateEgg` and `HatchMakeMon` are on it.
- Updated tests: `breeding/b66_egg_creation.py` and `breeding/b67_hatch_result.py` compute the egg's and
  the hatchling's stats with a Python formula: it gains the nature and the zero EVs (both would otherwise
  fail in B7.3 only because the formula, not the game, is out of date).
- `save-compat/b73_ev_conversion_unit.py`: the conversion for the 65 536 stat exp values (a loop in
  WRAM, as `b62_gender_unit.py`) against Python, and the bonus equality of [5.1](#51-stat-exp-to-evs).
- `save-compat/b73_v4_migration.py`: v0, v1, v2, v3 fixtures (+ noise in the reserved places): version
  4, `assert_v4_structs()`, EVs and natures against the Python model, **party stats identical** to the
  pre-migration ones (no nature effect yet), eggs untouched, both Day Care slots, SRAM box and block
  checksums, save + reload identical, reset before the migration save → same bytes (idempotency),
  a Pokémon above 510 kept.
- `save-compat/b73_power_cut.py`: SRAM captured at the entry of each routine of `SaveMigratedGame`
  and in the middle of the SRAM box conversion: each capture loads to the same final state.
- `save-compat/b73_downgrade.py`: the v4 file has the keyed checksum; the B6.9 ROM (scratch build)
  says "file destroyed" and offers no CONTINUE; the v4 ROM loads it; a crafted version 5 is refused;
  a v3 file with the standard checksum loads.
- `natures/b73_ev_gain.py`: KOs (Pidgey: 1 Spe; Geodude: 1 Def; Gastly: 1 SpA), two participants both
  get the full yield, EXP. SHARE recipients the full yield, caps 252 and 510 in stat order, a Pokémon
  above 510 gains nothing, level 100 gains, a link battle gains nothing.
- `natures/b73_vitamins.py`: +10, partial gain, the caps, "Ca ne marche pas.", ZINC on Sp. Def,
  CALCIUM on Sp. Atk, happiness hook kept (`h3_item_hooks.py` updated).
- `natures/b73_creation.py`: every source of [4.1](#41-sources) writes a valid nature with the marker;
  wild draws roughly uniform (loose bounds: the RNG reads `rDIV`); a caught Pokémon keeps the battle's
  nature (party and box); shiny and alpha DVs forced: nature still drawn; trainer natures equal at a
  rematch; mirror match copies.
- Updated: `g10_dv_viewer.py`, `b46_mega.py`, every test that writes bytes 17-26, `b5_old_save.py`,
  `b63_v3_migration.py`, `b5_nick_rename.py`, `b65_old_save.py` (version 4).

**Opus review (xhigh):** the struct audit list, the `wMiscBattleData` union exposure, the v4 test,
the migration order and the power-cut table, the checksum key, every `b` of [3.2](#32-calcstat-contract).

**As built (B7.3).** Documented in [natures.md](natures.md). What differs from the plan above: the new code is one floating
section, `"Natures"` (`engine/pokemon/natures.asm`, 681 bytes, with `CeilSqrt16` moved there from `Stats`), because
`CeilSqrt16` returns in `a`, which `callfar` clobbers, so every caller must share its bank; `callfar` also clobbers `b`, `c`
and `hl`, so `AddVitaminEVs` takes the struct in `de` and reads the stat from `wCurItem`. There is no `save_v4.asm` and no
`ev_gain.asm`. `PickEnemyMonDVsAndNature` calls `RollWildMonDVs` with `callfar`. **The trainer hash and the mirror match copy
are in B7.3** (the nature is stored, only its effect waits for B7.4). The Day Care slot 2 is converted in the **play** copy, not
the saved one (a sealed saved copy would have a wrong checksum for a moment: a cut there empties the slot), and the migration
save writes the party, then the extension block, then the main data, so that a cut after the block cannot leave a v3
extension block in a version 4 file. `ConvertBoxMon` computes the new bytes first and writes them in one burst, because a
struct cut in the middle of its conversion is neither v3 nor v4 (the plan counted it as atomic). `WriteNatureByte` rejects
a byte that is not a nature (the `wEnemyMonNature` union exposure). The constants are `MON_HP_EV` .. `MON_SPDEF_EV` and the WRAM
labels `\1HPEV`, `\1AttackEV`, `\1DefenseEV`, `\1SpeedEV`, `\1SpAtkEV`, `\1SpDefEV`, `\1Nature`, `\1Reserved`.
`b72_calcstat_golden.py` was rewritten for EVs (and `c = 6`), not retired. The old stat exp, struct audit and migration
tests are in the table of natures.md.

### B7.4 Natures in the stats

**Files:** `engine/pokemon/stats.asm` (nature multiplier, both modes), `special_split.asm` (c = 6),
`mega_evolution.asm`, `add_mon.asm` (`TrainerNatureHash`), `save_v4.asm` (party recomputed).

**Tests:**
- `natures/b74_nature_unit.py`: `CalcStat` for the 25 natures × 6 stats × levels 1, 50, 100 × DVs and
  EVs at the bounds, against Python (HP never changed, ×11/10 and ×9/10 floors, 999 cap).
- `natures/b74_battle.py`: wild and trainer battle mons' stats with their nature; a critical hit
  recomputes with it (`GetEnemyMonStat`); a capture keeps the nature and the battle stats; a Mega
  with a nature; GEN 1 rules (Special = Sp. Atk with its nature, Sp. Def not shown).
- `save-compat/b74_migration_stats.py`: party stats recomputed with `DerivedNature`, max and current HP
  unchanged, eggs and fainted Pokémon at 0 HP.
- Updated: special split and battle rules tests that compute expected stats.

**Opus review (xhigh):** `CalcStat`, `CalcSpDef`, Megas, the link-battle invariant (stats read from
structs only).

**As built (B7.4).** Only `stats.asm`, `natures.asm` (`RecalcPartyStats`) and `main.asm` changed in the engine: every other caller of
`CalcStat` already passed the struct (B7.3), so `special_split.asm`, `mega_evolution.asm`, `add_mon.asm` and the enemy paths needed
no edit, and the trainer hash and the mirror copy were B7.3's. `_CalcStat` reads the nature from `wEnemyMonNature` (`b` = 0) or the
struct (`b` not 0) and `NatureEffectOnStat` returns none / raised / lowered after a range check (the marker bit and a value
below 25, else neutral: B7.3 review N5); the multiplication and the division reuse `Multiply` and `Divide` through a local
`.divide`. `data/pokemon/natures.asm` moved into the `"Stats"` section (a plain read needs the same bank) and `ev_yields.asm` into
`"Natures"` with `GainEVs` (B7.3 review N3). `RecalcPartyStats` runs after the party conversion and does not write HP or max HP.
One thing the plan did not say: a mirror-match mon's stored stats come from its hash nature, its byte from the player's copy; the
stored stats of an enemy party are read only in link battles (no mirror match there), so the battle mon is computed from the final
byte and nothing differs in play. Details, tests and budget: [natures.md](natures.md#natures-in-the-stats).

### B7.5 Status screen

**Files:** `status_screen.asm` (`PrintStatsBoxSplit` used by both rules, nature line),
`status_screen_gx.asm` (DV / EV panel, palette map reset and restore), `color/color.asm`
(`SetPal_StatusScreen`: the two text palettes and the label tiles), GX guide text
([gx-guide.md](gx-guide.md)), `french.md` (names).

**Tests:** `status-screen/b75_nature_screen.py`: the 25 names read back from the tile map; the palette
map and the CGB palette RAM of the coloured labels (none for a neutral nature); both rules layouts;
the DV / EV panel values and total; the labels lose their colour under the panel and get it back;
entry from the party, a battle, the PC, the Day Care; the egg page unchanged. Captures and a
**review sheet** in `~/Images/pokemon-gx-tests/status-screen/`, redone until it is clearly good.

### B7.6 Link cable

**Files:** new `engine/link/link_gx.asm` (`EncodeLinkParty`, `DecodeLinkParty`, side channel),
`engine/link/cable_club.asm` (two calls), harness scripted partner.

**Tests:**
- `natures/b76_link_unit.py`: encode → decode round trip for random structs, byte for byte; a vanilla
  struct decoded as the migration does; the side channel found with the block shifted by 0-5 bytes;
  bad magic, version or sum → fallback; lists reaching byte 150 → side channel left out.
- `natures/b76_link_trade.py` (scripted partner): trade with a Red party (Gen 1 stat exp) → EVs and
  derived nature as expected, stats unchanged; with a GX v4 partner → identical struct; our party
  identical after each exchange; the saved party after the trade is v4.
- `natures/b76_link_battle.py`: link battle against a scripted Red partner: our party restored, the
  enemy's stats are the sent ones, no EV gain.

**Opus review (xhigh):** what crosses the wire, the side-channel parser, the invariant "the party is
never saved in Gen 1 format".

### B7.7 Everstone

**Files:** `scripts/Daycare.asm` (the Everstone prompt goes in the `daycare_keeper` macro, which is
assembled **twice**, once per keeper, about 530 bytes each in bank `$15`: the prompt costs its size twice),
the Route 5 old man's script (`DaycareOldMan`, the stone given once), `engine/pokemon/breeding.asm`
(`CreateEgg`), `constants/ram_constants.asm` (bits), texts (official wording to check, text linter). There
is no `daycare_gx.asm`. `CreateEgg` works on the 29-byte `wEnemyMon` scratch copy of the parents (`wBreedMon1`,
`wBreedMon2`, no room for a nature), so the holder's nature is read from the Day Care slot in SRAM
(`LoadBreedParents`) or from the party-format copy, written into the egg's struct after `AddPartyMon`
and before the `CalcStats` call. A small shared routine called from both keepers (`callfar`) keeps the
prompt from being paid twice.

**Tests:** `breeding/b77_everstone.py`: the stone given once; the prompt only with the stone in the
bag and unassigned; holder in slot 1, in slot 2, a Ditto; thousands of `CreateEgg` calls → always the
holder's nature, uniform without a holder; withdrawal clears the bit; save / reload keeps it; the
block checksum.

### B7.8 Docs, review, delivery

New page `docs/natures.md` (natures, EVs, formulas, migration, link; Mermaid diagrams of the nature
flow and of the link exchange). Updated: `status-screen.md`, `special-split.md` (Sp. Def now has its
own EV), `happiness.md` (version 4, checksum key), `breeding.md` (Everstone, natures of eggs, slot 2
in v4), `shiny.md`, `alpha-pokemon.md`, `mega-evolution.md`, `battle-rules.md` (natures in GEN 1
rules), `quality-of-life.md` (EXP. SHARE and EVs), `french.md`, `tooling.md` (`gen_ev_yields.py`),
`tests/README.md`, `next-ideas.md` (follow-ups), the progress page, `next-batch-plan.md`. Opus review of
the whole diff; old-save run on the user's real save (copy); delivery in `~/Pokemon-GX/` with
`NOUVEAUTES.md` (the one-way conversion and the advice to keep a backup of the `.sav`).

---

## 8. Budget

Measured on the build of 2026-11-30 (HEAD `0b750303`, `make check` / `bank_space.py`, B6.9 and the
follower views in); re-measure at B7.0.

| Resource | Room today | Batch 7 |
|----------|------------|---------|
| ROM0 | 100 bytes | **about 250 bytes gained** (`CalcStat` / `CalcStats` to ROMX), 1 used (ZINC in the mart list) |
| Battle Core (bank `$0f`) | 19 bytes | about 18 gained (DV choice in the `callfar`, `GetEnemyMonStat` copy removed) |
| Battle Engine 9 (`$15`, experience; also `Daycare.asm`) | 4 643 | about 25 gained (stat exp loop → `callfar`) |
| bank3 (items, `add_mon`) | 1 614 | about +80 |
| bank1 (Cable Club) | 827 | about +20 |
| Battle Engine 1 (`$04`, status screen) | 1 391 | about +30 |
| Floating ROMX | 989 806 bytes (15 345 in banks `$01-$3f`, 974 461 in `$40-$7f`; 58 empty banks `$45-$7e`) | about 3.8 KiB: stats 300, natures 260 (tables 225), EV yields and gain 480, migration 400, link 450, status screen 350, Everstone 600 (the prompt twice in the keeper macro, or about 250 behind one `callfar`), texts 600 |
| WRAM0 | 4 bytes | 0 |
| `wMiscBattleData` padding | 8 bytes | 1 (`wEnemyMonNature`) |
| SRAM | about 2.5 KB free in bank 1 | 0 (sizes unchanged; Everstone bits in `sGXBreedFlags`) |
| Save main data | 1 reserved byte | 0 |

Unchanged since the first measure: Battle Core 19, bank1 827, Battle Engine 1 1 391. The pinned banks
`$0f`, `$19`, `$1a`, `$1b` and `$31` are at 0-32 bytes (5 warnings of `make check`): nothing of Batch 7 may
land there without a `callfar` out. The follower views took banks `$40-$44` (pinned in `layout.link`,
`"Follower Views 1-5"`, 42 species each, 72.4 KiB in total; bank `$44` has 6 784 bytes left, the others 256):
Batch 7's new floating sections are placed by `rgblink` after them, so the free banks `$45-$7e` are the
room, and ROM0 and the low banks stay as listed. Bank `$40-$44` data must not move: the follower code
reads them through `GetFollowerViewPointer` banks.

## Risks

- **Main:** a writer of a struct forgets the nature byte or its marker (a later migration or the link
  would misread it). Covered by `b73_struct_audit.py` and `assert_v4_structs()` at the end of many
  tests.
- **No way back:** a v4 file is refused by older builds (by design); the delivery says to keep a copy.
- **RNG:** one more `Random` per created Pokémon reshuffles the random outcomes of deterministic tests;
  keep statistical checks loose.
- **Balance:** EVs give fewer points in total than stat exp ([3.6](#36-gameplay-impact)).
- **Link:** no hardware link test; the scripted partner tests the conversions, not the serial timing.
  A real-hardware or two-emulator check by the user is worth doing before delivery.
- **Battle Core** is at 19 bytes: every change there goes through a `callfar` that already exists.

## Follow-ups (not in this batch)

- Mints (AROMATES: "AROMATE RIGIDE" needs the 13-character names already decided for later), with a
  reserved byte for the stat nature if the original must stay visible.
- Held items (#13) and berries in the reserved byte; then a real held Everstone.
- Abilities (#14): the ability slot in the nature byte's spare bits or a reserved byte.
- Poké Ball caught in, shown on the status screen.
- Pokérus, EV-reducing berries, Macho Brace / Power items (need held items), an EV judge NPC.
- Hidden Power from the DVs (#10, no byte needed).
- Happiness kept in a cable trade between two GX v4 games (#3), thanks to the side channel.
- Hand-picked natures for the bosses' Pokémon (a data table over `TrainerNatureHash`).

## 9. Open questions

Answered by the user on 2026-11-29: Q2 (show EVs: yes), Q4 (cap 252), Q5 (any of the 25 natures), and the balance point of 3.6 (accepted). The others follow the recommendation below unless the user objects.

| # | Question | Recommendation |
|---|----------|----------------|
| Q1 | 6 EVs (Sp. Atk and Sp. Def apart) or 5 (one Special)? | **6**: modern training, yields and guides as published; 3 bytes stay free |
| Q2 | Show the EVs? | **Yes**: DV / EV panel with the total (DVs only, as today, is the alternative) |
| Q3 | Nature on page 1: last row of the stats box, labels in red / blue, capitals; GEN 1 layout on single rows to make room? | **Yes to all** |
| Q4 | Vitamin cap: 252 (Gen 8+) or 100 (Gen 3-7)? | **252**: 100 would make vitamins weaker than today |
| Q5 | Existing Pokémon: any of the 25 natures (stats ±10 %) or neutral only (stats untouched)? | **Any of the 25**, derived from DVs + OT ID |
| Q6 | Trainer natures: deterministic hash, neutral, or random at each battle? | **Hash**: varied and the same at each rematch |
| Q7 | Everstone: holder chosen at deposit, always passes (modern), or Emerald (mother / Ditto, 1 / 2)? Given by the old woman? | **Modern rule, given by the old woman** |
| Q8 | Link: Gen 1 wire format + GX side channel, or refuse partners that are not GX v4? | **Side channel**: Red / Blue / Yellow keep working |
| Q9 | Save the migrated file at once (party first), or check the party at every load? | **Save at once** |
| Q10 | Keyed main checksum so older builds refuse a v4 file? | **Yes** |
| Q11 | Migrated Pokémon above 510 EVs: keep or scale down? | **Keep** (no stat loss; no more gains) |
| Q12 | EXP. SHARE recipients: full EVs (Gen 6+) or half, like their experience? | **Full** |

## Sources

- Natures, French names, Everstone by generation, mints: [Poképédia, Nature](https://www.pokepedia.fr/Nature).
- Stat formula and nature multiplier: [pret/pokeemerald `src/pokemon.c`](https://github.com/pret/pokeemerald/blob/master/src/pokemon.c)
  (`CALC_STAT`, `ModifyStatByNature`: `stat * 110 / 100`, `stat * 90 / 100`); Everstone in Emerald:
  [`src/daycare.c`](https://github.com/pret/pokeemerald/blob/master/src/daycare.c) (`GetParentToInheritNature`:
  mother or Ditto, `Random() >= USHRT_MAX / 2`).
- Vitamins up to 252 EVs since Sword / Shield, 100 before, 510 total: [Bulbapedia, Vitamin](https://bulbapedia.bulbagarden.net/wiki/Vitamin).
- Poké Transporter, nature of Virtual Console Pokémon = experience mod 25:
  [PokéCommunity Daily](https://daily.pokecommunity.com/2017/09/21/pokemon-stats-red-blue-yellow-recalculated/),
  [Smogon, VC natures](https://www.smogon.com/ingame/guides/vc_natures).
- EV yields: [PokeAPI](https://github.com/PokeAPI/pokeapi) `pokemon_stats.csv` (`effort`).
