# Save version 6 (plan, Lot 11)

Status: **planned**, decided at the 10.6 go/no-go on 2026-12-03 ([johto-engine-plan.md](johto-engine-plan.md#106-gono-go-decided-2026-12-03)).
Nothing here is built. Release 10.0 stays **v5** ([save-v5.md](save-v5.md)); the first v6 build is 11.0. Step 11.0 freezes
this layout after re-reading Batch 9 and the spikes as built, and may change a number below (never a rule).

Version 6 is the one save change the whole Johto path needs. It carries four things at once: 16-bit species, 9-bit
moves, a Johto block, and a region for the blackout point. It is designed so that **Lots 12 to 16 add no v7**: every
field Johto will ever need is reserved here.

## What changes, and what does not

The decisive property is that **no Pokémon struct grows**. The party struct stays 44 bytes, the box struct 33, the
current box 1,122 B, and every SRAM address of the 9.0 layout stays where it is. Model H of the 16-bit spike (species
high byte in struct byte 26) and 9-bit moves (high bits in struct byte 25) both use bytes that v5 reserved as 0 for
exactly this purpose. A v5 file therefore already holds the right value for every Pokémon in every place.

| Field | Where | In a v5 file | Migration |
|---|---|---|---|
| `GX_SAVE_VERSION` = 6 | Main Data, as today | 5 | stamp, **written last** |
| **Species high byte** (model H) | struct byte 26 (party, 12 boxes, both Day Care slots, enemy, Hall of Fame spare byte) | 0 | none |
| **9-bit moves**: high bit of each of the 4 move slots | struct byte 25, bits 4-7 (bits 0-3 stay the ball code) | 0 (bits reserved in v5) | none |
| **Region of the blackout point** (`wLastBlackoutRegion`) | one of the 71 unnamed saved bytes of Main Data (W3, as 10.1b did for `wCurRegion`) | 0 = Kanto | none; it can even land before v6 |
| `wCurRegion` | Main Data, already named by 10.1b | 0 | none |
| **PC items (W1)** | an SRAM play copy (and a saved copy) in bank 1, in the pattern of `sGXExtPlay`; the 101 B leave Main Data | in Main Data | copy 101 B, then the old range is reused |
| **TMs and HMs as bits** (D6, items) | 7 B bit field (55 TMs and HMs), in Main Data space freed by W1; the bag keeps only real items | TM entries in the bag list | convert: set bit n for each TM n held |
| **Pokédex flags 201-296**, owned and seen | the GX extension block, 12 B + 12 B | 0 (inside the 69 reserved bytes) | none |
| **Johto block** | bank 1 tail (2,511 B free): 2 x 256 B + checksum, play copy + saved copy like `sGXExtPlay` | absent | zeroed, checksummed |
| Johto badges | `wBeatGymFlags` (W4) | 0 | none |

The Johto block reserves: the scene byte of each map that has scenes (Crystal has 52, so 52 B), Johto Fly and visited
flags (2 B), 3 roamers (24 B), fruit trees and Johto daily flags (4 B), Kurt and Apricorns, the Bug-Catching Contest,
rematch and tournament records, and spare room. Johto event flags take free bits of `wEventFlags` (2,034 free of 2,560
after 10.4), so they need no new bytes.

**Why 296.** The Pokédex has 193 entries today and Johto adds about 94 species, so about 287 numbers: flags 201-296
(96 bits, 12 B each for owned and seen) are enough, and the reserved block keeps 45 B free after them (the spike's
count). Extending to 384 would need 46 B and is not planned. `IsV3ExtBlock`, which today proves that a block was written
by a v3+ build by testing that its reserved bytes are 0, must test a smaller range once the dex flags sit in it, and
`b63_layout` takes the new field list.

**The id rules of a v6 save.** Species `$0100` and above, moves `$100-$145` (70 new) and the item space after I1 and the
TM bits are all **appended**; no existing id changes. The rules of [save-v5.md](save-v5.md#ids-a-save-stores-lot-10-on)
(toggles, events, sprites by index) stay in force.

```mermaid
flowchart LR
    subgraph v5["v5 struct (unchanged size)"]
        a25["byte 25: ball bits 0-3 | bits 4-7 = 0"]
        a26["byte 26 = 0"]
    end
    subgraph v6["v6 struct (same bytes)"]
        b25["byte 25: ball bits 0-3 | bits 4-7 = move 1-4 high bit"]
        b26["byte 26 = species high byte"]
    end
    a25 -->|"no conversion: 0 is a valid value"| b25
    a26 -->|"no conversion: 0 is a valid value"| b26
```

## The migration rule

This is the rule for v6 and for every later layout change:

1. **A save-layout break is acceptable only with a migration** that carries every existing save forward, with nothing
   lost: position, follower, clock, events, toggles, Pokédex, items, the Hall of Fame.
2. **In the game, at first boot, is the preferred form.** It is how v3 to v4 (7.0) and v4 to v5 (9.0) worked.
3. **An offline converter in the web page is the fallback**, used only when the new layout cannot be written in place
   (for example when the old and the new layouts never fit in the 32 KiB of SRAM together, as a rebase on pokecrystal
   would have forced). The page already reads the player's ROM to pick the patch; it would also take the `.sav`, return a
   converted file and keep the original. v6 does not need it: its changes are zero in a v5 file, or a copy of 101 B, or
   a 7-B conversion.
4. **Power-cut safe.** Each bank's version mark is written last, so a cut at any write leaves a file that migrates again
   from the start (idempotent), as `b93_power_cut.py` proves for v5.
5. **No way back.** An older build refuses a newer file ("file destroyed", nothing written, `TryLoadSaveFile`); 9.0 and
   10.0 refuse any version above 5. A player who starts a New Game on an older build and saves overwrites the file: the
   warning of [natures.md](natures.md) still applies.

```mermaid
stateDiagram-v2
    [*] --> v2: 5.11 file
    [*] --> v3: 6.8 / 6.9 file
    [*] --> v4: 7.0 / 8.0 file
    [*] --> v5: 9.0 / 9.0.1 / 10.0 file
    v2 --> v3: existing steps
    v3 --> v4: MigrateToV4
    v4 --> v5: MigrateToV5
    v5 --> v6: first load of 11.0, one way
    v6 --> v6: save
    v6 --> Refused: 9.0 / 10.0 (version above 5)
    note right of v5
        W1 copies 101 B of PC items to SRAM, TM list becomes bits,
        Johto block zeroed with its checksum, GX_SAVE_VERSION stamped last.
        Every older file passes through the existing chain first, in one load.
    end note
```

**Order of writes in the v5 to v6 step.** Everything that can be done without touching the old copy is done first:
1. build the Johto block and the Pokédex extension (zero) in the play copy, then the saved copy with its checksum;
2. write W1's PC-item copy and verify it byte for byte against Main Data;
3. convert the TM list to bits in memory;
4. write Main Data last, with `GX_SAVE_VERSION` = 6. This write is the commit.

A cut before step 4 leaves a valid v5 file plus harmless new data that the next load rebuilds.

## Tests and fixtures

- The `save-compat/` fixtures: `v2_ee879cef` and `v2_205ed4d4` (5.11), `v3_14480da6` (6.9), `v4_gx70`, `v4_gx80`, the
  moved-map saves, and the v5 file that the 9.0 migration writes.
- Added in 11.6: a **6.8** fixture (the v3 layout as 6.9, per [release.md](release.md)) and a **9.0.1** fixture, both built
  by the existing `make_*_save.py` from the real release ROMs, plus a copy of any real player save (never the original).
- Checks for each fixture after the load:
  - every struct byte equal to the old file's except the documented fields; byte 26 = 0, and bits 4-7 of byte 25 = 0;
  - the PC items byte-exact after the move, and the TM bits equal to the old list;
  - the Johto block zero with a valid checksum, region and blackout region 0;
  - CONTINUE on the same cell, with the follower;
  - a power cut at every write of the migration, and a downgrade refused by 9.0 and 10.0 with the cartridge RAM unchanged.
- A full-box stress fixture (260 Pokémon) and species and moves above 255 in the debug ROM, saved and reloaded.
- Link fixtures (`tools/gx/link_tools.py`) for Gen 1, 8.0, 9.0 and 11.0 partners: species and moves above what the partner
  knows are refused (D4), and the v6 block carries the high bytes between two v6 builds.

## Risks

| Risk | Answer |
|---|---|
| W1's access discipline: SRAM stays open during the PC item menus and the RTC register select must not be left on | the pattern of `sGXExtPlay`; tests on every PC item path (17 references in 9 files) |
| `IsV3ExtBlock` and `b63_layout` read the reserved bytes the dex extension now writes | shrink the tested range in 11.6, update the layout test |
| A stale persistent high byte turns the next Kanto lookup into a new species | set centrally, cleared on use; `species_width.py` in `make check` |
| The migration cannot be undone | the fixtures above, and one release (11.0) that carries it alone |
