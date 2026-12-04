# Save version 5 (Batch 9, step B9.3)

Batch 9 gives Pokémon a **held item**, a **capture ball** and an **ability**. All three live in the Pokémon struct,
in bytes that save version 4 reserved for this purpose. The struct sizes and every SRAM address stay the same. Version 5 changes
what those bytes mean, and the game moves to it automatically, one way, at the first load.

Next version: [save-v6-plan.md](save-v6-plan.md) (layout frozen at 11.0, built in Lot 11: species high byte in byte 26, move high bits in byte 25
bits 4-7, a Johto block, PC items in SRAM). Release 10.0 stays v5. **Step 11.1 built the version-gated part**
(`GX_SAVE_VERSION` = 6: the PC items in SRAM, the Johto badge byte, `MigrateToV6`): a v5 file is migrated at the first boot of that
build, one way, the way this page describes for v4 to v5; see "11.1 as built" in [johto-engine-plan.md](johto-engine-plan.md#111-as-built).
Two things of this page change with it: `MigrateToV5` is now **gated by the file's version** (below 5 only: `FinishMigration`
also runs for a v5 file, and the Everstone bits are never cleared), and a v5 file that this page's tests produce is v6 after a load.

Plan and decisions: [batch9-plan.md](batch9-plan.md#save-v5) (D8, D14, D15, D16). The v4 format and its migration are in
[natures.md](natures.md#struct-save-version-4); this page only covers what v5 adds.

## The struct

| Byte | v4 (7.0, 8.0) | v5 (9.0) | Constant / label |
|------|---------------|----------|------------------|
| 23 | bit 7 marker, bits 0-4 nature, bits 5-6 **0** | bits 5-6 = **ability slot**: 0 derived, 1, 2, 3 hidden | `MON_NATURE`, `ABILITY_SLOT_MASK` (`constants/ability_constants.asm`) |
| 24 | reserved, 0 | **held item**, 0 = none | `MON_ITEM`, `\1Item` |
| 25 | reserved, 0 | bits 0-3 **ball code** (0 POKé, 1 SUPER, 2 HYPER, 3 MASTER, 4 SAFARI; 5-15 for Johto), bits 4-7 reserved | `MON_BALL`, `BALL_MASK`, `BALL_CODE_*`, `\1Ball` |
| 26 | reserved, 0 | reserved, 0 (Batch 11) | `MON_GX_RESERVED`, `\1Reserved` |

A v4 file holds 0 in every one of these bits. v4 writes the nature as `$80 | nature`, and the cable decodes the reserved
bytes as 0. In v5, 0 means "no item, a POKé BALL, a derived ability slot". So **no Pokémon of the party, the boxes or the
Hall of Fame needs converting**. Slot 0 is resolved when the Pokémon is read (`GetMonAbility`, [abilities.md](abilities.md)).
It is not stored by the migration.

`save-compat/b93_layout.py` checks the offsets, the masks (nature, slot, marker and ball do not overlap), the version
constants, the item numbers and tables, the WRAM bytes, and the SRAM addresses (equal to the 8.0 build's).

## The version chain

```mermaid
flowchart TD
    L[TryLoadSaveFile] --> M[LoadMainData<br/>keyed or plain checksum]
    M -->|version > 5| R[refused: file destroyed,<br/>nothing written]
    M --> U[UpgradeGXSave<br/>v0..v2 steps, MigrateToV4 if v3,<br/>wGXSaveVersion = 5, carry]
    U -->|no carry: already v5| P[play]
    U -->|carry| E[LoadGXExtData<br/>saved copy -> play copy]
    E --> F[FinishMigration]
    F --> C2[ConvertDayCare2Play<br/>slot 2, v3 files only]
    C2 --> V5[MigrateToV5<br/>hook HOOK_MIGRATE_TO_V5]
    V5 --> S1[SavePartyAndDexData]
    S1 --> S2[SaveGXExtData]
    S2 --> S3[SaveMainData<br/>version byte 5: the commit]
    S3 --> P
```

- **One load, every step.** A v3 file goes through `MigrateToV4` and then `MigrateToV5` in the same load, with one
  migration save (`save-compat/b93_v3_chain.py`). No v4 file is ever written in between.
- **`MigrateToV5` runs in `FinishMigration`, not in `UpgradeGXSave`** (a deviation from the plan). The Everstone bits and the
  Day Care slot 2 live in the extension block, which is only loaded after `UpgradeGXSave` (by `LoadGXExtData`). In
  `UpgradeGXSave` the step would read the previous game's block. `FinishMigration` runs exactly when a migration happened,
  after the block is loaded, and before the three copies.
- **`RepairPlainSaveVersion` is unchanged.** It already maps any version byte of 4 or more in a plain file to 3, since only a
  keyed file can be v4 or newer.

### No way back

`GX_SAVE_VERSION` is 5 and the v4 checksum key (`$a5`) is kept. 7.0 and 8.0 accept the key, then refuse any version above
4 in `TryLoadSaveFile` (`cp GX_SAVE_VERSION + 1`): "file destroyed", no CONTINUE, nothing written.
`save-compat/b93_downgrade.py` runs both releases on a v5 file and compares the cartridge RAM byte for byte. The warning
from natures.md still applies: an old build that starts a **New Game** and saves overwrites the file.

## `MigrateToV5`: the Everstone at the Day Care (D16)

In 7.0 and 8.0 the PIERRE STASE given to a Day Care keeper was a flag: bit `BIT_BREED_EVERSTONE_SLOT1` / `_SLOT2` of
`sGXBreedFlags`. In 9.0 the stone is a held item. `MigrateToV5` (`engine/pokemon/save_v5.asm`) puts `EVERSTONE` in byte 24 of
the Pokémon in a slot whose bit is set:

| Slot | Struct | Reaches the file with |
|------|--------|-----------------------|
| 1 | `wDayCareMon` (WRAM, main data) | `SaveMainData` |
| 2 | `sGXDayCare2Mon` in the **play** copy of the extension block, and in the saved copy with its checksum | `SaveGXExtData` (play -> saved: identical bytes) |

Rules:
- The stone goes only into an empty hand (byte 24 = 0), and only when the slot is in use. A bit left set with no Pokémon
  in the slot is ignored (`b93_v5_migration.py` D).
- The bits are **not cleared**, and the stone in the bag stays (D16). Nothing sets them from v5 on, and B9.6 stopped reading them:
  `InheritEggNature` now looks at the Pokémon the Day Care keeps, and its held stone.
- The routine writes the same byte at every run. That makes it **idempotent**, which is what makes every power cut safe.

## Power cut

`FinishMigration` writes the party, then the extension block, then the main data. The main data holds the version byte, so it
is the commit:

| Cut before | File | Next load |
|------------|------|-----------|
| `MigrateToV5` | v4, as 8.0 wrote it | migrates again |
| `SavePartyAndDexData` | v4; slot 2's stone is in both copies of the block, the saved checksum right | migrates again, slot 2 already holds its stone |
| `SaveGXExtData` | v4, party written unchanged | the same |
| `SaveMainData` | v4 main data, the block written (identical bytes) | the same |
| (done) | v5 | no migration |

`MigrateToV5` writes slot 2's stone into the play copy, then into the saved copy with its checksum, in two consecutive
stores (as `RepairPlainSaveVersion` does for the version byte). The block copy of `SaveGXExtData` then rewrites identical
bytes, so a cut inside it keeps the old checksum valid and the slot. Cuts inside a copy otherwise behave as in any save of
this game:
- inside `SaveMainData`, the main data with version 5 copied and its checksum not (`SealMainChecksum`, its second call in
  the migration save: the first one seals `SavePartyAndDexData`'s copy): a stale checksum, the file is destroyed;
- between the saved byte and its checksum (one instruction, `MigrateToV5.sealSaved`): the block is reset at the next load,
  and slot 2 and the breeding flags are lost.

`save-compat/b93_power_cut.py` cuts at each point, for both fixtures, and requires the next load to write the same file as an
uninterrupted one, byte for byte, with no struct converted.

### The migration's struct test (`IsV5BoxMon`)

`ConvertBoxMon` skips a struct that `IsV5BoxMon` calls converted. The test is 8.0's (`IsV4BoxMon`) with one value more:

- the nature byte is `$80`-`$98` (the marker and a nature, no ability slot);
- byte 24 is 0 or `EVERSTONE`, the one item a migration writes;
- bytes 25 and 26 are 0.

**Only v3 data reaches it.** `MigrateToV4` runs for a v3 or older file only, and `ConvertDayCare2Play`, which `FinishMigration`
runs at every migration, returns at once when the file's own version byte (`sGXSaveVersion`, still the old one: the commit
has not run) is 4 or more. 7.0 and 8.0 never converted slot 2 of a v4 file either. So a struct with an ability slot, a ball
or another item never comes here, and slot 2 holding its stone after a cut (below) is not converted again.

**False positive bound: 8.0's.** A v3 struct has stat exp in these bytes (Speed high and low at 23-24, Special at 25-26). It
passes only with a Speed stat exp of `$80xx`-`$98xx` whose low byte is 0 or `$78`, **and** a Special stat exp of 0. Every
battle gives Special stat exp, so this does not happen in play.

**Why not a looser test.** The first B9.3 version masked the slot and accepted any item up to `NUM_ITEMS` and any ball up to
15, to keep slot 2's stone. That let a realistic 6.x Pokémon through: a CARBOS-boosted one (Speed stat exp 25 600 from the
vitamins, plus some battles) with a Special stat exp that is a multiple of 256 below 4 096. Its stat exp was kept as EVs, and it
held a key item (`$40`) with an unknown ball (14). `save-compat/b93_v3_vitamins.py` puts that struct in the party, the current
box, a PC box of each SRAM bank and both Day Care slots, plus a control at 8.0's bound (Speed `$8000`, Special 0, kept as 8.0
keeps it), and compares the file with `nature_tools.convert_struct`. The model's test (`nature_tools.is_v4`) is written from
the rule above, not from the ROM, so a migration test sees the ROM skip a struct the rule converts.

## New Pokémon: `InitMonGXBytes`

Every Pokémon the game creates gets its GX bytes from one routine, `InitMonGXBytes` (`engine/pokemon/new_mon_gx.asm`,
hook `HOOK_INIT_MON_GX_BYTES`). It writes byte 26, the ball, the item, and **the nature byte last**, as every writer of that
byte does. It replaces the reserved-zeros writer `WriteNatureByte` of B7.3.

```mermaid
flowchart LR
    A[_AddPartyMon<br/>gift, starter, fossil, egg,<br/>in-game trade, trainer party,<br/>caught into the party] --> W1[WriteNewMonNature]
    B[SendNewMonToBox<br/>caught or gift to a box] --> W2[WriteEnemyMonNature]
    C[_AddEnemyMonToPlayerParty<br/>cable trade] --> I
    W1 --> I[InitMonGXBytes<br/>de = struct + MON_NATURE<br/>a = nature byte, c = NEW_MON_*]
    W2 --> I
    I --> S[GetNewMonAbilitySlot<br/>B9.4]
    I --> T[GetNewMonItem<br/>B9.5: the caught Pokémon's item, a boss's item]
    I --> U[GetNewMonBall<br/>B9.7: the capture ball]
```

| Origin (`NEW_MON_*`) | Set by | Slot |
|----------------------|--------|------|
| `GIFT` | `wMonDataLocation` 0 | drawn (`ABILITY_ORIGIN_WILD`: 1 or 2) |
| `EGG` | `wMonDataLocation` `$40` | drawn; `InheritEggNature` keeps it when it copies a parent's nature |
| `TRADE` (in-game) | `wMonDataLocation` `$80` | 1 |
| `TRAINER` | a trainer party, no boss record | (species ^ trainer number ^ party slot) & 1 |
| `BOSS` | `FindBossNature` carry | the slot in the table byte; 0 there means as a trainer |
| `CAUGHT` | `WriteEnemyMonNature`, and `_AddPartyMon` in battle | the battle's slot (`wEnemyMonNature` bits 5-6), drawn if 0 |
| `LINK` | `_AddEnemyMonToPlayerParty` | kept from the received struct |

A wild Pokémon draws its slot when the battle starts. `PickEnemyMonDVsAndNature` ORs it into `wEnemyMonNature` (as wild, or
as alpha when `IsAlphaWildMon`), so the slot shown in battle is the one the caught Pokémon keeps. One more `Random` is called
after the nature (`natures/b73_creation.py`). A nature byte that is not a nature becomes nature 0, the B7.3 rule.
`natures/b93_nature_bits.py` checks every origin through the routine and the real paths of trade, gift, cable and boss.

The constants `NEW_MON_*` sit next to `ABILITY_ORIGIN_*` in `constants/ability_constants.asm`. The first five are the same
values, so the routine passes `c` straight to `GetNewMonAbilitySlot`.

### Writers and readers of the nature byte

Every writer keeps bits 5-6, and every reader masks them:
- **Mints** (`ApplyMint`): replace bits 0-4 only (already the case since B8.4).
- **`InheritEggNature`**: copies the parent's nature and keeps the egg's own slot.
- **Natures in stats, status screen, Everstone, boss table reads**: `NATURE_MASK` (bits 0-4).
- **Cable** (`EncodeLinkMon`, `DecodeLinkMon`): mask the slot before the `$80`-`$98` test, so that an 8.0 partner gets a byte
  it accepts. See [Link cable (B9.9)](#link-cable-b99): the slot travels in the extension block.

## Link cable (B9.9)

Item, ball and ability slot travel with the party: the 3 reserved bytes of each side channel entry carry item, ball and 0,
and the slots ride in the extension block (`n = 4`), because an 8.0 accepts nature bytes `$80`-`$98` only. The full format, the
rules per partner and the refusals are in [link-protocol.md](link-protocol.md). In short:

- between two 9.0 builds, bytes 23-25 of every Pokémon cross the cable and come back byte for byte; our own party is never
  changed by a session (B9.3's interim limit, slots back to 0, is gone);
- with an older partner the ball and the hidden ability are lost, and a Pokémon that holds an item is refused for the trade
  ("tient un objet. Retire-le avant l'échange.");
- a received struct is checked on arrival: an item that is not holdable or above what the partner knows, a ball code above 4, a
  slot field of an older partner and byte 26 all become 0.

## Items

- 20 new numbers, `LEFTOVERS` `$8E` to `SOOTHE_BELL` `$A1` (`FIRST_GX_HELD_ITEM`, `LAST_GX_HELD_ITEM`, `NUM_ITEMS` = `$A1`). The
  elevator floors move to `$A2`-`$AF`, which leaves 20 numbers before the HMs (`$C4`), as planned.
- French names of 13 tiles or fewer (`RESTES` ... `GRELOT ZEN`, the plan's list) and prices. None of them is a key item, and
  B9.5 and B9.6 gave them their effects and their sources.
- **BAIE, BAIE DOREE, BAIE MIRACLE** are used from the bag like potions (`ItemUseMedicine`: +10 HP, +30 HP, cures any status
  like a TOTAL SOIN). The other 17 are `UnusableItem`.
- **PIERRE STASE is no longer a key item** (price 3 000): it can be held, sold and tossed. Since B9.6 the Day Care keeper no longer
  asks for it: it is given to the Pokémon from the OBJET menu.
- `KeyItemFlags` has a bit for every number below the HMs, the floors included (0: they are never in the bag), and
  `IsKeyItem_` copies all of it, `(NUM_ITEMS + NUM_FLOORS + 7) / 8` = 22 bytes, into `wBuffer` (30 bytes, ASSERTed). It
  writes `wBuffer+0..21`; no byte of that union is live across the call.
- **Item names and prices left bank 1**, as a deviation: with the 20 new entries, the debug build's `bank1` overflowed by 231
  bytes. Every reader already switches to `BANK(ItemNames)` / `BANK(ItemPrices)`, so the data moved to the floating section
  `"Item Data"` with no code change.

## ROM-derived fields refreshed on load

A save holds a copy of the current map's header and of everything the game derived from the ROM when it entered the map.
CONTINUE used to trust that copy (`BIT_NO_PREVIOUS_MAP` made `LoadMapHeader` return before reading the ROM), so a build
that moved a map in ROM crashed there or drew garbage: the saved script pointer ran into other data. This is **not new
with 10.2**: 8.0 -> 9.0 moved 70 maps (Day Care, Saffron's Pokémon Center, Route 2, Victory Road 1F...) and 7.0 -> 8.0
moved 75 (three of them, Viridian Gym, Pewter Gym and Celadon Mansion 3F, only their blocks), and 9.0 players had it for any 8.0 file saved there. 10.2 made it visible (the gate grew by 162 bytes and
Bill's house moved behind it), and every Johto lot would have moved more.

Since 10.2 a load from a save runs `LoadMapHeader` in full, like any map change (`SavedMapStash` / `SavedMapPlace`,
`engine/overworld/saved_map.asm`, hooks `HOOK_SAVED_MAP_STASH` / `HOOK_SAVED_MAP_PLACE`). It is done where the save is
consumed, so **every path** that loads a map from a save gets it (CONTINUE, the unreachable cable-club reload in
`home/overworld.asm`, any later one): they all set `BIT_NO_PREVIOUS_MAP` and end in `LoadMapHeader`. The fields below
are the ROM-derived bytes of the saved WRAM range (`wMainDataStart`-`wMainDataEnd`, `wSpriteData`), found by reading
`ram/wram.asm` for addresses, banks and tables:

| Saved field | Refreshed by |
|-------------|--------------|
| `wCurMapTileset` (without bit 7), `wCurMapHeight`, `wCurMapWidth`, `wCurMapDataPtr`, `wCurMapTextPtr`, `wCurMapScriptPtr`, `wCurMapConnections` | the header copy of `LoadMapHeader` (`MapHeaderPointers`) |
| `wNorthConnectionHeader` ... `wEastConnectionHeader` (connected map, strip source pointer in the neighbour's blocks, strip length, alignment) | `CopyMapConnectionHeader`, the connections of the new header |
| `wObjectDataPointerTemp` | the object pointer of the header |
| `wMapBackgroundTile`, `wNumberOfWarps`, `wWarpEntries`, `wNumSigns`, `wSignCoords`, `wSignTextIDs` | the object data of the map |
| `wNumSprites`, `wMapSpriteData`, `wMapSpriteExtraData` (movement byte 2, text id, trainer class / set), the picture, cell and movement byte of every NPC | the object data of the map, see "What stays" |
| `wTilesetBank`, `wTilesetBlocksPtr`, `wTilesetGfxPtr`, `wTilesetCollisionPtr`, `wTilesetTalkingOverTiles`, `wGrassTile`, `hTileAnimations` | `LoadTilesetHeader` (the `Tilesets` table) |
| `wGrassRate`, `wGrassMons`, `wWaterRate`, `wWaterMons` | `LoadWildData` |
| `wCurrentMapHeight2`, `wCurrentMapWidth2` | derived from the size, in `LoadMapHeader` |
| `wMapMusicSoundID`, `wMapMusicROMBank` | `MapSongBanks`, in `LoadMapHeader` |
| `wToggleableObjectList` | `MarkTownVisitedAndLoadToggleableObjects` (already ran on every load) |
| `wSpriteSet`, `wSpriteSetID` | `InitMapSprites` (`LoadMapData`) |
| `wMapViewVRAMPointer` | reset by `LoadMapData` |
| `wChannel5`-`wChannel8` (the four sfx sound channels: `MusicID`, `MusicBank`, `MusicAddress`, `LastMusicAddress`... all ROM addresses of the build that wrote the file; they sit in the saved range) | switched **off** (`SOUND_CHANNEL_ON` of `Flags1` cleared) in `LoadMainData`, before the menu plays a frame |

Not refreshed, on purpose: `wCurrentTileBlockMapViewPointer` (an address in WRAM, worked out from the cell and the width;
it is rebuilt when the player is moved), `wTrainerHeaderPtr` (a ROM pointer, but only live while a trainer engages
the player: no save is possible then), the `wXxxCurScript` bytes (indexes of the map script, not addresses), the toggled
objects and the event flags (player progress), and the follower (never saved: it snaps onto the player on a new map,
`FollowerTrack`).

### What stays, and where the player stands

`SavedMapStash` (first line of `LoadMapHeader`; it runs `SavedMapGuard` first) and `SavedMapPlace` (before
`LoadTilesetHeader`) decide. `SavedMapStash` keeps the saved size, header and NPCs aside in `wOverworldMap` (free until
`LoadTileBlockMap`).

- **The saved header is the ROM's** (the 10 bytes `wCurMapHeader`: tileset, size, blocks, texts and script pointers,
  connections byte): nothing moved, so the player stays on the saved cell **whatever the blocks say**. A map script
  opens cells after the load (Victory Road's boulder barriers, a cut tree) that the static blocks show closed; this
  is the case of every save made by the same build, and it was the case before 10.2 (review I1).
- **The header differs** (a build moved or resized the map): the saved cell stays when it is inside the map, walkable
  (the bottom-left tile of the 2 x 2 cell against the tileset's list in the ROM, unless the player surfs or stands on a
  warp) and the size is the same; otherwise the player goes to **warp 1** of the map (`wDestinationWarpID = 0`,
  `LoadTilesetHeader` loads the position of the warp and the block coordinates) and stops surfing. The follower is not
  saved, so it snaps onto him.
  *Price:* a cell that a script opens, in a map that moved in ROM, counts as a wall for this test: an old file saved
  on Victory Road 1F (9, 12) after the switch, or on a cut tree's cell of Route 2, once, goes to warp 1
  (and the boulders of the floor start at their ROM cells). It happens on the first load only: the next save has the
  new header. The alternative (no walkable test unless the size changed) would also let an old save stand in a wall
  when a future lot redraws a map without resizing it; nothing does that today, and the test is a net for it.
  The test is not cheaper to refine: the stored layout is not in the save, and the script's blocks are not
  applied yet when the cell is placed.
- **The same shape and the ROM still describes the same NPCs** (count, text / movement / trainer tables, pictures): the
  NPCs come back exactly as saved (cell, facing, a walk in progress). Otherwise they start at the cells of the ROM.
  `wGXLoadKeep` stops `LoadTilesetHeader` from moving the player on a dungeon-type tileset (caves, gates: it places
  the player on the destination warp for them on every map load).
- **A map without warps** has no warp 1 to go to. `SavedMapGuard` handles it before the header is read (it runs first in `SavedMapStash`): if its size
  changed, or the saved cell is outside it, the player goes to **warp 1 of the last blackout town** (`wLastBlackoutMap`: a town, Red's house
  or a Pokémon Center's town, not the Pokémon Center itself), the map the game itself sends a blacked-out player to.
  No map without warps changes size today (`b102_map_data_guards.py` fails the day one does: it needs a warp).
- **A map id the build does not have** (`wCurMap >= NUM_MAPS`: a save from a future build, or a region renumbering)
  goes the same way, to warp 1 of the last blackout town, or to `REDS_HOUSE_2F` when `wLastBlackoutMap` is not a map either (a new
  game's value). The scratch `wCurMapScript` of the lost map means nothing in the new one: it is set back to 0 (the per-map
  `wXxxCurScript` bytes are kept as saved). Johto's lots
  (regions) must route this guard and the header lookup through the region tables, giving old saves region 0.

**Saved script steps** (`wCurMapScript` and the `wXxxCurScript` bytes) are kept as saved: no map script table has
ever got shorter (`b102_map_data_guards.py` checks every `def_script_pointers` table against the 9.0 tag), so an index
is always in range. A bound check was left out: an out-of-range index reset to 0 would replay the first step of a
map's script (Oak's walk in Pallet Town, a gym's entry), a worse bug than the one it guards against. A lot that
shortens a table must handle the old indexes itself.

Files from before 10.2 are fixed on the fly: nothing is written until the next save. A file written by 10.2 and loaded
by 9.0 meets the old problem the other way round: **do not go back to 9.0** (9.0 cannot be fixed).

Tests: `save-compat/b102_moved_maps.py` (below) loads 15 real saves made by the 9.0, 8.0 and 7.0 release ROMs; `b102_c1_followup.py` the cases above.

## WRAM

The 14 bytes 8.0 kept free after `wLinkSharedLastMove` are all declared now, so the later steps never edit `ram/wram.asm`
in parallel: `wBattleMonItem`, `wEnemyMonItem`, `wPlayerAbility`, `wEnemyAbility`, `wBattleGXFlags`, `wBattleGXFlags2`,
`wLinkSharedLastItem`, `wCaptureBall` (the plan's optional 8th byte, B9.7), `wBattleWeather` (B9.13, from
[batch9-abilities-complete.md](batch9-abilities-complete.md)), and 5 free bytes. None is saved. Each step clears its own
bytes where the plan says.

Lot 10.1b ([johto-engine-plan.md](johto-engine-plan.md#101b-as-built-w5-w3-p1-done)) changed two things here without a
save-format change. The 3 free bytes are now part of `wGXScriptState` (39 transient, unsaved bytes gathered from the
transient `WRAM` section, free for the Johto script VM). And the last of the 3 Main Data bytes that B5.11 reserved,
after `wDailyFlagsDay`, is named `wCurRegion` (0 = Kanto, 1 = Johto): it was never written, so it is 0 in every v2 to v5
file and a saved game loads in Kanto; the save stays v5 and no saved offset moved.

## Ids a save stores (Lot 10 on)

A v5 save keeps these by index, so the index of an existing entry never changes after 9.0: **toggle bits**
(`wToggleableObjectFlags`, by position in `ToggleableObjectStates`), **event flags** (and with them the trainer flags), the **picture
ids of the map objects** (`wSpriteStateData1`), item, move, species, map and music ids. A new entry is appended after the last 9.0
one (toggles: `FIRST_APPENDED_TOGGLE` and `ToggleableObjectAppendedStates`, with an init event for their default; sprites after
`SPRITE_GAMBLER_ASLEEP`), a replaced object keeps its slot and its own event flag. `save-compat/b103b_stable_ids.py` compares all of
them with the `gx-9.0` tag, and `jessie-james/b103c_old_saves.py` loads real 9.0 saves ([jessie-james.md](jessie-james.md#old-saves)).
CONTINUE keeps the saved map header and sprite table: a map whose code or objects changed since the save needs the CONTINUE refresh
of the 10.2 lane to behave as a fresh load.

## Tests

| Test | What |
|------|------|
| `save-compat/make_v4_80_save.py --regenerate` | builds `fixtures/v4_gx80*.sav` with the **8.0 release ROM** (tag `gx-8.0`, built outside the repo, SHA1 checked): full party, 260 Pokémon in the boxes, a mint, Hidden Power, the stone at the Day Care slot 1 (slot 2 in the second file) |
| `save-compat/b93_v5_migration.py` | the 8.0 files load as v5: version, checksum, banks 0/2/3 untouched, every struct equal to 8.0's but the stone, idempotent, a stale bit with an empty slot |
| `save-compat/b93_power_cut.py` | a cut before each write, inside two copies and between slot 2's saved byte and its checksum, for both slots; no struct converted |
| `save-compat/b93_v3_vitamins.py` | a CARBOS-boosted 6.x Pokémon in every place is converted, the 8.0 control is kept (review C1) |
| `save-compat/b93_downgrade.py` | 8.0 and 7.0 refuse a v5 file and write nothing |
| `save-compat/b93_v3_chain.py` | v3 and v2 reach v5 in one load and one save |
| `save-compat/b93_layout.py` | offsets, masks, items, WRAM, SRAM, hooks |
| `save-compat/make_moved_maps_saves.py --regenerate` | builds `fixtures/moved_*.sav` with the **9.0, 8.0 and 7.0 release ROMs** (`link_tools.ref90_dir()` / `ref80_dir()` / `ref70_dir()`, SHA1 checked): the old gate (4 cells), Bill's house, Route 22 / 23 outside the gate, three controls, three 8.0 files in maps 9.0 had moved, two 7.0 files (Saffron's Pokémon Center, Pewter's Gym: its blocks alone moved) |
| `save-compat/b102_moved_maps.py` | each of them CONTINUEs with the current build's header, pointers, blocks and warps, on the saved cell (or warp 1 when the size changed), follower, an NPC's text, a warp (contact sheets in `~/Images/pokemon-gx-tests/save-compat-moved-maps/`) |
| `save-compat/b102_c1_followup.py` | saves of the current build: Victory Road 1F (9, 12) after the switch with a pushed boulder, a script-opened cell and a surfing save are kept; the same files with a changed header (a cell the blocks forbid goes to warp 1, a surfing player stays, NPCs from the ROM); the guard (unknown id, no-warp map resized or cell outside it, last heal point or Red's house, script step 0; a no-warp map with the right size kept); the sfx channels off after `LoadMainData` |
| `save-compat/b102_map_data_guards.py` | static, against the `gx-9.0` tag: map ids unchanged, a map whose size changed has a warp, no script table shorter |
| `natures/b93_nature_bits.py` | `InitMonGXBytes` by origin, mint, boss, trade, gift, cable, berries |

Updated for v5: `b8_v4_70_load.py` (a 7.0 file is now migrated and written), `b73_v4_migration.py` and `b73_power_cut.py`
(the target version is 5; a "newer" file is version 6), the nature-byte tests (`b73_creation`, `b77_everstone`, `b84_mints`,
`b85_boss_natures`, `b91_hook_dispatch`: the slot is masked or checked), `b71_data` and `b84_mints` (the PIERRE STASE and
the floors), and `b73_struct_audit` (the new writers). `tools/gx/nature_tools` models the migration's test (`is_v4`) and a well-formed v5
struct (`is_v5_struct`, what `GX.assert_v4_structs` checks); `link_tools` models the cable.
