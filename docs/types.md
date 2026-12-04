# Modern types and base stats (B10.6c, release 10.0)

Every species uses the types and base stats of the current games, the 151 of Kanto included: Clefairy and Clefable are
FAIRY, Jigglypuff and Wigglytuff NORMAL / FAIRY, Mr. Mime PSYCHIC / FAIRY, Magnemite and Magneton ELECTRIC / STEEL; 57 species
get the base stats of today (Pidgeot Speed 101, Pikachu Defense 40, Charizard Sp. Atk 109, Chansey Sp. Atk 35, ...). The Mega
forms already were PokeAPI's. The 42 species GX adds already were, and the base Sp. Def table too ([special-split.md](special-split.md)).
Catch rates, base exp, growth rates, moves and TM / HM lists are untouched.

## Data

`tools/gx/gen_modern_stats.py` rewrites the stat line and the type line of the 193 `data/pokemon/base_stats/*.asm` from PokeAPI
`pokemon_stats.csv` / `pokemon_types.csv`, read at the commit pinned in `gen_ev_yields.py` (`POKEAPI_REF`, the same as the EV yields: a
re-run gives the same files on any day). Idempotent; 61 files changed. The Special slot of the base data is the modern **Sp. Atk**.

| Rule set | What the single "Special" is |
|----------|------------------------------|
| MODERN | Sp. Atk (the base data slot) and Sp. Def (`BaseSpecialDefense`), as before |
| GEN 1 and every link battle | one Special = the modern Sp. Atk, the Sp. Def is never read. Unchanged design ([special-split.md](special-split.md)); for many species this moves the Special from Gen 1's single value to the modern Sp. Atk (some go down: Chansey 105 to 35, Tentacruel 120 to 80; Charizard goes up, 85 to 109) |

The HP column did not change for any species, which is what keeps every stored HP valid (below).

**The GEN 1 rule set keeps modern types.** The option reproduces Gen 1 *mechanics* (critical hits, accuracy, sleep, freeze, the one
Special, the catch formula); it never touched data, and the Gen 6+ chart ([type-chart.md](type-chart.md)) and the Dark / Steel / Ghost /
Fairy types are not tied to it. A GEN 1 player who wants Clefairy as Normal has no reason to want Magnemite as Electric only and
Steelix to exist. The one place that needs Gen 1 data is the cable, where the other Game Boy is the judge (below).

## Where the types live, and what refreshes them

Types and the four computed stats are derived data: a struct stores them, but the species' base data can always give them again, so
**the save format does not change (still v5)**. The battle reads types from the struct for the player's party and a cable partner's
(`LoadBattleMonFromParty`, `LoadEnemyMonFromParty`); a wild or trainer Pokémon gets them from the species header, so those were
modern at once; the Pokédex, the status screen and the Pokédex type pages read the header too. Hall of Fame records hold species,
level and name only.

```mermaid
flowchart LR
    old["struct of 9.0.1<br/>old types, old stats"] -->|CONTINUE: RecalcPartyStats| party["party struct<br/>modern types, 4 stats"]
    old -->|PC withdraw, Day Care: _MoveMon| party
    cable["struct from a partner<br/>Gen 1 types, its stats"] -->|_AddEnemyMonToPlayerParty| party
    base[("BaseStats<br/>modern")] --> party
```

| Entry | Routine | What it does |
|-------|---------|--------------|
| Load a save (`TryLoadSaveFile`) | `RecalcPartyStats` (`engine/pokemon/natures.asm`) | for each party Pokémon: types from the header, then Attack, Defense, Speed and Special again from level, DVs, EVs and nature (the code the v4 migration already used) |
| Withdraw from the PC, take back from the Day Care (both slots) | `_MoveMon` (`add_mon.asm`) | it already recomputed the stats from the base data; it now copies the header's types too |
| Receive a Pokémon through the cable | `_AddEnemyMonToPlayerParty` | `RefreshPartyMon`: the partner's Gen 1 types and older stats become this build's |
| Evolution | `SetPartyMonTypes` (unchanged) | the header's types |

**What is never refreshed.** An **egg** (the species list says `EGG`; the struct keeps the real species, [breeding.md](breeding.md#eggs-b64)) and a
struct whose species has **no base data** (0, past the last species, `$FF`, the egg's own index `EGG`, the fossils and the ghost: no Pokédex
number) stay byte for byte as they were, on every path: `RecalcPartyStats` (CONTINUE), `RefreshPartyMonDE` (trade arrival),
`RefreshPartyTypes` / `LinkBattleGen1Types` / `EncodeLinkMon` (the link-battle type swap, which also leaves an egg alone so the pair stays
symmetric) and the type copy of `_MoveMon`. `GetMonHeader` of such an index reads past the table, so the refresh would write garbage, and
before 10.6c a trade kept these structs as sent. The v3 to v4 migration still brings an egg's stats to its nature
(`RecalcPartyStatsWithEggs`, as it always did; they come back at hatching anyway). Models: `nature_tools.recalc_party_struct(raw, base,
egg=...)` and `refreshed_regions`; test: `happiness/h8_link_trade.py`.

Boxes and the Day Care slots are **not** rewritten in SRAM at load (it would touch twelve checksummed boxes and make a save written by
10.0 differ from one the player may still want to carry back); the Pokémon in them are refreshed the moment they come out. Nothing else
reads a box struct's types.

**HP.** `RecalcPartyStats` writes neither HP nor max HP: no species changes its base HP, so max HP is the same, a hurt Pokémon keeps
its HP, a fainted one and an egg stay at 0, and no HP can exceed max HP. (`b106c_data.py` asserts "no base HP changed since 9.0.1"; a
future change of a base HP needs a rule for the current HP.)

## Cable (Gen 1 partners and older GX)

Every Game Boy of a link battle computes the whole battle locally, so both must read the same bytes. Rules:

1. **Stats travel as computed** and a battle never recomputes the partner's struct (unchanged since 7.0,
   [battle-rules.md](battle-rules.md)). Each Game Boy therefore uses the same Attack, Defense, Speed and Special for both sides whatever
   its own tables say.
2. **Types on the wire are Gen 1's for the seven species that changed, whoever the partner is**: `EncodeLinkMon` rewrites the struct's two type bytes from
   `LinkGen1Types` (Clefairy, Clefable, Jigglypuff, Wigglytuff NORMAL, Mr. Mime PSYCHIC, Magnemite, Magneton ELECTRIC). So Red / Blue / Yellow
   (no FAIRY, no STEEL) and every GX from 7.0 to 9.0.1 read the Pokémon they always read, and a 10.0 partner reads the same. The other species
   are sent as they are (GX-only species cannot exist in a Gen 1 game; the GHOST byte `$1B` that GX always sent is unchanged).
3. **Our own side of a link battle uses the same bytes**: `DecodeLinkParties` gives our party its modern types back after the exchange
   (the Trade Center needs that). What happens next depends on the **data level the two Game Boys share**
   ([link-protocol.md](link-protocol.md#types-and-stats-the-data-level-100), `wLinkGXPartner`):
   - **Level 1, two 10.0 games (`wLinkGXPartner` = 2): modern types on both sides.** `DecodeLinkParties` gives the partner's party its species' types
     (`RefreshEnemyTypes`, which replaces the Gen 1 ones it sent), and the Colosseum skips `LinkBattleGen1Types`. Both Game Boys hold the same
     modern bytes, so STAB and the chart match.
   - **Level 0, an older partner (9.0.1, 9.0, 8.0, 7.0, Red / Blue / Yellow): the Gen 1 fallback.** The Colosseum puts the Gen 1 types on our party
     just before `InitOpponent` (`LinkBattleGen1Types`) and takes them off after the battle (`RefreshPartyTypes`); the partner's are the ones it
     sent. A **link battle against it uses Gen 1 types for these seven species**.
   The chart stays Gen 6+ on all sides (a 7.0 to 9.0.1 partner has it too; a real Gen 1 cartridge never had it, a limit that predates this step).
4. **Critical hits read the base Speed of the species** (`wMonHBaseSpeed`), the only species table a battle reads outside the structs. Four
   species got faster (Pidgeot 91 to 101, Raichu 100 to 110, Dodrio 100 to 110, Electrode 140 to 150), so in a link battle
   against a partner of level 0 `LinkGen1BaseSpeed` (`engine/battle/core.asm`) answers with the old value (it returns at once when
   `wLinkGXPartner` is 2): both Game Boys get the same threshold whichever build they run.
5. **A Pokémon received by trade** is refreshed on arrival (above): a Gen 1 Clefairy joins as FAIRY, with this build's stats.

| Partner | Sees | We see | Link battle |
|---------|------|--------|-------------|
| 10.0 (data level 1) | Gen 1 types (it replaces them), our computed stats | its species' types, its stats | **modern types**, modern base Speed |
| 9.0.1 and older GX | Gen 1 types, our computed stats | its own (Gen 1) types, its stats | Gen 1 types, Gen 1 base Speed |
| Red / Blue / Yellow | the same | its types, its stats (stat exp converted as before) | the same |

## Everything else that reads types

Pokédex, status screen and move info read the species header (modern at once). Battle code reads `w{Battle,Enemy}MonType`: STAB,
the chart, weather immunities, abilities (the type-conversion and type-resistance abilities read the battle types), trainer AI and smart AI,
Conversion, Leech Seed, Transform, Mega Evolution (a form carries its own types, PokeAPI's). Hidden Power depends on the DVs, follower
palettes on the species: nothing changes there.

M1 (10.0), **MODERN rules only** ([battle-rules.md](battle-rules.md#modern-type-immunities-of-status-and-fixed-damage-moves-m1)): STEEL types cannot be poisoned, ELECTRIC types cannot be
paralysed, and the fixed-damage moves respect the type chart (Dragon Rage on a Fairy, Sonic Boom on a Ghost...). GEN 1 rules and link battles keep the
Gen 1 behaviour, since a Gen 1 partner does not have these rules. Not done: Counter and Bide (they reflect or store damage, not a fixed amount).

## Tests

All in `tools/gx/tests/type-chart/`:

- `b106c_data.py`: the ROM against PokeAPI (pinned CSV in `$GX_POKEAPI`) for the 193 species (types, five stats, Sp. Def) and the 20 Mega
  forms; against a build of the `gx-9.0.1` tag: exactly seven species changed types, no base HP changed, the other base data and the 42 GX
  species did not change; `LinkGen1Types` and `LinkGen1BaseSpeed` list exactly what changed, with the 9.0.1 values.
- `b106c_save.py`: a save made by the **real 9.0.1 release ROM** (`save-compat/fixtures/v5_gx901_types.sav`, regenerated by
  `save-compat/make_types_save.py --regenerate`) with Clefairy, Jigglypuff, Mr. Mime and Magnemite (hurt and fainted ones among them) in the
  party and the box and Mr. Mime in the Day Care, with Pikachu and Pidgeot as stat controls: old data in the file, modern types and the model's
  stats after CONTINUE, HP and every other byte as saved, version 5, box and Day Care withdrawals refreshed, a second save and load.
- `b106c_link.py`: the wire (no FAIRY / STEEL byte, Gen 1 types for the seven), our party back to modern after the exchange, the Colosseum
  start against a Red-style partner and the **real 9.0.1 build's own `EncodeLinkParty`**, trade arrival, the critical-hit thresholds.
- `b106c_battle.py`: twenty `AdjustDamageForMoveType` cases (Fairy vs Dragon x2, Dragon vs Fairy x0, Ground vs Magnemite x4, ...) and a real wild
  battle where Clefairy's MOONBLAST gets x2 and STAB, and none with a 9.0.1 struct.
- `b106c_link_pair.py` (I2): two emulated Game Boys, each running its own build (10.0 with 10.0, and the real 9.0.1, 9.0, 8.0, 7.0 builds and
  pret's Red as partners), a Colosseum battle (the two views mirror each other every turn; modern types in RAM on both sides of a 10.0 pair, Gen 1 on the
  10.0 side against the others) and a trade per pair. `b106c_link.py` also covers a scripted 10.0 partner and `RefreshEnemyTypes`.
- Updated: `natures/b99_link_unit.py` (our types are no longer compared byte for byte: Decode restores them from the species).

## Player-facing note (French)

Tous les Pokémon utilisent désormais leurs types et statistiques de base actuels, Kanto compris (Mélofée et Mélodelfe sont Fée, Rondoudou et Grodoudou Normal/Fée, M. Mime Psy/Fée, Magnéti et Magnéton Électrik/Acier).
Tes anciennes sauvegardes sont mises à jour toutes seules ; en combat par câble, deux jeux 10.0 se battent avec les types modernes ; contre une ancienne version ou une version rouge/bleue/jaune, ces sept Pokémon gardent leurs anciens types.
