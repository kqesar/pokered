# Johto engine plan (Lots 10-16)

Design for the engine path to Johto in Pokémon GX: what room is left, what can be reclaimed, how species become
16-bit, how Johto maps, tilesets and scripts get in, what each lot costs, and the detailed plan of Lots 10 to 12.
Status: **design only** (2026-12-02, written on `feat-gx-expansion` at `a2b2e6f0`, release 8.0). Nothing here is
built yet. Batch 9 (held items, abilities, save v5) is designed in parallel in `docs/batch9-plan.md`; Johto starts
after it, and the assumptions this plan makes about Batch 9 are listed in [Interfaces with Batch 9](#interfaces-with-batch-9).

Companion pages: [batch8-plan.md](batch8-plan.md) (roadmap and standing rules), [natures.md](natures.md) (save v4,
link side channel), [breeding.md](breeding.md) (GX extension block in SRAM), [options.md](options.md) (stack in
switchable WRAM), [follower.md](follower.md) (VRAM bank 1), [tooling.md](tooling.md) (`bank_space.py`, tests).

Standing constraints, unchanged: 2 MiB MBC3 + RTC cartridge (BGB, mGBA, RetroArch with Gambatte and SameBoy; no
MBC30), reclaim unused data before cutting content, a PC port only as a last resort.

## Contents

1. [Verdict](#verdict)
2. [Space audit](#1-space-audit)
3. [16-bit species](#2-16-bit-species)
4. [Map system](#3-map-system)
5. [Budget per lot](#4-budget-per-lot)
6. [Lots 10 to 12](#5-lots-10-to-12)
7. [Decisions for the user](#6-decisions-for-the-user)
8. [Sources and credits](#7-sources-and-credits)

## Verdict

- **Johto fits in 2 MiB.** The ROM has 983,123 free bytes (960 KiB), measured on 8.0. Batch 9 should take about
  25 KiB (an assumption), which leaves about 935 KiB. Johto is estimated at **about 615 KiB, range 515-760 KiB**,
  so the margin is 175-420 KiB before any reclaim. The estimate is built from measured Crystal data (French text) and
  measured GX per-species costs.
- **ROM size is not the binding constraint. These are:**
  - WRAM0 and WRAM bank 1: 4 bytes free and 14 reserved.
  - ROM0: 376 bytes free.
  - The Battle Core bank `$0F`: 239 bytes of room.
  - The cost of converting about 700 code sites to 16-bit species.
  - GX's colour pipeline, which cannot show a 192-tile tileset without being reworked.
- **Recommended path:**
  - Map identity: regions (Kanto = region 0, Johto = region 1) with gateway warps, not Crystal's map groups everywhere.
  - Tilesets: keep the **pokered tileset format**, with a converter that builds tile subsets of at most 96 tiles.
    214 of the 218 Johto maps fit as they are.
  - Scripts: a **Crystal-compatible script VM** bridged into the pokered map engine.
  - Species: **16-bit, in pokered-template's style** (wide IDs everywhere), stored little-endian.
  - Save: one save change, **v6 in Lot 11**, which also reserves every field Johto needs later. Lots 12 to 16
    then add no v7.
- **Biggest risks:**
  1. The 16-bit conversion breadth: `wCurPartySpecies` alone has 157 references in 55 files.
  2. WRAM0 room, which needs the reclaim steps W1 and W2.
  3. The 192-tile colour rework, if the user picks it (D1).
  4. Map-ID comparisons in shared Kanto code that would wrongly match Johto maps.
  5. The save v6 migration, with its power-cut safety.

## 1. Space audit

### 1.1 Method

All numbers below come from a `make -j16` build of `a2b2e6f0`: `pokered.map`, `pokered.sym`, the output of
`python3 tools/gx/bank_space.py --all`, and scans of the sources.

The Crystal numbers come from scripts that read `~/wd/pokecrystal` and `~/wd/pokecrystal-mobile-fra` without
building them. The reference repos are never built or run.

The scripts measure:
- `.blk` sizes;
- `object_event`/`warp_event`/`coord_event`/`bg_event` counts at Crystal's encoded sizes;
- script commands at their encoded sizes, with 3 bytes assumed for the rare unknown ones;
- text characters per `text`/`line`/`cont`/`para` line plus one command byte;
- tileset PNG tile counts, `*_metatiles.bin` and `*_collision.asm`.

Lot 10.0 turns these scratch scripts into `tools/gx/johto_budget.py`, so that `make check` can re-measure.

### 1.2 ROM (2,048 KiB, 128 banks, header `-m MBC3+TIMER+RAM+BATTERY -r 03`)

| Category (sections) | KiB | Note |
|---|---:|---|
| Music (`Songs*`, `RBY/TCG/TCG2/Pinball Songs*`, `Extra Songs*`) | 173.8 | **125.2 KiB never referenced** (see R2/R3) |
| RED/YELLOW sprite-style pics (`Gen 1 Pics *`) | 131.2 | the SPRITES POKéMON option |
| Text (`Text 1-11`) | 116.6 | |
| GSC-style pics (`Pics *`) | 96.0 | front avg 363 B, back avg 277 B |
| Maps (`Maps 1-21`: headers, blocks, objects, asm scripts) | 88.7 | 225 `.blk` = 24,113 B |
| Follower views (`Follower Views 1-5`) | 72.4 | 384 B per species, banks `$40-$44` |
| Tilesets (`Tilesets 1-3`) | 47.8 | 19 tilesets, uncompressed: 26,032 B gfx + 22,960 B blocksets |
| Battle engine sections | 45.6 | |
| Mon icons | 26.3 | |
| GX species pics (`GX Pics *`) | 24.9 | |
| Sound effects + audio engine | 22.2 | |
| NPC sprites | 21.2 | |
| Pokédex text | 16.6 | |
| `bank31` | 16.0 | **dead**, see R1 |
| Trainer pics | 14.4 | |
| Mega pics | 14.2 | |
| Hidden events | 5.1 | |
| Everything else (code, tables) | 154.5 | |
| **Used** | **1,087.6** | 1,113,653 B |
| **Free** | **960.4** | ROMX floating 983,123 B (8,662 B in `$01-$3F`, 974,461 B in `$40-$7F`; banks `$45-$7E` empty) + ROM0 376 B |

The table above counts total ROM space. The pinned sections below are the places that break first:

| Bank / area | Room | Why it matters for Johto |
|---|---:|---|
| ROM0 | 376 B (334 contiguous at `$3EB2`) | 16-bit HOME helpers and the VM's far-byte reader go here |
| `$0F` Battle Core | 239 B | 16-bit species inside the battle core |
| `$05` NPC Sprites 2 + Battle Engine 2 | 121 B | battle code |
| `$1E` | 178 B | |
| `$01` | 357 B | |
| `$13` Trainer Pics, Maps 9, Predefs | 947 B | |
| `$19`/`$1A`/`$1B` Tilesets | 32 / 1 / 0 B | New tilesets do not have to go here: a tileset header carries its own bank. |
| `$31` `bank31` | 0 B | It is a full bank of dead data (R1). |

### 1.3 WRAM

GX links in DMG mode (`RGBLINKFLAGS += -d`). Because of that, the linker's "WRAM0" covers `$C000-$DFFF`, which is
hardware WRAM0 plus switchable bank 1. Banks 2-7 are handled by hand (`color/wram.asm`).

| Range | Section | Bytes |
|---|---|---:|
| `$C000-$C0F8` | Audio RAM | 249 |
| `$C0F9-$C0FF` | Follower State | 7 |
| `$C100-$C2FF` | Sprite State Data | 512 |
| `$C300-$C39F` | OAM Buffer | 160 |
| `$C3A0-$C6E7` | Tilemap | 840 |
| `$C6E8-$CBFB` | Overworld Map (`wOverworldMap`, 1,300 B) | 1,300 |
| `$CBFC-$D162` | WRAM (mostly unions of transient buffers) | 1,383 |
| `$D163-$D2F6` | Party Data (saved) | 404 |
| `$D2F7-$DA8B` | Main Data (saved) | 1,941 |
| `$DA8C-$DEF8` | Current Box Data (saved) | 1,133 |
| `$DEF9-$DEFB` | Follower Map, Clock State | 3 |
| `$DEFC-$DEFF` | **free** | **4** |
| `$DF00-$DFFF` | Stack | 256 |

- **WRAM0/1 spare bytes:**
  - 4 bytes free, plus **14 reserved** (`ds 14 ; free (GX)` after `wLinkSharedLastMove`). They are reserved
    because nothing can take them without moving later addresses.
  - The saved Main Data block has 345 bytes of anonymous `ds`. Of these, 256 are unions with audio channels 5-8
    and 17 belong to the wild-data union. That leaves **about 70 truly spare saved bytes**, scattered, with the
    largest run at 10 bytes.
  - It also holds three named unused saved bytes: `wUnusedLastMapWidth`, `wUnusedMapVariable` and
    `wUnusedCardKeyGateID`.
- **Stack rule.** The stack lives at `$DFxx`, inside switchable WRAM, as explained in
  [options.md](options.md#pitfall-the-stack-lives-in-switchable-wram). Any code that maps bank N must:
  - balance its pushes and pops while bank N is mapped;
  - keep `$DF00-$DFFF` of bank N free, because an interrupt pushes there.

  For that reason, WRAMX suits self-contained data with leaf accessors. It does not suit state that the general
  engine reads, such as the VM's state or species variables.

| WRAMX bank | GX use | Free, `$DF00-$DFFF` excluded |
|---|---|---:|
| 2 | colour engine: palette buffers, tile→attribute table `$D200` (384 B), sprite palette map, screen palette buffer, flags, tint tables | 2,637 B in 6 holes (largest `$D960-$DEFF`, 1,440 B; `$D083-$D1FF` 381 B) |
| 3 | list-menu bottom tiles (120 B) | 3,720 B |
| 4 | evolution silhouette work map (transient) | 3,840 B, scratch only |
| 5 | evolution BG map copy `$D000-$D47F` (transient) | 2,688 B + 1,152 B scratch |
| 6 | none | 3,840 B |
| 7 | none | 3,840 B |

That is 16,725 bytes of permanent room and 4,992 bytes of evolution-time scratch.

### 1.4 HRAM, VRAM

- **HRAM:** 0 bytes free.
- **VRAM bank 0:** full in the classic pokered layout:
  - tileset tiles `$00-$5F` at `$9000`;
  - text-box tiles `$60-$7F`;
  - the **font at `$80-$FF`** (`$8800`).
- **VRAM bank 1:**
  - follower tiles 0-23 (`$8000-$817F`);
  - BG attribute maps (`$9800-$9FFF`).

  **`$8180-$97FF` is free (360 tiles).** That includes `$9000-$95FF`, the area Crystal uses for the second 96
  tiles of a tileset.

### 1.5 SRAM (32 KiB, 4 banks)

| Bank | Content | Free |
|---|---|---:|
| 0 | sprite buffers (scratch), `ds $100` gap, Hall of Fame (50 teams × 6 × 16 B) | 2,216 B (1,960 tail + 256 gap) |
| 1 | `ds $598` leading padding, main save, GX extension block (`$B530-$B630`) | 3,943 B (1,432 head + 2,511 tail) |
| 2 | boxes 1-6 (6 × 1,122 B) + checksums | 1,453 B |
| 3 | boxes 7-12 | 1,453 B |
| **Total** | | **9,065 B** |

A Hall of Fame record (`HOF_MON` = 16 B) has 3 spare bytes, so 16-bit species fit in it without growing it.

### 1.6 Reclaim list

ROM, ordered by risk, then by gain:

| # | What | Bytes | Evidence | Risk | When |
|---|---|---:|---|---|---|
| R1 | `bank31` blob (`color/data/bank31.bin`): the "DMG jingle" audio copy. The jingle call in `color/dmg.asm` is commented out and nothing reads the bank | 16,384 | only `INCBIN` refers to it | none; the "Game Boy Color only" screen stays | Lot 10.1 |
| R2 | Unreferenced Crystal songs that Johto does not need: mobile / Battle Tower / printer (3,063), radio and Pokégear (2,179, if radio stays out), openings and Yellow leftovers (4,829) | about 10,000 | label scan: no `Music_*` reference outside `crysaudio/music/` | low | when needed |
| R3 | TCG, TCG2 and Pinball songs (no `MUSIC_*` id, no reference) | 94,322 | same scan: TCG/TCG2 68,425, Pinball 25,897 | none technically. **User decision** (a jukebox idea exists in the proposals) | only if the budget gets tight |
| R4 | SGB code on a CGB-only cartridge (`PrepareSuperNintendoVRAMTransfer`, 1,799 B, and the SGB packet senders) | about 2,000-3,000 | header `-C`. Needs a call-graph proof, because pokered-gbc colourizes through the SGB palette commands | medium | Lot 11 audit |
| R5 | LZ compression of Kanto tileset gfx and blocksets (49 KiB raw) | about 15,000-20,000 | Crystal ships its tilesets LZ-compressed; a decompressor is a few hundred bytes plus scratch in WRAMX bank 6 | low-medium (load time) | when needed |
| R6 | LZ compression of follower views (74 KiB, plus about 36 KiB for Johto) | about 30,000-35,000 | 384 B decompressed per species change | medium (VBlank-safe copy) | when needed |
| R7 | Dictionary compression of Johto map text (about 168 KiB FR) | about 40,000 | | medium (text engine is in HOME, ROM0 is tight) | only if needed |
| R8 | RED/YELLOW sprite-style pics | 134,357 | | **removes an option: user decision** | last, before any PC port |

Of the 125.2 KiB of unreferenced music, **23.3 KiB are Johto songs to keep**: New Bark, Elm's Lab, Route 29/30/36/37,
gym and trainer battles, rival and Rocket battles, the towers, and Meet Jessie & James. All 103 Crystal songs are
already in the GX ROM, so Johto music costs nothing new.

WRAM, ROM0 and pinned banks:

| # | What | Gain | Risk | When |
|---|---|---:|---|---|
| W1 | PC item box (`wNumBoxItems` + `wBoxItems`, 101 B of saved WRAM0; 14 references in 7 files) moves to a play copy in SRAM, the pattern of `sGXExtPlay` | 101 B WRAM0 | medium: SRAM stays open during the PC item menus, and the RTC register select must not be left on | Lot 11.1 |
| W2 | Current box (1,133 B) accessed in SRAM directly, as in Crystal | 1,133 B WRAM0 | medium-high (82 references in 18 files) | plan B if W1 + W3 fall short |
| W3 | Spare saved bytes and the three `wUnused*` saved bytes | single bytes | low | as needed |
| W4 | `wBeatGymFlags` becomes the Johto badge byte, once its 9 references (7 Kanto gym scripts) read `wObtainedBadges` instead | 1 B, no layout change | low | Lot 12.5 |
| P1 | Move at least 1 KiB of non-time-critical HOME code to ROMX (call-graph audit) | ≥ 1 KiB ROM0 | medium | Lot 11.1 |
| P2 | Battle Core diet: move at least 1 KiB out of bank `$0F`, as B8.1 did | ≥ 1 KiB in `$0F` | medium | Lot 11.1 |

## 2. 16-bit species

### 2.1 Why 16 bits

- **Today:**
  - 196 species indexes (`$01-$C4`), plus `EGG` at `$C5`.
  - `$C6` and `$C7` are free.
  - `OPP_ID_OFFSET` = 200 shares `wCurOpponent` with trainer classes.
  - The Pokédex has 193 entries.
- **Johto adds about 94 species**, so about 290 indexes and about 287 Pokédex numbers.
- **The 8-bit ceiling,** even after trainers are decoupled from species:
  - usable IDs are `$01-$FD` minus `EGG`;
  - `$FE` is the link "no data" byte and `$FF` ends the lists;
  - that gives **252 species**.

  That leaves room for only **56 new species**. This is the **"reduced Johto" fallback**: fewer than the 78 Gen 2
  species still missing, and none of the later relatives.

### 2.2 Reference implementations

| | pokered-template (Iddjy) | pokecrystal16 (DanielOlivaw fork; vulcandth's master has no 16-bit code checked out) |
|---|---|---|
| Model | 16-bit IDs everywhere: `dw` species in the structs (big-endian in WRAM, so ROM reads swap bytes), 2-byte lists ended by `$FFFF`, `wMonSpeciesTemp` replaces `wCurSpecies`/`wCurPartySpecies` | 8-bit "IDs" in the structs, translated through `wPokemonIndexTable` (256 B in WRAMX: 100 entries + locked + cache + recent), with garbage collection, saved to SRAM |
| Structs | box 30 B, party 43 B (the catch-rate byte dropped) | unchanged |
| Pokédex | dex number separate from the species ID; flag arrays over `NUM_POKEMON` (402) | |
| Tables | base stats and evolution pointers by species ID; names, dex entries and cries by dex number; pics bank chosen by a chain of dex ranges | indirection on every access |
| Trainers | `OPP_ID_OFFSET` removed; `wEngagedTrainerClass`; party member = `dw species, db level, 4 × db move` | |
| Link | **no Gen 1 compatibility** (raw blocks) | |
| Limits | | IDs on screen must be locked; no room for a full living dex |

**GX takes the pokered-template model.** It adds little-endian storage (§2.3) and keeps Gen 1 compatibility on
the cable (§2.7). The conversion-table model is rejected for three reasons:
- GX can hold 248 Pokémon at once (12 boxes of 20, the party, two Day Care slots). They can be 248 distinct
  species, and the 287-entry Pokédex browses many more, so the 253-slot table can overflow.
- Every display path would need ID locking.
- GX already has save-migration machinery (v3→v4), so widening the structs costs a migration, not a rewrite.

### 2.3 GX design

**ID space.**
- Existing species keep their IDs `$01-$C4`, and `EGG` keeps `$C5`.
- New species start at **`$0100`**. With an ID of 256 or more, any code that still reads 8 bits returns the wrong
  species, so the bug shows up in tests.
- Choose test IDs whose low byte is a distinctive Kanto species. For example, `$0110` (272) truncates to `$10`.
- Lists end with `$FFFF`.

**Struct v6.**
- The species becomes a **little-endian word at offsets 0-1**.
- Every other field moves up by one byte. The box struct grows to **34 B** and the party struct to **45 B**.
- Little-endian matches ROM `dw` data, so there are no byte swaps.
- Wide reads stay natural: `ld a, [hli]` / `ld h, [hl]`.
- Risk: an unconverted 1-byte read still gets a plausible low byte. That is why §2.9 relies on a static checker
  and on test IDs of 256 and above.
- The type bytes stay. They are redundant with the species, but the Gen 1 wire format needs them, and keeping
  them changes less code.

| Offset v6 | Field | Note |
|---:|---|---|
| 0-1 | species (lo, hi) | |
| 2-3 | HP | |
| 4 | box level | |
| 5 | status | |
| 6-7 | types | |
| 8 | happiness | |
| 9-12 | moves | |
| 13-14 | OT ID | |
| 15-17 | exp | |
| 18-23 | EVs | |
| 24 | nature | bits 5-6 are given to Batch 9 |
| 25-27 | Batch 9 fields (v4 "reserved" bytes 24-26) | held item / ability / ball, per `batch9-plan.md` |
| 28-29 | DVs | |
| 30-33 | PP | **box struct ends: 34 B** |
| 34 | level | party only |
| 35-44 | stats | **party struct ends: 45 B** |

**Lists and variables.**
- These lists widen to 2 bytes per entry: `wPartySpecies` (14 B), `wEnemyPartySpecies` (14 B), `wBoxSpecies` (42 B).
- These become words: `wCurPartySpecies`, `wCurSpecies`, `wPokedexNum` (dex numbers above 255 exist),
  `wEnemyMonSpecies`, `wEnemyMonSpecies2`, `wBattleMonSpecies2`, `wDayCareMon*` species, `wFossilMon`,
  `wRivalStarter`, `wPlayerStarter`, the evolution species pair, the in-game trade species, the follower species,
  the egg and breeding species, and the generated-trainer pools.
- Most of these live in transient unions. The saved growth is about 76 B in total:
  - party +13;
  - current box +41;
  - Pokédex flags +22.
- §2.8 says where those bytes come from.

**Tables.**
- Every species-indexed table (about 22 files today, found by grepping `NUM_POKEMON*` in `data/`, `color/`,
  `crysaudio/` and `engine/`) is reached through one helper. The helper takes a 16-bit index and an entry size, and lets a table span more
  than 256 entries.
- Pic banks become an explicit per-species bank byte (about 290 B). pokered-template's chain of range comparisons
  is not used.
- `BaseStats` (28 B × 287 ≈ 8 KiB) still fits one bank.

### 2.4 Per-species assets

| Asset | GX source today | Johto source (decided: GSC-style pics only) | Cost per species |
|---|---|---|---:|
| Front + back pics | `gfx/pokemon/gsfront`, `gsback` (`.pic`) | pokecrystal; pokecrystal16-danielolivaw for later-gen relatives | about 640 B |
| Follower views (front, back, side, 2 frames each) | `Follower Views 1-5`, `tools/gx/follower_views.py` | RHH | 384 B |
| Party icon | `data/pokemon/mon_icon_pointers.asm` | PokeAPI | about 130 B |
| Cry | crysaudio cry header (base cries already include every Gen 2 cry) | header only. Later-gen relatives reuse base cries, kept recognizable (memory rule) | 6 B (+ about 200 B if a new base cry is needed) |
| Palettes | `PAL_*` ids: **256 of 256 used** (`PAL_EGG` = `$FF`) | per-species RGB, normal + shiny (Lot 11.3) | 8 B |
| Data | base stats, SpDef, EV yield, breeding, tutor bits, names, dex order, French dex entry, evolutions and learnset | pokecrystal-mobile-fra (names, dex text), pokecrystal (data) | about 215 B |
| **Total** | | | **about 1.37 KiB** |

In the RED/YELLOW sprite styles, a species without a Gen 1 pic falls back to its GSC pic, as the 46 GX species
already do. The RED/YELLOW *palette* styles keep their classic `PAL_*` for the 151 and use the species RGB for the
others.

### 2.5 Evolutions, learnsets, breeding, tutor

- The evolution target becomes a `dw`.
- Every tool that writes these tables (`evolution_tools.py`, `gen_mons.py`, `gen_breeding.py`, `gen_tutor.py`,
  `gen_megas.py`) emits words. The tutor bit arrays (`TUTOR_FLAGS_LENGTH`) are sized from the new index count.
- Mega Evolution stays a battle form, not a species.

### 2.6 Trainer parties, separate from species IDs (Lot 11.2)

- `wCurOpponent` is split into:
  - `wCurOpponentSpecies` (word: static or wild Pokémon);
  - a trainer class in `wEngagedTrainerClass` (0 = wild).
- `OPP_ID_OFFSET` is removed, and trainer classes can go up to 254. Johto needs about 80 classes:
  - GX has 47 today;
  - Johto adds about 33: 8 leaders, Silver, Will, Karen, Gold, Schoolboy, Grunt F, Executive M/F, Skier,
    Teacher, Guitarist, Firebreather, Sage, Medium, Boarder, Pokéfan M/F, Kimono Girl, Twins, Officer,
    Mysticalman, Swimmer F, Camper, Picnicker…
- **New party format:**
  - a flags byte per trainer: moves, held item, nature, ability, DVs;
  - then `level, dw species` per Pokémon, and the optional fields.
- This carries the "real challenge" teams (Champions Tournament, rematches) without a side table. It replaces
  B8.5's separate boss-nature table.
- A tool converts the existing parties. A parity test checks that every Kanto trainer still produces the same
  enemy party.

### 2.7 Link compatibility

| Partner | Wire | Rule in GX 11+ |
|---|---|---|
| Red / Blue / Yellow | Gen 1 block: 8-bit species, 44-B structs | `EncodeLinkParty` packs 45 → 44 B and drops the high byte. **Any Pokémon that is not one of the 151 is refused**, both when picked for a trade and at battle start. This also closes a current gap: GX-only species such as Steelix are not guarded today and would reach a Red cartridge as glitch IDs (D4) |
| GX 8.0 (v4 side channel) / 9.0 (v5 block) | Gen 1 block + side channel | the partner knows the 8-bit indexes up to its own maximum. Unknown species are refused the same way moves above `wLinkSharedLastMove` are today |
| GX 11+ (v6) | + a v6 block: the 6 species high bytes and the partner's last species | full exchange. The shared maximum is the lower of the two |

The side channel already sits at offset 150 of the 200-byte patch list, has 35 bytes, and leaves 15 bytes spare
([natures.md](natures.md#what-crosses-the-wire)). Batch 9 adds a block. The v6 fields must go next to it, with
the same magic/version/sum pattern.

### 2.8 Save v6 (Lot 11)

| Area | v4 / v5 | v6 |
|---|---|---|
| Party (bank 1) | 404 B | 417 B |
| Current box (bank 1) | 1,122 B | 1,163 B |
| Pokédex flags | 2 × 25 B | 2 × 36 B |
| PC items | in Main Data (101 B) | moved to the Johto block (W1); this frees the WRAM0 room for the growth above |
| Boxes (banks 2-3) | 6 × 1,122 + 7 | 6 × 1,163 + 7 = 6,985 B (1,207 B left per bank) |
| Hall of Fame (bank 0) | 16 B per record | species high byte in a spare byte; same size |
| **Johto block** (bank 1 tail, 2,511 B free) | — | **2 × 256 B + checksum**, play copy + saved copy as in `sGXExtPlay`. Reserved now so that Lots 12-16 never need v7 |

The Johto block reserves:
- PC items (101 B);
- the region of the current map, plus the blackout region;
- Johto Fly flags (2 B);
- the scene bytes of the 52 Johto maps that have scene scripts (52 B);
- 3 roamers (24 B);
- rematch and tournament records;
- spare room.

The Johto badge byte takes `wBeatGymFlags` (W4). Johto event flags take free bits of `wEventFlags` (§3.7), so
they need no new bytes.

```mermaid
stateDiagram-v2
    [*] --> v4: 7.0 / 8.0 file
    [*] --> v5: 9.0 / 10.0 file
    v4 --> v5: 9.0 migration (Batch 9)
    v5 --> v6: 11.0 load, one way
    v6 --> v6: save
    v6 --> Refused: older build (keyed checksum)
    note right of v5
        bank 2 boxes rewritten, then bank 3, then bank 1,
        each bank's version mark written last (power-cut safe, as v3 -> v4)
    end note
```

### 2.9 Migration path and tests

1. **Storage first.** Widen the structs, lists and variables. All reads stay low-byte reads. No behaviour changes
   for species below 256.
2. **One subsystem per sub-step:**
   - (a) tables and HOME helpers;
   - (b) party, PC, Day Care, breeding, eggs;
   - (c) battle: core, AI, Transform, Mega, catch, exp, link battle;
   - (d) evolution, learnsets, tutor, relearner;
   - (e) Pokédex: 16-bit numbers, flags, pages;
   - (f) gifts, trades, statics, wild, generated trainers, Hall of Fame;
   - (g) follower, icons, cries, pics, palettes.

   Each sub-step is reviewed by Opus at xhigh.
3. **Static checker** `tools/gx/species_width.py`. It flags every 1-byte access to a symbol on the "species
   word" list or to `MON_SPECIES` unless the line carries `; species-lo ok`. It runs in `make check`, and the
   count of unconverted sites must reach 0 by the end of Lot 11.
4. **Test species of 256 and above** in the debug ROM only (clones of existing data at `$0110`, `$01C5`…). The
   party, PC, battle, evolution, breeding, trade and Hall of Fame suites run with them.
5. **Kanto parity.** The full suite (188 scripts), plus seeded replays (wild encounters, trainer parties, damage),
   must match 10.0 exactly.
6. **Save fixtures.** `save-compat/` gets v3, v4 and v5 fixtures → v6 with byte-exact expectations, the power-cut
   and downgrade tests, and a full-box stress fixture.
7. **Link fixtures** with Gen 1, 8.0, 9.0 and 11.0 blocks (`tools/gx/link_tools.py`).

## 3. Map system

### 3.1 Johto, measured

These counts include Routes 26-28, Tohjo Falls, the Victory Road Gate, Silver Cave and the Indigo rooms of the
Johto Elite Four. They exclude the Battle Tower, mobile rooms, link rooms and the Pokécenter 2F.

| Item | Crystal (FR text) | GX Kanto, for comparison |
|---|---:|---:|
| Maps | 218 (EN text: same maps) | 226 map IDs (+ 22 `UNUSED_MAP_*` slots) |
| Map blocks (`.blk`) | 23,698 B | 24,113 B |
| Events (951 objects, 204 trainers, warps, signs, triggers) | 21,447 B | in `Maps` sections |
| Scripts (bytecode) + movement | about 34.5 KiB + 1.7 KiB | asm, in `Maps` sections (88.7 KiB with blocks) |
| Headers + connections (67) | about 5.4 KiB | |
| Map text | **152,686 B FR** (148,223 B EN) | |
| Tilesets | 30: 79,872 B of raw tile gfx (192-tile max), 33,408 B metatiles, 8,448 B collision | 19: 26,032 B + 22,960 B |
| Event flags referenced | 969 (Johto maps + engine data) | 512 named of 2,560 bits |
| Maps with scene scripts | 52 (112 scene scripts), 74 callbacks | asm state bytes |
| Tiles per map, including 3-block connection strips | median 47, max 116 | ≤ 96 by design |
| Distinct NPC sprites | 89; at most 9 per outdoor map, 15 with neighbours | sprite sets of 11 |

### 3.2 Map identity: regions and gateway warps

`NUM_MAPS` is `$F8`, which leaves 29 free IDs: 22 `UNUSED_MAP_*` and `$F8-$FE`. Johto needs 218, so one 8-bit
ID space cannot hold both regions.

The choice is a **region byte**, `wCurRegion` (0 = Kanto, 1 = Johto). Map IDs stay 8-bit inside a region, and
every table indexed by map gains a per-region pointer:
- `MapHeaderBanks` and `MapHeaderPointers`;
- songs, sprite lists, wild data, map palettes and tilesets;
- town-map entries and the Fly list;
- toggles: Kanto only;
- hidden events: Kanto only, because Johto uses `bg_event`.

Crossing regions uses a **gateway warp**:
- the warp's destination is the reserved map ID `GATEWAY` (`$FE`);
- its warp index selects an entry of the region's gateway table, which gives the destination region, map and warp.

`LAST_MAP` (`$FF`) keeps its meaning inside a region.

```mermaid
flowchart LR
    W["warp_event dest = map id"] -->|"0..$FD"| L["same region:<br/>RegionTables[wCurRegion].MapHeader*"]
    W -->|"LAST_MAP $FF"| LM["wLastMap, same region"]
    W -->|"GATEWAY $FE, warp k"| G["GatewayTable[region][k] -><br/>(region', map, warp)"]
    G --> S["wCurRegion = region'<br/>load region tables, tileset, sprites"]
    S --> L
```

Alternatives rejected:
- **Crystal's (group, number) pair everywhere.** It touches every map-ID consumer in Kanto code (`wCurMap`: 81
  references in 36 files) and gains nothing that regions do not already give.
- **16-bit map IDs.** Same cost.
- **Using only the 29 free Kanto IDs.** Too few.

**Pitfall.** Shared engine code that compares `wCurMap` with a Kanto constant (follower rules, day/night outdoor
checks, special warps, Safari Zone, Cycling Road…) would match a Johto map with the same number. Lot 12.1 audits
the 81 references and adds a region check wherever the code can run in Johto. Kanto map scripts only run on Kanto
maps, so they stay as they are.

Other region-aware state:
- `wLastBlackoutMap` gets a region byte;
- Fly, Teleport, Dig and the Escape Rope read their region's tables;
- the Johto Elite Four rooms are Johto-region maps, reached from the Indigo lobby through a gateway, which keeps
  the free Kanto IDs free.

### 3.3 Tilesets: Crystal format (T1) or pokered format plus a converter (T2)

Crystal loads 192 tiles: 96 in VRAM0 at `$9000`, and 96 in VRAM1 at `$9000`. Metatiles use IDs `$80-$DF` for the
second half. `_LoadOverworldAttrmapPals` takes the VRAM bank and palette from a per-tile nibble table, then clears
bit 7 of the tile ID (`res B_OAM_BANK1 + 4, [hl]`).

GX's colour pipeline instead computes **attribute = `W2_TilesetPaletteMap[tile ID]`** on the fly, for every tile
it transfers (`LoadMapVramAndColors`, `RefreshWindow` in thirds). IDs `$80-$FF` are the font, so a map tile in
VRAM1 cannot be told apart from a letter.

| | T1: Crystal format | T2: pokered format + converter |
|---|---|---|
| Tiles per map | 192 | 96 |
| Johto maps that fit | all 218 | **214/218**. Ecruteak needs 115 distinct graphics (none duplicated), so it needs a 19-tile trim. The 3 Unown word rooms need 98-102 (see §3.9) |
| Engine change | an attribute-map buffer (360 B, fits the 381-B hole `$D083-$D1FF` of WRAM bank 2), kept by map drawing, scrolling and text boxes; VBlank budget re-checked in the 60 fps mode | none for graphics; animated tiles read a per-tileset table |
| Outdoor data | shared `johto` and `johto_modern` | 33 outdoor maps → **7 clusters of at most 96 tiles** (greedy), about +20-30 KiB in all |
| Risk | **high**: the most fragile GX code (stack in WRAMX, VBlank thirds, follower OAM, day/night tint, the evolution and hatching screens that borrow the BG maps) | low engine, medium tooling |

**Recommendation: T2** (decision D1).

The trial in Lot 10 measures T2 on New Bark Town. T1 is worth it only if the user wants Ecruteak and the word
rooms 1:1 at any engine cost.

Connection strips are drawn with the current map's tileset, in Crystal and in pokered alike. The converter
therefore keeps each neighbour's 3-block edge strip inside every subset (already counted in the 96).

### 3.4 Collision

- **Crystal's model:** one collision byte per 2×2 quadrant of a block, 4 B per block.
- **pokered's model:** per-tile lists (passable tiles, grass, water, warps, doors, ledges, counters, bookshelves).
- **Measured conflicts** (a tile whose collision differs between blocks): 0 to 7 per tileset.

The converter does the following:
- It maps the `COLL_*` values to the GX lists.
- It resolves conflicts by duplicating the tile, which fits under 96 in nearly every subset.
- Where duplication does not fit, it emits a per-map coordinate override table.

Johto needs these new behaviours, added as tile classes plus small engine hooks in Lots 12, 14 and 15:
- ice sliding;
- whirlpools, waterfalls and currents;
- pits and holes;
- ladders and buoys;
- headbutt trees and Rock Smash rocks.

No quadrant-collision engine is needed.

### 3.5 Converter

```mermaid
flowchart LR
    subgraph IN["read-only inputs"]
        PC["pokecrystal<br/>maps/*.blk, data/maps/*.asm,<br/>tilesets png/metatiles/collision/palette_map,<br/>data/wild, data/trainers"]
        FR["pokecrystal-mobile-fra<br/>maps/*.asm French text, names"]
    end
    PC --> T["tools/gx/crystal_import/<br/>tileset subsets (max 96 tiles), blocksets,<br/>collision lists, palette maps"]
    PC --> M["maps: blocks, header v2,<br/>events with flags, connections"]
    PC --> S["scripts: macro-compatible VM source,<br/>movement -> GX movement bytes"]
    FR --> X["text: charmap mapping (PLAY_G, #, accents),<br/>check_text.py widths"]
    PC --> D["wild (time of day), trainers (new format),<br/>event flag allocation, sprite lists"]
    T --> OUT["GX sources under maps/johto/, data/maps/johto/,<br/>gfx/tilesets/johto/, scripts/johto/, text/johto/"]
    M --> OUT
    S --> OUT
    X --> OUT
    D --> OUT
```

The output is plain assembly source that is reviewed and committed. The converter is not run at build time, so
hand fixes survive and the build does not depend on the reference repos.

### 3.6 Scripts: a Crystal-compatible VM inside the pokered map engine

**Why a VM.**
- Johto's scripts are about 34.5 KiB of Crystal bytecode.
- Written as pokered-style asm they would take about 2-3 times as much: an estimated +40-70 KiB. For scale,
  the 4 Yellow map scripts that hold Jessie and James total 1,984 lines of asm.
- They would also have to be hand-ported over 218 maps instead of converted mechanically.
- Crystal's VM is 170 commands in about 3.6 KiB (`engine/overworld/scripting.asm`, size estimated from its source).

**The bridge.** The pokered map engine stays: headers, objects, warps, connections and text pointers.

```mermaid
sequenceDiagram
    participant P as player (A button / step)
    participant E as pokered map engine
    participant B as bridge (Johto map script)
    participant V as GX script VM
    P->>E: talk to object k / step on tile
    E->>B: text pointer k = text_asm RunScript / per-frame map script
    B->>V: script bank:pos (object script, coord event, scene script, callback)
    loop until end or yield
        V->>V: fetch command (far byte reader in HOME)
        V->>E: call engine routines (text, movement, battle, items)
    end
    V-->>B: yield on applymovement / pause / startbattle (state kept in WRAM0)
    B-->>E: return; resume next frame or after the battle
```

**Format and behaviour.**
- A Johto map header v2 adds, on top of today's header:
  - the event flag and script pointer of each object (the object is hidden while its flag is set, as in Crystal);
  - coord events, bg events, scene scripts and callbacks (`MAPCALLBACK_NEWMAP`/`OBJECTS`/`TILES`).
- The VM's macros keep Crystal's names and arguments, so converted scripts assemble as they are.
- `callasm` is the escape hatch for specials.

**VM state.** About 24 bytes, in WRAM0: script bank and position, a 4-deep call stack, a variable, flags, a delay
and the last-talked object. It must survive battles, so it cannot sit in a battle union. It also cannot sit in
WRAMX, because of the stack rule. The bytes come from the 14 reserved bytes plus W1.

| Command set | Lot | Approx. code |
|---|---|---:|
| **Mini** (about 35): `opentext`, `writetext`, `closetext`, `waitbutton`, `promptbutton`, `end`, `faceplayer`, `jumptext`, `jumptextfaceplayer`, `checkevent`, `setevent`, `clearevent`, `iftrue`, `iffalse`, `ifequal`, `ifnotequal`, `sjump`, `scall`, `applymovement`, `turnobject`, `playmusic`, `playsound`, `waitsfx`, `special`, `callasm`, `giveitem`, `verbosegiveitem`, `yesorno`, `warp`, `setscene`, `checkscene`, `appear`, `disappear`, `pause`, `setval`/`readvar` | 10 (trial) | 1.5-2 KiB |
| **Full** (about 110): the mini set plus `loadtrainer`, `startbattle`, `reloadmapafterbattle`, `winlosstext`, `trainer` headers, `givepoke`, `giveegg`, `loadwildmon`, money and coins, `checkitem`, `takeitem`, `follow`, `stopfollow`, `moveobject`, `showemote`, `earthquake`, `changeblock`, `pokemart`, `elevator`, `fruittree`, `checktime`, `random`, `getmonname`/`getitemname`/`getstring`, `cry`, `pokepic`, `musicfadeout`… | 12 | 4-5 KiB, plus std scripts 2-3 KiB |
| **Out**: phone (`phonecall`, `addcellnum`…), mobile, Battle Tower, `pokemail`, printer | — | — |

### 3.7 Flags

- **Events.**
  - Crystal's Johto references 969 event flags. GX's `wEventFlags` has **2,048 unused bits** out of 2,560.
  - An allocator (part of the converter) assigns `const_next` slots. It avoids every `ResetEvents` and
    `ResetEventRange` window: `INDIGO_PLATEAU_EVENTS_START..END`, `EVENT_1B8..EVENT_1BF`, the Route 22 rival
    range, the Safari Zone pair, and the ranges that 10.1 lists.
  - **No new event RAM.**
- **Object visibility:** Johto objects use their event flag. The 28 free toggles stay for Kanto; Lot 10 uses 8 of
  them for Jessie and James.
- **Hidden items and trainers:** event flags, as in Crystal. pokered's trainer flags are event bits too.
- **Scenes:** one byte per map with scene scripts (52 B) in the Johto block. They are read at map load and by
  `setscene`/`checkscene`, so the SRAM access cost does not matter.

### 3.8 Badges, trainer classes, sprites, town map

- **Badges.**
  - The second badge byte is `wBeatGymFlags` (W4).
  - Badge counting covers both bytes. The Route 28 guard checks for 16 badges.
  - The trainer card gets a second page (8 badges, about 1.5 KiB of tiles and palettes).
  - Johto field moves (Whirlpool, Waterfall, Rock Smash, Headbutt) are gated by Johto badges.
- **Trainer classes:** about 80 after Lot 11.2 (§2.6). Each class costs about 0.45 KiB for a GSC-style pic, plus
  its name.
- **NPC sprites.**
  - An outdoor map has at most 9 sprites of its own, but 15 together with its neighbours, so Kanto's sprite
    sets of 11 do not fit.
  - Johto maps get per-map sprite lists, and the graphics are reloaded at a connection. pokered already does
    this when the sprite set changes.
  - About 50 sprites are new, at about 0.3 KiB each.
- **Town map and Fly.** Crystal's Johto map gfx and landmark positions, French landmark names, and Johto Fly
  flags in the Johto block: about 6-8 KiB. Fly between regions opens once Route 26 is open.
- **Phone and radio: out.**
  - Elm's calls become events: his aide, or an NPC at the lab door.
  - The Radio Tower stays as a plot location.
  - The Lake of Rage signal becomes story text.

### 3.9 Optional Johto features

The roadmap left these to the Lot 10 plan, so they are listed as decision D3.

| Feature | Approx. cost | Recommendation |
|---|---:|---|
| Phone (Pokégear calls, rematch calls) | 45-55 KiB + SRAM | out |
| Radio | 15-20 KiB (songs already in ROM) | out |
| Unown, the Ruins of Alph puzzles and word rooms | 25-30 KiB + a form system (26 pics) | keep the outer ruins and one chamber; no Unown forms |
| Bug-Catching Contest | 6-8 KiB | later, optional |
| Kurt and Apricorn balls | about 4 KiB + items | keep if Batch 9 records ball types |
| Fruit trees (berries) | about 2 KiB (daily flags exist) | keep (held items come in Batch 9) |
| Roaming legendary dogs | about 2 KiB + 24 B in the Johto block | keep |
| Route 34 Day Care | — | out (Kanto has two) |
| Headbutt / Rock Smash encounters | about 2 KiB | keep |

## 4. Budget per lot

Confidence reflects how much of the figure was measured rather than inferred.

| Lot | Content | Estimate (KiB) | Range | Confidence |
|---|---|---:|---:|---|
| 10 | Jessie & James (4 scripts + text, 3 sprites, 4 parties) 12, Route 22 hub 2.5, Giovanni leaves 0.5; trials in the debug ROM only; R1 −16 | **+15, net −1** | 12-20 | high |
| 11 | 16-bit engine 8-12, trainer format 3, RGB palettes 2.4, save v6 + migration 2, link v6 1; HOME code moved (0) | **+18** | 15-25 | medium |
| 12 | regions 2, full VM + std scripts 7, tileset pipeline 1 (T2) or 4 (T1), header v2 events 2, badges and card page 2, Johto town map + Fly 7 | **+22** | 18-28 | medium |
| 13 | about 94 species × 1.37 KiB + new base cries 3 (Unown forms +16 if kept) | **+130** | 115-150 | medium-high |
| 14 | about 55 % of the maps: map data 48, text 92, tilesets 60 (most introduced here), trainers 12, sprites 9, wild 4, specials 6 | **+231** | 190-270 | medium |
| 15 | about 30 %: map data 26, text 50, tilesets 30, trainers 6, sprites 4, wild 2, specials (roamers, Radio Tower, Rocket HQ traps, ice) 8, Johto League 6 | **+133** | 105-160 | medium |
| 16 | about 15 %: map data 13, text 25, tilesets 10, trainers 4, sprites 2, wild 1, Champions Tournament 6, rematches 4, Gold 2 | **+67** | 50-85 | low-medium |
| **Total** | | **≈ 616** | **515-760** | |

| Free room | KiB |
|---|---:|
| 8.0, measured | 960 |
| after Batch 9 (assumed −25) | ≈ 935 |
| after Johto, central | ≈ 320 |
| after Johto, worst case | ≈ 175 |

**If a lot goes over its budget, cut in this order** (least loss first):
1. Zero-loss reclaim: R1 (16 KiB, already in Lot 10), R2 (about 10 KiB), R4 (2-3 KiB).
2. Compression, which costs CPU but no content: R5 tilesets (15-20 KiB, plus about 35 % of Johto tile gfx),
   R6 follower views (30-35 KiB), R7 Johto text (about 40 KiB).
3. R3: TCG, TCG2 and Pinball songs (94 KiB). **User decision.**
4. Johto trims:
   - Unown and the puzzles (25-30 KiB);
   - Bug Contest (6-8 KiB);
   - flavour-only houses and text (15-20 KiB);
   - Johto interiors drawn with GX's Kanto tilesets (about 15 KiB, a visible change).
5. R8: the RED/YELLOW sprite styles (131 KiB). **Removes an option. User decision.**
6. PC port: excluded unless every step above fails.

## 5. Lots 10 to 12

### 5.0 Dependencies and lanes

At most 3 agents run at once. Writers are Sonnet at high effort, and reviews are Opus. There is one worktree per
step, and lane A merges first in each lot.

```mermaid
flowchart TB
    B9["Batch 9 / 9.0<br/>save v5"] --> L10
    subgraph L10["Lot 10 / 10.0"]
        A10["A: 10.1 reclaim -> 10.2 hub -> 10.4 Giovanni"]
        B10["B: 10.3 Jessie, James, Meowth"]
        C10["C: 10.5a converter -> 10.5b region spike -> 10.5c mini VM -> 10.5d 16-bit spike"]
    end
    L10 --> GO{"10.6 go / no-go<br/>(user)"}
    GO -->|"full Johto"| L11
    GO -->|"reduced Johto: 8-bit, max 56 species"| L11
    subgraph L11["Lot 11 / 11.0, save v6"]
        A11["A: 11.1 reclaim -> 11.2 trainers"]
        B11["B: 11.3 RGB palettes"]
        C11["C: checker, fixtures"]
        S11["11.4 16-bit (sequential) -> 11.5 save v6 -> 11.6 link v6"]
    end
    A11 --> S11
    B11 --> S11
    C11 --> S11
    L11 --> L12
    subgraph L12["Lot 12 (no release)"]
        H["12.0 header v2 spec"] --> A12["A: 12.1 regions -> 12.5 badges, Fly"]
        H --> B12["B: 12.2 tileset pipeline"]
        H --> C12["C: 12.3 full VM -> 12.4 converter"]
    end
    L11 --> L13["Lot 13 species, in parallel with 12"]
    L12 --> L14["Lot 14 / 14.0"]
    L13 --> L14
```

### 5.1 Lot 10: Jessie and James, the Route 22 hub, Giovanni leaves, technical trials

The save **stays v5**: events and toggles use free bits. Trial code is built only into `pokered_debug.gbc`
(`IF DEF(_DEBUG)`), so release 10.0 carries only the player-facing content.

| # | Step | Files | Tests | Review | Lane |
|---|---|---|---|---|---|
| 10.0 | This plan. `tools/gx/johto_budget.py` (the measurement scripts of §1.1) and an unreferenced-label report join `make check` | `docs/`, `tools/gx/` | `tooling/` | — | — |
| 10.1 | **R1**: remove the `bank31` blob and keep the DMG error screen. List every `ResetEvents`/`ResetEventRange` window for the allocator | `color/color.asm`, `color/data/bank31.bin`, `layout.link` | bank `$31` empty in the map; DMG-mode boot (PyBoy `cgb=False`) shows the message; full suite | Sonnet | A |
| 10.2 | **Route 22 hub**: `ROUTE_22_GATE` becomes a 10×9-block gate with 4 doors, laid out like Crystal's `VICTORY_ROAD_GATE`, drawn with the GX `GATE` tileset. South: Route 22. North: Route 23, badge check unchanged. East (Route 26) and west (Route 28) are guarded, closed until Lots 14 and 16. French text | `maps/Route22Gate.blk`, `constants/map_constants.asm` (dims), `data/maps/headers/` and `objects/Route22Gate.asm`, `scripts/Route22Gate.asm`, `text/Route22Gate.asm`, Route 22/23 warps | new overworld test: every door, guards block, the follower crosses, 60 fps on/off, night tint; contact sheet | Opus high | A |
| 10.3 | **Jessie, James and Meowth** at Yellow's 4 places: Mt. Moon B2F, Rocket Hideout B4F, Pokémon Tower 7F, Silph Co. 11F, placed as in pokeyellow's scripts. Text from pokeyellow-fr, `Music_MeetJessieJames` (already in ROM), 4 `ROCKET` parties at GX levels with natures. Jessie and James sprites from pokeyellow; a Meowth NPC sprite built from its GX follower view | the 4 maps' scripts, text and objects; `constants/toggle_constants.asm` (+8); `data/maps/toggleable_objects.asm`; `constants/event_constants.asm` (+4); `data/trainers/parties.asm`; `gfx/sprites/`; `constants/sprite_constants.asm` | per encounter: triggers once, music, battle, hidden afterwards, save/reload, follower during the cutscene; contact sheet | Opus high | B |
| 10.4 | **Giovanni leaves** after his rematch (B8.5): a closing line, a fade, his toggle off, an event. The gym stays leaderless, with a hint about Silver | `scripts/ViridianGym.asm`, `text/ViridianGym.asm`, event constants | `post-game-battles/` extended | Sonnet | A, after B's constants merge |
| 10.5a | **Converter v0** with the T2 subset builder (T1 output too if D1 = T1): New Bark Town, Elm's Lab, the player's house, Route 29's edge strip | `tools/gx/crystal_import/`, `gfx/tilesets/johto/`, `maps/johto/` | tool tests (tile counts, collision conflicts, bytes); screenshot against a Crystal reference capture | Opus high | C |
| 10.5b | **Region spike**: `wCurRegion`, region-1 tables for these maps, one gateway from the hub's east door (debug ROM only). Save, load and blackout inside region 1 | `home/overworld.asm`, `engine/overworld/region.asm` (new), `data/maps/johto/` | debug-ROM tests: in and out, save/load, blackout, follower, day/night | Opus xhigh | C |
| 10.5c | **Mini VM** (about 35 commands, §3.6). New Bark's scripts converted: Silver at the lab window, Elm's intro up to a starter-choice stub | `engine/overworld/gx_script.asm`, `macros/scripts/gx_script.asm` (new) | one harness test per command; New Bark scripted walk-through | Opus xhigh | C |
| 10.5d | **16-bit spike** in a throwaway worktree, not merged: Chikorita as species `$0110` (272) with its real data, through party, PC, battle, Pokédex and save. Sites converted and hours are logged | spike branch only | spike tests | Opus xhigh on the findings | C |
| 10.5e | **T1 spike** (user decision 2026-12-02): New Bark Town in Crystal's 192-tile format on the debug ROM only, with the attribute-map buffer in WRAM bank 2, map drawing, scrolling, text boxes and the 60 fps mode. Measured against 10.5a (T2): VBlank headroom at 30 and 60 fps, map load time, ROM and WRAM cost, regressions in follower, day/night tint, evolution/hatch screens, menus | spike branch only (not merged) | the overworld, follower, day/night and evolution suites on the spike ROM; side-by-side screenshots T1 / T2 / Crystal | Opus xhigh on the findings | C |
| 10.6 | **Go/no-go report** against the criteria below; then the user decides | this file, "as measured" section | — | Opus xhigh | — |
| 10.7 | Docs, full suite, **release 10.0** (BPS, page, `~/pokemon-gx.gbc`, BGB/mGBA/RetroArch launch) | docs, `tools/gx/release/` | full suite; `save-compat/` unchanged | Opus xhigh | — |

**Go/no-go criteria (10.6):**

| Area | GO if | Otherwise |
|---|---|---|
| Space | `johto_budget.py`, re-based on the trial's real bytes per map and per species, projects Johto ≤ free room after 9.0 minus a 96 KiB reserve | apply R2, R4-R7, then the trims of §4 |
| Map conversion (T2) | New Bark and Elm's Lab match a Crystal reference capture tile for tile (palette mapping aside); collisions identical on a scripted walk; ≤ 96 tiles including strips | hand fixes per map, or T1 |
| Script VM | the converted scripts behave as in Crystal for the commands covered; VM core ≤ 2 KiB; ≤ 24 B of WRAM0; script bytes ≤ 1.3 × Crystal's | asm scripts for Johto (+40-70 KiB, much more porting work) |
| Region | gateway in and out, save/load in region 1, blackout, follower and day/night all correct | none: regions are required |
| 16-bit | the spike passes party, PC, battle and save with ID 272; the measured rate puts the full conversion within Lot 11's size; no unexplained regression | **reduced Johto**: 8-bit IDs after the trainer decoupling, at most 56 new species |

**File conflicts:**
- B owns `constants/event_constants.asm`, the toggle files and `data/trainers/parties.asm`. A's Giovanni event is
  added after B merges.
- A owns `layout.link` (R1) and the hub's map constant. C adds its debug sections after A merges, and keeps its
  region-1 constants in a new `constants/johto_map_constants.asm`.
- Only C touches `home/overworld.asm`.
- Merge order: A, then B, then C (C's 10.5d is never merged).

### 5.2 Lot 11: Engine I, invisible (release 11.0, save v6)

| # | Step | Tests | Review | Lane |
|---|---|---|---|---|
| 11.0 | Read Batch 9 as built; freeze the v6 layout (§2.8), the v6 link block and the Johto block | — | Opus xhigh | — |
| 11.1 | **W1** (PC items to SRAM), **P1** (≥ 1 KiB of HOME to ROMX), **P2** (≥ 1 KiB out of `$0F`), R4 audit | PC item tests, `bank_space.py` thresholds, full suite | Opus high | A |
| 11.2 | **Trainers decoupled**: `wCurOpponentSpecies` (word) + `wEngagedTrainerClass`; `OPP_ID_OFFSET` removed; classes up to 254; new party format and conversion tool | parity: every Kanto trainer's enemy party unchanged; generated trainers; statics; Giovanni and boss natures | Opus xhigh | A |
| 11.3 | **Per-species RGB colours** (normal + shiny, 8 B, indexed by 16-bit species). The `PAL_*` species entries are retired, and the classic styles are kept for the 151 | shiny and palette tests, contact sheets in every style | Opus high + sheets | B |
| 11.4 | **16-bit species**: storage, then sub-steps (a)-(g) of §2.9, each with test species of 256 and above in the debug ROM | static checker at 0, full suite, Kanto parity replays | Opus xhigh per sub-step | sequential |
| 11.5 | **Save v6** + migration from v4 and v5 (power-cut safe), Johto block reserved | `save-compat/` v3, v4, v5 → v6 fixtures; power cut; downgrade refused; full boxes | Opus xhigh | sequential |
| 11.6 | **Link v6**: species guard (D4 for Gen 1), v6 block | link fixtures: Gen 1, 8.0, 9.0, 11.0 | Opus xhigh | sequential |
| 11.7 | Docs, release 11.0 | full suite + emulator matrix | Opus xhigh | — |

**Conflicts:**
- 11.2 and 11.4 both touch the battle core and `wCurOpponent`, so 11.2 merges first.
- 11.3 builds its table with a 16-bit index from the start, so that 11.4 does not redo it.
- Lane C (`species_width.py`, the v6 fixture builders, the link fixtures) touches only `tools/gx/`.

### 5.3 Lot 12: Engine II, invisible (no release; feeds 14.0)

| # | Step | Tests | Review | Lane |
|---|---|---|---|---|
| 12.0 | **Johto map header v2 spec**: object flags and scripts, coord/bg events, scenes, callbacks, region tables, gateway table, per-map sprite lists | — | Opus xhigh | — |
| 12.1 | **Regions, complete**: every map-indexed table, Fly, Teleport, Dig, Escape Rope, blackout; audit of the 81 `wCurMap` references in shared code | region test folder; Kanto full suite unchanged | Opus xhigh | A |
| 12.2 | **Tileset pipeline** (D1), animated tiles per tileset, the collision classes of §3.4 | converter tests on all 30 tilesets; screenshot comparisons; ice, water and ledge walks | Opus high (T2) / xhigh (T1) | B |
| 12.3 | **Full VM** (about 110 commands), std scripts (nurse, mart, PC, bookshelves…), object visibility by event, coord/bg events, scenes, callbacks, movement conversion | one test per command; nurse, mart and PC in Johto | Opus xhigh | C |
| 12.4 | **Converter complete**: all 218 maps, events, scripts, French text (charmap mapping, `check_text.py`), wild data by time of day, trainers, items, event allocation. Everything assembles into the debug ROM and nothing is reachable in the release ROM | assemble-all; `check_text` 0 lines too wide; random-walk smoke test over every map (no crash, no warp into void) | Opus high | C |
| 12.5 | **Johto badge byte** (W4), trainer card page 2, badge gating, Johto town map, Fly and landmarks | badge and Fly tests, trainer card sheet | Opus high | A |

**Conflicts:**
- Lanes A and C both extend map loading. 12.0 fixes the interface first: A owns `home/overworld.asm`, and C adds
  new files only.
- B touches `color/` only for T1. Under T2 it stays inside `tools/` and `gfx/tilesets/johto/`.
- Lot 13 (species data) runs in parallel once 11.0 has shipped. It touches `data/pokemon/` and `gfx/pokemon/`,
  so it does not conflict with Lot 12.

### Interfaces with Batch 9

This plan assumes the following about Batch 9. Each point is checked in 11.0.

1. Save v5 uses struct bytes 24-26 and bits 5-6 of the nature byte. v6 moves those fields up by one byte.
2. Batch 9 adds a new block on the cable. The v6 block uses the same pattern next to it.
3. Batch 9 takes none of the 14 reserved WRAM0 bytes. If it does, W1 moves into Lot 10 and W2 becomes likely.
4. Batch 9 costs about 25 KiB of ROM and adds a ball record. Kurt's balls (D3) depend on that record.

## 6. Decisions for the user

| # | Decision | Recommendation |
|---|---|---|
| D1 | Tileset format: **T2**, pokered format + converter, with Ecruteak trimmed by about 19 tiles and the word rooms by 2-6; or **T1**, Crystal's 192 tiles, which reworks the colour pipeline | **T2**: same look on 214/218 maps, no risk to the colour/VBlank code; +20-30 KiB. **User (2026-12-02): run both T1 and T2 trials in Lot 10 (10.5a + 10.5e) and decide at Lot 12 on the measured numbers** |
| D2 | 16-bit go/no-go after the Lot 10 trial: full Johto (about 94 species) or reduced Johto (at most 56, 8-bit) | decide on the 10.6 report |
| D3 | Optional Johto features (§3.9): phone and radio out; Unown reduced; Bug Contest later; fruit trees, roamers, headbutt and Rock Smash kept; Kurt if Batch 9 records balls | as in §3.9 |
| D4 | Refuse non-Gen-1 species with Red/Blue/Yellow partners. Today a GX-only species would reach a Red cartridge as a glitch ID | refuse, as moves are refused today |
| D5 | TCG, TCG2 and Pinball songs (94 KiB, unreferenced): keep them for a possible jukebox, or reclaim them | keep; reclaim only if the §4 order reaches step 3 |

## 7. Sources and credits

None of these repositories has a licence. Their content is borrowed with credit in the README and the release
notes, and they are never built or run. See `~/wd/REFERENCE-REPOS.md`.

- **pret/pokecrystal:** Johto maps, tilesets, scripts (VM model), wild data, trainers, pics, music (already in GX
  through crysaudio).
- **gb-mobile/pokecrystal-mobile-fra:** official French Crystal text, names and Pokédex entries.
- **pret/pokeyellow and Narishma-gb/pokeyellow-fr:** Jessie and James scripts, sprites and French text.
- **Iddjy/pokered-template:** the 16-bit species model in a pokered base.
- **vulcandth/pokecrystal16, DanielOlivaw/pokecrystal16:** the conversion-table model (studied and rejected);
  GSC-style pics of later-generation relatives.
- **Polished Crystal (Rangi42):** reference only, if a map or tileset fix is needed.
