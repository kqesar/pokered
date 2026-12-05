# The 94 Johto species: data wired in (Lot 13a)

Lot 13a puts the import of [johto-species-import.md](johto-species-import.md) (94 species, modern base stats and types, the user's
decisions) into the real tables, in the formats of 11.4 ([species16.md](species16.md)) and 11.5 ([moves16.md](moves16.md)). Graphics
and cries are **Lot 13b** (below).
The species are in the release ROM's tables too, but nothing in Kanto's maps can produce one until Lot 14: the debug ROM reaches them
(party, wild battles, Day Care, Pokédex, trades), and the release behaves as before.

```mermaid
flowchart LR
    M["johto_staging/manifest.json<br/>(import: every field + source)"] --> W["johto_species/wire.py"]
    W --> C["constants/johto_species_constants.asm<br/>constants/johto_dex_constants.asm"]
    W --> D["data/pokemon/johto/*.asm<br/>(rows, per-species base stats, learnsets, dex text)"]
    D -->|"INCLUDE before the debug rows"| T["the 19 species tables"]
    M --> G["gen_tutor.py (bits of the new slots)"]
    M --> A["gen_abilities.py (stage V)"]
    W --> P["asset rows (13b): own pictures, icons, views, cries"]
```

## Ids and numbers

| | |
|---|---|
| Species | `FIRST_NEW_SPECIES` + k, **k in national Pokédex order of the import** (CHIKORITA `$0101` ... DUDUNSPARCE `$015E`); `DEF CHIKORITA EQU ...` in `constants/johto_species_constants.asm` |
| Pokédex number | `FIRST_NEW_DEX` + k = 194 + k (CHIKORITA 194, CELEBI 271, AZURILL 272, DUDUNSPARC 287): `DEX_*` constants, 194-200 in WRAM's flag range, 201-287 in the SRAM range |
| `NUM_JOHTO_SPECIES` | 94. `NUM_NEW_SPECIES` is 94 in the release and **97 in the debug ROM**: the 3 test species (clones of BULBASAUR, CHARIZARD, MEWTWO, low bytes MAGBY, SANDSHREW, SANDSLASH) now come **after** the Johto ones, ids `$015F-$0161`, numbers 288-290, all in the SRAM range |
| Debug ROM flag boundary | `DEX_WRAM_FLAGS` is 200 in both ROMs (it was 195 in the debug ROM so that 3 test species straddled the boundary: the real species do now) |

Low bytes: `$01-$5E`, never `$00`, `EGG` ($C5) or `$FF` (asserted by `b13a_data`). Save-stable: no Kanto id moved, the new ones are appended
(a test compares every species, move, item, ability and Pokédex constant of lot11-int `e4c785dd` with this tree).

## What each table got

Every row is the manifest's (the import's tables, **modern** stats, types, catch rate, exp, growth, gender, cycles, egg groups; see the
import page for the sources). `b13a_data` reads the built release and debug ROMs and compares each field of each species.

| Table | Rows | Notes |
|---|---|---|
| `BaseStats` (28 B) | dex 194-287 | level-1 moves: the Kanto-id ones in the header (at most 4); a move of `$101+` cannot be in a `db`, so it is a **level 1 entry of the learnset** (`learn_move_hi 1, X`) |
| `BaseSpecialDefense`, `EVYields`, `BaseGender`, `BaseEggGroups`, `BaseEggCycles`, `EggSpecies`, `EggMovePointers` | dex order | `EggSpecies` follows GX's rule (lowest stage; 0 for the undiscovered group): Marill hatches Azurill, Sudowoodo Bonsly, Wobbuffet Wynaut, Mantine Mantyke |
| `MonsterNames`, `EvosMovesPointerTable`, `MonAbilities`, `WildHeldItems`, `FollowerPalettes`, `PokedexEntryPointers` | slot `EGG + 1 + k` | French names (official, 10 letters; DEUSOLOURD and the 4 hand-written texts as the user accepted: `~/Pokemon-GX/johto-dex-texts-to-review.md`); the follower palettes are the import's real colours |
| Evolutions, learnsets | `data/pokemon/johto/evos_moves.asm` | 11.4 d word format (`evo_species`), 9-bit moves with bit 7 of the level byte; items: the stones and the 4 new items below |
| Pokédex | entries (category, height, weight, `text_far`) and the French texts | texts in their own floating section "Pokédex Text Johto" (the pinned text bank is full) |
| `TutorCompatibility` | rows now **37 B** (`TUTOR_FLAGS_LENGTH`) | bit `EGG + k` of each tutor move from the manifest's lists by `gen_tutor.py`; the Kanto bits are byte for byte the old ones; `TUTOR_TEST_BITS` is now the top 3 bits (debug only) |
| TM/HM bits | in the base stats (7 B) | the 55 Kanto TM/HM moves, as the import computed them |
| `MonColorsJohto` | 94 rows (+3 test rows) | now always included (the switch of 11.4 g, `NUM_NEW_SPECIES == 94`, is gone: the rows are the species') |

**Egg moves.** The egg-move lists name all 187 egg moves of the 94 species, **55 of them new moves** (Lot 13c): a move of 256+ is written `egg_move_hi MOVE`
(a `0` before the low byte, `macros/data.asm`), so Kanto's lists are untouched; 13a had dropped these 55 because the lists were 8-bit. `wire.py` writes them from the
manifest (`python3 -m johto_species.wire --eggs-only`: the full run cannot start again once the tables hold the Johto rows), and the breeding code compares both halves of a
move and carries the high bits of the parents' moves in `BM_MOVES_HI` ([breeding.md](breeding.md#egg-moves), "The egg: CreateEgg").

## What had to be created because the species need it

- **The 70 new move constants** (`SKETCH = FIRST_NEW_MOVE` ... `BEAT_UP`, Crystal's order, [save-v6-plan.md](save-v6-plan.md#the-70-new-moves)) in
  `constants/move_constants.asm`: the learnsets name them. Their **rows, names and effects are written by Lot 13c** ([johto-moves.md](johto-moves.md)): `NUM_NEW_MOVES` is 70 in every build.
- **4 evolution items**, `DUSK_STONE`, `PEAT_BLOCK`, `RAZOR_CLAW`, `RAZOR_FANG` (`$A2-$A5`, "PIERRE NUIT", "BLOC TOURBE", "GRIFFE RASOIR", "CROC RASOIR"; `ItemUseEvoStone`,
  the party menu's stone list, prices 2,000-2,100). They are not sold anywhere yet. `NUM_ITEMS` is `$A5`: 30 free ids remain (`$A6-$C3`).
- **17 abilities (stage V, 128-144)**: Sap Sipper, Super Luck, Plus, Huge Power, Moody, Speed Boost, Telepathy, Pickpocket, Magma Armor, Prankster, Contrary,
  Honey Gather, Suction Cups, Poison Heal, Bulletproof, Cud Chew, Armor Tail. **Id, French name, description and flags are complete** (`ability_data.py`, `gen_abilities.py`,
  reproduced byte for byte for 1-127). **As built in Lot 13c, the effects exist**: `ABILITIES_STAGE` is 5 and `ABILITY_LAST_ACTIVE` is 144 (`LAST_STAGE_V_ABILITY`), so the fallback to ability 1
  now applies to no ability (a slot that holds a stage V ability returns it: SLUGMA, MAGCARGO, YANMA, OCTILLERY, FARIGIRAF... have theirs in battle) and `GetMegaAbility` needed no change (no Mega form has a
  stage V ability). The rules, the code (`engine/battle/abilities_v.asm`, section `"Held Items"`) and the three abilities that are **inert in a single battle on purpose** (PLUS, TELEPATHE: they need an
  ally; CHERCHE MIEL: it picks Honey up in the overworld) are in [abilities.md](abilities.md#stage-v-lot-13c). The `b13a_data` check that pinned the inert state now asserts 144.

## Lot 13b: the assets

13b replaced every placeholder row: each species now has its own pictures, icon, follower views, menu icon family and cry. `wire.py` writes them (`asset_rows`, `base_stats`);
the placeholder list and the Kanto stand-ins are gone (`placeholders.json` deleted, the "rows are the stand-in's" check of `b13a_data` replaced by `b13b_assets_data`).

| What | Where | Source |
|---|---|---|
| Front and back pictures | `gfx/pics_johto.asm`: one `SECTION "Johto Pics <Name>"` per species (front and back share a bank, as `pics_gx.asm`); BaseStats rows name `<Name>PicFront / PicBack`; `gen1_pics_red/yellow.asm` rows point at the same Gen 2 pictures (the RED and YELLOW styles fall back, as for the 46 GX species) | 78 pokecrystal, 15 Polished Crystal, Ursaluna pokecrystal16-danielolivaw (first frame of the animation strip) |
| Party icons | `gfx/mon_icons_johto.asm`, 32 per floating section; `icon_pointers.asm` | Polished Crystal (Dudunsparce: pokeemerald-expansion, reduced) |
| Menu icon family | `menu_icons.asm`: Polished's family mapped to GX's ten (`ICON_FAMILY` in `wire.py`; a relative takes its Johto relative's, `ICON_ANCHOR`). It only chooses the party list's motion, since GX draws every icon from its own 2 frames | the manifest |
| Follower views | `gfx/follower_views_johto.asm`; `follower_view_pointers.asm` | pokeemerald-expansion reduction, then `retouch.py` |
| Cries | `data/pokemon/johto/cries.asm` | the manifest's headers |

Everything is generated from the staging PNGs under `gfx/pokemon/johto_staging/`, which stay where the import put them (the Makefile's `%.pic` / `%.2bpp` rules build them).

**Follower review.** On the contact sheet (x3, `~/Images/pokemon-gx-tests/johto-species/`) the automatic front views read worse than Polished's hand-drawn icons (a Furret as a brown tower, a Chinchou
as two flat blobs), exactly the case for which Kanto's `RETOUCH_FRONT` maps most species to `ICON`. `johto_species/retouch.py` therefore makes every front view the icon (2 frames, the same pixels the
party menu shows) and holds the two hand fixes that the review found (Azurill's side view, whose second frame was 3 pixels, takes the icon; Furret's back view is a hand grid). `python3 -m johto_species`
runs it after the reduction; it needs no clone. Backs and sides stay automatic: they read well at 16x16.

**Cries.** The 78 Crystal species' headers equal `pokecrystal/data/pokemon/cries.asm` byte for byte (asserted). The 16 relatives' are provisional by construction (their Johto relative's base cry, baby higher and shorter,
evolution lower and longer); they were auditioned against the only independent reference, DanielOlivaw's pokecrystal16 headers: for 11 of the 16 (Azurill, Wynaut, Mismagius, Honchkrow, Bonsly, Mantyke, Weavile,
Togekiss, Gliscor, Wyrdeer, Ursaluna) it picks the same base cry as ours with a pitch and length of the same order, and Ambipom, Yanmega, Mamoswine, Farigiraf and Dudunsparce have no usable entry there (default row
or absent). They were therefore kept (consistent convention, nothing exotic: the cry stays the relative's own); `b13b_assets_data` asserts the base cry, the shift (at most 200 in pitch, 25 % + 80 in length) and its
direction. No audio was listened to: a recording by ear is still the user's call.

**Room.** The assets cost about 100 KiB of floating ROMX (907 to 805 KiB free): pictures 640 B x 94, icons and views 512 B x 94, plus the pointer rows; ROM0, WRAM and HRAM are unchanged (573 B free in ROM0), the ROM is 2 MB.
All the new sections float (the pinned Kanto follower and icon sections are full) and land in banks `$40` and above; the bank bytes of the pointer rows make that invisible. `johto_budget.json` sets
the species item to `built: 94` (data 22 KiB + assets about 100 against the plan's 129 KiB): the central margin is 199 KiB, 99 KiB in the worst case.

**Credits.** README and `CREDITS_FR`: Ursaluna's pictures from DanielOlivaw/pokecrystal16 (an expansion of aaaaaa123456789 and vulcandth's pokecrystal16), the relatives' sprites from Polished Crystal.

**Tests** (`tools/gx/tests/johto/`, helper `tools/gx/johto_assets_tools.py`):
- `b13b_assets_data` (no emulator): both ROMs, 94 species: sprite dimensions, front / back pointers and banks, the built `.pic` bytes at the labels, Gen 1 picture rows, icon and view bytes against the PNGs encoded by the
  test itself, menu icon families, cry rows (78 equal to pokecrystal's, 16 relatives' shifts), distinct labels and addresses, no stand-in left, 2 MB and over 700 KiB of floating room.
- `b13b_assets_play` (debug ROM, guard on): the enemy's front and the player's back pictures in battle (normal and shiny, pixel for pixel against the PNG rendered with the manifest's colours), the status screen and the
  Pokédex data page (mirrored, as Gen 1 draws them), the party menu icons and palettes, the follower's view tiles, palette and OAM on the overworld, and `PlayCry` of all 94 species. Sheets: `b13b_play.png`, `b13b_battles.png`.

## Room (measured on the release ROM)

ROM0 573 B free (floor 300: unchanged, nothing in ROM0 grew), no WRAM or HRAM. Two pinned banks were full and gave way (the linker said so):
- **bank `$2C`** (colour code): `MonColorsJohto` and `FollowerPalettes` grew by 2.2 KB; the **DMG error screen** (`color/dmg.asm`, 1.2 KB, reached by `jpfar`) became its own floating section.
- **bank `$1C`**: the party icon types (+47 B) overflowed the section before the pinned `InitPartyMenuBlkPacket`; its `org $5fb6` in `layout.link` is dropped (it is `farcall`-ed by label), so it follows
  the previous section. The next growth there needs a new section.

Floating ROMX after the lot: 907 KiB free (`make check`'s johto_budget): the data cost about 22 KiB.

## Decisions and deviations

1. **Test species after the Johto ones** (above): the 11.4 tests that hardcoded `$0101-$0103` and numbers 194-196 were ported (constants, `NUM_JOHTO_SPECIES` offset); the Mega check with a
   256+ species of low byte KANGASKHAN now uses BAYLEEF (`$0102`); the random-pool duplicate check uses SANDSLASH / TEST_MON_3.
2. **The Diploma's completion test still counts every flag** (`CountDexOwnedSat` >= 192): while Johto is unreachable the release behaves as before; once Lot 14 gives a way to own
   Johto species, count Kanto's 193 numbers only (one routine) or the Diploma opens with 192 mixed species. Oak's aides and posters count the national total, as Crystal does.
3. **Stage V abilities inert** (above), recorded in the species' rows by comment. The 55 egg moves of the new moves, dropped in 13a, are back (13c).
4. **`PlayCry` of an id without a Pokédex number** (the fossils, the ghost) reads 6 bytes before `PokemonCries`: garbage that depends on the layout and can hang a harness call; nothing calls it for them in the game, and
   `b114a` no longer asks.
5. `names_english.asm` (the English names the old-save nickname migration compares against) is untouched: no old save holds a Johto species.
6. The generators of Kanto tables (`gen_breeding.py`, `gen_ev_yields.py`, `gen_wild_items.py`, ...) still write only the 193 rows: re-running one drops the `INCLUDE` of the Johto rows; the Johto rows
   come from `wire.py`. `gen_tutor.py` and `gen_abilities.py` were updated and reproduce today's files exactly.

## Tests

`tools/gx/tests/johto/` (`GX_BASE_DIR` = a release build of lot11-int `e4c785dd`, default `/var/tmp/gx/13a/base`):
- `b13a_data` (no emulator): both ROMs, the 94 species field by field against the manifest, the ids, the new items and abilities, save-stable constants, Kanto rows equal to the base.
- `b13a_species_play` (debug ROM, guard on): party with moves (including 9-bit ones), the header lookups, tutor bits, five wild battles and a fight round, nine evolutions (level, stones, happiness,
  the relatives' items) and three that must not happen, breeding compatibility and a CreateEgg, the Pokédex list and data page of DEUSOLOURD.
- `b13a_kanto_parity_evolution`: the release ROMs of the base and this tree, seeded, equal (the 11.4 d version of the parity test, now that the base has the fixes).
Ported: `b114a`, `b114b`, `b114d`, `b114e_dex_flags`, `b114e_dex_flows`, `b114f_*`, `b114g_johto_colors`, `b114g_scenes`, `b114g2`, `b115d`.
