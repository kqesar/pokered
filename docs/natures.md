# Natures and modern EVs (Batch 7)

Status: **B7.0-B7.7 built and reviewed**, final review fixes in (B1 and I1, [below](#after-the-final-review-of-batch-7)):
save version 4, six EVs, EV gain, vitamins and ZINC, a nature on every Pokémon that changes its stats and shows on the status
screen, the Everstone in the Day Care, and the link cable carrying both ([link cable](#link-cable-b76)). Design, decisions and the reasoning: [batch7-natures-plan.md](batch7-natures-plan.md); the status of each
step: [next-batch-plan.md](next-batch-plan.md#batch-7-validated-2026-11-29). This page is the **as-built** description: what the code does
today, and where it differs from the plan.

Read with: [happiness.md](happiness.md#version-scheme) (save versions, `UpgradeGXSave`), [breeding.md](breeding.md)
(extension block, eggs, [Everstone](breeding.md#everstone-held-b96)), [special-split.md](special-split.md) (Sp. Def),
[status-screen.md](status-screen.md).

## What changed for the player

- A Pokémon trains six EVs, as since Ruby / Sapphire: HP, Atk, Def, Spe, Sp. Atk, Sp. Def, 0-252 each and 510 in total. A
  defeated Pokémon gives its species' **EV yield** (1-3 points, [PokeAPI](https://github.com/PokeAPI/pokeapi)'s `effort`)
  to **every** Pokémon that gains experience from it, the EXP. SHARE recipients included. The bonus a stat gets is
  `EV / 4`, as the stat exp bonus was.
- The vitamins (PV PLUS, PROTEINE, FER, CARBONE, CALCIUM) and the new **ZINC** (Sp. Def, ¥9 800, Celadon Dept. Store 5F)
  add 10 EVs, up to 252 per stat and 510 in total.
- Every Pokémon has a **nature** (the 25 of the modern games, [plan, section 1](batch7-natures-plan.md#the-25-natures)),
  drawn at random when it is wild, given, hatched or traded in the game, derived from its DVs and OT ID when the Pokémon
  is older than the update. It raises one stat by 10 % and lowers another by 10 % (5 natures change nothing), as in the
  modern games: [Natures in the stats](#natures-in-the-stats). The status screen shows it ([status screen](#status-screen)).
- A parent that holds the **PIERRE STASE** (Everstone) at the Day Care passes its nature to the egg ([Everstone](#everstone)).
- The 21 **AROMATES** (mints, ¥20 000, Celadon Dept. Store 5F after the League) set a Pokémon's nature to the one on the label ([Mints](#mints-b84)).
- An old save is converted once, at the first load ([migration](#migration-save-version-4)): every stat keeps its stat exp bonus
  exactly, but the party's Attack, Defense, Speed and Special **move by 10 % at most** with the derived nature (HP never does),
  and the file cannot be read by an older build afterwards. **Keep a copy of the `.sav`.**

## The nature through the game

One byte per Pokémon (byte 23 of the struct, `$80 | nature`), written at birth and never changed afterwards; every
other feature reads it from there.

```mermaid
flowchart LR
    subgraph birth["Birth: one write per Pokémon"]
        W["wild, caught, gift,<br/>starter, in-game trade"]
        E["egg: CreateEgg"]
        T["trainer party"]
        O["old save: MigrateToV4"]
        L["cable partner of an older build"]
    end
    W -->|"RandomNature (wild: into wEnemyMonNature,<br/>copied into the struct on capture)"| B[("struct byte 23<br/>$80 | nature")]
    E -->|"random, or the Everstone holder's"| B
    T -->|"TrainerNatureHash"| B
    O -->|"DerivedNature"| B
    L -->|"side channel, else DerivedNature"| B
    B --> S["_CalcStat: +10 % / -10 %<br/>level up, evolution, vitamins, Megas"]
    B --> D["status screen: name,<br/>red / blue labels"]
    B --> K["Day Care: the holder's byte<br/>goes into the egg"]
    B --> X["link cable: side channel"]
    B -.->|"trainer battle mon"| Q[("wEnemyMonNature<br/>the enemy in battle")]
```

The byte is the single source of truth; the stored stats of a party Pokémon are derived from it and from the EVs, which is why
each place that recomputes stats (migration, level up, evolution, vitamins, Mega Evolution) goes through the one routine
`_CalcStat` ([Natures in the stats](#natures-in-the-stats)). The detail of each arrow follows in the sections below.

## Struct, save version 4

Save version 5 (Batch 9) gives bytes 24-26 and bits 5-6 of the nature byte a meaning: held item, ball, ability slot. See
[save-v5.md](save-v5.md).

Only the 10 stat exp bytes of a box struct change, the box (33 bytes) and party (44 bytes) sizes and every SRAM address stay
(`save-compat/b73_layout.py`).

| Offset | v3 | v4 | Constant / label |
|--------|----|----|------------------|
| 17-22 | stat exp HP, Atk, Def, Spe (high / low) | HP, Atk, Def, Spe, Sp. Atk, Sp. Def **EV** | `MON_EVS` = `MON_HP_EV` .. `MON_SPDEF_EV`, `\1HPEV` .. `\1SpDefEV` |
| 23 | Speed stat exp (low), Special stat exp | **nature byte** | `MON_NATURE`, `\1Nature` |
| 24-26 | | reserved, **0** | `MON_GX_RESERVED`, `\1Reserved` |
| 27-28 | DVs | DVs | `MON_DVS` |

The nature byte is `$80 | nature`: bits 0-4 the nature (`NATURE_MASK`, 0-24), bit 7 the v4 marker (`BIT_NATURE_V4`), bits
5-6 free. The old names (`MON_HP_EXP` .. `MON_SPC_EXP`, `*HPExp` .. `*SpecialExp`) are removed, not aliased: a reader that
still assumed stat exp does not assemble. `natures/b73_struct_audit.py` lists every source that names the new fields
with a count, so a new reader or writer has to be reviewed.

**The v4 test**: a struct is v4 if its nature byte is `$80-$98` **and** bytes 24-26 are 0. A v3 struct passes it only
with a Speed stat exp of 32 768-38 912 that is a multiple of 256 and a Special stat exp of 0, which the game cannot
produce (every battle gives Special stat exp, vitamins stop at 25 600). The test is used **only by the migration**, never
on a v4 save.

`wEnemyMonNature` (WRAM, 1 byte, `$80 | nature`) holds the nature of the enemy battle mon. It sits in the padding of
`wMiscBattleData`, which `InitBattleVariables` clears at battle start, and it is written by `PickEnemyMonDVsAndNature`
(from `LoadEnemyMonData`) just before the capture routines copy it.

## Natures in the stats

```
other stat = floor(((Base + DV) * 2 + floor(EV / 4)) * Level / 100) + 5      then, for the stat the nature touches:
raised     = floor(other * 11 / 10)           lowered = floor(other * 9 / 10)           then the cap of 999
HP         = floor(((Base + DV) * 2 + floor(EV / 4)) * Level / 100) + Level + 10        never changed by a nature
```

The nature comes after the +5 and before the cap (as `ModifyStatByNature` in pokeemerald), so a raised stat of 910 gives 999,
not 1 001. Raised = nature / 5 and lowered = nature mod 5 in the order Atk, Def, Spe, Sp. Atk, Sp. Def
(`NatureStatEffects`, one nibble each: the same stat twice is a neutral nature).

`_CalcStat` (`engine/pokemon/stats.asm`) takes the nature from the mode it is called in:

| `b` | EVs | Nature | Callers |
|-----|-----|--------|---------|
| 0 | none | `wEnemyMonNature` | `LoadEnemyMonData` (wild and trainer battle mon), `GetEnemyMonStat` (a critical hit), `LoadEnemyMonSpDef` of a wild mon, the HP of `_AddPartyMon` |
| not 0 | `[hl + c]` | the struct: `hl + MON_NATURE - (MON_EVS - 1)` | `_AddPartyMon` (fresh stats of a gift, a trade, a trainer mon), `CreateEgg`, `HatchMakeMon`, level up, evolution, vitamins and Rare Candy, the status screen of a box mon, `CalcSpDef` of the party, of a trainer mon and of `wLoadedMon`, `ComputeMegaStats`, `RecalcPartyStats` |

`NatureEffectOnStat` (a, c = the nature byte and the stat; returns 0 none, 1 raised, 2 lowered) is the only reader of the nature
table. It **range-checks** (review N5 of B7.3): the v4 marker (bit 7) must be set and bits 0-4 below 25, otherwise the nature is
neutral. A byte that is not a nature can come from a corrupted file, a trade with another build (before B7.6 handled the cable)
or an overwritten union byte; it must never index the table. Bits 5-6 are free and ignored. HP (c = 1) is neutral before any lookup.

What follows from using the one routine:

- **Sp. Def** (c = 6): the base Sp. Def, the Special DV and the Sp. Def EV, with the nature's Sp. Def column. `CalcSpDef` and
  `ComputeMegaStats` pass it as before; the party, the trainer, the status screen and the Mega get it from the struct, the wild
  enemy from `wEnemyMonNature`.
- **GEN 1 rules**: the Special is the Sp. Atk column of the nature (a +A.SP nature raises it, a -A.SP lowers it), and the Sp. Def,
  which the GEN 1 rules neither show nor use, is computed as always.
- **Mega Evolution**: the form's base stats with the Pokémon's DVs, EVs and nature, HP unchanged (`ComputeMegaStats` calls
  `CalcStat` with `b` = TRUE on the struct).
- **Enemy Pokémon**: wild and trainer battle mons have 0 EVs and the nature of `wEnemyMonNature` (written by
  `PickEnemyMonDVsAndNature`: drawn for a wild one, the stored hash nature for a trainer's); a Transformed enemy keeps its
  own nature. A **capture** copies the battle stats and the nature byte, and a later recomputation from the struct (EVs 0, same
  DVs and nature) gives the same numbers, so a caught Pokémon does not jump at its first level up.
- **Link battles**: the partner's stats are read from its struct (`LoadEnemyMonFromParty`, `GetEnemyMonStat`'s link branch) and
  never recomputed, so a nature cannot desynchronise the two Game Boys (`natures/b74_battle.py` stores stats that no nature
  could give and reads them back untouched). The Sp. Def is always computed from the structs on both sides.
- A mirror-match mon's stored stats are those of its hash nature, then its nature byte is replaced by the player's copy
  (`ReadGeneratedTrainer`): the struct stats are only read in a link battle, which never has a mirror match; the battle mon
  and its Sp. Def are computed from the final byte.

The code sits in the `"Stats"` section together with `NatureStatEffects` and `NatureNames` (a plain load reads the table: the same
section is the same bank). The nature code costs about 100 bytes there; ROM0 does not change.

## Nature sources

```mermaid
flowchart LR
    W["wild: LoadEnemyMonData"] -->|"PickEnemyMonDVsAndNature<br/>RandomNature"| E[(wEnemyMonNature)]
    E -->|"catch: _AddPartyMon,<br/>SendNewMonToBox"| S[(struct byte 23)]
    G["gift, starter, in-game trade,<br/>egg (CreateEgg)"] -->|"WriteNewMonNature<br/>RandomNature"| S
    GB["gift, party full:<br/>_GivePokemon"] -->|"the wild path"| E
    T["trainer party:<br/>_AddPartyMon (enemy)"] -->|"TrainerNatureHash"| S
    S -->|"trainer battle mon"| E
    M["mirror match"] -->|"copied from the player's mon"| S
    O["old save: MigrateToV4"] -->|"DerivedNature"| S
```

| Source | Code | Nature |
|--------|------|--------|
| Wild (grass, water, fishing, static, Safari, alphas) | `PickEnemyMonDVsAndNature`, from `LoadEnemyMonData` | uniform random, drawn after the DVs; an alpha and a Shiny Charm roll still draw one |
| Caught | `_AddPartyMon` (a wild battle), `SendNewMonToBox` | the nature of the battle (`wEnemyMonNature`) |
| Gift, starter, fossil, in-game trade, Magikarp | `_AddPartyMon` | uniform random, after the DVs |
| Gift with a full party | `_GivePokemon` -> `LoadEnemyMonData` -> `SendNewMonToBox` | the wild path |
| Egg | `CreateEgg` -> `_AddPartyMon` | uniform random, or the Everstone holder's ([Everstone](#everstone)); hatching keeps it (`HatchMakeMon`) |
| Trainer | `_AddPartyMon`, enemy branch | a boss: the hand-picked byte of `BossNatures` ([Boss natures](#boss-natures-b85)); anyone else: `TrainerNatureHash` |
| Mirror match | `ReadGeneratedTrainer` | the player's Pokémon's byte, copied after the hash gave one |
| Old save | `ConvertBoxMon` | `DerivedNature` |
| Cable partner of an older build | `DecodeLinkMon` ([link cable](#link-cable-b76)) | `DerivedNature`, as the migration |

The draw is uniform: `RandomNature` draws again while the byte is 250 or more, then takes it mod 25 (a plain mod 25 of a
byte favours the natures 0-5 by 11 / 256 against 10 / 256). The two hashes are deterministic, with a Python model in
`tools/gx/nature_tools.py`:

```
xorshift16(x):  x ^= x << 7;  x ^= x >> 9;  x ^= x << 8                    (16-bit, a bijection)
DerivedNature   = xorshift16( ((DVs high) ^ (OT ID low)) << 8 | ((DVs low) ^ (OT ID high)) ) mod 25
TrainerNatureHash(slot) = xorshift16( ((class << 8) | trainer no) ^ ((species << 8) | slot * 37) ) mod 25
```

`DerivedNature` reads only the DVs and the OT ID, which never change in a Pokémon's life, so a Pokémon gets the same
nature from the migration, after a reset before saving, and (B7.6) each time it comes back from a Red / Blue / Yellow
game. The mod 25 is `Mod25` (256 = 6 mod 25: no division).

`WriteNatureByte` is the one writer of the byte: it masks, **checks the value is a nature** (a byte that is not one,
for instance `wEnemyMonNature` overwritten by overworld data when `_GivePokemon` runs outside a battle, becomes nature 0), ORs the marker and
writes the 3 reserved zeros. Exposure of that union byte: between `LoadEnemyMonData` and `SendNewMonToBox` of a gift,
the game only prints the "obtained" text; the simulated joypad list that shares the bytes is idle. The check turns a
corruption into a valid, wrong nature instead of a broken struct.

## Boss natures (B8.5)

The hash gave the bosses random natures: a Brock whose Onix is Naughty, a Champion whose Alakazam is Adamant. The 15 boss
classes (and, since B10.3, Jessie and James: [jessie-james.md](jessie-james.md)) now have hand-picked natures (**Lot 11.2: a field of their party records in `data/trainers/parties.asm`, [trainers.md](trainers.md); the `BossNatures` table of this section is gone**; formerly `data/trainers/boss_natures.asm`; since B9.1 in the `Boss Data` section
with `FindBossNature`, reached through the `rst $30` hook `HOOK_FIND_BOSS_NATURE`, [hooks.md](hooks.md)).
`WriteNewMonNature` calls `FindBossNature` first and falls back to `TrainerNatureHash` when it finds no record, so every
other trainer, the generated trainers (`RANDOM_TRAINER_NO`) and the mirror match are unchanged.

One record per party, 8 bytes: class, trainer number (1-based, `wTrainerNo`, the order of `data/trainers/parties.asm`) and
6 natures, one per party slot (unused slots `HARDY`). The key is the party, not the Pokémon, so the rematch (number + 1,
or +3 for the Champion) has its own record; a party edit in `parties.asm` needs its line edited too, and
`natures/b85_boss_natures.py` fails when a party has no record or the species noted at the end of a line (a comment the
test parses) are not the party's. 57 records (53 before B10.3), 456 bytes + terminator. The lookup is a linear scan (at most 57 x 8 bytes,
once per Pokémon at party creation, not in the battle loop).

Choices (a physical attacker gets Adamant or Jolly, a special one Modest or Timid, a wall Bold, Impish or Calm; Jolly or
Timid when the species outspeeds the field; the second copy of a species in a party may differ):

| Trainer | Natures |
|---------|---------|
| Rival (starter line) | Squirtle and Bulbasaur lines Modest, Charmander line Timid; Pidgey line and Rattata Jolly; Abra line Timid; Growlithe, Arcanine, Gyarados, Rhyhorn line, Scizor Adamant; Exeggcute line, Magmortar, Kingdra Modest |
| Brock | Geodude, Graveler, Rhyperior, Kabutops Adamant; Onix, Aggron Impish; Omastar Modest; Aerodactyl Jolly |
| Misty | Staryu, Starmie Timid; Lapras, Kingdra, Blastoise Modest; Politoed Bold; Gyarados Adamant |
| Lt. Surge | Voltorb, Electrode, Pikachu, Raichu, Jolteon, Zapdos Timid; Electivire Adamant; Magnezone Modest |
| Erika | Victreebel, Vileplume, Bellossom, Exeggutor, Venusaur Modest; Tangela, Tangrowth Bold; Leafeon Jolly |
| Koga | Koffing, Weezing Bold; Muk Adamant; Venusaur Modest; Gengar, Tentacruel Timid; Crobat Jolly |
| Sabrina | Kadabra, Alakazam, Mr. Mime, Venomoth, Espeon Timid; Hypno, Slowking Calm; Exeggutor Modest |
| Blaine | Growlithe, Arcanine, Flareon Adamant; Ponyta, Rapidash Jolly; Magmortar, Charizard, the second Ninetales Modest or Timid |
| Giovanni (all 4 parties) | Onix, Nidoqueen Impish; the Rhyhorn line, Kangaskhan, Nidorino, Nidoking, Marowak, Tyranitar, Sandslash Adamant; Dugtrio Jolly |
| Lorelei | Dewgong Calm; Cloyster Adamant; Slowbro Bold; Jynx Timid; Lapras, Glaceon Modest; Slowking Calm |
| Bruno | Onix, Steelix Impish; the Hitmons, Annihilape, Machamp Adamant (Hitmonlee Jolly) |
| Agatha | Gengar, Haunter Timid (the second Gengar Modest); Golbat, Crobat Jolly; Arbok Adamant |
| Lance | Gyarados, Dragonite, Salamence, the first Dragonair Adamant; second Dragonair, Kingdra Modest; Aerodactyl Jolly; Charizard Timid |
| Champion | as the rival |

The exact bytes are the table; the generator that wrote it was a one-shot script from the species above (not kept). The
enemy takes the byte through the usual path (`PickEnemyMonDVsAndNature` reads the party struct), so the stats, the Sp. Def
and a Mega's stats (`ComputeEnemyMegaStats`) follow with no other change. The `PickEnemyMonDVsAndNature` DVs stay the fixed
trainer DVs.

## EV gain and vitamins

`GainExperience` (`engine/battle/experience.asm`) calls `GainEVs` (`engine/pokemon/natures.asm`) in place of the stat exp
loop, for every party mon that gains experience (`ExpShareGiveExp` runs `GainExperience` again for the recipients, with the
halved experience and the full yield, since the yield is read from the table, not from the divided
`wEnemyMonBaseStats`). The **EXP. ALL item** (the MULTI EXP. option off, the default) is the Gen 1 branch of
`GiveExpForEnemyMon`: it runs `GainExperience` twice, once for the fighters and once for the whole party, the fighters
again with the other half of the experience. The experience split is Gen 1's, but the yield must reach each Pokémon
once: `GiveExpForEnemyMon` keeps the fighters' mask in `wExpAllFighters` (battle-scope WRAM in the padding of `wMiscBattleData`, cleared at battle start; **not** `wBuffer`, which the yes / no menu of a move prompt overwrites, B7.4 review I1) and `GainEVs` gives nothing
to a mon of that mask while `wBoostExpByExpAll` (set only in that second pass) is on. Captures take the same code
(`GiveCatchExperience`). The species is `wEnemyMonSpecies2`, the one before a Transform. `GainEVs` returns `de` at
`MON_DVS - 1`, where the code after the old loop expects it. Link battles return first, as before.

```
gain(stat) = min(yield, 252 - EV, 510 - total)       in the order HP, Atk, Def, Spe, SpA, SpD
```

A Pokémon at or above 510 in total (a migrated one can hold 1 512) gains nothing and keeps what it has. `EVYields` is
2 bytes per species (`data/pokemon/ev_yields.asm`, generated by `tools/gx/gen_ev_yields.py` from PokeAPI pinned at a commit, [plan 3.3](batch7-natures-plan.md#33-ev-gain)); the 12 bits are read as one 16-bit shift register.
Of the 193 species, 70 give 1 EV, 83 give 2 and 40 give 3.

| Item | Stat | Message (`VitaminStats`) |
|------|------|--------------------------|
| PV PLUS, PROTEINE, FER, CARBONE | HP, Atk, Def, Spe | `VIE`, `FOR`, `DEF`, `VIT` |
| CALCIUM | Sp. Atk | `ATQ.SPE` (`SPE` with the GEN 1 rules) |
| ZINC | Sp. Def | `DEF.SPE` |

The use is `AddVitaminEVs` (the stat is read from `wCurItem`: `callfar` overwrites `hl`, `a`, `b`, `c`). 10 points, within
252 and 510; a partial gain is a use; no gain gives "Ca ne marche pas." and keeps the item. The Sp. Def of a battle mon, of
the stats screen and of a Mega comes from `CalcSpDef` / `ComputeMegaStats` with `c = STAT_SP_DEF` (6): the base Sp. Def, the
Special DV and **its own EV** (before, the Special stat exp fed both).

## Migration, save version 4

`UpgradeGXSave` runs `MigrateToV4` for the versions below 4 after the older steps and returns carry; `TryLoadSaveFile` then
runs `FinishMigration` (the file is written **before** the main menu lets the player choose). Per struct,
`ConvertBoxMon`:

```
EV = min(252, ceil(sqrt(stat exp)))       HP, Atk, Def, Spe, Sp. Atk;  Sp. Def EV = the Special's;  nature = DerivedNature
```

That keeps every stat bonus exactly: `floor(EV / 4)` equals the old `floor(min(255, ceil(sqrt(x))) / 4)` for the 65 536 values
(`b73_ev_conversion_unit.py` checks all of them through the ROM, and 600 random Pokémon through `CalcStats`). **Over 510**
is kept (no stat drops; it gains no more). A struct that passes the v4 test is skipped, so the step is repeatable.

```mermaid
sequenceDiagram
    participant M as MainMenu
    participant L as TryLoadSaveFile
    participant U as UpgradeGXSave / MigrateToV4
    participant S as SRAM
    M->>L: a save exists
    L->>S: plain checksum: version byte above 3, or below 3 with a 6.x block: 3 (RepairPlainSaveVersion)
    L->>S: load main data, box, party (checksum: plain or keyed)
    L->>L: version above 4 (keyed file): refused like a damaged file
    L->>U: version 3 or older
    U->>S: steps 1-3 if needed
    U->>S: PC boxes (banks 2, 3) converted in place, checksums rewritten
    U->>U: party, current box, Day Care 1 in WRAM; version = 4; carry
    L->>S: LoadGXExtData (saved copy to play copy)
    L->>S: FinishMigration: slot 2 of the play copy converted
    L->>S: SavePartyAndDexData (keyed checksum)
    L->>S: SaveGXExtData
    L->>S: SaveMainData (the version byte, the current box)
    L-->>M: CONTINUE available
```

| Where | Converted |
|-------|-----------|
| Party, current box, Day Care slot 1 | in WRAM (count checked: 6, 20; slot 1 if `wDayCareInUse`), saved by `FinishMigration` |
| 12 PC boxes (SRAM banks 2, 3) | **in place, at load**, only if `BIT_HAS_CHANGED_BOXES`; a box whose count is above 20 is left alone; `RecalcBoxChecksums`; the SRAM copy of the current box too (stale, valid) |
| Day Care slot 2 | the **play copy** of the extension block ([breeding.md](breeding.md#versioning-and-migration)) |
| Eggs | the same conversion anywhere: stat exp 0 -> EVs 0, the nature derived; HP 0 and the hatch counter (happiness byte) untouched |
| Hall of Fame | nothing: records, not structs |

### The party's stored stats

Box Pokémon have no stored stats, the party has: `RecalcPartyStats` (called by `MigrateToV4` right after the party is converted)
runs `CalcStat` (`b` = TRUE) for the Attack, Defense, Speed and Special of each of the up to 6 structs: species and level from
the struct, the EVs just converted, the **derived nature**. HP and max HP are not written: the nature never touches HP and the EV
keeps its bonus, so current HP stays as it was, and an egg or a fainted Pokémon stays at 0 HP. It depends on the struct only,
so the step a power cut repeats gives the same bytes (`save-compat/b74_migration_stats.py`). A Pokémon whose derived nature is
neutral keeps its stats; the others move by at most 10 % (floor). If a stored stat had been stale (stat exp gained without a
level up, which Gen 1 does not apply until the next recalculation), the recomputation also applies the stat exp it had banked.

### The migration save and a power cut

`FinishMigration` writes the party **first**, then the extension block, then the main data (which holds the version byte and,
redundantly, the current box). Nothing was played since the load, so the order is free; the normal order (main data first)
would leave a file whose version is 4 and whose party is v3. Every write seals the **keyed** checksum, and `MigrateToV4` seals it **before the first PC box is converted** (it
enables SRAM, selects the save bank and calls `SealMainChecksum`: nothing in the main data has changed yet, and
`CheckMainChecksum` accepts the keyed form), so an older build refuses the file from the first SRAM write on.

| Cut | The file | The next load |
|-----|----------|---------------|
| before the first seal | the old file, untouched (plain checksum, version 3) | converts everything: same result |
| during the PC box conversion (between structs) | version 3, **keyed** checksum, boxes partly v4, stale box checksums | converts again, skips the v4 structs, checksums rewritten |
| between the SRAM stage and the first copy | version 3, keyed, all boxes v4 | converts the rest (WRAM, slot 2): same result |
| after the party | version 3, **keyed** checksum, v4 party | party skipped |
| after the extension block | version 3, keyed, v4 party and block | party and block skipped |
| during a copy | the checksum is stale: "file destroyed" (no backup copy in Gen 1, as for any save) | |
| inside the extension block copy | the block has no valid checksum: `LoadGXExtData` clears it, **the Day Care slot 2 Pokémon is lost** (the limit of [breeding.md](breeding.md#limits)), the rest loads | |

`save-compat/b73_power_cut.py` records the cartridge RAM at 14 points of one load (before the first seal, before the 1st, 2nd,
17th, 41st and 74th struct, before bank 3, before the box checksums, before the slot 2, at each copy, inside two copies) and loads each: the WRAM
Pokémon equal the model, and the file the load writes equals the uninterrupted one byte for byte.

Two honest limits against the plan's wording:

1. **Inside a struct.** The 10 new bytes overlap the old ones, so a struct cut in the middle of its conversion is neither
   v3 nor v4. `ConvertBoxMon` computes every value first (the slow part: 5 square roots) and writes the struct in one burst of
   about 100 cycles: the EVs, the 3 reserved zeros, then the nature byte, which is the commit (a struct passes the v4
   test only with the zeros in place). A reset exactly there, in a PC box, leaves a Pokémon with wrong EVs
   (never a crash: the EVs are bytes 0-255). The plan's table counted the struct as atomic.
2. **The extension block.** The plan converted slot 2 in the *saved* copy and sealed it, which leaves a few hundred
   microseconds with a wrong checksum, and a cut there empties the slot. The slot is converted in the **play copy** instead;
   the saved copy stays v3 (valid) until the copy `FinishMigration` makes anyway.

### Checksum key and no way back

From version 4 the main checksum is stored XOR `GX_V4_CHECKSUM_KEY` ($a5). `CheckMainChecksum` accepts both forms (an old
file has the plain one), `SealMainChecksum` writes the keyed one, whatever the version in the file (even the version 3 file
with a v4 party of the migration save). An older build sees a wrong checksum: "file destroyed", no CONTINUE, the cartridge
RAM untouched (`save-compat/b73_downgrade.py` runs the 6.9 build on a v4 file, on a half-migrated one and on the file as it stands once
the first PC box bank is converted). A version above `GX_SAVE_VERSION` (4 in 7.0 and 8.0, 5 since
[save v5](save-v5.md#no-way-back)) is refused
the same way (`TryLoadSaveFile`); only a keyed file can get there, a plain one is version 3 or older whatever its byte says
([below](#version-byte-of-a-plain-file)). One thing to know: an old build that is given a **New Game** and saves, overwrites
the file without asking (`SaveMenu` saves at once when the status is "no valid file", the plan assumed a prompt).

### Version byte of a plain file

**The defect (final review B1).** The Cable Club exchange receives the partner's 424-byte block at `wSerialEnemyDataBlock`
(`$d89f`): its last byte lands on `wGXSaveVersion` (`$da46`) and the `$FE` written after it on `wHappinessStepCount`. In Gen 1
those were padding; GX put its version and step counter there in Batch 5. The partner's byte 423 is its `wPokedexOwned + 2`
(the "owned" flags of #17-#24) for any GX build and for Red / Blue / Yellow, or an earlier byte of its block when the stream is
late. The trade's own `SavePartyAndDexData` does not write the main data, but the next START > SAUVER does. So since Batch 5 a
file saved after a link session can hold any version byte; until Batch 7 it hardly mattered (an older build ignores a version
above its own), but 7.0 refuses a version above 4 and runs the old, non-idempotent steps for 0-2 (the Day Care slot 2 emptied,
every happiness byte reset). It is in the files of every 6.x player who traded or battled by cable and saved afterwards.

**At the source.** `CableClub_DoBattleOrTradeAgain` pushes the two bytes before the block exchange and writes them back after
its trailing `$FE` (14 bytes in `bank1`). Two `ASSERT`s fail the build if the block stops ending exactly on `wGXSaveVersion`
(a WRAM move would reopen or move the hole). The random number exchange ends inside the 360-byte tile map union and the patch
list exchange writes exactly its 200 bytes: neither reaches a saved byte.

**At the load: the files already written.** A keyed file can only come from a version 4 build, whose exchange keeps the byte
(and 7.0 is the first release). A **plain** file was written by a build of version 3 or older, so its byte is not trusted.
`RepairPlainSaveVersion` (`engine/menus/save.asm`, called by `LoadMainData` right after the checksum check, before anything reads
the byte) decides the version from what the file is:

| Plain file, version byte (7 bits) | Extension block (`IsV3ExtBlock`) | Taken as |
|-----------------------------------|----------------------------------|----------|
| 3 | any | 3 (nothing written) |
| 4-127 | any | 3: no plain build wrote 4 or more, it can only be the garbage |
| 0-2 | written by a version 3 build: checksum right, the 69 reserved bytes 0, not empty | 3 |
| 0-2 | anything else | the byte |

The new byte (bit 7, the happiness step phase, kept) goes into the **file**, with the plain checksum it implies, in two
consecutive stores (a cut between them is "file destroyed", like a cut in any save). Writing it to the file, not only to WRAM, is
what keeps the power-cut table [above](#the-migration-save-and-a-power-cut) true: `MigrateToV4` seals the keyed checksum before
the first PC box, and a keyed file holding the garbage byte would be refused (above 4) or migrated by the wrong steps at the next
load.

**Why the block is a reliable witness.** Every version 3 build writes the saved copy and its checksum at every save, and it zeroed
the whole block (reserved bytes included) when it created it (`ResetGXExtData`, `ClearGXExtPlay`); no code writes the reserved
bytes (offsets 59-127). A file of version 0-2 never had a block: what is at `$b5b0` is cartridge RAM never written (zeros in
the fixtures, `$FF` after the title screen's save clear `ClearAllSRAMBanks`, anything on a real cartridge). All zeros fail the
checksum (`$FF` expected), all `$FF` fail the reserved bytes, and random bytes would need a matching checksum **and** 69 zero
bytes. The block must also not
be **empty**: a 6.x build that loads an older file writes the empty block at once (`ResetGXExtData` in `UpgradeGXSave`), before the
file is ever saved as version 3, so an empty block with a right checksum proves nothing. In practice a 6.x player who used the
second Day Care slot keeps stale bytes there for good (the slots are swapped, never cleared), so any player with an egg has a
non-empty block.

What each kind of file becomes (`save-compat/b7f_plain_version.py`):

- a 6.9 / 6.8 file whose byte became 4 or more (most partners): version 3, migrated normally. Before the fix 7.0 said "file
  destroyed", or, for exactly 4, skipped the migration and read stat exp as EVs and natures;
- a 6.x file whose byte became 0, 1 or 2 and whose block is not empty: version 3, the block kept;
- a 6.x file whose byte became 0-2 with an **empty block** (the second Day Care slot never used, so no egg): the byte
  stands, as 6.x itself did at its next load. Version 0 resets every happiness byte to 70 (the only real loss; no egg can be there),
  1 also renames a nickname that is exactly an English species name, 2 resets an empty block. Accepted: telling it apart from a
  5.x file that a 6.x build loaded once without saving is not possible, and that file needs its old steps;
- a 6.x file with a damaged block **and** a byte of 0-2: the same (two faults at once);
- a 5.11 / 5.x file (no block): its byte, or 3 if the byte is above 3; then its block fails `LoadGXExtData`'s checksum and is
  cleared, which is exactly step 3, so 3 and 2 give the same file. A byte of 3 or more on a 5.x file after a link session was
  already read that way by 6.x.

`wHappinessStepCount` needs nothing: any value is a valid count of steps (0-255), so the `$FE` left by an old exchange only moves
the next phase flip and the next egg cycle, once. The same for bit 7 of a garbage byte: the step phase, at most one happiness
point 256 steps early or late.

## Status screen

Page 1 of the status screen shows the nature and the EVs; the page itself is described in [status-screen.md](status-screen.md).

```
┌────────┐   MODERNE rules, TIMIDE (+VIT, -FOR)      GEN 1 rules
│        │
│FOR  247│   FOR label in blue                      FOR  247   (blue)
│DEF  197│                                          DEF  197
│VIT  279│   VIT label in red                       VIT  279   (red)
│A.SP 343│                                          SPE  343   (the Sp. Atk colour)
│D.SP 199│
│        │
│TIMIDE  │   row 16: the nature                     row 16: the nature
└────────┘
```

- **Nature row.** `StatusScreenPrintNature` (`engine/pokemon/status_screen_gx.asm`) copies the 8 tiles of the name from `NatureNames`
  (another bank: `FarCopyData` into `wStringBuffer`) and prints it at (1, 16). `PrintStatsBox` sends the status screen
  to `PrintStatsBoxSplit` for **both** rule sets; the GEN 1 rules print four rows (FOR, DEF, VIT, SPE, the Special being the Sp. Atk
  stat), no Sp. Def. Only the level-up box (battle, Rare Candy) of the GEN 1 rules keeps Gen 1's two-row layout, and no
  level-up box shows a nature.
- **Invalid byte.** `GetLoadedMonNature` range-checks the byte the way `NatureEffectOnStat` does (marker bit 7 set, bits 0-4 below
  25, bits 5-6 ignored), so the screen always names the nature the stats use; anything else (a cable trade before B7.6, raw bytes)
  shows HARDI with no colours instead of indexing past `NatureNames` / `NatureStatEffects`.
- **Colours** (`StatusScreenNatureColorsOn / Off`, same file). Sword / Shield's convention: the label of the raised stat is
  red, the lowered one blue, nothing for a neutral nature. Two BG palettes, `BG_PAL_NATURE_UP` (5) and `BG_PAL_NATURE_DOWN` (6),
  are **copies of palette 1** (the page's palette, whose background colour is right in the three COLOR PALETTE styles) with the text
  colour (colour 3) replaced by `NATURE_UP_COLOR` (RGB 26,3,3) / `NATURE_DOWN_COLOR` (3,9,27), written into WRAM bank 2 each time
  the colours are turned on, so no palette table changes. The palette map entries of the label tiles (columns 1-4 of rows 10-14,
  one row per stat in both rule sets) are set from `NatureStatEffects` (read with `GetFarByte`). Under the GEN 1 rules a Sp. Def
  change has no label to colour. The hook is `SetPal_StatusScreen` (`farjp`), which the egg screen shares: the routine returns
  at once for an egg. Bank 2 is mapped without touching the stack.
- **Off** is called when the DV / EV panel opens (it covers the labels) and when the page is left by A / B (page 2 prints its
  moves where the labels are, and the map is static); **On** when the panel closes and the boxes are redrawn.
- **DV / EV panel** (SELECT): the six stats with their DV (0-15; A.SP and D.SP show the one Special DV) and their EV, and a TOTAL row.
  The total takes 4 digits: a migrated Pokémon can hold up to 6 x 252 = 1512. `wBuffer`: DVs 0-5, total 6-7, EVs 8-13.
- The Day Care Pokémon's screen (`DAYCARE_DATA`) is Gen 1 code no menu reaches; it works the same.

## Everstone

The egg of a pair in which a parent holds the PIERRE STASE has **that parent's nature**, always; otherwise it has the random nature
`AddPartyMon` gave it (uniform over the 25). The mechanism (the held item, the gift, both parents holding one) is in
[breeding.md](breeding.md#everstone-held-b96); the nature side is:

- `InheritEggNature` (`engine/pokemon/breeding.asm`, called by `CreateEgg` right after `InheritEggDVs`) reads the holder's nature
  byte (struct byte 23, `$80 | nature`; the holder is found by byte 24 since B9.6) from its Day Care slot and writes it into the egg's struct. It has to sit **after**
  `AddPartyMon` and **before** `CalcStats`: the latter reads the nature from the struct (`b = TRUE`) and the egg's stats are
  computed with it, never with a stale `wEnemyMonNature`.
- The byte is range-checked as every nature read from a struct (`NatureEffectOnStat`): bit 7 set and bits 0-4 below `NUM_NATURES`, else the holder
  is ignored and the egg keeps its random nature. It is written clean (marker + nature; B7.7 review); since save v5 bits 5-6
  are the egg's own ability slot and are kept ([save-v5.md](save-v5.md#writers-and-readers-of-the-nature-byte)). Nothing is
  derived (`DerivedNature` is for old saves and the cable).
- `engine/pokemon/natures.asm` is untouched: the new code is in the breeding bank, next to `CreateEgg`. The other review findings are
  in [breeding.md](breeding.md#everstone-held-b96).

## Mints (B8.4)

The 21 **AROM. <NATURE>** items (`MINT_LONELY` ... `MINT_CAREFUL`, item IDs `$79`-`$8D`) set the nature of a party Pokémon. One per
nature that changes a stat (20) plus SERIEUX (`MINT_SERIOUS`, to get back to a neutral nature), as in Sword / Shield; the four other
neutral natures have no mint. They are not key items (they stack, 99 per slot) and cost ¥20 000.

| Part | How |
|------|-----|
| Item | `ItemUsePtrTable` points the 21 entries to `ItemUseVitamin`: in battle it says "CHEN: Allô?..." (nothing used), otherwise it falls into `ItemUseMedicine` and its party menu, where an egg is already refused ("Cela ne s'utilise pas sur un OEUF."). `.useVitamin` (name, level, `GetMonHeader`) then branches on `FIRST_MINT` to `.useMint`. |
| Effect | `ApplyMint` (`engine/pokemon/natures.asm`, same bank as the other nature code, called with `callfar`) reads the nature of the mint in `MintNatures` (21 bytes, by item order), compares it with the nature of the struct and returns **z** (the "Ca ne marche pas." of the vitamins, mint kept) when it is the same one. Otherwise it writes `(old byte & $E0) \| nature \| $80`: the marker is forced and bits 5-6 are kept, and copies the French nature name from `NatureNames` to `wStringBuffer`. |
| Stats | `.recalculateStatsKeepHP`, the vitamin's path (`CalcStats`, `b = 1`): the four stored stats follow the new nature. A nature never touches HP, but the recalculation applies the HP EVs not yet applied (a Pokémon at level 100 or at the level cap keeps gaining EVs without new stats), so it also adds the max HP gained to the current HP, as a level-up does, so a full-HP Pokémon stays full; a fainted one stays at 0. |
| Text | `La nature de / <NOM> est` then `devenue / <NATURE>!` (two boxes of two lines, `_MintNatureChangedText` in `data/text/text_6.asm`). |
| Status screen | reads the struct each time it opens: the new name and label colours are there at once. |
| Day Care, link | nothing to do: the Everstone passes the byte of the Day Care slot (`CreateEgg` takes the nature of the Pokémon that holds the stone, so a minted one passes the minted nature), and the link side channel carries the nature byte of the struct. Both are tested with a minted Pokémon. |
| Save | unchanged (v4): no new field, only the nature byte of an existing struct. |

**The shop.** A third clerk of Celadon 5F (`CeladonMart5FMintClerkText`, at (9, 3); the two others sell the X items and the vitamins)
runs a `text_asm`: before `EVENT_BEAT_ELITE_FOUR` he says (three boxes) "Nos AROMATES sont réservés aux CHAMPIONS de la LIGUE POKéMON. Revenez
quand vous l'aurez vaincue!"; after it he does what `DisplayPokemartDialogue` does for a `script_mart` text (greeting, `LoadItemList`,
`DisplayPokemartDialogue_`, called with `callfar`: `homecall` would switch the bank of the code that is running), with the 21 mints in one
shop. That needed three changes:

- `wItemList` (the stock of a shop and the other menu lists) was 16 bytes, so 14 items at most (the two Mega Stone clerks and the two
  4F evolution-item clerks are split for that reason). It is now `MAX_ITEM_LIST_LENGTH` = 24 bytes (22 items) and shares the 28 bytes of
  `wGymCityName` / `wGymLeaderName` in a `UNION`: those are copied when the Gym map loads (and in Viridian every frame of the map script); no `wItemList` user (marts, elevators, badge house) exists in a Gym, and a list loaded in a Gym would garble the statue text.
  The 16 bytes it used to take stay in place as free room (`ds 16 ; free`), so no later WRAM address moves (WRAM0 free: 4 + 16 bytes).
- A shop sells at most 49 mints at a time (`DisplayPokemartDialogue_`, `wMaxItemQuantity`): 99 x ¥20 000 overflows the six digits of the price
  and of the money (¥999 999). Selling has no cap: `DisplayChooseQuantityMenu` halves the unit price once (`HalveItemPrice`, pokemart bank:
  shift the BCD right, subtract 3 from every digit >= 8) before the quantity loop. It is exact because every price is even, and 99 x ¥10 000
  fits; it used to halve the total, which saturated at 999 999 from 50 mints (¥499 999 for 99 mints).
- `UseItem_` indexed `ItemUsePtrTable` with `dec a / add a`, which overflows for the items from `$81` on (the 9th mint): it adds the
  index twice in `hl` now (same size). Nothing before B8.4 had an item ID above `$80` that was not a TM / HM (`$C4`+, handled before).
  `IsKeyItem_` copies 18 bytes of `KeyItemFlags` (was 15: 141 items need 18); the elevator floors (item IDs used as floor names) moved from
  `$54`... to `$8E`-`$9B`, and their names, prices and the stale `$54`... comments follow the constants.

**Tests.** `natures/b84_mints.py`: the data (IDs, names, prices, flags, use table, `MintNatures`), the 21 mints from the real bag and party menu
against `nature_tools.stat`, the refusals (same nature with and without a stray bit, egg, in battle), the status screen, the bag, the Everstone,
the link side channel, the shop before and after the League. Contact sheets in `~/Images/pokemon-gx-tests/mints/`.

## Budget

Measured at HEAD `446eb6b7` (`make check` / `bank_space.py`), against the plan's measure of 2026-11-30 (HEAD `0b750303`, [plan section 8](batch7-natures-plan.md#8-budget)):

| Resource | Plan's measure | Now | Why |
|----------|---------------:|----:|-----|
| ROM0 free | 100 | 344 | `CalcStat` / `CalcStats` moved to ROMX (two 20-byte stubs stay); ZINC in the Celadon mart list took 1 byte |
| Battle Core (`$0f`) free | 19 | 35 | the DV choice and the nature go through one `callfar` (`PickEnemyMonDVsAndNature`); `GetEnemyMonStat` lost its copy |
| Battle Engine 9 (`$15`) free | 4 643 | 4 622 | the stat exp loop became a `callfar` (+25), then the 4 `InheritEggNature` call sites (-40) and the stack frame of `ExpShareGiveExp` (-6) |
| bank3 free | 1 614 | 1 558 | the item code (vitamins, ZINC) and `add_mon` (the nature write) |
| bank1 (Cable Club) free | 827 | 787 | the two `callfar` of the link (16 bytes), the rest is not itemised |
| Battle Engine 1 (`$04`, status screen) free | 1 391 | 1 361 | the status screen hooks (the new code is in floating sections) |
| Floating ROMX free | 989 806 | 986 668 | **3 138 bytes** for the whole batch (the plan expected about 3.8 KiB) |
| WRAM0, SRAM, save main data | unchanged | unchanged | `wEnemyMonNature`, `wExpAllFighters` and `wExpShareSlot` use 3 of the 8 padding bytes of `wMiscBattleData`; Everstone bits in `sGXBreedFlags` |

`make check`: 0 too-wide lines, the same 5 warnings (the pinned banks `$0f`, `$19`, `$1a`, `$1b`, `$31`).

Per step, as built:

- **B7.3**: ROM0 345 -> 344 free (ZINC in the mart list); Battle Core 19 -> 41; floating ROMX -640 bytes net: `Natures` section 681 bytes
  (`engine/pokemon/natures.asm`: `CeilSqrt16` moved there, the generators, `GainEVs`, the vitamins and the migration), `Stats`
  336 -> 259, small growths in the item, save and add_mon banks. `wEnemyMonNature` took 1 of the 8 padding bytes of `wMiscBattleData`.
  After its review (`a3a53c8a`): Battle Core 41 -> 35 (the fighters' mask), `Natures` 1 102 bytes (it holds `EVYields` now), the
  `"Nature Data"` section kept the two nature tables (225 bytes), ROM0 unchanged at 344.
- **B7.4**: `"Stats"` 259 -> 588 bytes (the nature code, about 100 bytes, and the two tables of 225 bytes moved from `"Nature Data"`,
  which is gone: `EVYields` stays in `"Natures"`), `"Natures"` 1 102 -> 1 176 (`RecalcPartyStats`), Battle Core unchanged at 35 free, ROM0 at 344.
  Its review: Battle Engine 9 +6 bytes (the stack frame); the two WRAM bytes were padding of `wMiscBattleData`.
- **B7.5**: floating ROMX +448 bytes (the panel, the nature row, the colour routine, the guide text); ROM0 unchanged (344 free).
- **B7.6**: in [its section](#budget-and-the-banks-b76) below.
- **B7.7**: bank `$15` 4 668 -> 4 628 bytes of room (4 call sites of 10 bytes); floating ROMX -453 bytes (the routines, the gift
  and the prompt texts, in the `Breeding Data` section); ROM0, WRAM and SRAM unchanged.
- **Final review fixes** (B1, N2): `bank1` 787 -> 773 bytes of room (the two bytes kept across the exchange: 14 bytes);
  `Engine Save` (bank `$1c`) +90 bytes (`RepairPlainSaveVersion`, `IsV3ExtBlock`; the bank's room 3 348 -> 3 258); floating ROMX
  986 660 -> 986 556 free; ROM0 (344 free), WRAM and SRAM unchanged (`sGXSaveVersion` only names a byte of `sMainData`); N2 is
  the same size. `make check`: 0 too wide, the same 5 warnings.

## Review findings

### After the Opus review of B7.3

| Finding | Fix |
|---------|-----|
| I1: EXP. ALL item, fighters got the yield twice | `wExpAllFighters`, `GainEVs` skips the fighters in the item's second pass ([EV gain](#ev-gain-and-vitamins)) |
| N1: the nature byte was not the last write | `ConvertBoxMon` writes the EVs, the zeros, then the nature byte |
| N2: `IsV4BoxMon` clobbered `de` | it keeps `de` as its comment says |
| N3: `EVYields` in another section than `GainEVs` | `ev_yields.asm` is included by the `"Natures"` section, plus `ASSERT BANK(EVYields) == BANK(GainEVs)` |
| N4: a window with a plain checksum and v4 boxes | `MigrateToV4` seals the keyed checksum before the first box |
| N5: a nature byte that is not a nature | no reader exists in B7.3 (`WriteNatureByte` already checks); the B7.4 readers range-check: marker set and 0-24, else a neutral nature |

### After the Opus review of B7.4

| Finding | Fix |
|---------|-----|
| I1: the EXP. ALL item's fighters mask (`wBuffer + 16`) was overwritten by the yes / no menu of a move prompt (`TwoOptionMenu_SaveScreenTiles` fills `wBuffer + 0..29`): EVs lost or doubled | `wExpAllFighters` is a named byte in the padding of `wMiscBattleData` (battle scope, cleared at battle start), next to `wEnemyMonNature` |
| I2 (older than B7.4): the MULTI EXP. option kept its scratch in `wBuffer + 16..24`, so a move prompt of a fighter or a recipient wiped the share of the slots after it | the fighters' mask uses `wExpAllFighters` too, the slot counter is `wExpShareSlot` (the second padding byte), the 7 bytes of experience data live on the stack of `ExpShareGiveExp` (`add sp, -7`, `ld hl, sp + 0`); the wrong "LearnMove only uses wBuffer + 0..5" comment is gone |
| N1: `_CalcStat.divide` said it kept `bc` | the comment says `b` = 3 on return |
| N2: this document | the B7.3 findings above are the state at `a3a53c8a` (the `"Nature Data"` section was folded into `"Stats"` by B7.4) |
| N3: no test crossed a move prompt | `natures/b73_ev_gain.py` section M: EXP. ALL with the fighter, then two non-fighters of the second pass leveling into prompts; the option with the fighter, then two recipients leveling into prompts; EVs and experience right for every slot (the four cases fail on the commit before) |

### After the Opus review of B7.7

`InheritEggNature` takes the nature the way `NatureEffectOnStat` does (marker, bits 0-4 below 25) and writes it clean (marker + nature,
no stray bits 5-6). The other findings (a full bag no longer hides the egg, a stale holder bit cleared at a deposit) are in
[breeding.md](breeding.md#everstone-b77).

### After the Opus review of B7.6

`b0cc8ab7`: `FindLinkSideChannel` skips a stray `$FD` / `$FE` before the magic and re-checks the 35-byte bound each round; the
`ASSERT`s on the banks of `NatureStatEffects` and `CeilSqrt16` ([Budget and the banks](#budget-and-the-banks-b76)); the version
rule, the decode cost and the B7.3-to-merge ROMs are in [Limits](#limits).

### After the final review of Batch 7

| Finding | Fix |
|---------|-----|
| B1: the Cable Club exchange overwrote `wGXSaveVersion` and `wHappinessStepCount`, so 7.0 refused (or mis-migrated) the file of anyone who saved after a link session, 6.x players included | the exchange keeps both bytes; a plain-checksum file is identified by what it holds, not by its byte ([Version byte of a plain file](#version-byte-of-a-plain-file)); `natures/b7f_link_clobber.py`, `save-compat/b7f_plain_version.py`, the two `b76_link_*` tests check the bytes after each exchange |
| I1: the release notes did not say that version 4 is one-way | `make_release.py` gives the 3 -> 4 crossing its own line and "way back" paragraph (converted at the first start, an older version calls the file destroyed, no NOUVEAU JEU there, keep the `.sav` / `.rtc`, stats move by up to 10 %), and `docs/release.md` the same for the web page |
| N1: this page said the B7.6 review was pending | the status line and [above](#after-the-opus-review-of-b76) |
| N2: the status screen accepted fewer nature bytes than the stats code | `GetLoadedMonNature` masks with `NATURE_MASK` like `NatureEffectOnStat` and `InheritEggNature` ([Status screen](#status-screen)) |
| N3: most Batch 7 tests run on the debug ROM, whose bank layout differs | left as is: the bank `ASSERT`s cover the plain table reads, and the review's journey (release ROM: migration, EV gain, ZINC, Day Care, Everstone, egg, hatch, trade, save) was run again after the fixes, outside the repo |
| N4: the real-ROM half of `tooling/release_bps.py` runs only locally | to run with `GX_BASE_ROM` before cutting 7.0 ([release.md](release.md)) |

## Tests

The new tests live in `tools/gx/tests/natures/`, `save-compat/`, `status-screen/` and `breeding/`; the full list with what each checks is in
[tools/gx/tests/README.md](../tools/gx/tests/README.md). The B7.6 tests are in [their section](#tests-b76). Static checks need no emulator
(`b71_data.py`, `b73_layout.py`, `b73_struct_audit.py`).

| Test | Checks |
|------|--------|
| `natures/b71_data.py` (B7.1) | ROM bytes equal the sources; `GX_POKEAPI=<csv dir>`: the yields equal PokeAPI's; the 25 names fit 8 tiles; ZINC and PIERRE STASE in the item tables |
| `natures/b72_calcstat_golden.py` (B7.2) | `CalcStats` / `CalcStat` / `CalcSpDef` / `ComputeMegaStats` / `CeilSqrt16` against Python, a wild battle |
| `save-compat/b73_layout.py` | static: the struct offsets, 33 / 44, the SRAM addresses, `wEnemyMonNature`, the new routines |
| `natures/b73_struct_audit.py` | static: every source that names the new fields (count per file), no stat exp name left, the writers (`_AddPartyMon`, `SendNewMonToBox`, `WriteNatureByte`, `ConvertBoxMon`, `CreateEgg`, `HatchMakeMon`) |
| `save-compat/b73_ev_conversion_unit.py` | `ConvertBoxMon` for 65 536 values in each of the 5 slots against Python, the bonus equality, 600 random Pokémon through `CalcStats` and `CalcSpDef` |
| `save-compat/b73_v4_migration.py` | the v3 fixture: the whole file against a Python model, byte for byte; mon by mon in WRAM; v0, v1, v2, noise, a damaged box; idempotency; a version 5 file refused |
| `save-compat/b73_power_cut.py` | 14 cut points of the migration (the first seal included), each loaded to the same final file; the checksum is keyed from the first seal on |
| `save-compat/b73_downgrade.py` | the 6.9 build refuses a v4 file, a half-migrated one and the window before the first copy, untouched; a plain-checksum v4 file loads (taken as version 3: the migration skips its v4 structs) and is saved keyed |
| `save-compat/b7f_plain_version.py` | the version byte of a plain file ([above](#version-byte-of-a-plain-file)): the v3 fixture with 10 classes of byte (0-2, 4, 5, `$15`, `$7f`, `$80`, `$95`, `$ff`) gives the v3 migration with the phase bit kept; v2 with `$15` = v2; v0 with a noise or an empty block = v0; a 6.x block in a v2 file is kept; the empty-block limit; a keyed `$15` still refused |
| `natures/b7f_link_clobber.py` | the review's repro as a regression: a link session (partner byte `$15`, then 0) keeps the version and the step counter, the saved file reloads with the Day Care slot 2 and the happiness intact; the same session on the 6.9 build still writes the garbage, and 7.0 loads that file as version 3 |
| `natures/b73_ev_gain.py` | `GainEVs` for the 193 species and 700 random states against the model; real battles (participants, EXP. SHARE, caps, 510, level 100, link); the EXP. ALL item, with the option off and on, and the capture path |
| `natures/b73_vitamins.py` | the 6 vitamins from the real menus: +10, partial, caps, 510, messages, Sp. Def, GEN 1 `SPE`, the use table and the mart |
| `natures/b85_boss_natures.py` (B8.5) | every party of the 16 boss classes (Jessie and James since B10.3) has a record and its species match; `ReadTrainer` puts each table nature in the enemy struct (twice: rematch); `FindBossNature` found / not found; non-boss trainers keep the hash; a boss Pokémon's `wEnemyMonNature` |
| `natures/b73_creation.py` | every nature source with `Random` forced: wild (256 draws), alpha, Shiny Charm, trainer hash (8 non-boss trainers, rematch), mirror, caught, gifts, box, egg, hatch |
| `natures/b74_nature_unit.py` | `CalcStat` by direct calls for 25 natures x 6 stats x levels 1 / 50 / 100 x 8 species x DV / EV bounds x `b` = 0 / 1 against the Python model (`nature_tools.stat`), the guard (no marker, 25-31, free bits), the 20 effects against Bulbapedia, floors at level 1, the cap (raised 912 -> 999, lowered 1 000 -> 900, level 255), HP, registers kept, the Gen 1 Special |
| `natures/b74_battle.py` | wild battle mons (25 natures, then real battles), `LoadEnemyMonSpDef`, trainers (Brock, Surge, Rival, Lance: stored stats, battle mon, Sp. Def) and the mirror match, `GetEnemyMonStat` for a critical hit, the link invariant, the party's stats and Sp. Def in real battles, a box mon on the status screen, a capture, the 20 Megas x 4 natures, GEN 1 rules |
| `save-compat/b74_migration_stats.py` | the fixture's party and 5 crafted saves with every nature (30 Pokémon): the party equals the model byte for byte, HP and max HP unchanged, eggs and fainted at 0 HP, the saved file the same |
| `status-screen/b75_nature_screen.py` | the 25 names from the tile map; the palette map, palette RAM and **rendered pixels** of the labels for each nature (none when neutral); both layouts; the panel values and the 1512 total; colours gone under the panel and on page 2, back after; party, battle, PC box and Day Care entries; the egg page unchanged; the review sheet |
| `natures/b84_mints.py` (B8.4) | the 21 mints from the real menus, the refusals, the shop ([Mints](#mints-b84)) |
| `held-items/b96_pc_daycare.py` (was `breeding/b77_everstone.py`, B7.7) | the gift, no keeper prompt any more, `CreateEgg` with each holder and without (uniform), non-nature holder bytes ignored; [breeding.md](breeding.md#everstone-held-b96) |
| updated (they computed stats without a nature, or counted the tables) | `b71_data.py` (the tables' banks), `b73_struct_audit.py` (counts), `b72_calcstat_golden.py` (neutral byte, the wild battle with the drawn nature, EVs, `c = 6`), `b73_ev_conversion_unit.py`, `b73_vitamins.py`, `b73_v4_migration.py`, `b5_old_save.py`, `b5_nick_rename.py`, `b63_*`, `b65_old_save.py`, `b66_old_save.py`, `b66_egg_creation.py`, `b67_hatch_result.py` (`hatch_tools.expected_hatch`), `b67_hatch_save.py`, `b46_mega.py`, `g10_dv_viewer.py` (the panel), `h3_item_hooks.py`, `delivered_upgrade.py` (`converted_regions` recomputes the party); `b44b_60fps_side_by_side.py` walks to its start cell at 30 fps (the B7.4 timings moved an NPC and made the 60 fps step overshoot onto a door: a test-setup flake, not a game change) |

## Link cable (B7.6)

Design and options: [plan, section 6](batch7-natures-plan.md#6-link-cable)
(option A: the Gen 1 wire format plus a GX side channel). Code: `engine/link/link_gx.asm` (two entry points, in the
`Natures` section next to `CeilSqrt16` and `DerivedNature`), two `callfar` in `engine/link/cable_club.asm`, one WRAM label
(`wLinkOwnSideChannel`), the `LINK_SIDE_*` constants (`constants/serial_constants.asm`).

### The problem

The Cable Club sends the **live party** as it lies in WRAM, so a partner reads bytes 17-26 of each 44-byte struct. In v4 they
are six EVs, the nature byte and 3 reserved bytes; Red / Blue / Yellow (and older GX builds, and Crystal's Time Capsule) read
them as five 16-bit stat exp. Sent as they are, an HP EV of 0 and an Attack EV of 252 would be 252 HP stat exp on a Red
cartridge, and a received Red Pokémon would land in our party with its stat exp read as EVs and no nature.

### What crosses the wire

```mermaid
sequenceDiagram
    participant A as GX v4 (us)
    participant B as partner
    A->>A: EncodeLinkParty (before the patch lists are built):<br/>17-26 = EV² of HP, Atk, Def, Spe, Sp. Atk;<br/>Sp. Def EV + nature kept in wLinkOwnSideChannel
    A->>A: patch lists as today ($FE -> $FF), side channel copied at offset 150 of the list sent
    A->>B: random numbers, then the party block (Gen 1 format)
    B->>A: its party block
    A->>B: patch list + side channel (after its 2nd terminator)
    B->>A: its patch list (+ its side channel if GX v4)
    A->>A: unpatch both parties as today
    A->>A: DecodeLinkParties: ours from wLinkOwnSideChannel (exact),<br/>the partner's from its side channel, else the migration's rules
```

| Bytes of a struct | Sent as | Why |
|-------------------|---------|-----|
| 17-26 | `EV²` (16 bits, big endian) of HP, Atk, Def, Spe, Sp. Atk | `252² = 63 504` fits; `ceil(sqrt(EV²)) = EV`; a Red cartridge computes the stat the EV gives today. A square is never `$FE` (high byte at most `$F8`; low byte is 0 or 1 mod 4, `$FE` is 2 mod 4), and an EV is clamped to 252 first |
| 34-43 (stats) | as they are | the partner battles with them; **never recomputed** on the receiving side, so the two Game Boys cannot disagree whatever the natures |
| all the others | as they are | |
| Sp. Def EV, nature byte, 3 reserved bytes | the **side channel** | no room in the Gen 1 struct |

**Side channel**, 35 bytes at offset 150 of the 200-byte patch list that is sent: magic `47 58 34` ("GX4"; none of
`$00 $FD $FE $FF`), version 4, 6 × 5 bytes (Sp. Def EV, nature byte, 3 reserved bytes of each Pokémon, 0 for the unused
slots), a 7-bit sum of the version and the payload. Red / Blue / Yellow read the list up to its second terminator and stop;
the bytes after it are zeros for them. The payload has no `$FE` (EVs are clamped to 252, the nature byte is `$80-$98`, the
reserved bytes are 0). It is written **before** the patch lists are built, which is safe because the receiver does not rely on
the offset: see "Parser".

Our own copy of the side channel lives in `wLinkOwnSideChannel`, behind `wSerialEnemyMonsPatchList` in the same 480-byte union
(`wTileMapBackup` / `wSurroundingTiles` / the two patch lists), which nothing else uses between the encoding and the decoding.
It exists because the copy at offset 150 can be overwritten by a very long patch list (the lists grow with the number of
`$FE` bytes), and our party must come back exactly in every case.

### Parser (`FindLinkSideChannel`)

Over the received `wSerialEnemyMonsPatchList` (200 bytes, possibly shifted by a few bytes, as the stream is):
walk to the **second terminator** (`$FF`); skip the zeros after it (and a stray `$FD` / `$FE`, as the stock parsers do: the channel holds none, and `$FE` is what `Serial` leaves when the other side has nothing ready); require at least 35 bytes to be left in the list (a
channel cut by the end, or a read into the next buffer, is refused); compare the 4 header bytes; add up the version and 30
payload bytes (7 bits) and compare with the byte after them. Anything wrong gives "no side channel" (`de = 0`); a Red / Blue /
Yellow partner, an older GX build and a damaged transfer all land there.

### Decoding (`DecodeLinkMon`)

For each of the first `min(count, 6)` Pokémon of a party in Gen 1 format:

| Field | With a side channel | Without |
|-------|---------------------|---------|
| HP, Atk, Def, Spe, Sp. Atk EV | `min(252, ceil(sqrt(word)))` of bytes 17-26 | the same: **the migration's conversion** of the stat exp |
| Sp. Def EV | the channel's, clamped to 252 | the Sp. Atk EV (both stats used the Special stat exp) |
| nature byte | `$80` + nature of the channel if it is in `$80-$98`, else the derived one | `DerivedNature` (DVs + OT ID), the migration's |
| reserved bytes | 9.0 (B9.9): item, ball and 0, checked by `FinishLinkParty` ([link-protocol.md](link-protocol.md)); before 9.0: 0 (not read) | 0 |

It does not call `ConvertBoxMon`: that routine skips a struct that passes the v4 test, and an encoded struct can pass it (Spe EV 192
and Sp. Atk EV 0 send `$9000 $0000` in bytes 23-26, a v4-looking nature byte). The conversion is written again here, without
the test. `b76_link_unit.py` has that case.

### Invariants

- **The party is in Gen 1 format only between `EncodeLinkParty` and `DecodeLinkParties`**, both inside
  `CableClub_DoBattleOrTradeAgain` around the three exchanges and the unpatching; nothing saves, reads or shows the party in
  between (no `SavePartyAndDexData`, no menu). `DecodeLinkParties` always runs: there is no exit between them (a lost connection
  leaves the loops as before).
- Our party comes back **byte for byte** (a hacked struct, an EV above 252 or a bad nature byte, is repaired the same way it would
  be sent: clamped, derived).
- A received struct is always a valid v4 struct: EVs at most 252, a nature byte `$80-$98`, 3 reserved zeros. That includes the
  struct that `_AddEnemyMonToPlayerParty` copies in a trade (it copies bytes 17-26 raw, which is right now that `wEnemyMons` holds
  decoded structs), the one the battle loads (`LoadEnemyMonFromParty`) and the one the trade screens show.
- A received Pokémon gets its nature's effect at its next stat recalculation (level up, evolution, PC withdrawal); its stored
  stats are the sent ones.
- The exchange runs again after each trade (`CableClub_DoBattleOrTradeAgain`): the party after the trade is encoded and decoded
  again; `SavePartyAndDexData` (end of the trade) saves the decoded, v4 party.

### Happiness in a trade (B8.6)

Byte 7 of a party struct is the catch rate on Red / Blue / Yellow and the happiness in GX (since Batch 5). It crosses the cable
untouched in both formats (`EncodeLinkMon` and `DecodeLinkMon` only write bytes 17-26; the scripted-partner test compares whole
structs), so a GX partner already sends its real happiness. What decided its fate was `_AddEnemyMonToPlayerParty`, which wrote
`BASE_HAPPINESS` (70) into the received struct for every partner, as Crystal's Time Capsule does for Gen 1 mons.

- `DecodeLinkParties` stores whether `FindLinkSideChannel` found a valid channel in `wLinkGXPartner` (WRAM0, 1 byte at `$CF7B`, the first of the bytes B8.4 reserved, not saved;
  `EncodeLinkParty` clears it at the start of every exchange, so a session that fails before the decode leaves 0).
- `_AddEnemyMonToPlayerParty` keeps the received byte when the flag is 1, else writes 70. No new wire byte, no version bump.
- The flag cannot live next to the side channel: that sits in the union of `wTileMapBackup`, which the trade menus overwrite
  between the exchange and the trade.
- **What a partner sends**: a 7.0 / 8.x build its real happiness (valid channel: kept). A Red / Blue / Yellow build a catch rate and
  a GX build older than 7.0 its happiness without a channel: both 70, as before. A channel damaged in transit (bad sum) also gives
  70 and the derived nature, the same fallback as for the natures.
- **Eggs**: the byte of an egg is its hatch counter. The Cable Club refuses a party with an egg (`CableClubNPC`), so no egg
  is traded and none can come from a vanilla partner; a modified GX partner could send one, and with a valid channel it keeps its
  counter (resetting it to 70 would add about 70 cycles). `_AddEnemyMonToPlayerParty` also skips the Pokédex marks for an egg: it
  has no number, and `dec a` on 0 flagged bit 255 (outside `wPokedexOwned`).
- **Crystal** resets every non-egg Pokémon received in a trade to 70, Gen 2 to Gen 2 included (`AddTempmonToParty`, pokecrystal
  `engine/pokemon/move_mon.asm`); keeping the value between two GX builds is a deliberate GX deviation. **7.0 and 8.0**: a 7.0
  receiving from 8.0 still writes 70 (old code); an 8.0 receiving from 7.0 keeps its happiness (7.0 sends a valid v4 channel and byte 7
  is the happiness since Batch 5).
- Trading is still not a way to raise happiness: the value is the one the Pokémon had.

Tests: `happiness/h8_link_trade.py` (the routine, 9 cases: flag 0 gives 70 for any byte, flag 1 keeps 213 / 0 / 255 and an egg's
37, no Pokédex mark for an egg) and `natures/b76_link_trade.py` (the scripted partner: GX keeps 213 and the flag is 1 after both
exchanges, Red gives 70 with the flag 0, a damaged side channel gives 70 with the flag 0, the saved party holds the byte).

### Extension block (8.0)

**Problem.** 7.0 and 8.0 send the same v4 channel, so `wLinkGXPartner` was 1 for both and 8.0 could not protect a
7.0 partner from Hidden Power (move `$C0`, unknown to 7.0: [hidden-power.md](hidden-power.md#link-cable)). The
version byte could not be bumped: 7.0 compares the 4 header bytes and a sum that covers the version, so a v5
header would make 7.0 treat 8.0 as vanilla (happiness 70, derived natures, Sp. Def = Sp. Atk EV).

**Design.** 8.0 keeps the v4 channel byte for byte and writes a 6-byte block right after its sum byte (offset 185 of
the 200-byte list), where 7.0 never reads: 7.0's `FindLinkSideChannel` (identical in `gx-7.0`) stops at the v4 sum
byte, and the stock unpatch loops of every build stop at the second terminator. The reserved bytes of the v4
payload were the other candidate (7.0 does not read them, and the sum would absorb them); they were left alone
because they are per Pokémon (zero for empty slots) and belong to a future struct field.

| Bytes | Value (8.0) | Meaning |
|-------|-------------|---------|
| 0-2 | `47 58 45` ("GXE") | magic |
| 3 | `01` | length n of the payload, at least 1 |
| 4 .. 3+n | `C0` | payload; byte 0 = the last move ID the sender knows (`NUM_ATTACKS`) |
| 4+n | `41` | 7-bit sum of the length and the payload |

9.0 sends `n = 4` and appends the last item ID known and the ability slots ([link-protocol.md](link-protocol.md)); an 8.0 reads byte 0 and ignores the rest.

No byte is `$FD`-`$FF` (a move ID stays below `$FD`: asserted). `LinkExtBlock` is a template copied by
`EncodeLinkParty` (9.0 fills its two slot bytes and the sum); `FindLinkExtension` runs inside `DecodeLinkParties` only after a valid v4 channel.

```mermaid
flowchart LR
    A["v4 channel valid?"] -->|no| R["wLinkGXPartner 0<br/>shared last move $BF"]
    A -->|yes| B["GXE block after its sum byte:<br/>magic, 1 <= n, fits in the list, sum"]
    B -->|no: 7.0, or damaged| S["wLinkGXPartner 1<br/>shared last move $BF"]
    B -->|yes| C["wLinkGXPartner 1<br/>shared last move = min(byte 0, ours)<br/>($BF if byte 0 is below it)"]
```

`wLinkSharedLastMove` (WRAM0, after `wLinkGXPartner`, not saved) is set to `LINK_OLD_LAST_MOVE` (`$BF`) by
`EncodeLinkParty` and raised by `FindLinkExtension`. Both sides compute `min(ours, theirs)`, so they agree. It drives
three checks, all in [hidden-power.md](hidden-power.md#link-cable): the Trade Center refuses a Pokémon with a move
above it (`CheckLinkTradeMon`, before the choice is sent), the Colosseum does not start a battle when a party Pokémon
has one (`CheckLinkBattleParty`, right after the exchange), and Metronome rerolls such a draw in a link battle
(`MetronomePickMove`, 15 bytes in Battle Core). The texts (`PrintLinkRefusal`) live in the `Natures` bank; the Cable
Club (bank 1, a few bytes left) only calls them. The Colosseum refusal clears the "please wait" box and, before going
back to the room, plays the trade menu's music again: the exchange stops the music, and the room's fade into the
Pokémon Center's music needs one playing (silent, the game froze there in the tests).

| Partner | `wLinkGXPartner` | `wLinkSharedLastMove` | Hidden Power trade / battle |
|---------|------------------|-----------------------|-----------------------------|
| 8.0 | 1 | `$C0` | allowed |
| 7.0 | 1 | `$BF` | refused (7.0 still takes 8.0 for a GX v4 partner: natures and happiness as before) |
| GX older than 7.0, Red / Blue / Yellow | 0 | `$BF` | refused |

**Robustness.** A block cut by a shifted stream, damaged, or overwritten by a very long patch list is simply not
found: the partner is then taken for one that lacks the new moves, which refuses more, never less. The block needs
6 bytes after the channel; the shifted-stream tests (-5..+5) keep it. If one side found the block and the other did
not, they would disagree on Metronome and on the Colosseum check; that needs a transfer damaged on one side only,
the same exposure the v4 channel already accepts.

**For Batch 9.** Keep the v4 channel and this block; append new fields to the payload and raise the length: an 8.0
reads byte 0 and ignores the rest. Room: 15 bytes follow the channel at offset 150 (n up to 10); the parsers do not
rely on the offset, so `LINK_SIDE_OFFSET` can move down for more (the patch lists start at byte 10 and are a few
bytes long in play). Byte 0 means "the last move I know", not a version: a 9.0 with more moves sends its own last
move, and `min()` keeps an 8.0 partner at `$C0`.

### Limits

- No hardware test: the scripted partner tests what is sent and received, not the serial timing. A real-hardware or two-emulator
  check is worth doing before delivery (plan, Risks).
- A partner that is a GX v4 build is told apart from the others only by the side channel. That is how the happiness is kept
  ([above](#happiness-in-a-trade-b86)); a GX build older than 7.0 (no side channel) is a vanilla partner for it. An 8.0+
  partner is told apart from 7.0 by the [extension block](#extension-block-80).
- A stream shifted by more than a few bytes (the code already skips leading `$00 / $FD / $FE`) is handled for the side channel by
  skipping zeros after the second terminator; it is lost only if less than 35 bytes remain in the list, and the partner is then
  treated as vanilla (derived nature, Sp. Def = Sp. Atk EV).
- **Versions.** The parser accepts exactly version 4 (header compared as 4 bytes, and the sum covers the version). A build that
  needs more data must not bump the version: it keeps writing the v4 channel unchanged (the reserved bytes stay 0 until one of
  them gets a meaning that an old reader can ignore) and appends its own block, with its own magic, after the v4 one. An old
  build never looks past the 35 bytes, so nothing breaks. Bumping the version is for a change that must make old builds fall
  back to the vanilla rules (derived nature, Sp. Def = Sp. Atk EV), both ways. Accepting `version >= 4` was rejected: the sum
  covers the version byte, so a newer layout would need a rule for what its sum covers, for a gain nobody has asked for. Since B8.6 the same rule also decides whether the happiness of a received Pokémon is kept, so Batch 9's new cable block must follow it:
  an 8.0 that met a 9.0 with a bumped version would treat it as vanilla (happiness 70, derived natures). 8.0 follows the rule:
  its [extension block](#extension-block-80) comes after the v4 channel, which is unchanged.
- A stray `$FD` / `$FE` *inside* the 35 bytes still makes the parser give up (the fallback above); only the zeros before the
  magic are skipped. The channel is written where `IE` is `IE_SERIAL` only, so the risk is low.
- The decode costs about 7 frames at the end of the exchange (12 structs x 5 `CeilSqrt16`, about 480 `Multiply`), half of it on our
  own party (decoded from its squares with `wLinkOwnSideChannel`). It stays inside the 66-frame delay of
  the internal-clock side, so a vanilla master is not out-waited. Keeping our 5 squared EVs per Pokémon (30 bytes, 465 of the
  480 bytes of the union) would halve it; not done, no measurable effect.
- **Never share a ROM built between B7.3 and the B7.6 merge (`446eb6b7`).** A v4 build without the wire format sends the raw
  v4 bytes: a B7.6 partner would read them as stat exp (garbage EVs, derived nature), and the old build would store our squares as
  EVs and bytes 23-26 as nature and reserved bytes, unvalidated.
- Checked with an in-process two-ROM bridge (two PyBoy instances exchanging the three `Serial_ExchangeBytes` payloads, GX against
  GX, streams late by 1 and 3 bytes): both parties came back exactly. A serial-level link and a vanilla Red cartridge were not run.

### Tests (B7.6)

| Test | Checks |
|------|--------|
| `natures/b76_link_unit.py` | `EncodeLinkParty` / `FindLinkSideChannel` / `DecodeLinkParties` through a WRAM program and a hooked exchange: random parties of 1-6, the wire format and the side channel against the Python model (`tools/gx/link_tools.py`), the exact restoration, the shifted stream (-5..+5), a Red party against `nature_tools.convert_struct`, every kind of bad side channel, range checks, hacked structs, counts above 6; (8.0) the extension block sent at 185 and 18 received cases (8.0, 7.0, Red, a longer later block, bad magic / length / sum / value, cut, after a damaged channel, shifted) against `link_tools.shared_last_move` |
| `natures/b76_link_trade.py` | `CableClub_DoBattleOrTrade` with the scripted `Partner`: what is on the wire (patch list and extension block included), a trade with a Red, a GX 7.0-style and an 8.0 partner, the received struct, v4 after, SRAM party after the trade, the second exchange, streams late by 2-4 bytes; (8.0) `wLinkSharedLastMove`, the Hidden Power refusal against 7.0 and Red (both text pages, no nybble sent, the next Pokémon traded) and the Hidden Power trade with 8.0; the 7.0 build decoding the list 8.0 sent (natures from the channel) |
| `natures/b76_link_battle.py` | a link battle start with a Red, a GX 7.0-style and an 8.0 partner: our party unchanged at `InitOpponent`, the partner's structs, the enemy's stats as sent, EVs untouched; (8.0) Hidden Power in the party: no battle against 7.0 or Red (two text pages, back to the room), a battle against 8.0 |

### Budget and the banks (B7.6)

Measured at the merge into the batch branch (`446eb6b7`): ROM0 unchanged (344 bytes free); `bank1` (Cable Club) -16 bytes (two
`callfar`); the `Natures` section 1 176 -> 1 547 bytes (+371, `link_gx.asm`); `Stats` unchanged at 588 bytes (it keeps the two
nature tables); WRAM: `wLinkOwnSideChannel` (35 bytes) in the 480-byte tile map union, WRAM0 and SRAM unchanged. `make check`:
0 too wide, the same 5 warnings. The review fixes (the stray-byte skip in `FindLinkSideChannel`) added 8 bytes to `Natures`
(1 555; floating ROMX 986 660 free).

**Which code reads which table, and how the bank is guaranteed.** A floating section can move to another bank at any build, and
a plain `ld hl, Label` / `[hli]` reads the table of the bank that is mapped, i.e. the one of the code that runs. So each reader
either shares the section of its table or switches banks, and `main.asm` makes the build fail if that stops being true:

| Table | Reader | How | Guard |
|-------|--------|-----|-------|
| `NatureStatEffects` | `_CalcStat` (`stats.asm`) | plain load; the table is `INCLUDE`d in `"Stats"` next to `stats.asm` | `ASSERT BANK(NatureStatEffects) == BANK(_CalcStat)` |
| `NatureStatEffects`, `NatureNames` | the status screen (`status_screen_gx.asm`) | `GetFarByte` / `FarCopyData` with `BANK(...)`, so any bank | none needed |
| `EVYields` | `GainEVs` | plain load; the table is `INCLUDE`d in `"Natures"` | `ASSERT BANK(EVYields) == BANK(GainEVs)` |
| `CeilSqrt16`, `DerivedNature` | `link_gx.asm` | plain `call`; `link_gx.asm` is `INCLUDE`d in `"Natures"` | `ASSERT BANK(EncodeLinkParty) == BANK(CeilSqrt16)` (both routines are in `engine/pokemon/natures.asm`) |

Without the guard the failure is silent: every `CalcStat` would read its nature nibble from another bank, so the wrong +/-10 %
would land on every recalculated stat (level up, evolution, PC withdrawal, migration), and the save would store it.

**History.** B7.3 found that `GainEVs` read `EVYields` from a floating section of its own (`Nature Data`): the linker put both
in one bank until `Natures` grew, then they separated and `b73_ev_gain.py` failed (garbage EV yields). The fix (`a3a53c8a`)
put the table in `Natures`. B7.4 then moved the nature tables to `Stats`, beside the only plain reader of them.
