# Save version 5 (Batch 9, step B9.3)

Batch 9 gives Pokémon a **held item**, a **capture ball** and an **ability**. All three live in the Pokémon struct,
in bytes that save version 4 reserved for this purpose. The struct sizes and every SRAM address stay the same. Version 5 changes
what those bytes mean, and the game moves to it automatically, one way, at the first load.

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

## WRAM

The 14 bytes 8.0 kept free after `wLinkSharedLastMove` are all declared now, so the later steps never edit `ram/wram.asm`
in parallel: `wBattleMonItem`, `wEnemyMonItem`, `wPlayerAbility`, `wEnemyAbility`, `wBattleGXFlags`, `wBattleGXFlags2`,
`wLinkSharedLastItem`, `wCaptureBall` (the plan's optional 8th byte, B9.7), `wBattleWeather` (B9.13, from
[batch9-abilities-complete.md](batch9-abilities-complete.md)), and 5 free bytes. None is saved. Each step clears its own
bytes where the plan says.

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
| `natures/b93_nature_bits.py` | `InitMonGXBytes` by origin, mint, boss, trade, gift, cable, berries |

Updated for v5: `b8_v4_70_load.py` (a 7.0 file is now migrated and written), `b73_v4_migration.py` and `b73_power_cut.py`
(the target version is 5; a "newer" file is version 6), the nature-byte tests (`b73_creation`, `b77_everstone`, `b84_mints`,
`b85_boss_natures`, `b91_hook_dispatch`: the slot is masked or checked), `b71_data` and `b84_mints` (the PIERRE STASE and
the floors), and `b73_struct_audit` (the new writers). `tools/gx/nature_tools` models the migration's test (`is_v4`) and a well-formed v5
struct (`is_v5_struct`, what `GX.assert_v4_structs` checks); `link_tools` models the cable.
