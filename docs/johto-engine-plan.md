# Johto engine plan (Lots 10-16)

Design for the engine path to Johto in Pokémon GX: what room is left, what can be reclaimed, how species become
16-bit, how Johto maps, tilesets and scripts get in, what each lot costs, and the detailed plan of Lots 10 to 12.
Status: **Lot 10 in progress; step 11.0 (freeze) done; step 12.0 (the Johto map header v2, [spec](johto-map-header-v2.md)) done;
the go/no-go (10.6) is decided: GO for complete Johto on option E**, see
[the decision record](#106-gono-go-decided-2026-12-03). Written on 2026-12-02 at `a2b2e6f0` (release 8.0). **Step 10.0 is done**
(2026-12-03, at `bae161fa`, release 9.0): the room is re-measured in [§1.0](#10-as-measured-after-90), Lot 10 is
re-planned in [§5.1](#51-lot-10-jessie-and-james-the-route-22-hub-giovanni-leaves-technical-trials), and
`tools/gx/johto_budget.py` and `tools/gx/unreferenced_labels.py` run in `make check`. Batch 9 shipped as 9.0;
[Interfaces with Batch 9](#interfaces-with-batch-9) records what it changed.

Companion pages: [batch8-plan.md](batch8-plan.md) (roadmap and standing rules), [natures.md](natures.md) (save v4,
link side channel), [breeding.md](breeding.md) (GX extension block in SRAM), [options.md](options.md) (stack in
switchable WRAM), [follower.md](follower.md) (VRAM bank 1), [tooling.md](tooling.md) (`bank_space.py`, tests).

Standing constraints, unchanged: 2 MiB MBC3 + RTC cartridge (BGB, mGBA, RetroArch with Gambatte and SameBoy; no
MBC30), reclaim unused data before cutting content, a PC port only as a last resort.

## Contents

0. [10.6 go/no-go (decided 2026-12-03)](#106-gono-go-decided-2026-12-03), including [Parked (not now)](#parked-not-now)
1. [Verdict](#verdict) (written before the trials; superseded where the decision record says so)
2. [Space audit](#1-space-audit)
3. [16-bit species](#2-16-bit-species)
4. [Map system](#3-map-system)
5. [Budget per lot](#4-budget-per-lot)
6. [Lots 10 to 16](#5-lots-10-to-16)
7. [Decisions for the user](#6-decisions-for-the-user) (all decided)
8. [Sources and credits](#7-sources-and-credits)

## 10.6 go/no-go (decided 2026-12-03)

**Decision: GO for complete Johto, on option E.** The GX engine stays and owns every system (battle, party, Pokédex,
items, save, cable, options, follower, clock). Crystal's map layer is attached to it: Johto's maps and tilesets stay in
Crystal's own 192-tile format (**T1**), drawn by the renderer of spike 10.5e, with collision fed by a converter that
renumbers the tiles. Johto scripts run on the Crystal-compatible VM of 10.5c. The region layer of 10.5b switches
between Kanto and Johto. In short, "Gen 2 in reverse": Crystal is a Johto engine that carries Kanto as data, and GX
becomes a Kanto engine that carries Johto as data. The user validated all eleven recommendations of the study with
"OK pour tout". The full reasoning, tables and sources are in the study `engine-strategy-10.6.md` (kept in the author's
`~/Pokemon-GX/reviews/`, not in the repository). This section is the in-repo record; §5.4 and §6 carry the rest.

### Why E

| | A: T2 + fixes for 7 maps | B: T1 + quadrant collision | C: rebase on pokecrystal | D: rebase on Polished Crystal | **E: GX + Crystal map layer** |
|---|---|---|---|---|---|
| 2 MiB MBC3 + RTC | yes | yes | only without RED/YELLOW styles and the TCG/Pinball songs, no reserve | **no**: 13,288 B of ROMX free | yes: about 210 KiB central / 90 KiB worst margin |
| The 7 overflow maps drawn like Crystal | 3 by override, Lance by a tile swap, 2-3 only through a T1 path built anyway | all | all | all | **all** |
| Cable with Red/Blue/Yellow and GX 7-10 | unchanged | unchanged | **trades only**; link battles lost | n/a | **unchanged** |
| 9.0.x saves | in-game v6, lossless | same | offline converter, lossy | n/a | **in-game v6, lossless** |
| Effort, Lots 11-16 (agent-steps) | 50-56 | 49-56 | 85-110, tests rewritten | blocked | **47-53** |
| Lifted / new code | 55 / 45 | 55 / 45 | 30 / 70 | n/a | **60 / 40** |
| Verdict | viable, more parts | fallback for one tileset | no-go | no-go (also no licence, English only) | **chosen** |

1. **It is the only option that keeps both the players' saves and the cable, and still draws all of Johto like
   Crystal.** C would lose link battles with Gen 1 and GX <= 10 (each Game Boy computes the battle itself, so both must
   run the same engine) and would re-port 28,384 lines of Kanto asm scripts.
2. **It fits.** T1 costs about 125 KiB raw of tilesets, against the plan's 100 KiB for T2. The central margin goes from
   235.0 KiB (after 10.3) to **about 210 KiB**, worst case about 90 KiB, after the 96 KiB reserve. Crystal's LZ
   decompressor on Johto's tiles (R5: 45.4 KiB compressed against 79.9 KiB raw) would give about 34 KiB back if needed.
3. **It is the cheapest in quota.** 16-bit species are needed in every option, so Lot 11 is the same everywhere; E
   avoids the rebuilt Kanto and the rebuilt feature set (26,800 added lines of engine asm).

### The measured numbers that drove it

| Question | Measured | Source |
|---|---|---|
| Does T1 draw a 192-tile map safely? | yes: Ecruteak (125 tiles with its roof) is drawn identical to Crystal at 30 and 60 fps, under text boxes, menus, battle, evolution and hatching. VBlank headroom **680** M-cycles (T2 640, Kanto 521-640), no lag frame. One overrun was found (text boxes, 1,192 M-cycles past VBlank) and fixed by precomputing the attributes outside VBlank | spike 10.5e |
| What does T1 cost? | **+3,062 M-cycles per step** (8.7 % of a double-speed frame), map load +0.7 frame; ROM0 21 B; ROMX about 1.3 KiB of code; WRAM bank 2: 360 + 5 B in the hole at `$d083` and 40 B at `$d960`; VRAM bank 1 `$9000-$95ff` (free) | 10.5e |
| Can pokered's per-tile collision survive T1? | a plain stripped-number scheme conflicts on 154 of 388 maps. A converter that **renumbers** tiles (a probe tile with k collision classes is duplicated k - 1 times) fits **all 35 Crystal tilesets** in 192 slots (largest: `lab`, 189) and in at most 96 VRAM numbers per probe set. This is a counting bound, not yet a build: pins (animated tiles, roof tiles `$0a-$12`) and the numbering across connections are 12.4's work | study §2.3 |
| Do converted maps walk like Crystal's? | 0 of 608 cells differ (T2 converter, scripted walk through the region loader) | 10.5a, 10.5b |
| How many maps overflow T2? | 7 over 96 tiles: Ecruteak 125, Battle Tower Outside 123, Lance's Room 106, Ice Path 1F 99, National Park 99 (and its contest copy), the mobile admin office 181 | 10.5a |
| Region switch | 14 B of ROM0 code, 17 B of lists, 0 B of WRAM; the gateway costs 0-1 frame; 82 readers of `wCurMap` in 36 files to audit | 10.5b |
| Script VM | core **1,393 B** for 48 commands (criterion 2 KiB), **20 B** of state (criterion 24 B), bytecode **0.98 x** Crystal's (criterion 1.3 x); 58.2 % of 2,003 scripts convert now, about 25 more commands reach 88 % | 10.5c |
| 16-bit species | model H (high byte in struct byte 26) costs **0 B of saved WRAM0**; 746 sites in 139 files, 464 left to convert; ROM0 -156 B (to 244, **below the 300 B floor**), Battle Core -140 B for a third of its sites; 15 B of `wGXScriptState` (21-23 B in full); 7-8 steps | 10.5d |
| Ids (D6) | Johto needs 70 moves and about 70 items that GX lacks. M1 would free 57 move ids (13 short). Code that reads a move id: about 300 sites (746 for species). I1 + TM bits free 89 item ids | 10.5d, study §6.2 |
| Transient WRAM0 | the two spikes both claimed the 39-B `wGXScriptState`: 10.5c uses 26 B, 10.5d 15 B (21-23 in full), 9-bit moves 6-10 B. **53-59 B needed, 39 available** | study §6.5 |
| Room after 10.3 | free floating ROMX 944.9 KiB; margin 235.0 / 115.9 KiB (T2 rates); ROM0 400 B free (floor 300); WRAM0 4 B free; HRAM 0 | `johto_budget.py` |
| Alternatives, measured | pokecrystal `96e5274`: ROMX 454,934 B free, WRAM0 53 B, ROM0 289 B. Polished Crystal 3.2.3: **13,288 B** of ROMX free, no licence, English only | linker maps of throw-away builds |

### Go/no-go criteria: outcome

| Area (criteria of §5.1) | Outcome |
|---|---|
| Space | met: 227 KiB, then 235 KiB central margin on T2 rates; about 210 KiB with T1 |
| Ids (D6) | met by 9-bit moves and I1 + TM bits (no 16-bit ids, no W2) |
| Map conversion | met by T2 on the four trial maps; **T1 chosen** because 7 maps cannot be identical under T2, and a T1 path would be built anyway |
| Script VM | met on all three limits |
| Region | met (gateway, save/load, blackout inside region 1, follower, day/night); the blackout region byte comes with v6 |
| 16-bit | met: model H passes party, PC, battle, Pokédex and save with id 272; **full** Johto, not the reduced one |

### Decisions of the user (all validated 2026-12-03)

| Topic | Decision |
|---|---|
| Scope | **Complete Johto**: about 223 maps, about 94 species, the story up to Mt. Silver. **Every map identical to Crystal's**, the 7 overflow maps included |
| Engine | **Option E** (above). Rebasing on pokecrystal or Polished Crystal is rejected |
| Moves | **9-bit moves**: the high bit of each of the four move slots in struct byte 25, bits 4-7. New moves sit at `$100-$145`; animation ids stay where they are, so M1 is not needed |
| Items | **TMs and HMs become bits** (7 B) and the 14 elevator floors leave the item list: 89 free ids for 70 needed, all 8-bit |
| Nights | **Crystal-style nights on Kanto too, shipped in release 10.0** (step 10.6b). **Crystal's morning**. The RED and YELLOW palette styles and the follower keep GX's computed darkening |
| Interiors | Johto interiors in Crystal's colours (BROWN colour 0 `(26,24,17)`, GREEN `(18,24,9)`); Kanto interiors unchanged |
| Blackout | in Johto, a blackout returns to the **last Johto Pokémon Center where the nurse healed**. GX's rule in both regions; a saved region byte names the point |
| Battle Tower, Pokécom | Battle Tower Outside is drawn (a normal map) **without the Tower challenge**. **No Pokécom office** (mobile only) |
| Save | **W1** (PC items to SRAM) in v6; **P1** (at least 1 KiB of HOME moved to ROMX) **before** Lot 11. A save-layout break is acceptable **only with a migration**: in-game at first boot preferred, otherwise an offline converter in the web page |
| Phone, radio | **not now** (parked, not rejected): see [Parked](#parked-not-now) |
| Method | **Reuse first**: lift code and data from the `~/wd` clones, and credit them (README and release credits) |

### What this changes in the plan below

- D1 is settled to T1 for all of Johto. The T2 subsets, the 7 clusters, strip renumbering and the per-map overrides of
  §3.3-§3.4 are not built. 10.5a's converter stays as the Crystal reader and the reference renderer.
- D6 is settled to 9-bit moves and I1 + TM bits; W2 is not needed.
- W1 and P1 become prerequisites of the species conversion (§5.4).
- The species model is **H** (high byte in struct byte 26), not the shifted struct of §2.3. The save is described in
  [save-v6-plan.md](save-v6-plan.md).
- A new Lot 10 step, **10.6b Kanto nights**, runs before 10.7.
- Text that this decision supersedes keeps a "Superseded at 10.6" note where it stands, so that the history stays readable.

Spikes. They are measurements and are never merged; Lots 11 and 12 redo the work cleanly from their numbers.

| Spike | Branch and commit | Document | Note |
|---|---|---|---|
| 10.5d 16-bit species | `worktree-agent-a82ecb5b0c75a5a74`, `9c1c57c0` | `git show 9c1c57c0:docs/species16-spike.md` | model H, the 746 sites, the room numbers above |
| 10.5e T1 tilesets | `worktree-agent-a2d529ba5f0a186e4`, `f6370595` | `git show f6370595:docs/t1-spike.md` | debug ROM only. Its own recommendation (T2, T1 as a fallback) was overruled by the "identical maps" decision |
| 10.5c script VM | commit `253d394f` (branch `worktree-agent-aa15c4a92cf03f652`) | `docs/script-vm.md` | the only one of the three that merges (§5.4) |

### Parked (not now)

Decided with the user on 2026-12-03: not rejected, to be proposed again later. Nothing in Lots 11-16 depends on them.

| Feature | Cost | What it would take |
|---|---|---|
| **Phone and radio** (Crystal's Pokégear: rematch calls, Elm's and Mom's calls, radio shows) | about 45-55 KiB of ROM, 3-4 agent-steps, SRAM for the contact list | lift the Pokégear, phone and radio code from pokecrystal; the commands `phonecall`, `addcellnum`, ... join the VM. Until then Elm's calls are events, the Radio Tower stays a plot location and the Lake of Rage signal is story text (§3.8) |
| **Battle Tower challenge** | about 20 KiB plus trainer data | the outside map is drawn anyway; the inside, the rules and the rosters are the cost |

Not parked, simply out: the **Pokécom Center admin office** (mobile only, 181 tiles, unreachable in international Crystal).

## Verdict

> **Superseded at 10.6 on three points:** tilesets are T1, not the pokered format with a converter
> (D1); 16-bit species use model H, not the shifted struct (§2.3); and D6 is 9-bit moves with I1 and TM bits.
> The rest of this page is as measured before the trials.

- **Johto fits in 2 MiB.** After 9.0 the floating ROMX has 955,786 free bytes (933 KiB; 983,123 on 8.0, so
  Batch 9 took 26.7 KiB against the 25 assumed). `johto_budget.py` projects what Johto still costs at
  **610 KiB, range 496-733 KiB**. After the 96 KiB reserve, the margin is **227 KiB (central) and 105 KiB (worst
  case)**, with no reclaim but R1. On 8.0 the estimate was about 615 KiB (515-760). The projection uses measured
  Crystal data (French text) and measured GX per-species costs. 10.6 re-bases it on the trials.
- **ROM size is not the binding constraint. These are (after 9.0):**
  - WRAM0 and WRAM bank 1: 4 bytes free and 3 reserved. On 8.0, 14 were reserved; Batch 9 took 11.
  - ROM0: 302 bytes free (376 on 8.0). That is 2 bytes above the 300-byte floor that
    `natures/b72_calcstat_golden.py` enforces.
  - The 8-bit id spaces: 20 free item ids and 20 free move ids. Crystal's Johto uses about 70 items and
    71 moves that GX does not have (new, [D6](#6-decisions-for-the-user)).
  - The cost of converting about 700 code sites to 16-bit species.
  - GX's colour pipeline, which cannot show a 192-tile tileset without being reworked.

  The Battle Core bank `$0F` is no longer one of them: it has 587 bytes of room (239 on 8.0).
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
  2. WRAM0 room: 7 bytes after 9.0. Step 10.1b compacts transient bytes for the trials. W1 and W2 change the save
     format, so they can only come with v6.
  3. The 192-tile colour rework, if the user picks it (D1).
  4. Map-ID comparisons in shared Kanto code that would wrongly match Johto maps.
  5. The save v6 migration, with its power-cut safety.
  6. The item and move id room (D6). It must be decided before 11.0 freezes the v6 layout.

## 1. Space audit

### 1.0 As measured after 9.0

Lot 10.0 re-measured the build of `bae161fa` (release 9.0) with `python3 tools/gx/johto_budget.py --full` and
`tools/gx/unreferenced_labels.py` ([tooling.md](tooling.md)). `make check` repeats the measure on every build.
Sections 1.2 to 1.5 keep the 8.0 measurement (`a2b2e6f0`) for history.

| Item | 8.0 (§1.2-1.5) | After 9.0 | Note |
|---|---:|---:|---|
| Floating ROMX free | 983,123 B | **955,786 B** (933.4 KiB) | Batch 9: −27,337 B |
| … in banks `$01-$3F` | 8,662 B | 3,813 B | the old 1 MB is nearly full; new data goes to `$40-$7F` |
| Empty banks | `$45-$7E` (58) | `$46-$7E` (57) | |
| ROM0 free | 376 B (334 at the end) | **302 B** (263 at the end) | 2 B above the 300-B floor of `natures/b72_calcstat_golden.py` |
| `$0F` Battle Core room | 239 B | **587 B** | P2 is less urgent |
| Other pinned rooms | `$01` 357, `$05` 121, `$13` 947, `$1E` 178 | `$01` 2,435, `$05` 121, `$13` 947, `$1E` 153, `$32` 537; `$19`/`$1A`/`$1B`/`$31` 32/1/0/0 | |
| WRAM0/1 free | 4 B + 14 reserved | **4 B + 3 reserved** (`ds 3 ; free (GX)`) | Batch 9 took 11 of the 14 |
| WRAM0 unnamed bytes, transient `WRAM` section | — | 57 B in 28 runs (largest 9), plus the 3 reserved | not saved: free to move (W5) |
| WRAM0 unnamed bytes, saved Main Data | about 70 B | 71 B in 33 runs (largest 10) | moving them changes the save format; naming one does not (W3) |
| HRAM free | 0 B | 0 B; 10 unnamed bytes in 6 runs (largest 4) | H1 |
| WRAMX banks 2-7 | 16,725 B + 4,992 B scratch | unchanged | bank 2's hole `$D083-$D1FF` (381 B) is still free for T1's attribute buffer |
| SRAM free | 9,065 B | unchanged | the GX extension block has 69 reserved bytes per copy |
| Event flags free | 2,048 of 2,560 | 2,044 | |
| Toggle bits free | — | 16 of 256 (240 used) | 10.3 took 12 (done) |
| `rst $30` hook ids | — | Johto block `$E0-$EF`: 16 free; debug block `$F0-$FF`: 16 free | |
| Item ids free | — | **20** (`$B0-$C3`: 161 items and 14 elevator floors, then HM01 at `$C4`) | D6 |
| Move ids free | — | **20** (197 moves, then 37 battle-animation ids up to `$EA`; `$FF` is `CANNOT_MOVE`) | D6 |
| 8-bit species ids free | — | 2 (`$C6-$C7`, between `EGG` and `OPP_ID_OFFSET`) | 16-bit in Lot 11 |
| Johto projection (`johto_budget.json`) | ≈ 616 KiB (515-760) | **610 KiB** (496-733) | 223 maps; R1's −16 counted until `bank31` is gone |
| Margin after the 96 KiB reserve | — | **227 KiB** central, 105 KiB worst case | `make check` fails below 0 (central) |

What changed for Johto:
- **ROM** is not a concern: the margin is wider than the 10.6 criterion asks for.
- **WRAM0.** Batch 9 used 11 of the 14 reserved bytes. That triggers point 3 of
  [Interfaces with Batch 9](#interfaces-with-batch-9). §5.1 decides how Lot 10 copes: step 10.1b, without W1.
- **ROM0** is 2 bytes from failing a test. No release step of Lot 10 may grow HOME until 10.1b removes the 94 dead
  bytes the label report finds there.
- **Id spaces.** Crystal's Johto needs more items and moves than the 8-bit spaces have free. Compared by
  constant name, 71 of Crystal's 251 moves and 87 of its 167 items have no GX constant. Of those 87 items, 10 are
  mail and a few are only spelled differently. This is D6.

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

Lot 10.0 turned these scratch scripts into `tools/gx/johto_budget.py --crystal`, with a written map rule: Johto
landmarks without the Battle Tower, plus Routes 26-28, Tohjo Falls and the Victory Road Gate, plus the five Elite
Four rooms, minus the mobile room. Its re-measure differs from the 8.0 scratch numbers that §3.1 keeps:

| | 8.0 scratch | `--crystal` (stored in `johto_budget.json`) | Why |
|---|---:|---:|---|
| Maps | 218 | 223 | the five Elite Four rooms are counted one by one |
| `.blk` bytes | 23,698 | 22,042 | a `.blk` shared by several maps is counted once |
| Events | 21,447 B | 20,769 B | |
| Scripts + movement | about 34.5 + 1.7 KiB | 29.3 + 1.3 KiB | macro sizes are read from Crystal's macros (the larger branch of an `if`), not estimated |
| Map text (FR) | 152,686 B | 163,536 B | 5 more maps, and every text command form counted |
| Tilesets | 30 | 31 | |

The per-map rate in `johto_budget.json` (1.826 KiB central) is the one from §4. Applied to 223 maps instead of 218,
it adds 9 KiB to the projection. That direction is safe. The text measure (+7 %) is a reason for 10.6 to re-base
the rate on the 10.5a maps.

### 1.2 ROM (2,048 KiB, 128 banks, header `-m MBC3+TIMER+RAM+BATTERY -r 03`)

Sections 1.2 to 1.5 are the 8.0 measurement. See §1.0 for the numbers after 9.0.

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
| `bank31` | 16.0 | **dead**, see R1 (removed by 10.1) |
| Trainer pics | 14.4 | Johto classes' pictures done in 14t (about 10 KiB, two floating sections) |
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
| `$31` `bank31` | 0 B | It was a full bank of dead data (R1). Removed by 10.1: the bank is a floating bank again. |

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
| R1 | `bank31` blob (`color/data/bank31.bin`): the "DMG jingle" audio copy. The jingle call in `color/dmg.asm` is commented out and nothing reads the bank | 16,384 | only `INCBIN` refers to it | none; the "Game Boy Color only" screen stays | Lot 10.1 (**done**) |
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
| W1 | PC item box (`wNumBoxItems` + `wBoxItems`, 102 B of saved WRAM0 (11.0 measured 1 + 101); 14 references in 7 files) moves to a play copy in SRAM, the pattern of `sGXExtPlay` | 102 B WRAM0 | medium: SRAM stays open during the PC item menus, and the RTC register select must not be left on | **Done in 11.1** ([as built](#111-as-built)) |
| W2 | Current box (1,133 B) accessed in SRAM directly, as in Crystal | 1,133 B WRAM0 | medium-high (82 references in 18 files) | plan B if W1 + W3 fall short |
| W3 | Spare saved bytes and the three `wUnused*` saved bytes. **10.1b named one: `wCurRegion`** | single bytes | low | as needed |
| W4 | `wBeatGymFlags` becomes the Johto badge byte, once its 9 references (7 Kanto gym scripts) read `wObtainedBadges` instead | 1 B, no layout change | low | **11.1** (review C1: the byte is set by the 8 Kanto gym scripts, so the v5 to v6 step zeroes it and the conversion lands with the stamp); the Johto badges are written from 12.5 |

| W4 | `wBeatGymFlags` becomes the Johto badge byte, once its 9 references (7 Kanto gym scripts) read `wObtainedBadges` instead | 1 B, no layout change | low | **11.1** (review C1: the byte is set by the 8 Kanto gym scripts, so the v5 to v6 step zeroes it and the conversion lands with the stamp); the Johto badges are written from 12.5. **Done in 11.1**: `wJohtoBadges`, no gym script writes it |
| P1 | Move at least 1 KiB of non-time-critical HOME code to ROMX (call-graph audit). **Done** ([home-budget.md](home-budget.md)): 1,460 B | ≥ 1 KiB ROM0 | medium | Lot 11.1 |
| P2 | Battle Core diet: move at least 1 KiB out of bank `$0F`, as B8.1 did | ≥ 1 KiB in `$0F` | medium | Lot 11.1 |

**Checked after 9.0 (Lot 10.0).** Every item above still exists. `unreferenced_labels.py` now measures the ones
that are dead code or data. It counts a label's bytes up to the next global label, and the labels that only dead
labels name are dead too:

| # | After 9.0 |
|---|---|
| R1 | still there: section `bank31`, 0 B of room in `$31`, and only the `INCBIN` names it. Step 10.1 |
| R2 | cannot be measured by name. `crysaudio/music_pointers.asm` lists every Crystal song, so a song no script plays is still "referenced". R2 stays a manual audit of the `MUSIC_*` ids |
| R3 | dead with their channels: TCG and TCG2 68,425 B (24,006 + 44,419), Pinball 26,451 B. Also dead: 5 Yellow songs (2,410 B), one of them `Music_MeetJessieJames` (361 B), which 10.3 gives a `MUSIC_*` id |
| R4 | 1,183 B of bank `$1C` are dead by name (36 labels: the SGB `BlkPacket_*` tables, `CopyGfxToSuperNintendoVRAM`, …). The rest of R4 still needs the call-graph proof |
| R5-R8 | unchanged |
| W1 | still there: 17 references in 9 files (14 in 7 on 8.0) |
| W2 | unchanged (1,133 B) |
| W3 | code writes the three `wUnused*` saved bytes (pret names a byte that is written but never read `wUnused*`), so they are not free. The free saved bytes are the 71 unnamed ones (§1.0) |
| W4 | 13 occurrences of `wBeatGymFlags` |
| P1 | 94 B of HOME are dead by name (10 labels: `FarCopyData3` 30, `SetSpriteMovementBytesToFE` 14, `OverwritewMoves` 10, `GetwMoves` 9, `PrintLevelFull` 8, `UnusedMartClerkText` 8, …). Step 10.1b took them (done: ROM0 302 to 400 B) |
| P2 | `$0F` has 587 B of room; 14 B are dead by name |

New items from the 10.0 audit:

| # | What | Gain | Risk | When |
|---|---|---:|---|---|
| R9 | `CryData` (`data/pokemon/cries.asm`), pokered's cry table: crysaudio's cry headers replaced it, and only commented-out code names it | 588 B in `$0E` | low; first check the generators that write the file | when needed |
| W5 | **Done in 10.1b** (39 B, [as built](#101b-as-built-w5-w3-p1-done)). Compact the transient `WRAM` section: gather its unnamed bytes (57, plus the 3 reserved) into one named block. Transient bytes are never saved, so moving them changes no save format | one run of ≥ 24 B | low-medium: code that walks across a gap with `hli` | **10.1b** |
| H1 | HRAM: 10 unnamed bytes in 6 runs | up to 10 B | medium, little gain | when a step needs HRAM (none in Lots 10-11) |
| I1 | Item ids: the 14 elevator-floor ids leave the item id space (the elevator menu gets its own list) | 14 ids | medium | with D6 |
| M1 | Move ids: the 37 battle-animation ids that follow the moves get their own space, so moves can use every id up to `$FE` | 37 ids (57 free) | medium: every writer of `wAnimationID` | with D6 |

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

> **Superseded at 10.6:** the struct is **not** widened. Species use **model H**: the high byte lives in struct byte 26,
> with 0 B of saved WRAM0 ([save-v6-plan.md](save-v6-plan.md), spike `9c1c57c0`). The id space (`$0100` and up), the test
> species and the table helpers below still hold; the struct table and the "saved growth" figures do not.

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
| Palettes | `PAL_*` ids were 256 of 256 used; **11.3 done**: `MonColors`, [mon-colors.md](mon-colors.md) | per-species RGB, normal + shiny: `MonColorsJohto`, one 8-byte entry per id (the staging `JohtoPalettes` has them) | 8 B |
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

> **Superseded at 10.6** by [save-v6-plan.md](save-v6-plan.md): no struct growth, 9-bit moves, a region byte for the
> blackout, Pokédex flags 201-296, W1. The table below is the pre-trial design.

| Area | v4 / v5 | v6 |
|---|---|---|
| Party (bank 1) | 404 B | 417 B |
| Current box (bank 1) | 1,122 B | 1,163 B |
| Pokédex flags | 2 × 25 B | 2 × 36 B |
| PC items | in Main Data (102 B) | moved to their own SRAM block (W1, [save-v6-plan.md](save-v6-plan.md)); this frees the WRAM0 room for the growth above |
| Boxes (banks 2-3) | 6 × 1,122 + 7 | 6 × 1,163 + 7 = 6,985 B (1,207 B left per bank) |
| Hall of Fame (bank 0) | 16 B per record | species high byte in a spare byte; same size |
| **Johto block** (bank 1 tail, 2,511 B free) | — | **2 × 256 B + checksum**, play copy + saved copy as in `sGXExtPlay`. Reserved now so that Lots 12-16 never need v7 |

The Johto block reserves:
- PC items: no longer here, W1 has its own block (11.0);
- the region of the current map, plus the blackout region;
- Johto Fly flags (2 B);
- the scene bytes of the 53 Johto maps that have scene scripts (56 B reserved);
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

These are the 8.0 scratch numbers. `johto_budget.py --crystal` (10.0) re-measures them with a written map rule:
223 maps, 163,536 B of French text, 31 tilesets. §1.1 explains the differences.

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
| Johto maps that fit | all 218 | **214/218**. Ecruteak needs 115 distinct graphics (none duplicated), so it needs a 19-tile trim. The 3 Unown word rooms need 98-102 (see §3.9). *10.5a measured all 388 maps with the final converter: 7 are over 96 tiles, see "10.5a as built"* |
| Engine change | an attribute-map buffer (360 B, fits the 381-B hole `$D083-$D1FF` of WRAM bank 2), kept by map drawing, scrolling and text boxes; VBlank budget re-checked in the 60 fps mode | none for graphics; animated tiles read a per-tileset table |
| Outdoor data | shared `johto` and `johto_modern` | 33 outdoor maps → **7 clusters of at most 96 tiles** (greedy), about +20-30 KiB in all |
| Risk | **high**: the most fragile GX code (stack in WRAMX, VBlank thirds, follower OAM, day/night tint, the evolution and hatching screens that borrow the BG maps) | low engine, medium tooling |

**Recommendation: T2** (decision D1). **Superseded at 10.6: T1 was chosen for all of Johto** (the 7 overflow maps cannot be
identical under T2). Collision stays pokered's, fed by a converter that renumbers tiles ([record](#106-gono-go-decided-2026-12-03)).

The trial in Lot 10 measures T2 on New Bark Town. T1 is worth it only if the user wants Ecruteak and the word
rooms 1:1 at any engine cost.

Connection strips are drawn with the current map's tileset, in Crystal and in pokered alike. The converter
therefore keeps each neighbour's 3-block edge strip inside every subset (already counted in the 96).

### 3.4 Collision

> **Superseded at 10.6:** no subsets, so no duplication under a 96-tile limit and no override table. The converter
> renumbers each 192-tile tileset so that every (probe tile, collision class) pair has its own tile; all 35 tilesets fit
> (12.4 builds it, with Crystal's quadrant collision as the fallback).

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
- **Scenes:** one byte per map with scene scripts (56 B reserved for 53 maps) in the Johto block. They are read at map load and by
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

**Correction (10.0).** The total ≈ 616 adds up the rows with Lot 10 at +15. It leaves out the R1 gain (−16) that
the Lot 10 row lists, so the net total is ≈ 600. `johto_budget.py` counts R1 as a gain until the `bank31` section
is gone, and never twice.

**After 9.0, measured** (`johto_budget.py`):

| | KiB |
|---|---:|
| Free floating ROMX | 933 |
| Johto still to build: central (low-high) | 610 (496-733) |
| Reserve (10.6 criterion) | 96 |
| Margin: central / worst case | **227 / 105** |

The rates are this table's. The map rate is applied to 223 maps, and the species rate is §2.4's 1.19-1.56 KiB.
`make check` fails if the central margin drops below 0. Each step that lands Johto content marks its item `built`
in `tools/gx/johto_budget.json`.

**Re-based at 10.6.** T1 costs about 125 KiB of tilesets per the study, against the 100 KiB that the T2 plan assumed, so
the central margin is **about 210 KiB** (235.0 after 10.3) and the worst case about 90 KiB. With Crystal's LZ
decompressor on Johto's tiles (R5) about 245 / 125 KiB. **Done at 11.0:** `johto_budget.json` carries the T1 rates (the
100 KiB of T2 tilesets leave the per-map rate, a 125 KiB item for the 31 Crystal tilesets replaces them), and `make check`
prints a margin of **209.0 KiB central, 90.4 KiB worst case**; the 96 KiB reserve rule is unchanged.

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

## 5. Lots 10 to 16

### 5.0 Dependencies and lanes

At most 3 agents run at once (3-4 for Lots 11-16, see §5.4). Writers are Sonnet at high effort, and reviews are Opus. There is one worktree per
step, and lane A merges first in each lot.

```mermaid
flowchart TB
    B9["Batch 9 / 9.0<br/>save v5"] --> L10
    subgraph L10["Lot 10 / 10.0"]
        A10["A: 10.1 R1 -> 10.1b WRAM + ROM0 room -> 10.2 hub -> 10.4 Giovanni"]
        B10["B: 10.3 Jessie, James, Meowth"]
        C10["C: 10.5a converter -> (10.1b merged) 10.5b region spike -> 10.5c mini VM<br/>spikes, not merged: 10.5d 16-bit, 10.5e T1"]
    end
    L10 --> GO{"10.6 go / no-go<br/>DECIDED 2026-12-03"}
    GO -->|"full Johto, option E"| L11
    GO -.->|"reduced Johto: not taken"| L11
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

The save **stays v5**: events use free bits, toggles are **appended** after the last 9.0 one (never inserted: a save keeps the
toggle bits, the picture ids of the map objects and the event flags by index, see [jessie-james.md](jessie-james.md#ids), which the
10.3 review made a rule for every step), and 10.1b only names a spare saved byte. Trial code is
built only into `pokered_debug.gbc` (`IF DEF(_DEBUG)`), so release 10.0 carries only the player-facing content.

**What Lot 10 needs, and where it comes from after 9.0** (re-planned in 10.0):

| Need | Step | Source |
|---|---|---|
| 12 toggles (Jessie, James and Meowth at 4 places; the plan counted 8, Meowth is an object too) | 10.3, done | 28 free → 16 |
| 8 event flags: pokeyellow uses 4 "beaten" and 4 "which side" flags, not the 4 this plan first counted (10.3 done: 2,036 free). Giovanni adds 1 (10.4 done: 2,034 free) | 10.3, 10.4 | 2,034 free |
| `wCurRegion`: 1 byte, saved, 0 = Kanto | 10.5b | an unnamed saved byte of Main Data, named by 10.1b (W3). It is 0 in every existing save, so v3-v5 saves load in Kanto, with no format change |
| VM state, ≤ 24 B (10.6 criterion): transient, because no script runs across a save | 10.5c | the block 10.1b compacts out of the transient `WRAM` section (W5) |
| Attribute-map buffer, 360 B | 10.5e | WRAM bank 2, hole `$D083-$D1FF` (381 B), unchanged by 9.0 |
| HOME bytes for the trials | 10.5b, 10.5c | debug ROM only: 271 B free in its ROM0. The trial code itself lives in ROMX, behind the debug hook block `$F0-$FF` |
| HOME bytes in the release | none planned | 302 B, floor 300. 10.1b frees 94 B, so that an incidental change does not break `b72` |
| HRAM | none | H1 is not needed |

W1 does **not** move into Lot 10, although Batch 9 took the reserved bytes (Interfaces point 3). Moving the PC
items to SRAM changes the save format, while Lot 10 keeps v5, and W5 + W3 cover what Lot 10 needs. W2 stays plan
B. 10.6 decides on it, with the WRAM0 bytes that the 16-bit spike (10.5d) counts.

| # | Step | Files | Tests | Review | Lane |
|---|---|---|---|---|---|
| 10.0 | **Done** ([as built](#100-as-built)). This plan re-measured after 9.0 and re-planned; `tools/gx/johto_budget.py` and `tools/gx/unreferenced_labels.py` join `make check` | `docs/`, `tools/gx/`, `Makefile` | `tooling/b100_johto_budget.py`, `tooling/b100_unreferenced_labels.py` | — | — |
| 10.1 (**done**) | **R1**: remove the `bank31` blob and keep the DMG error screen. Probe `nosection:bank31` in `johto_budget.json` then takes the 16 KiB. List every `ResetEvents`/`ResetEventRange` window for the allocator | `color/color.asm`, `color/data/bank31.bin`, `layout.link` | bank `$31` empty in the map; DMG-mode boot (PyBoy `cgb=False`) shows the message; full suite | Sonnet | A |
| 10.1b (**done**, [as built](#101b-as-built-w5-w3-p1-done)) | **Room for the trials** (new in 10.0). (1) **W5**: the transient `WRAM` section's unnamed bytes gathered into one named block, `wGXScriptState` (≥ 24 B, unused in the release until 12.3). (2) **W3**: `wCurRegion` names an unnamed saved byte of Main Data, one that git history never named. (3) **P1-lite**: the 10 dead HOME labels of the label report (94 B) removed | `ram/wram.asm`, `home/copy2.asm`, `home/map_objects.asm`, `home/overworld_text.asm`, `home/pokemon.asm`, `home/vcopy.asm`, `data/items/marts.asm` | new tooling test: the block is ≥ 24 B and in the `WRAM` section, `wCurRegion` is in Main Data, and the transient bytes moved are none of the saved ones; `wCurRegion` = 0 after loading each `save-compat/` fixture (v3, v4, v5); `johto_budget.py` shows ROM0 ≥ 390 B; the label report no longer lists them; full suite | Opus high | A |
| 10.2 (**done**) | **Route 22 hub**: `ROUTE_22_GATE` becomes a 10×9-block gate with 4 doors, laid out like Crystal's `VICTORY_ROAD_GATE`, drawn with the GX `GATE` tileset. South: Route 22. North: Route 23, badge check unchanged. East (Route 26) and west (Route 28) are guarded, closed until Lots 14 and 16. French text | `maps/Route22Gate.blk`, `constants/map_constants.asm` (dims), `data/maps/headers/` and `objects/Route22Gate.asm`, `scripts/Route22Gate.asm`, `text/Route22Gate.asm`, Route 22/23 warps | new overworld test: every door, guards block, the follower crosses, 60 fps on/off, night tint; contact sheet | Opus high | A |
| 10.3 (**done**, [as built](#103-as-built)) | **Jessie, James and Meowth** at Yellow's 4 places: Mt. Moon B2F, Rocket Hideout B4F, Pokémon Tower 7F, Silph Co. 11F, placed as in pokeyellow's scripts. Text from pokeyellow-fr. `Music_MeetJessieJames` is in the ROM but dead (no pointer entry): it gets a `MUSIC_*` id. 4 `ROCKET` parties at GX levels with natures. Jessie and James sprites from pokeyellow; a Meowth NPC sprite built from its GX follower view. Marks its `johto_budget.json` item built | the 4 maps' scripts, text and objects; `constants/toggle_constants.asm` (+8); `data/maps/toggleable_objects.asm`; `constants/event_constants.asm` (+8, as pokeyellow); `data/trainers/parties.asm`; `gfx/sprites/`; `constants/sprite_constants.asm`; `crysaudio/music_pointers*.asm`, `constants/music_constants.asm` | per encounter: triggers once, music, battle, hidden afterwards, save/reload, follower during the cutscene; contact sheet | Opus high | B |
| 10.4 (**done**, [as built](#104-as-built)) | **Giovanni leaves** after his rematch (B8.5): a closing line (a son who went west: a seed, no name), a fade, his toggle off, an event. The gym stays leaderless; the guide says he left for good | `scripts/ViridianGym.asm`, `text/ViridianGym.asm`, `constants/event_constants.asm` | `post-game-battles/b104_giovanni_leaves.py` (+ b512 adjusted) | Sonnet | A, after B's constants merge |
| 10.5a (**done**) | **Converter v0** with the T2 subset builder (T1 output too if D1 = T1): New Bark Town, Elm's Lab, the player's house, Route 29's edge strip | `tools/gx/crystal_import/`, `gfx/tilesets/johto/`, `maps/johto/` | tool tests (tile counts, collision conflicts, bytes); screenshot against a Crystal reference capture | Opus high | C |
| 10.5b (**done**) | **Region spike** ([regions.md](regions.md); after 10.1b): `wCurRegion` (the byte 10.1b names), region-1 tables for these maps, one gateway from the hub's east door (debug ROM only). Save, load and blackout inside region 1 | `home/overworld.asm`, `engine/overworld/region.asm` (new), `data/maps/johto/` | debug-ROM tests: in and out, save/load, blackout, follower, day/night | Opus xhigh | C |
| 10.5c (**done**, [as built](#105c-as-built)) | **Mini VM** (about 35 commands, §3.6), with its state in 10.1b's `wGXScriptState`. New Bark's scripts converted: Silver at the lab window, Elm's intro up to a starter-choice stub | `engine/gx/script_vm*.asm`, `macros/scripts/gx_script.asm` (new) | one harness test per command; New Bark scripted walk-through | Opus xhigh | C |
| 10.5d (**done as a spike, not merged**: branch `worktree-agent-a82ecb5b0c75a5a74`, commit `9c1c57c0`, `docs/species16-spike.md` there) | **16-bit spike** in a throwaway worktree, not merged: Chikorita as species `$0110` (272) with its real data, through party, PC, battle, Pokédex and save. The log records the sites converted, the hours, and the WRAM0 bytes the conversion needs (input for W2) | spike branch only | spike tests | Opus xhigh on the findings | C |
| 10.5e (**done as a spike, not merged**: branch `worktree-agent-a2d529ba5f0a186e4`, commit `f6370595`, `docs/t1-spike.md` there) | **T1 spike** (user decision 2026-12-02): New Bark Town in Crystal's 192-tile format on the debug ROM only, with the attribute-map buffer in WRAM bank 2 (hole `$D083-$D1FF`, still free after 9.0), map drawing, scrolling, text boxes and the 60 fps mode. Measured against 10.5a (T2): VBlank headroom at 30 and 60 fps, map load time, ROM and WRAM cost, regressions in follower, day/night tint, evolution/hatch screens, menus | spike branch only (not merged) | the overworld, follower, day/night and evolution suites on the spike ROM; side-by-side screenshots T1 / T2 / Crystal | Opus xhigh on the findings | C |
| 10.6 (**done**, 2026-12-03) | **Go/no-go record** against the criteria below, from the engine-strategy study and the spikes: GO for complete Johto on option E ([record](#106-gono-go-decided-2026-12-03)) | this file, `docs/save-v6-plan.md` | — | Opus xhigh (study) | — |
| 10.6b (**done**, 2026-12-03) | **Crystal-style nights on Kanto** (user decision 2026-12-03), shipped in release 10.0. Scope: [10.6b scope](#106b-scope-crystal-style-nights-on-kanto). Starts after 10.5c merges (both touch `color/time_of_day.asm`) | `color/time_of_day.asm`, `color/` palette data, the `b57_*` tests | the `b57_*` day/night tests with new expectations; a night contact sheet of every outdoor Kanto map, looked at before release | Sonnet, Opus review | A |
| 10.6c (**done**, [as built](#106c-as-built)) | **Modern types and base stats for every Pokémon** (user decision 2026-12-03), shipped in release 10.0 | `tools/gx/gen_modern_stats.py`, `data/pokemon/base_stats/`, `engine/pokemon/natures.asm`, `add_mon.asm`, `engine/link/`, `engine/menus/save.asm` | `type-chart/b106c_*`, real 9.0.1 save fixture | Sonnet | A |
| 10.7 | Docs, full suite, **release 10.0** (BPS, page, `~/pokemon-gx.gbc`, BGB/mGBA/RetroArch launch) | docs, `tools/gx/release/` | full suite; `save-compat/` unchanged | Opus xhigh | — |

#### 10.6b scope: Crystal-style nights on Kanto

Decided on 2026-12-03 (study §6.3). It is Kanto-only and independent of the engine choice, which is why it ships in
10.0 and not with Johto. One Sonnet step plus an Opus review; about 0.3 KiB of data and about 0.3 KiB of code in
`bank2C`, none in ROM0.

- **Mechanism.** GX's day colours for outdoor maps already equal Crystal's day row (10.5a: New Bark's 7 colour
  palettes are identical). The computed night filter is replaced by Crystal's own rows, selected by period: the morn,
  day and nite rows of `bg_tiles.pal` for the outdoor environment (plus the "overworld water" night row), the nite roof
  pair of `roofs.pal` for each map group (Crystal has entries for the Kanto towns), and the nite rows of
  `npc_sprites.pal` for NPCs. The 7-step fade stays, interpolating between two rows instead of two filters.
- **Lit windows come almost free.** GX's `color/tilesets/overworld.asm` descends from Crystal's
  `kanto_palette_map.asm`: 5 of its 12 rows are identical, among them the row that puts tiles `$0a-$0c` (house windows,
  and the door at `$0b`) on YELLOW. Crystal lights windows exactly that way, since its night YELLOW row has colour 0 =
  (30,30,11). Crystal's Kanto palette *maps* do not apply (they index Crystal's redrawn tiles); its *colours* do.
- **To look at on the night contact sheet:** the door `$0b`, which glows if it stays YELLOW; tile `$01` of FOREST
  (YELLOW); PLATEAU, which has no YELLOW tile, so the Indigo Plateau windows stay dark unless re-mapped.
- **Decided details.** Day is unchanged. Morning is Crystal's morn row (only colour 0 changes, to (28,31,16), a pale
  yellow-green). The RED and YELLOW palette styles keep the computed tint (Crystal has no rows for them). The follower
  and shiny palettes keep a computed night tint on OBJ 6 only. Interiors and caves are unchanged, as in Crystal.
  Johto interiors' colour 0 is not part of this step: it comes with 12.6.
- **Tests.** The `b57_*` expectations change on purpose. The contact sheet covers every outdoor Kanto map at night and is
  reviewed before the release (risk 8 of the study).

#### 10.6b as built (Kanto nights, done)

Docs: [day-night.md](day-night.md#colors-b57-crystals-own-nights-since-106b). Deviations from the scope above are listed last.

- **Lifted from pokecrystal:** `gfx/tilesets/bg_tiles.pal` (morn / nite rows, "overworld water") and `roofs.pal` (night pair of the 11 Kanto
  towns and New Bark), by `tools/gx/gen_period_palettes.py` into `color/data/period_palettes.asm`; the object night rows were already in
  `SpritePalettesNite`. The generator also checks the roof pairs written by hand in `roofpalettes.asm` and `johto_newbark_palmap.asm`.
  Credited in the README and `CREDITS_FR`. `tools/gx/crystal_shots.py` captures real Crystal for the contact sheet.
- **Mechanism.** GBC style: the map loader writes Crystal's rows as palette data (`ApplyPeriodRows`, `LoadTownPalette`'s night roof pair,
  `SpritePalettesNite`), selected by `W2_PeriodRows` (set by `SetPeriodState`); nothing runs per frame. RED / YELLOW and the follower's
  object palette 6 keep the computed filter, reached through `W2_TintPalMask` (one byte per palette, read by `SetColor`). The fade blends
  two palette snapshots per 5-bit channel (`BlendPalettes`) next to the unchanged filter fade. Caves and interiors never change.
- **Costs.** ROM0: **0 B** (400 free, as before: every hook already existed). `bank2C` +0.8 KiB (data 0.27, code 0.53); WRAM bank 2: 16 B
  of mask, 6 B of flags and scratch, 256 B of fade snapshots (`$db00-$dc7f`), none saved, clear of 10.5e's `$d960` and `$d083` areas.
  VBlank: no VBlank code changed (the diff is `SetColor`, pre-VBlank); a refresh with the tint on costs about 3 k cycles instead of
  about 10 k in the GBC style (the filter now reaches 4 follower colours, not 64); the fade's blend runs outside VBlank.
- **Day unchanged:** the palette data of 15 outdoor maps at noon equals the 9.0.1 build's (`b106b_crystal_data`). **Saves:** no saved
  byte; the saved-region labels sit at the 9.0.1 addresses; real saves made by the 9.0.1 release ROM (Celadon at night, Pallet in the
  morning) CONTINUE on the same cell with Crystal's rows (`b106b_old_save`).
- **Looked at:** `~/Images/pokemon-gx-tests/day-night/b106b_contact_sheet.png` and `b106b_contact_sheet_more.png` (twelve places, morning / day /
  night, GX beside real Crystal), `b106b_night_zoom.png` and `b106b_night_zoom_more.png` (night only, 3x) and `b106b_styles_night.png`. Review fix:
  Crystal lights a door's glass pane only, so GX's door art lost the bright highlight strips beside the door (8 pixels of `$0b-$0c`, colour 0 to 1 in
  `gfx/tilesets/overworld.png`; see [day-night.md](day-night.md#gbc-style-crystals-rows)); day and morning differ by those 8 pixels per door and nothing else
  (all 12 places diffed). `b106b_night_zoom*.png` also have `b106b_day_zoom.png`. Tile by tile against Crystal (roofs, fences, flowers, water, trees, signs, ledges, Poke Center and Mart roofs): the
  palette data are Crystal's rows, every remaining difference is tile art or GX's day hue (Vermilion's red roof turns olive at night: Crystal's pair
  for that town).
- **VBlank headroom** (measured as 10.5e did, 2,280 M-cycles of VBlank): Pallet Town walking, worst frame ends at 1,827 (30 fps) / 1,632 (60 fps),
  453 / 648 free, identical to the base commit; across the day-to-night boundary 1,632 (648 free) at 60 fps against 2,053 (227 free) before.
- **Deviations / findings.** (1) The base commit did not link its debug ROM: `NewBarkTownSignText` was defined by both 10.5b's New Bark
  and 10.5c's VM test; the VM test's copy is renamed `VmTestSignText`. (2) The fade rebuilds the tables 9 times, not 8 (one more at the
  start, from `SetPeriodState`); `b57_fps60` says 9. (3) Day to morning shows red rising by one at the last step (floor average);
  the fade test tolerates it. (4) `b57_filter` runs in the RED style (its formula is the RED / YELLOW and follower mechanism now);
  the other `b57_*` tests keep their checks through `Pal.expect_bg`, which knows both styles. (5) Johto interiors' colour 0 stays 12.6's.

#### 10.6c as built

Decision and design in [types.md](types.md). What was built:

- **Data.** `gen_modern_stats.py` (PokeAPI at the `gen_ev_yields.py` pin) rewrote 61 of 193 base files: 7 species change types, 57 change a stat (never HP);
  the Special slot is the modern Sp. Atk. Mega forms and the 42 GX species already matched PokeAPI (asserted). No catch rate, base exp or growth rate
  changed (asserted against the 9.0.1 build). GEN 1 rules keep modern types and the modern Sp. Atk as the one Special.
- **Saves, no version bump.** Types and the four stats are derived data. `RecalcPartyStats` (now `RefreshPartyMon` per struct, also writing the types) runs
  at every CONTINUE; `_MoveMon` copies the header's types on every box or Day Care withdrawal (it already recomputed the stats); a Pokémon received by trade is
  refreshed in `_AddEnemyMonToPlayerParty`. SRAM boxes are left alone. HP is never written: no base HP changed. Proved with a save made by the real 9.0.1 ROM.
- **Cable.** The seven species go on the wire with Gen 1 types (`LinkGen1Types`); our own party gets the modern types back after the exchange, wears the Gen 1
  ones during a Colosseum battle (`LinkBattleGen1Types`, `RefreshPartyTypes`); in a link battle the critical hit rate uses the pre-10.0 base Speed of Pidgeot,
  Raichu, Dodrio and Electrode (`LinkGen1BaseSpeed`). Checked against Red-style structs and the real 9.0.1 `EncodeLinkParty`.
- **Deviations from the brief.** No separate Day Care slot 2 fixture: both slots end in `_MoveMon` (tested through slot 1). The Gen 1 mapping covers the 7 species,
  not every STEEL / FAIRY byte, because GX-only species cannot exist in a Gen 1 game. Steel poison immunity and Electric paralysis immunity landed afterwards (M1 of the 10.0 review, [battle-rules.md](battle-rules.md#modern-type-immunities-of-status-and-fixed-damage-moves-m1)).
- **Room.** Battle Core 587 to 553 bytes free, ROM0 untouched, `make check` clean. Risky spots for the reviewer: `RefreshPartyTypes` runs after `InitOpponent` (a link that
  dies mid-battle returns through the same line); `callfar` replaces hl, hence `RefreshPartyMonDE`.

#### 10.1 as built (R1, done)

Nothing in the blob was in use, so nothing of it is kept. The DMG error screen never read bank `$31`:

- `RunDmgError` (`color/dmg.asm`, included at the end of the pinned section `bank2C`) copies a 5-byte wait loop to `$d000`, loads `FontCopy`
  (`gfx/font/font.1bpp`, in the same section) and prints `DmgText` (4 lines, French "Ce jeu ne marche que sur la
  Game Boy Color ou la GBA"), then idles in the loop. The jingle that used the blob was commented out in pokered-gbc
  and nothing else referenced it: the map had `bank31` as one 16,384-byte section, `INCBIN`ed and unreferenced.
- Removed: `SECTION "bank31"` and its `INCBIN` (`color/color.asm`), `color/data/bank31.bin`, the pinned `ROMX $31` line
  of `layout.link`, and the commented-out jingle code in `color/dmg.asm` (the header comment says what it was).
  The screen code, font and text stay where they were (about 1.1 KiB at `$2c:6c3d-$70db`, in the pinned section `bank2C`, bank `$2c`): no move was needed and no section was added.
- Measured with `tools/gx/bank_space.py`: floating ROMX free 955,786 B before, 972,170 B after (**+16,384 B**, exactly
  the blob); empty banks `$46-$7e` become `$45-$7e`. Bank `$31` is no longer pinned, so the linker fills it with
  floating sections (now `Mon Icons 3` and `Mon Icons 2`): the gain shows as the free space and as one more empty
  bank at the top, not as an empty `$31`. The "bank `$31` is full" warning is gone from the report.
- Tests: `tools/gx/tests/tooling/b101_dmg_error.py` boots a copy of the release ROM in PyBoy with `cgb=False`: the
  background map holds `DmgText` at rows 7-10 and nothing elsewhere, the screen has ink in those 32 pixel rows only,
  the CPU idles at `$d000`, still so 5 s later; the screenshot is looked at (`~/Images/pokemon-gx-tests/tooling/`).
  A CGB boot does not enter the loop and a ROM bank is loaded; a one-off run showed 4 screenshots (300-2400 frames)
  pixel-identical to the 9.0 build. `b60c_rom_size.py` (used banks `$40-$7e` contiguous) passes unchanged.

#### 10.2 as built (Route 22 hub, done)

Detail and the hook for Lots 14 and 16: [route22-hub.md](route22-hub.md). Summary:

- `ROUTE_22_GATE` is 10 × 9 blocks (`maps/Route22Gate.blk`, `constants/map_constants.asm`): a floor-filled hall (stripe
  wall, statues, lockers, plants) with a carpet corridor and two walled two-cell aisles, four new blocks `$75-$78` in
  `gfx/blocksets/gate.bst` (free slots). 12 warps: 4 south, 4 north, 2 + 2 mats for the side doors (placeholders,
  `LAST_MAP`, to be replaced by gateway warps). Warp ids 1-4 keep their 9.0 meaning (south, south, north, north), so
  Routes 22 and 23 keep their vanilla warps.
- **Saves of older builds** (review C1): the gate's growth moved Bill's house in bank 7, and a save holds the map header
  and its ROM pointers. A load from a save now reloads the map from the ROM and keeps the player's cell (always when the saved header is the ROM's, so
  script-opened cells stay), or sends him to warp 1 when the map moved and the size changed or the cell is a wall
  ([save-v5.md](save-v5.md#rom-derived-fields-refreshed-on-load)). An unknown map id, or a map without warps that was resized,
  goes to the last heal point: **lot 12 (regions) must route that guard and the header lookup through the region tables**
  (old saves: region 0). The same problem already existed for 8.0 -> 9.0 saves in the 70 maps 9.0 moved.
- **Deviation from Crystal**: the black void around the cross is a floor-filled hall (the `GATE` look); each side
  aisle is closed by its guard plus a pillar block, so no push-back script is needed; Route 22 is south (Crystal: east).
- The north guard keeps its script and texts; the existing check is the BOULDERBADGE only (the 8-badge check is
  Route 23's guards'). `wLastMap` is set from `y < 9`.
- Nothing in the tables of town map, fly list, hidden events or signs referenced the gate beyond the map constants;
  the follower code has no fixed coordinates. ROM0 free space unchanged (302 B, `make check`); the map grew by 70 B and the texts by two short entries.
- Tests: `tools/gx/tests/route22-hub/b102_route22_hub.py` (every south and north door, 30 and 60 fps, day/night, save/reload, the
  follower at every crossing, BFS proof that no side door cell is reachable). Existing Route 22 / 23 / Victory Road tests
  needed no change.

**Event windows for the allocator (§3.7).** Only `ResetEventRange` clears a bit window; `ResetEvents a, b, ...` clears
the listed events one by one, not the span between them. No other code touches `wEventFlags` outside the macros of
`macros/scripts/events.asm` (checked by a search of `wEventFlags` over the tree). Numbers are event indices
(`NUM_EVENTS` = 2,560; byte = index / 8, bit = index % 8).

| Macro | Where | Bits cleared |
|---|---|---|
| `ResetEventRange` | `scripts/HallOfFame.asm:45` | `INDIGO_PLATEAU_EVENTS_START..END` = 2272..2310 (bytes 284-288) |
| `ResetEventRange` | `scripts/IndigoPlateauLobby.asm:22` | `INDIGO_PLATEAU_EVENTS_START..EVENT_LANCES_ROOM_LOCK_DOOR` = 2272..2303 (inside the window above) |
| `ResetEvents` (listed) | `scripts/CeladonCity.asm:3` | `EVENT_1B8` 440 and `EVENT_1BF` 447 only (**not** the span 440..447: the 6 bits between are not cleared; the allocator may keep them out anyway to be safe) |
| `ResetEvents` | `scripts/Route22.asm:231`, `:375`, `scripts/PewterGym.asm:76` | `EVENT_1ST_ROUTE22_RIVAL_BATTLE` 1312, `EVENT_2ND_ROUTE22_RIVAL_BATTLE` 1313 (Route22:375 only), `EVENT_ROUTE22_RIVAL_WANTS_BATTLE` 1319 |
| `ResetEvents` | `scripts/Route23.asm:13-14` | Victory Road 2 switches 1336, 1343; Victory Road 3 switches 1632, 1638 |
| `ResetEvents` | `scripts/SafariZoneGate.asm:241` | `EVENT_SAFARI_GAME_OVER` 590, `EVENT_IN_SAFARI_ZONE` 591 |
| `ResetEvents` | `scripts/CinnabarLabFossilRoom.asm:106` | 736, 737, 738 (`GAVE_FOSSIL_TO_LAB`, `LAB_STILL_REVIVING_FOSSIL`, `LAB_HANDING_OVER_FOSSIL_MON`) |

Single `ResetEvent` / `ResetEventReuseHL` / `CheckAndResetEvent` sites clear one bit each; those events are already
named constants and any new event gets a fresh index, so they matter only to avoid reusing them: `EVENT_2A7` 679,
`EVENT_67F` 1663, `EVENT_IN_PURIFIED_ZONE` 263, `EVENT_POKEMON_TOWER_RIVAL_ON_LEFT` 238, `EVENT_MANSION_SWITCH_ON` 632,
`EVENT_FIGHT_ROUTE12_SNORLAX` 1166, `EVENT_FIGHT_ROUTE16_SNORLAX` 1224, `EVENT_BILL_SAID_USE_CELL_SEPARATOR` 1374,
`EVENT_PIKACHU_FAN_BOAST` 343, `EVENT_SEEL_FAN_BOAST` 342, `EVENT_VICTORY_ROAD_1_BOULDER_ON_SWITCH` 2327,
`EVENT_IN_SEAFOAM_ISLANDS` 1280, `EVENT_NUGGET_REWARD_AVAILABLE` 1353, `EVENT_BOUGHT_MUSEUM_TICKET` 104,
`EVENT_1ST_LOCK_OPENED` 353, `EVENT_IN_SAFARI_ZONE` 591. `SetEventRange` (gym trainers, Fighting Dojo) sets bits and
never clears. The plan's wording "`EVENT_1B8..EVENT_1BF`" in §3.7 is a list of 2 events, not a range.

**Go/no-go criteria (10.6):**

| Area | GO if | Otherwise |
|---|---|---|
| Space | `johto_budget.py`, re-based on the trial's real bytes per map and per species, projects Johto ≤ free room after 9.0 minus a 96 KiB reserve (on 10.0's rates: met, 227 KiB central margin) | apply R2, R4, R5-R7, R9, then the trims of §4 |
| Ids (D6) | the moves and items that Johto's trainers, learnsets and map items use (the converter lists them) fit the id room D6 chose | D6's other option, or Johto trims |
| Map conversion (T2) | New Bark and Elm's Lab match a Crystal reference capture tile for tile (palette mapping aside); collisions identical on a scripted walk; ≤ 96 tiles including strips | hand fixes per map, or T1 |
| Script VM | the converted scripts behave as in Crystal for the commands covered; VM core ≤ 2 KiB; ≤ 24 B of WRAM0; script bytes ≤ 1.3 × Crystal's | asm scripts for Johto (+40-70 KiB, much more porting work) |
| Region | gateway in and out, save/load in region 1, blackout, follower and day/night all correct | none: regions are required |
| 16-bit | the spike passes party, PC, battle and save with ID 272; the measured rate puts the full conversion within Lot 11's size; no unexplained regression | **reduced Johto**: 8-bit IDs after the trainer decoupling, at most 56 new species |

**File conflicts:**
- B owns `constants/event_constants.asm`, the toggle files, `data/trainers/parties.asm` and the music ids. A's
  Giovanni event is added after B merges.
- A owns `layout.link` (R1), `ram/wram.asm` and the dead HOME files (10.1b), and the hub's map constant. C adds its
  debug sections after A merges, and keeps its region-1 constants in a new `constants/johto_map_constants.asm`.
- Only C touches `home/overworld.asm`.
- Every step that lands content updates `tools/gx/johto_budget.json` (one line each; a conflict there is trivial).
- Merge order: A (10.1, 10.1b), then B, then C. C's 10.5d and 10.5e are never merged.

**Can start now, from `bae161fa`** (at most 3 agents): **10.1** (A, then 10.1b in the same lane), **10.3** (B),
**10.5a** (C: tools, tilesets and maps under `johto/` only). 10.5b and 10.5c wait for 10.1b's merge. The spikes
10.5d and 10.5e need nothing from Lot 10 and take a slot when one frees up. 10.2 follows 10.1b, and 10.4 follows
B's merge.

#### 10.0 as built

- `tools/gx/johto_budget.py` with `tools/gx/johto_budget.json` (§4 rates, plus the stored Crystal measurement),
  and `tools/gx/unreferenced_labels.py` with `tools/gx/unreferenced_allowlist.txt`. Both run in `make check` and
  print 3 lines and 2 lines ([tooling.md](tooling.md)).
- One rule fails the build: the central projection plus the 96 KiB reserve no longer fits in the free floating
  ROMX. A worst case that does not fit only warns. The label report never fails; it warns on a stale allowlist
  line.
- A cost is projected until its step marks it `built` in the JSON. A gain counts only through a probe
  (`built_if`), so R1's 16 KiB count once, until `bank31` is gone.
- Found by the audit: 9.0 left ROM0 2 bytes above a test's floor; the id spaces (D6); dead data R9 (`CryData`);
  4 extra event flags for 10.3; and a §4 total that left out R1's gain.

#### 10.3 as built

Details, trigger cells and choices: [jessie-james.md](jessie-james.md). Differences from the row above:

- A new trainer class `JESSIE_JAMES` (`$30`) instead of `ROCKET`: its own picture (Yellow's, in "Trainer Pics") and name, no
  ROM0 hook. It reuses `PAL_ROCKET`: the palette table is full. Parties at Lv 16 / 25 / 27 / 33;
  4 records in `boss_natures.asm` and `boss_items.asm` (`gen_boss_items.py` knows the class and a hand table).
- **12 toggles, not 8**: Meowth is a map object on each map. Free toggles 28 → 16. They are appended (`$E4-$EF`) at the end of
  `ToggleableObjectStates`, which names their map, and a 9.0 save gets them hidden by one `EVENT_APPENDED_TOGGLES_INIT` at its
  first map load. Event flags 9 (8 as planned, plus that marker): 2,044 → 2,035.
- `MUSIC_MEET_JESSIE_JAMES` is the last music id, with a pointer in both branches of `music_pointers_red.asm`.
- Three walking sprites (`SPRITE_JESSIE`, `SPRITE_JAMES`, `SPRITE_MEOWTH`) are appended after the last 9.0 sprite (the 4-tile test of
  `map_sprites.asm` is by range now); Meowth's sheet is an upright (two-legged) drawing built by `tools/gx/gen_meowth_npc.py`.
  `constants/sprite_constants.asm` hex comments were off by one and are recomputed.
- Rocket Hideout B4F: the two grunts at Giovanni's door are replaced (by Jessie and James, in the same object slots, so the third
  grunt keeps his object and his event flag) and the door opens with the scene (a Red/Yellow merge decision, see the doc); the other
  three maps keep their grunts. Silph's scene does not play once Giovanni is beaten, nor the Tower's once Mr. Fuji is rescued.
- Every scene snaps the follower onto the player, so no actor is drawn on it (`FollowerSnapToPlayer` is global).
- Tests: `b103` (all approach cells), `b103b_stable_ids` (every 9.0 id against the tag), `b103c_old_saves` (real 9.0 saves in the four
  places). A scene started at the first frame of a CONTINUE needs the CONTINUE fix of the 10.2 lane (it refreshes the saved sprite
  table and map header): merge it first or together with this step.
- The shared steps are macros (`macros/scripts/jessie_james.asm`), about a third of the asm pokeyellow needs.
- Budget item marked `built` in `johto_budget.json`: it leaves the projection (`make check`: 944.9 KiB free, margin 235.0 KiB
  central, 115.9 KiB worst case, free toggles 16, events 2,035).

#### 10.4 as built

Giovanni's rematch ([B8.5](batch8-plan.md#b85-as-built)) used to leave him standing in his gym, rematchable for ever. Now the first rematch won
in this build ends his story in Kanto:

```mermaid
flowchart LR
    T[talk to Giovanni after the League] --> R[GiovanniRematch: challenge text, battle]
    R -->|"script step = LEAVES"| W{won?}
    W -->|lost| L[script reset, blackout: nothing changed]
    W -->|won| E[end text 'Superbe!...'] --> F[farewell: son who went west]
    F --> B[GBFadeOutToBlack, HideObject, SetEvent EVENT_GIOVANNI_LEFT_GYM, GBFadeInFromBlack]
    B --> G[gym leaderless; guide: 'il a quitté JADIELLE pour de bon']
```

- **Script.** The rematch branch of `ViridianGymGiovanniText` sets `wViridianGymCurScript` to the new step `SCRIPT_VIRIDIANGYM_GIOVANNI_LEAVES`
  (appended after the last 9.0 step, so every saved step keeps its meaning). It runs after the battle's end text, as the first-win step does:
  `LOST_BATTLE` resets the script (the blackout leaves everything as it was), otherwise the closing line
  (`TEXT_VIRIDIANGYM_GIOVANNI_FAREWELL`, appended to the text table), the fade, `HideObject` on his existing toggle, the event, the fade-in,
  `ViridianGymResetScripts`. `ViridianGymShowGiovanni` returns first when the event is set, else the League test would show him again.
- **Event.** `EVENT_GIOVANNI_LEFT_GYM` is appended after `EVENT_APPENDED_TOGGLES_INIT`, the last entry of 9.0 and 10.3 (bit 2,524 of 2,560): a free
  bit in every old save. No toggle, no object, no sprite, no hook is added: the gym keeps its 11 objects, and with Giovanni's spot empty the room
  stays free for a later scene (Jessie and James). Free events 2,035 → 2,034. `johto_budget.json`: item marked `built`.
- **The text** (French, 18 columns, the tone of the games; no region or rival name): "Tu m'as vaincu encore une fois. Je n'ai plus rien à
  prouver ici. / Mon fils... Il est parti vers l'ouest. Il me ressemble trop. / Je ne reviendrai pas. Sois digne de ton titre, <PLAYER>."
  The son is a seed for Lot 14 and later. The gym guide has a new line once the event is set (his old after-battle line is kept for the
  player who has not rematched). The trainers of the gym stay as they were: their texts are fixed by their headers, and the guide is enough.
- **9.0 saves.** A 9.0 save holds no record of a rematch won (9.0 sets no flag), so "made after the rematch" and "made before" are the same
  file: Giovanni stands in the gym (the League is beaten, `ShowGiovanni` runs on CONTINUE) and the event is clear. The clean choice is no
  retroactive departure: on CONTINUE he is there, his next rematch is won again and he leaves then. The alternative (guess from the League event
  and hide him at once) would take away a fight that 9.0 players may never have had, and cannot tell the two cases apart.
- **No softlock.** The script frees `wJoyIgnore` through `ViridianGymResetScripts` on every exit; `PAD_CTRL_PAD` only while the text runs.
  The tile he stood on and the one he was talked from are plain floor (test), and a hidden object never blocks.
- **Tests.** `post-game-battles/b104_giovanni_leaves.py`: on the debug ROM, with the player placed next to him through a hook on
  `LoadDestinationWarpPosition` (the arrow tiles stop the harness walking there), the texts in order, the fade after the last line and not
  before, toggle and event, script 0, the player free, no added object, free tiles, the guide, a menu save reloaded by the release ROM (he
  stays away), a lost rematch (nothing changes); and two real 9.0 saves (before the rematch; after a rematch really won in 9.0) loaded here:
  he stands there, the rematch is replayed, he leaves, the guide's line. `b512_gym_rematch.py` expects the new ending. The text check
  rejects any Johto / Silver name. Contact sheet: `~/Images/pokemon-gx-tests/post-game-battles/sheet_giovanni_leaves.png`.

#### 10.5a as built

Converter in `tools/gx/crystal_import/`, outputs in `gfx/tilesets/johto/` and `maps/johto/`, documented in
[crystal-import.md](crystal-import.md). Nothing is built into any ROM and `pokered.gbc` is unchanged (same SHA-1 as
the base): the game test loads the data through the harness and runs the engine's own `LoadCurrentMapView` and
`SetPal_Overworld`. A follow-up commit corrected the first version after an Opus review (palettes, coverage,
collision, all-maps run); the numbers below are the corrected ones.

**Measured, for 10.6** (T2, 96-tile limit, roof and strip tiles included):

| Subset (Crystal tileset) | Blocks | Graphics | Tiles | Hard collision conflicts | Bytes (gfx, blockset, coll list + class table, palmap, maps) | Total |
|---|---:|---:|---:|---:|---|---:|
| New Bark Town + strips of Route 29 (west) and Route 27 (east) (`johto`) | 22 | 44 | **45** | 1 (tree trunk: headbutt tree vs wall, +1 tile) | 720, 352, 4 + 45, 96, 90 + 2 x 27 strips, roof pair 4 | 1,365 |
| Elm's Lab (`lab`) | 14 | 67 | **67** | 0 | 1,072, 224, 5 + 67, 96, 30 | 1,494 |
| Player's house 1F (`players_house`) | 13 | 49 | **49** | 0 | 784, 208, 5 + 49, 96, 20 | 1,162 |
| Player's room 2F (`players_room`), with the new-game decorations | 10 | 52 | **52** (40 raw + 12) | 0 | 832, 160, 3 + 52, 96, 12 | 1,155 |

- **Match with Crystal:** the converter's reference renderer was validated against **real pokecrystal** (built in a copy
  under `/var/tmp`, SHA-1 equals `roms.sha1`, run in PyBoy, `tests/johto/b105a_crystal_capture.py`): 9 spots in the
  four maps, BG tiles, palette numbers and palette RAM equal, no flip or priority bit. The game then equals the
  reference on all pixels and palette numbers of 10 screens (6 of the town incl. both strips and the border, 2 of the lab,
  1 + 1 of the house; the 2F with its decorations); the first version compared against a reference that used the outdoor
  palette rows for interiors (found by the review, fixed).
- **Palette colours, for 10.6 (decision):** Crystal picks palette rows by map *environment* and time of day. Outdoor
  New Bark matches GX's `OVERWORLD` set exactly. Indoors, GX's `INDOOR_BROWN` and `INDOOR_GREEN` have colour 0
  `(30,28,26)`, Crystal's `(26,24,17)` and `(18,24,9)`: Johto interiors drawn with GX's sets look lighter than in
  Crystal. Options: keep GX's indoor sets (no work, Kanto look) or a per-region palette set copied from Crystal's indoor
  rows. Not decided here; pinned in the test so a choice shows up as a changed expectation.
- **Coverage:** New Bark carries both 3-block strips (Route 27's east edge costs 7 tiles: 38 alone, 45 with it); with all
  of Route 29 as well it is 50 graphics, 57 tiles, 2 conflicts. The 2F room needs Crystal's decoration blocks: the
  new game's bed (block `$1b`) and town-map poster (`$1f`) cost +12 tiles (a scripted layer, listed in the manifest
  per map); the whole catalogue (4 beds, carpets, posters, plants) would be 94 tiles.
- **Collision:** all quadrants of the four maps checked, no class differs. Conflicts cost 1 tile per extra hard class;
  soft ones (door, stair) cost nothing. Ledges (`HOP_*`) and one-way walls (`*_WALL`) are LAND in Crystal but are
  **not** in any passable list (pokered's ledge jump needs a non-passable tile): each direction has its own slot and
  class byte, and `_coll.asm` lists them for the ledge table. Warp carpets keep one slot per direction. Route 29, the
  real test: its ledge graphic costs 6 duplicates. The *scripted walk* go/no-go (walk every tile of the converted
  map) was done in 10.5b, which owns the region loader it needs: 0 of 608 cells differ (see "10.5b as built"). No coordinate override table was needed.
- **All maps, report only** (`maps/johto/all_maps_report.json`, 388 maps built, 0 failed; each map alone, every strip,
  group roof, `changeblock` blocks): **over 96 tiles, for 10.6 and 12.4:** Pokecom Center Admin Office Mobile 181
  (Mobile-only), **Ecruteak City 125** (29 over; 124 without the roof; the plan assumed a 19-tile trim, so the number
  to cut is 29), **Battle Tower Outside 123** (27 over), **Lance's Room 106** (98 + 8 for its `changeblock`s), Ice Path
  1F 99, National Park 99 (also the Bug Contest copy). Within 8 of the limit: Ice Path B1F 95, Ho-Oh word room 95, Radio
  Tower 2F 94, Fuchsia 93, Goldenrod Game Corner 93, Omanyte word room 93, Aerodactyl and Kabuto word rooms 92, Goldenrod
  City 90, Ice Path B2F Blackthorn side 90, Olivine City 89, Cerulean 88, Vermilion 88. 283 maps have at least one
  hard conflict (810 duplicate slots in all). This replaces "10.6 should use 28": **use this list**, not Ecruteak alone.
- **12.4 input collected:** map-to-`.blk` mapping from `data/maps/blocks.asm` (436 labels, 302 files: 153 of 388 maps
  failed with the first version), `changeblock` blocks in 22 maps (79 blocks, in the report; `GoldenrodUndergroundSwitchRoomEntrances`
  has one macro line the converter flags instead of guessing), maps with roofs by `MapGroupRoofs`.
- **Pinned tiles:** Crystal animates `$14` (water) and `$03` (flower) like pokered, so those ids are kept and
  `TILEANIM_WATER_FLOWER` needs no change; the frames are Kanto's, so Johto water and flowers animate differently. A
  pinned graphic duplicated for collision does not animate in its second slot (counted in the manifest).
- **Palette numbers:** Crystal's 8 tile palette names are GX's `PAL_BG_*`, so the mapping is the identity by name; only the
  town roof pair is Crystal's. Palette set per subset: `OVERWORLD`, `LAB`, `HOUSE`, `REDS_HOUSE_2`.
- **Risks left for 10.5b / 12.2:** a neighbour's strip is renumbered for one subset, so neighbouring maps must share a
  cluster (edge renumbering and the tileset swap on crossing are the engine's job); `LoadTilesetPalette` reads 96 palette
  bytes per tileset (the palmap is always 96 B); `tools/gfx --trim-whitespace` trims trailing blank tiles (the `.2bpp`
  is the tile count; a warning fires when the last slot is blank); the debug test hides the time of day by setting the
  clock to noon.
- **Tests:** `tests/johto/b105a_converter.py` (tool, 85+ checks), `b105a_johto_render.py` (game) and the optional
  `b105a_crystal_capture.py` (real Crystal, needs a built ROM).

#### 10.5b as built (region spike, debug ROM only; done)

Design, hooks and the table of Lot 12 consequences: [regions.md](regions.md). The release ROM is byte-identical to the
base (SHA-1 `ee6f57a4...`); everything is under `IF DEF(_DEBUG)` or in sections the release does not link.

- **Built:** `wCurRegion` selects region-1 tables (banks, headers, songs, tilesets, door tiles, sprite sets, palette
  maps, roof) read through five `rst $30` hooks; New Bark Town, Elm's Lab and the player's house 1F/2F from 10.5a's
  outputs; one gateway pair (Route 22 hub east door <-> New Bark's west edge); warps inside region 1 and back; save,
  CONTINUE and blackout; the follower; a villager, two signs and an aide with the official French text; Crystal's New
  Bark and Elm's Lab songs.
- **Blackout (decision for the user, recorded):** a blackout, Fly, Escape Rope, Teleport or new game resets the region
  to Kanto and uses Kanto's last heal point. `wLastBlackoutMap` has no region byte, so a Johto center cannot be a heal
  point before v6 adds one (Lot 12).
- **CONTINUE guard:** the saved id is looked up in the saved region's tables. An id region 1 does not have, or a
  Kanto-only id read in region 1, goes to Kanto's last heal point (then `REDS_HOUSE_2F`), region reset to 0.
- **Measured:** ROM0 14 B of code (4 `gxhook` sites, 8 B, plus 6 B in `ExtraWarpCheck`) and 17 B of passable lists:
  369 B free before, 338 after in the debug ROM, 400 in the release (floor 300). WRAM 0 new bytes. ROMX: region code and
  tables 231 B, maps 565 B (one bank), tilesets 4,352 B, palette maps 4 x 96 B. Per map 38 to 298 B (header, objects,
  texts, blocks). The gateway warp is 34 frames away from the overworld loop (33 back), an ordinary Kanto door 33: the
  region switch costs 0 to 1 frame.
- **Scripted walk (10.5a's deferred go/no-go): GO.** The game's own collision test (tileset passable list on the tile it
  probes) against Crystal's class of the same quadrant, on all 608 cells of the four maps: 0 differ (8 cells of the
  room's bed and poster belong to the scripted layer and are left out). All 326 reachable walkable cells were walked.
- **Broke, for Lot 12.1 (details in regions.md):**
  - a hook that returns a pointer must return one into the *caller's* bank (the tileset row was copied from the wrong bank
    and gave garbage);
  - a `farcall` clobbers `a`, `b`, `c` and `hl` on the way in: arguments go in `d` or `e`;
  - the region byte must change inside a warp, never before: flipping it on a map makes that map's script run from the
    other region's bank;
  - the colour code cannot read `wCurRegion` (WRAM bank 2 window; `hColorHackTmp` is clobbered by the VBlank): the region
    rides in bit 7 of the tileset id *in a register* of `LoadTilesetPalette` (never stored) and in the roof index
    (`+ FIRST_INDOOR_MAP`);
  - a Crystal staircase is a *warp tile*, not a door tile: a door makes the player step down after the warp (review fix);
  - `LoadTilesetHeader` does not place the player when the tileset is unchanged: region 1 always places it;
  - not touched and still Kanto-indexed: the town map and the fly list (`NUM_CITY_MAPS`), `GetClassicOverworldPalette`,
    `wLastMap`, trades, marts and Pokédex areas; Kanto `MapHeaderBanks/Pointers` are 678 B of ROM0, so region tables go to ROMX.
- **Test:** `tools/gx/tests/johto/b105b_region.py` (debug ROM, 60 checks). The harness gained `GX.boot_main_menu()` (the
  debug ROM boots into the debug new game: CONTINUE was out of reach) and `const()` assembles with `-D _DEBUG` for a debug ROM.

#### 10.5c as built

Debug ROM only; `pokered.gbc` is byte-identical to the base (SHA-1 unchanged). Full description, diagrams and the
per-command table: [script-vm.md](script-vm.md). Hook block `$F8-$F9` (`HOOK_GX_SCRIPT_TICK` in `RunMapScript`,
`HOOK_GX_SCRIPT_TALK` in `DisplayTextID`); the bridge to a map is a debug table (talk and coord event), no map file.

**Measured, for 10.6** (criteria in italics):

| Item | Measured | Criterion |
|---|---|---|
| VM core, 48 commands, bank `$14` | **1,492 B** (+224 B debug bridge and tables) | *at most 2 KiB: met* |
| VM state | **22 B** in `wGXScriptState` (bank, pos, var, flags, wait, talked, depth, 12 B stack, trainer, map) | *at most 24 B: met* |
| HOME / ROM0 | release **0 B**; debug 4 B (two `gxhook` sites) | debug ROM0 has 365 B free |
| Script bytes vs Crystal's | **0.98 x** over the corpus' shared commands (28,995 vs 29,696 B) | *at most 1.3 x: met* |
| Script bytes vs pokered asm | 44 vs 40 B (event chain), 3 vs 5 B (text), 57 vs 99 B (movement, emote, yes/no) | no criterion |
| Cost per command | 218-410 M-cycles (50-80 per frame); `gxhook` dispatch 182; idle tick 70 | no criterion |
| Pokecrystal corpus (388 maps, 2,003 scripts) | **58.2 %** fully convertible as is; 69 % with `jumpstd`; 80 % with 8 more; about 25 commands reach 88 % | no criterion |
| Movement data | 88.7 % of 391 blocks use the VM's five macros | no criterion |

The Script VM criterion is **met on every number**; what is open is coverage (the ladder in script-vm.md: `jumpstd`,
`sdefer`, `cry`, `pokemart`, `fruittree`, `endcallback`, `checkflag`/`setflag`, `changeblock`, `moveobject`,
`winlosstext`, `setmapscene`), and the converter's real work (event and scene numbering, `trainer` headers, per-map scenes
in the Johto save block, `warp` by id). The 2 KiB budget covers about 70 commands at the measured 29 B each.

**Fixes after the Opus review** (commit after the merge of 10.4, 10.5b and 10.6): the bridge hooks do nothing in region 1
(`wCurRegion != 0`: region 1's `NEW_BARK_TOWN` is `$00` like `PALLET_TOWN`); `scall` / `farscall` nested 5 deep stop the
script instead of returning to a bad address; `pause n` lasts `2n` frames like Crystal's; `jumptext` ends with `end`
(returns to the caller of an `scall`); coord events fire once per cell; the talk path closes the box once; `Begin` clears
the talked-to sprite; a waiting script ends when the map changes under it; `startbattle` (not `loadtrainer`) sets
`wCurOpponent`, and the var holds the battle result. Details in script-vm.md.

**Deviations from the plan's text.** 48 commands, not 35 (Crystal's names and arguments kept). `warp` takes a pokered
warp id. `showemote` ignores its frame count. Route 29's `follow`, `stopfollow`, `loadwildmon` and `catchtutorial` were
dropped from the port (no VM equivalent). New Bark's lab-window Silver and Elm's starter choice were not ported: the
ported set is the New Bark teacher, fisher and signs, Route 29's tutorial and Elm's intro whole, on Pallet Town's sprites
with adapted walks (no map file is touched while 10.5b works on the maps). `writetext` takes a near pointer in the
script's bank.

**What the tests found** (both fixed): `ifequal` stopped the script when the variable was below the value (`cp` left
carry set, and carry set means "stop"); a battle wait kept `wJoyIgnore` set, so the player could not press A in the battle
menu. Also learned: a script placed in `wOverworldMap` is wiped by the map reload after a battle; a sprite held in the
"waiting" state never refreshes its screen position (a test trap, not a game one); the `step` movement macro collides
with a `FOR step` loop variable (renamed in `color/time_of_day.asm`).

**Tooling.** `tools/gx/gxvm_measure.py` (cycles by `DIV`), `tools/gx/gxvm_tools.py` (micro-script assembler for tests),
`tools/gx/crystal_import/scripts.py` (corpus survey, report only). Test: `tools/gx/tests/johto/b105c_script_vm.py`.

#### 10.1b as built (W5, W3, P1; done)

**Result.** WRAM0 free is unchanged (4 B at the end of WRAM0). The transient `WRAM` section now holds
`wGXScriptState` (**39 B**, `$d112-$d138`) in place of 29 unnamed runs (60 B, 3 of them the bytes 9.0 reserved).
ROM0 free went from 302 to **400 B** (+98: the 94 dead bytes, plus 2 + 2 for the `jr` to the next instruction that
removing `FillBgMap` and `PrintLevelFull` left in `ClearBgMap` and `PrintLevel`). `make check`: 0 too wide;
`johto_budget` prints `ROM0 400 ... WRAM0 0+4 (+39 in wGXScriptState)`.

**W5: which gaps moved, and which did not.** The block sits where the last movable gap was (before `wWhichPrize`), so
every label from there to `wPlayerName`, and so Party Data, Main Data and the link block, keeps its address: 672 labels
of the section moved down by 2 to 34 B, none after `wSavedSpriteMapX`. The 39 B are: 14 gaps (26 B), the 3 reserved
bytes, 5 of the 7 bytes after `wStatusScreenHPBarColor`, and the 5 B that were before `wWhichPrize`.
Moved: the `ds` after `wMenuCursorLocation` (2), `wTradeCenterPointerTableIndex` (1), `wCheckFor180DegreeTurn` (1),
`wTrainerHeaderFlagBit` (1), `wNPCMovementScriptBank` (2), the union before `wNPCMovementDirections2Index` (1),
`wOverrideSimulatedJoypadStatesMask` (1), `wMiscFlags` (9), `wCurSpriteMovement2` (2), `wScriptedNPCWalkCounter` (1),
`wTrainerClass` (1), `wTrainerPicPointer` (1), the union before `wTrainerBaseMoney` (2), `wToggleableObjectCounter` (1).

Kept in place, each for a reason the audit found (the first three carry a comment in `ram/wram.asm` and an assertion
in the test; they are traps for any later compaction):
- the byte after `wPrize3`: `CopyString` writes the prize list `wPrize1..3` with its `$ff` terminator there;
- the 2 bytes after `wUnusedAlreadyOwnedFlag`: with the 4 named bytes around them they are the 6-byte preamble of
  `wSerialPlayerDataBlock`, so `wPlayerName` must stay at `+6` (the link block spans this section's tail, Party Data
  and Main Data, and `cable_club.asm` asserts that its end is `wGXSaveVersion`);
- 2 of the 7 bytes after `wStatusScreenHPBarColor`: `color/color.asm` reads 9 bytes from `wPartyMenuHPBarColors` (6
  colours, the status screen colour, then these 2), now named `wPartyMenuHPBarColorsPad`;
- not taken, 16 B in 10 gaps of 1-2 B: those inside the battle status structs, the animation and sprite temporaries,
  and `wSavedTileAnimations`..`wDamage`. They are the best candidates if a trial needs more than 39 B; each needs the
  same walk-across check first.

Method (no gap moved on a hunch): for every gap, every `ld hl|de|bc, <label>` whose label lies within 48 B before it,
with the `hli` / `inc hl` count and the constant byte counts that follow; every `label - label` range (clears and
copies: a range that spans a moved gap only shrinks and still covers every named byte); every `HIGH()` / `LOW()` of a
label of the section (`wBuffer`, `wStringBuffer`, `wPlayerAbility`: each compares with a label of its own union or is
asserted); `ram/sram.asm` and `engine/menus/save.asm` (only `wPlayerName` of this section is saved, and it did not
move); fixed addresses in the harness and tests (only WRAMX ones, in `color/wram.asm`); every `ASSERT` (all hold).
The transient bytes are not saved.

**W3: `wCurRegion`.** It names the last of the 3 bytes B5.11 reserved between `wDailyFlagsDay` and `wPlayTimeHours`
(the other two became `wDailyFlags` and `wDailyFlagsDay`): nothing ever wrote it and no label pointed at it. No saved
byte moved: Main Data is still 1,941 B and `wCurRegion` is at the offset of the `ds 1` it replaces. It is 0 in the raw
file of all 7 fixtures (three v2, v3, v4 from 7.0, v4 from 8.0 and its slot-2 twin), 0 after CONTINUE on each, 0 after
CONTINUE on the v5 file the migration wrote, and a New Game writes 0 (`PrepareOakSpeech` zeroes `wPlayerName` to
`wBoxDataEnd`; the test sets 7 at the main menu first).

**P1.** Removed from HOME: `FarCopyData3`, `SetSpriteMovementBytesToFE`, `OverwritewMoves`, `GetwMoves`,
`PrintLevelFull`, `FillBgMap`, `ExclamationText`, `GroundRoseText`, `UnusedBikeShopClerkText`, `UnusedMartClerkText`.
Each name appears only at its definition in the whole tree (sources, macros, pointer tables, `tools/`, tests, docs).
`FillBgMap` and `PrintLevelFull` fell through into `FillBgMapCommon` / `PrintLevelCommon`, so the routine before each
now falls through instead of using a `jr` to the next line. Not taken (ROMX, not ROM0): `_ExclamationText` (3 B) and
`_GroundRoseText` (32 B) in `data/text/text_1.asm` are dead too now.

**Tests changed because the layout moved (full suite otherwise unchanged and green).** `b93_layout.py` no longer pins
`wListPointer` at 8.0's address (it checks the 11 named bytes are followed by `wListPointer`, and that the distance from
`wLinkSharedLastMove` is 3 less than in 8.0). `b92_moved_effects.py` compared WRAM deltas with the 8.0 build by absolute
address: it now names each byte from the nearest label both builds have. The same run showed two timing effects of
removing the `jr`s (the cycle count before boot changes `Random`, so the debug party's DVs and the Metronome picks
change; the base commit passed by luck): `b92` pins the player's stats like the foe's, `b81` skips the turns where
Metronome picks RAGE, THRASH or PETAL_DANCE, whose lock repeats the lines.

**Tooling.** `johto_budget.py` reports the block (`wram_script_block`). The label report's allowlist names
`wGXScriptState`, `wCurRegion` and `wPartyMenuHPBarColorsPad` (no code names them yet; drop the first two lines when
10.5b and 10.5c use them). Test: `tools/gx/tests/tooling/b101b_room.py`: block size and place, no overlap with saved
ranges, the three kept layouts, `wCurRegion` place, size of Main Data and values in every fixture and after a New Game,
the dead labels gone from both builds, ROM0 at least 390 B.

#### P1 as built (HOME to ROMX; done)

**Result (measured, release ROM).** ROM0 free went from 400 to **1,856 B** (+1,456 net of the Old Man's list; the goal was +1,024, to 1,424).
`make check` 0 too wide, `johto_budget` prints `ROM0 1856`. The audit table, the routines that must stay and the rules
for the next pass are in [home-budget.md](home-budget.md); the test is `tools/gx/tests/tooling/p1_home_budget.py`.

**What moved.** The sprite decompressor's unpack modes (472 B), `DisplayChooseQuantityMenu` (210 B),
`PrintListMenuEntries` (280 B) and the table `MapHeaderPointers` (496 B). The first three keep their names as 3-byte
`rst $30` stubs on hook ids `$48-$4a` (a new block P1, `$48-$4f`, taken from B9.6's unused range, not from the Johto
block); the table is read through `GetMapHeaderPointer` behind a `farcall`. Reused: the existing hook dispatcher
(the same idea as pret's `predef` table, and it already keeps every register; pokecrystal, pokered-template and pureRGB
only offer `farcall` / `predef` wrappers of the same kind, so no new trampoline was written).

**Deviation from the plan's text.** `MapHeaderBanks` was already in ROMX (bank `$03`); only `MapHeaderPointers` (496 B)
was in ROM0, not 678 B. `docs/regions.md` is corrected. For Lot 12 this means the region table of pointers can sit in
ROMX like the banks table.

**Checks.** Same decoded sprite buffers for the 190 front pictures, flipped and not (hashes recorded on `3b63783a`, all
three unpack modes occur); `GetMapHeaderPointer` equals the table for every map id with `de` kept; the stack depth is
unchanged on a Mega turn (111 B) and in the battle bag (89 B); the suite and the save-compat fixtures were green, but it had
no check of the Old Man's bag list, which the first build broke (review C1: `OldManItemList` sat in the Battle Core's bank,
read by the moved printer). Fixed: the list moved to ROM0 (4 B, ROM0 1,856 B free), `tools/gx/list_pointer_audit.py`
(in `make check`) rejects any `wListPointer` list outside WRAM and ROM0, and `p1b_old_man_list.py` checks the screen on both ROMs.

#### P2 as built (ROM0 won back after Lot 16; done)

The release ROM had 236 B of ROM0 free and failed three floors (300, 390, 470). The Pokédex flag routines, `GetMachineName` and
the 9-bit move lookups (`GetMoveName`, `MoveRowPointer`, `GetMoveAnimation`, `LoadMoveRow9`, `RemindEntryToMove`) moved to the
"Moved from Home" ROMX section behind 12 `gxhook` stubs (ids `$40-$47`, `$4b-$4e`): **713 B free (+477)**, floors unchanged.
Detail and the checks: [home-budget.md](home-budget.md#p2-rom0-won-back-after-johto-done).

### 5.2 Lot 11: Engine I, invisible (release 11.0, save v6)

> **Rewritten at 10.6** (2026-12-03). The earlier table assumed T2 and a shifted 16-bit struct. The steps below follow
> the study's §8 and the decisions of the [10.6 section](#106-gono-go-decided-2026-12-03). The save is detailed in
> [save-v6-plan.md](save-v6-plan.md).

**Prerequisites, before 11.1 starts.** Both are invisible and neither adds content.

| # | What | Why it must come first | Size |
|---|---|---|---|
| **P1** (**done**, [as built](#p1-as-built-home-to-romx-done)) | Move at least 1 KiB of non-time-critical HOME code to ROMX, after a call-graph audit. A step of its own, merged after release 10.0 and before 11.0 | ROM0 has 400 B free and a 300 B floor (`b72_calcstat_golden.py`). The 16-bit helpers and wider lookups cost 156 B in the spike (to 244 B), the region hooks 15 B, the VM 4 B, the T1 hooks 13-21 B. Without P1 the floor breaks inside 11.4 | 0.5-1 step, Sonnet, Opus review |
| **W1** | The PC item box (`wNumBoxItems` + `wBoxItems`, 102 B of saved WRAM0 (11.0 measured 1 + 101), 17 references in 9 files) moves to a play copy in SRAM, the pattern of `sGXExtPlay`. First step of 11.1 | frees 102 B of saved Main Data. This is what resolves the transient shortage below, and it needs the v6 migration to carry the items (102 B copied once) | inside 11.1 |

**The 10.5c / 10.5d conflict over `wGXScriptState`.** 10.1b compacted 39 transient bytes into `wGXScriptState`. Both spikes
claimed it, and together they do not fit:

| Consumer | Bytes |
|---|---:|
| Script VM (10.5c): 20 of state, 5 of text stub, 1 scene | 26 |
| Species high bytes (10.5d model H): 15 in the spike, 21-23 in full | 21-23 |
| Move high bits for battle (9-bit moves) | 6-10 |
| **Need** | **53-59** |
| Available in the block | 39 |

Resolution, in order (**settled at 11.0** with the VM as built at 22 B: see [11.0 as built](#110-as-built) and the exact
bytes in [save-v6-plan.md](save-v6-plan.md#transient-allocation)):
1. **10.5c merges first, as built** (26 B of the 39, 13 B spare). It runs only in the debug ROM until 12.3.
2. **10.5d is never merged.** Lot 11 re-implements model H from its numbers, and allocates its bytes in 11.0 on paper.
3. **After W1** the 102 B it frees are the overflow area for the 14-20 B that do not fit. They are plain WRAM0 bytes: a
   byte placed there that is transient must be cleared at load, since Main Data is saved with the file. 11.0 chooses
   which fields go where and freezes the map in `ram/wram.asm`; nobody edits that file in parallel afterwards.
4. Fallbacks, only if 11.0 finds the numbers worse: the 16 B in 10 small gaps that 10.1b left (each needs its
   walk-across audit), or H1 (10 B of HRAM).

| # | Step | Tests | Review | Lane |
|---|---|---|---|---|
| 11.0 (**done**, [as built](#110-as-built)) | Read Batch 9 and the spikes as built. **Freeze** the v6 layout ([save-v6-plan.md](save-v6-plan.md)), the v6 link block, the transient allocation above, and the id plans (9-bit moves: count the move sites; I1 and the TM bit list). Re-base `johto_budget.json` from T2 to T1 rates (about +25 KiB of tilesets) | `make check` | Opus xhigh | none |
| 11.1 (**done**, [as built](#111-as-built)) | **W1 + W4 + the v6 stamp, together** (review C2: the PC copy is the only version-gated part of the migration, so it lands with `GX_SAVE_VERSION` = 6; the v6 step also zeroes `$d546-$d5ab` and `$d736`; the 5 fixtures of [save-v6-plan.md](save-v6-plan.md#tests-and-fixtures) first: 10.0, a real gym win, 50 PC items, machines in bag and PC, Day Care 2), **P2** (at least 1 KiB out of Battle Core `$0F`), the R4 audit (SGB code), the static checkers (extend the symbol lists as sites are found) | PC item tests on every path, a gym win then `$d736` = 0 and Kanto badges intact, power cut in the v6 step, `bank_space.py` thresholds, full suite | Opus high | A |
| 11.2 | **Trainers decoupled**: `wCurOpponentSpecies` (word) + `wEngagedTrainerClass`; `OPP_ID_OFFSET` removed; classes up to 254; new party format and conversion tool | parity: every Kanto trainer's enemy party unchanged; generated trainers; statics; Giovanni and boss natures | Opus xhigh | A |
| 11.3 (**done**, [as built](#113-as-built)) | **Per-species RGB colours** (normal + shiny, 8 B), indexed by 16-bit species from the start. The `PAL_*` species entries are retired; the classic styles are kept for the 151 | shiny and palette tests, contact sheets in every style | Opus high + sheets | B |

| 11.2 (**done**, [as built](#112-as-built)) | **Trainers decoupled** (as built: `wCurOpponent` stays a byte, a species or the marker `$FF`, the class in `wTrainerClass`; the plan's word and `wEngagedTrainerClass` were dropped, see the notes): `OPP_ID_OFFSET` removed; classes up to 254; new party format and conversion tool | parity: every Kanto trainer's enemy party unchanged; generated trainers; statics; Giovanni and boss natures | Opus xhigh | A |
| 11.3 | **Per-species RGB colours** (normal + shiny, 8 B), indexed by 16-bit species from the start. The `PAL_*` species entries are retired; the classic styles are kept for the 151 | shiny and palette tests, contact sheets in every style | Opus high + sheets | B |
| 11.4 (**done**: storage and (a)-(g), as built: [storage and (a)](#114-as-built-storage-and-a), [(b)](#114-as-built-b), [(c)](#114-as-built-c), [(d)](#114-as-built-d), [(e)](#114-as-built-e), [(f)](#114-as-built-f), [(g)](#114-as-built-g)) | **16-bit species, model H**, sub-steps (a)-(g) of §2.9, each with test species of 256 and above in the debug ROM | checker at 0, full suite, Kanto parity replays | Opus xhigh per sub-step | sequential |
| 11.5 (**done except the retirement of the 55 machine item ids**, [as built](#115-as-built)) | **9-bit moves, I1, machine ids**: move high bits in struct byte 25, bits 4-7; 272 sites in 38 files; `$100-$145` for the 70 new moves; the elevator floors get their own list; the 55 machine ids retire and the machines of a v5 bag or PC box move into the existing bits (idempotent, no version gate; the TM bits themselves exist since the TM case). **Link:** payload byte 5 advertises no move above `$FF` until the effects of the 70 are final (review I2); the 70 effects are scheduled before the first release that advertises them | move checker at 0, battle, tutor, TM case and link suites, Kanto parity | Opus xhigh | sequential |
| 11.6 (**done**, [as built](#116-as-built)) | **Rest of save v6 + link v6 + fixtures**: the Johto block and the dex extension (idempotent), recovery from the play copy on a bad block checksum and New Game clearing both play copies (review I4, I6), the downgrade rule, the species and move guards for older partners (D4), the v6 block (`n = 7`, bytes 5 and 6), our own party restored from entry byte 4 (review I3) | `save-compat/` fixtures from every release (see the plan), power cut, downgrade, link fixtures (Gen 1, 8.0, 9.0, 11.0) | Opus xhigh | sequential |
| 11.7 | Docs, full suite, emulator matrix, **release 11.0** | full suite | Opus xhigh | none |

#### 11.0 as built

Docs and tooling only: no ROM change (release SHA-1 `374862714a0603f72ff67822a12f7f94103405c3` before and after). What was
frozen, and where:

| Freeze | Where | Checked by |
|---|---|---|
| Save v6 byte layout: struct bytes 25 and 26, Main Data fields with WRAM and SRAM addresses, the blackout region byte (`$d722`), the GX block (dex flags 201-296 at `$b56b`), W1's PC block and the Johto block (SRAM bank 1 from `$b631`), the Hall of Fame spare byte, the version stamp | [save-v6-plan.md](save-v6-plan.md) (status: frozen) | `tools/gx/tests/tooling/b110_v6_freeze.py`, from `pokered.sym` |
| v6 link block: entry byte 4 carries the species high byte and the move high nibble, extension block `n = 6` (11 B, 196 of 200) | save-v6-plan.md, "Link v6" | the same test (fit) |
| Transient allocation | save-v6-plan.md, "Transient allocation" | the same test |
| Id plans: 272 move sites in 38 files, 701 species sites in 133 files, the 70 moves `$100-$145`, I1 (36 lines in 9 files), the machine ids | save-v6-plan.md, "The id plans" | `move_width.py`, `species_width.py`, the same test |
| `johto_budget.json` on T1 | the margin line of `make check` | `b100_johto_budget.py` |

**Deviations from the plan, all from reading the code:**
1. **W1 frees 102 B, not 101** (`wNumBoxItems` is the extra byte).
2. **The TM bits already exist** (`wTMCaseFlags`, [tm-case.md](tm-case.md)): v6 has no TM field. The 89 free item ids still
   need the 55 machine **ids** retired, which touches about 130 lines in 70 files and the `cp HM01` tests. D6 stands, but this
   is bigger than "I1 + TM bits" suggested; the fallback (34 ids, about 29 Johto items cut) is in save-v6-plan.md.
3. **The transient shortage is settled differently from the table above.** The VM keeps its whole 39-B block (it merged as
   built: 22 B of state + 9 aux + 8 spare). The species (23 B) and move (16 B) high bytes go to W1's freed range, which is
   saved, so they are cleared at load and by the migration. The plan's "6-10 B" for moves became 16 B, unpacked on purpose.
4. **The link v6 block is 2 bytes, not a growth of 6**: the high bytes ride in the side channel's always-zero entry byte 4, and the extension block gains the two bound bytes (species and move, `n = 6`).
5. **Amended after the Opus review the same day** (commit after `09fc27bc`): **C1** `wBeatGymFlags` holds the Kanto badges in played files (the 8 gym scripts set it), so W4 moves into 11.1 and the migration zeroes it; **C2** the transient clear moves after the migration and the W1 copy lands with the v6 stamp in 11.1 (the clear in `LoadMainData` would have wiped the PC items); **I1** the fossil, starter and wild-slot high bytes sit in the persistent part of W1's range; **I2** the link block grows to `n = 6` (payload byte 5: highest move above `$FF`), 196 of 200 bytes; **I3** our own party is restored from entry byte 4; **I4** a bad block checksum recovers from the play copy; **I5** five fixtures added to the plan; **I6** New Game clears both play copies and a block is valid only with its format byte or terminator, never by checksum alone; the minor facts (Main Data 1,941 B, species low bytes `$00`/`$C5`/`$FF` excluded for good, HM06 and HM07 are field moves, the checkers are heuristics).
6. **Static checkers exist already** (`species_width.py`, `move_width.py`, with `width_sites.py` and per-file baselines): a
   file may not gain a site; 11.1 extends the symbol lists, 11.4 and 11.5 drive the counts to 0. 11.1 keeps the R4 audit and
   the P2 diet.

#### 11.3 as built

Per-species colours in the GBC sprite style, by 16-bit species id; the full mechanism, sites and numbers are in
[mon-colors.md](mon-colors.md). What matters for the lanes that follow:

- **Table**: `data/pokemon/mon_colors.asm`, `MonColors` (196 internal ids x 8 B: normal light / dark, shiny light / dark),
  `MonColorsJohto` empty with `NUM_MON_COLORS_JOHTO` = 0. `LoadMonColors` (bank `$2C`) takes the species low byte in `d` and the
  palette, the object / shiny flags and the **species high byte (e bits 5-7)** in `e`: a far call only keeps `d` and `e`. **11.4 adds the high
  byte at 8 sites** (all marked `e bits 5-7 (11.4)`), and fills `MonColorsJohto` from the staging palettes.
- **`PAL_*` retired**: 170 species-only ids removed from `palette_constants.asm` and `sgb_palettes.asm` (256 ids used to 87, `PAL_MON`
  added after the classic ones; **169 ids are free** for Johto trainer classes, `TrainerPalettes` has 49 entries). `PAL_EGG`, the
  trainers and the utility palettes stay (`PAL_EGG` is no longer `$FF`; no code reads its value). `MonsterPalettes` is gone,
  `MonsterPalettesGen1` and `SuperPalettesRed` / `Yellow` are byte for byte 10.0's (checked by hash).
- **Visual parity**: the normal pair is Crystal's wherever Crystal has the species: **48 of 193 changed** (37 of the 151), the shiny
  pairs and the 20 later species not at all. RED / YELLOW sprite styles pixel for pixel identical on the battle screens.
- **Deviations**: (1) the lookup is by internal id, not Pokédex number, so there is no `IndexToPokedex` call (Johto dex numbers
  overflow a byte); (2) the follower / party icons use `MonColors` in the RED / YELLOW *palette* styles where they used the species `PAL_*`;
  (3) `shiny_palettes.asm` and `gen_shiny.py` are deleted (the shiny pairs live in `mon_colors.asm`); (4) `species_width_baseline.json`
  re-baselined: five files had drifted from the 11.0 baseline before this step (not 11.3's), and `color/color.asm` gained 2 sites (the Pokédex and whole-screen
  re-reads, which 11.4 converts).
- **After the review** (cecf70e1): the three megas whose base species changed (Venusaur, Aerodactyl, Scizor) follow it (`gen_megas.py --colors-only`); a transformed shiny mon keeps its shiny colours on every refresh (a 10.0 bug); the intro Nidorino in the classic sprite styles is `PAL_PURPLEMON` (a documented, invisible deviation); the 11.4 hand-off is to OR the high byte into `e`.
- **WRAM**: `W2_EnemyMonPalette`, `W2_BattleMonColors` (5 bytes in the bank 2 holes). ROM: floating ROMX +440 B free, banks `$01-$3f` -572 B.

#### 11.2 as built

Full description: [trainers.md](trainers.md). Parity is proven by `tests/trainers/b112_parity.py` (964 byte-for-byte dumps of
`ReadTrainer` in the base build and this one: every party, HARD, every gym lone move, the Champion's starter, the mirror match).

**Deviations from the row above, all from reading the code:**
1. **`wCurOpponent` stays a byte.** It holds a species low byte (wild or static) or the marker `OPPONENT_TRAINER` (`$FF`, a value no
   species can have); `wCurOpponentHi` is 11.4's, in the W1 range that 11.1 frees (it does not exist yet, so 11.2 could not place it).
   The class is not in `wEngagedTrainerClass` (the sighted trainer's class, in a union with battle data and set long before the battle
   may start) but in the existing `wTrainerClass`, written before the marker. No WRAM byte was added.
2. The rule "never `$C8-$FE`" for new species low bytes ends here; `$00`, `$C5` and `$FF` stay out for good (57 free ids).
3. **Map objects** need a trainer-or-Pokémon flag now that both are plain ids: `object_event_mon` sets bit 7 of the second byte.
4. **Boss natures and items** (B8.5, B9.5) became party-record fields and their tables, `FindBossItem` and `gen_boss_items.py` were
   deleted; `FindBossNature` and `GetNewMonItem` read two staged bytes (the former `wUnusedNamePointer`, three dead writes removed).
5. The Elite Four's and the Champion's moves moved from code into `PARTY_MOVES` records; the gym lone move stays in code
   (`PARTY_LONE`), since a script picks it.
6. ROM: the parties need about 4.9 KiB (2.2 before), so `ReadTrainer`, the generated parties and the data moved to a floating
   section "Trainer Parties" (5.6 KiB); ROM0 lost 18 B.
7. **Checker baselines.** The merge of 11.0 and P1 left `species_width.py` red (moved and merged files: `color/time_of_day.asm`,
   `engine/menus/list_menu_entries.asm`, `add_mon.asm`, `natures.asm`, `core.asm` over their baseline); `--write` refreshed it (690
   sites) together with `move_width_baseline.json` (270, the Champion's move code left). Two tests were made independent of NPC timing
   (`b105c_script_vm`: the cell next to the girl is searched, not assumed).

**Conflicts.**
- 11.2 and 11.4 both touch the battle core and `wCurOpponent`: 11.2 merges first.
- 11.3 builds its table with a 16-bit index from the start, so that 11.4 does not redo it.
- 11.4 and 11.5 both widen Battle Core. Species (about -350 to -450 B) and moves (about +300-500 B) against the 587 B of
  room is why P2 is mandatory in 11.1; the two steps run one after the other.
- Lane C work (`species_width.py` and `move_width.py` skeletons exist since 11.0; the v6 fixture builders, the link fixtures) touches only `tools/gx/`.

#### 11.1 as built

**Built: W1 (the PC items in SRAM), W4 (the Johto badge byte) and the v6 stamp, together; the static checkers.** P2 (1,265 B out of Battle Core)
and R4 (1,167 B of SGB code) are in [11.1 as built: P2 and R4](#111-as-built-p2-and-r4) at the end of the plan. ROM0 is unchanged (1,856 B free, floor 300): the save code is in bank `$1C` ("Engine Save", about 270 B)
and the PC menu helpers in bank 1 (21 B). Release 10.0 stays v5; every build from here writes **v6**.

| What | Where | Checked by |
|---|---|---|
| `GX_SAVE_VERSION` = 6; the 102 B of `$d546-$d5ab` are `wGXV6Transient` (67, cleared after every load and by a New Game) and `wGXV6Persistent` (35, saved, never cleared); `wBeatGymFlags` is `wJohtoBadges` | `constants/ram_constants.asm`, `ram/wram.asm` | `tooling/b110_v6_freeze.py` (addresses, no `wNumBoxItems` / `wBoxItems` / `wBeatGymFlags` symbol left) |
| The PC block: `sGXPCItems` (play, `$b631`), `sGXPCItemsSaved` (`$b697`), `sGXPCItemsChecksum` (`$b6fd`); `GX_PC_ITEMS_SIZE` = 102 | `ram/sram.asm` | `b110_v6_freeze.py` (the tail of bank 1: only these three symbols, the Johto block of 11.6 starts at `$b6fe`) |
| `SaveGXPCItems` (play to saved, then the checksum) is the last write of `SaveGameData`; `LoadGXPCItems` runs after a load of a file that is already v6 | `engine/menus/save.asm` | `b111_pc_paths.py`, `b111_v6_migration.py` (second load) |
| `MigrateToV6` in `FinishMigration`: validates the old list, writes both copies and the checksum, reads both back and compares byte for byte, **then** zeroes the 102 B and `wJohtoBadges` in WRAM; the caller's `SaveMainData` (version byte 6) is the commit | `engine/menus/save.asm` | `b111_v6_migration.py`, `b111_v6_power_cut.py` |
| `ClearGXTransient` after `FinishMigration` / after the version check of a v6 file; a New Game empties the PC play copy (`ClearGXExtPlay`) and adds the starting POTION through SRAM; the PC menus open SRAM before every use and close it on return to the PC menu; `GiveTMCaseIfMissing` reads the PC list in SRAM | `save.asm`, `init_player_data.asm`, `oak_speech.asm`, `players_pc.asm`, `tm_case.asm` | `b111_pc_paths.py`, `b63_new_game.py` |
| W4: the 8 Kanto gym scripts no longer write the second badge byte, the guides and the statues read `wObtainedBadges` | `scripts/*Gym.asm`, `gym_statues.asm` | `b111_gym_w4.py`, `b110_v6_freeze.py` |
| Fixtures: `v5_gx100_base` (a 10.0 file), `v5_gx100_gym` (Brock beaten by play: the byte holds `$01`), `v5_gx100_pc50` (50 stacks), `v5_gx90_machines` (machines x2-5 in the bag and the PC, made by the 8.0 then the 9.0 ROM, the bag never opened), `v5_gx100_daycare2` (both Day Care slots, stale Everstone bits), and **`v3_gx68`** (a real 6.8 file: the v3 layout as 6.9, planned for 11.6 and done here) | `tools/gx/tests/save-compat/make_v5_fixtures.py`, `fixtures/` | every fixture goes through `b111_v6_migration.py` |
| Checkers extended (`species_width.py`, `move_width.py`): constants used as an operand of an instruction (`cp PIKACHU`, `ld a, SURF`) and the routines that take an id (`GetMonHeader`, `GetMonName`, `PlayCry`, `GetCryData`, `IndexToPokedex`, `PokedexToIndex`, `GetMoveName`) are sites; baselines **701 to 976 sites in 168 files** (species) and **272 to 401 in 44 files** (moves); `data` tables (`db`) stay out, they are format decisions of 11.4 and 11.5 | `tools/gx/width_sites.py` | `b110_v6_freeze.py` (synthetic sources) |
| `list_pointer_audit.py` accepts a list in SRAM (the PC items); `johto_budget.py` reports W1's 102 B | `tools/gx/` | `make check` |

**What the tests prove.** `b111_v6_migration.py` loads each of the 29 files of `fixtures/` (5.11, 6.8, 6.9, 7.0, 8.0, 9.0, 9.0.1 and
10.0 files, the moved-map saves, the five new ones) with the 10.0 release ROM (built outside the repo, `save_tools.ref100_dir`, SHA1
pinned) and with this build, and requires the cartridge RAM of this build to equal, byte for byte, a Python model written from the plan
(`v6_tools.v6_model`): the PC block from the old list, `$d546-$d5ab` and `$d736` zero, version 6, keyed checksum. `b111_v6_power_cut.py`
cuts at every step and inside both block copies; `b111_pc_paths.py` drives the real PC menus; `b111_v6_downgrade.py` shows 10.0, 9.0.1,
9.0, 8.0 and 7.0 refusing a v6 file untouched.

**Deviations and findings.**
1. **`MigrateToV5` is now gated by the file's version.** `FinishMigration` runs for any migrated file, so it would also have run for a v5
   file, and the Everstone bits of the Day Care are never cleared: a player who took the stone off a Day Care Pokemon in 9.0 or 10.0 would
   have got it back. `v5_gx100_daycare2` (both bits set, both hands empty) is the test.
2. **`MigrateToV6` is gated "older than v6", not "v5 only"**: a v2 to v4 file goes through the whole chain in one load and holds its PC
   items in Main Data too. The gate is the file's own version byte (`sGXSaveVersion`), still the old one until the commit.
3. **Two behaviours the page leaves open.** A PC list in Main Data that is not well formed (no writer produces one) keeps its leading
   valid entries (an item id other than 0 and `$ff`, a quantity of 1 to 99, at most 50), none at all giving an empty PC (review M2;
   `SalvagePCItemsList`, also used by the loader for a play copy that is ill formed too). A read-back that differs (cartridge RAM that
   does not hold a write) returns carry before anything is zeroed, `TryLoadSaveFile` takes the "file destroyed" path (status 1) and the
   cartridge RAM is as it was: exactly for a v5 file; for a v2 to v4 file the older steps' idempotent pre-commit writes (`MigrateToV5`'s
   Everstone byte and the GX block checksum, `ResetGXExtData`) have already happened. `SaveMenu` now always looks at the file, so a
   NEW GAME asks "older file" before it overwrites that intact file (review M1).
4. **Names.** `wBeatGymFlags` is `wJohtoBadges` and the 102 B are `wGXV6Transient` / `wGXV6Persistent` (the page named neither); 11.4 and
   11.5 carve their fields out of these two. The page's tables keep the old names, their status line says so.
5. **The save order is not the page's (review I2).** The page wrote Main Data, the party and boxes, the GX block, then the PC block: a cut
   between the first and the last (about 53 ms, as long as the vanilla window that destroys a file) left the new bag with the old PC list
   (deposits lost, withdrawals doubled), which v5 never did. `SaveGameData` now writes the PC block **right after Main Data**, and
   `SaveGXPCItems` stores `$ff` as the saved copy's count while it copies and the real count last, so a cut inside the copy is an ill
   formed saved block and the loader keeps the play copy (the new list). What is left is the few cycles (about 12 us) between the main
   checksum and that first store. `b111_v6_power_cut.py` cuts a deposit and a withdraw at every point.
6. **A harness trap, for whoever writes the next gym test:** after a trainer battle `wEnemyMonSpecies` still holds the last Pokemon of that
   trainer, so `win_battle` of the next fight KOs the party before the first send-out and the battle never ends (garbage name, HP
   37,511). Clear `wEnemyMonSpecies` before talking to the leader (`b111_gym_w4.py`, `make_v5_fixtures.py`).
7. **Old tests, updated with the format:** every save-compat test that said "version 5 after a load" says `save_tools.CURRENT` (6); the
   ones that compared the tail of bank 1 compare after the PC block (`$b6fe`); the JSON regions of the PC items (`wNumBoxItems`) are read
   from the SRAM list (`save_tools.region_bytes`); `b63_new_game.py` and `b63_corruption.py` build their v6 inputs with a PC block
   (`save_tools.set_pc_block`); three feature tests (`q7_pc_box`, `b42_tm_case`, `b82_long_names`) use `gx.pc_items()` / `gx.set_pc_items()`.
8. **Which 10.0.** The five v5 fixtures were made on 2026-12-04 by commit `6db668e9` (ROM SHA1 `feb25450...`), the day before the tag
   `gx-10.0` (`023da799`, ROM SHA1 `5fbb3a40...`, which also holds the Gen 1 link move-data fix); the save code is the same. The tests
   start from the tag (`save_tools.ref100_dir`, SHA1 pinned) and fail loudly if it differs, and their JSON says which build made each file.
9. **Not done, on purpose:** the Johto dex bits of the "Day Care 2" fixture (a 10.0 file cannot hold dex 194-200; 11.6 adds them), and
   `wCopyingSGBTileData` (R4 left it unread, `ram/wram.asm` unchanged to keep every address).

#### 11.4 as built: storage and (a)

Storage and sub-step (a) of §2.9 (tables and HOME helpers). The convention every later sub-step follows is in
[species16.md](species16.md); the numbers and what was left are here. Tests: `tools/gx/tests/species16/b114a_species16_tables.py`.

**Storage (step 1).** No behaviour change below 256:
- `MON_GX_RESERVED` is `MON_SPECIES_HI` (struct byte 26), `HOF_MON_SPECIES_HI` = 13 (constants only; no writer yet).
- `wGXV6Transient` is carved as the frozen plan says: the 23 species high bytes (`wCurSpeciesHi` at `$d546`, 12 single bytes, `wSpecies16Tmp`, the
  evolution and trade pairs, 5 spare), then 44 B reserved for 11.5 (move high bytes and the battle state of the 70 moves). `wGXV6Persistent`
  holds `wFossilMonHi`, `wPlayerStarterHi`, `wRivalStarterHi` (`$d589`), `wGrassMonsHi` and `wWaterMonsHi` (10 B each), 12 B reserve. Addresses of
  everything else are unchanged (`b110_v6_freeze.py` passes; its checker call follows the new rule below).
- Lists and variables keep their low byte only; their `*Hi` is read where a converted site reads the variable.

**Sub-step (a).**
- **Constants:** `FIRST_NEW_SPECIES` = `$0101` (not `$0100`: its low byte is 0), new species in Pokédex order (`NEW_SPECIES_DEX_SHIFT` = `$3F`), so the id to
  number step is arithmetic and no `PokedexOrder` row exists for them; `NUM_NEW_SPECIES` is 3 in the debug ROM (test species `$0101-$0103`, clones of
  BULBASAUR, CHARIZARD, MEWTWO) and 0 in the release; `NUM_SPECIES_SLOTS` (ids, `EGG`, then the new ones) and `NUM_DEX_SLOTS`.
- **Helpers** (`home/species16.asm`, ROM0, **222 B**: 1,838 to 1,616 B free, floor 300): `SpeciesToSlot`, `GetSpeciesTableEntry`, `GetTableEntry16`,
  `SpeciesIsReal`, `DexIsReal`, `SpeciesToDex`, `TakeSpeciesHi`, `GetStructSpecies16`. Lifted from the 10.5d spike (`9c1c57c0`, `home/species16.asm`,
  `GetMonHeader`, `GetMonName`, `PlayCry`): the consume-and-clear argument bytes and the dense slots. Changed from the spike: `GetTableEntry16` is
  shift-and-add (the spike's loop cost 11 cycles per slot), the dex number of a new species is arithmetic (the spike had a table slot), `IndexToPokedex`
  and `PokedexToIndex` take and return the pair `wPokedexNum` / `wPokedexNumHi`, and the 8 duplicated "guard, IndexToPokedex, save wPokedexNum" blocks
  of the engine became `SpeciesToDex`.
- **Converted entry points:** `GetMonHeader` (fossils and ghost only below 256), `LoadFrontSpriteByMonIndex`, `UncompressMonSprite`, `GetMonName`, `PlayCry`,
  `IndexToPokedex`, `PokedexToIndex`, `LoadGen1MonPicPointers`, `GetGenderRatio`, `AbilityRow`, `GetSpeciesWeight`, `CalcSpDef`, `GetMonPointer` (icons,
  views), `GetPartyMonSpriteID`, the palette id routines (a number past `NUM_POKEMON` is `PAL_MON`), the breeding lookups (`BreedDexNum`,
  `BreedTableEntry`, `GetEggMove`, the egg species word), `PlayWildMonIntroCry`, `HeldWildRoll`, the EV yield, `IsRealSpecies`, the four
  `EvosMovesPointerTable` readers, `CanLearnTutorMove` (bit slot - 1), the Pokédex entry pointer of `ShowPokedexData`.
- **Tables:** 19 tables got `NUM_NEW_SPECIES` rows (`IF DEF(_DEBUG)` blocks), the species-indexed ones also an `EGG` row where they lacked it
  (`WildHeldItems`, `FollowerPalettes`, `PokedexEntryPointers`); `EggSpecies` is a `dw` table; `MonColorsJohto` has its 3 rows; `TUTOR_FLAGS_LENGTH` follows
  `NUM_SPECIES_SLOTS` (25 B still) and the three universal rows carry `| TUTOR_TEST_BITS` (`gen_tutor.py` emits it). The generators that write the other
  tables (`gen_breeding.py`, `gen_ev_yields.py`, `gen_abilities.py`, `gen_wild_items.py`, `gen_spdef.py`, `gen_follower_palettes.py`, `evolution_tools.py`)
  were **not** changed: re-running one drops the debug rows and the length assert fails loudly; Lot 13 rewrites them with the real species.

**Checker.** `species_width.py` ignores the `*Hi` names and counts a low-byte line as converted when a high byte of its own (or an argument byte) is named
within 8 lines in the same routine; `b110_v6_freeze.py` and the baseline follow. Baseline **967 to 844** sites in 163 files. A heuristic: it also clears
a few neighbours that are not converted (the `PrintNumber` of a number in `ShowPokedexData`).

**Tests.** `b114a_species16_tables.py` (about 3 min): every helper over its whole domain, every table row of a test species against its clone (found by
independent arithmetic) and different from the row of the species its low byte names, 20 routines called through `gx.call` with the test species (and
with ids that are not species), and 3,935 lookups of the 196 ids and `EGG` byte for byte equal to the lot11-int build (the ids without a Pokédex number
excluded for the lookups that read before a table). Updated: `b113_mon_colors_*` (the Johto block is no longer empty in the debug ROM).

**Deviations and what is left.**
0. **Load order of a save (found by the old save tests, fixed here).** The species routines write W1's transient range, and a file is
   loaded long before the game clears it: a v5 file holds its PC items there until `MigrateToV6` has copied them, and any file holds the
   stale bytes the game had when it saved. `RecalcPartyStats` (types and stats at CONTINUE) ran first and read them as high bytes (the
   PC items of 6 fixtures were destroyed, and a party was left unrefreshed). `TryLoadSaveFile` now calls `MigrateToV6` (only for a file whose
   version byte is below 6, so a v6 load is unchanged) and then `ClearGXTransient` **before `UpgradeGXSave` and `RecalcPartyStats`**;
   `FinishMigration` no longer calls `MigrateToV6`; the clear after the load stays. A cut or a failed read-back still leaves the file as it was
   (the block write is before every other step now). Tests: `b111_*`, `b63_corruption` (a file whose range holds junk), `b5_old_save`.
1. **A consumed argument byte, not a register, for every routine that took a species in `a`/`b`/`d`:** it keeps all Kanto callers untouched and the 8-bit
   paths byte for byte. The price is the rule that a converted caller must set the byte right before the call (docs/species16.md).
2. **Test species at `$0101-$0103`, not `$0110`:** tables are dense, so `$0110` would need 15 filler rows in every table of the debug ROM.
3. **Not done, on purpose** (callers and subsystems of the later sub-steps): `MegaForms` (c), the evolution entry species and `wEvoOldSpeciesHi` writers (d),
   the Pokédex list, flags, pages and `pokedex_gx_pages.asm` (e), the follower and icon palette routines in `color/` that take the species in `d`, the 8
   `LoadMonColors` call sites (OR the high byte into `e` bits 5-7) and `StoreFollowerPaletteID` (g), the wild data, trainer parties and `AddPartyMon` writing
   byte 26 (f, b). `InitMonGXBytes` still writes 0 there.
4. **Stack:** `GetMonHeader` +2 B, every `GetTableEntry16` user +2 B (`CalcSpDef` +4 with `SpeciesToDex`); the battle margin was not re-measured here.
5. **Risk for the reviewer:** `wPokedexNumHi` is both the argument of `IndexToPokedex` and its result (dex number above 255): the callers that read only
   `wPokedexNum` afterwards leave a stale high byte for a number of 256 and above. Nothing has such a number until Lot 13; sub-step (e) clears it where it
   prints one (`ShowPokedexData` already does).

**After the Opus review (the commit that follows e91678cc).** I1: the Pokédex page of a new species printed the name of its low byte (the palette
command consumed `wPokedexNumHi` before `GetMonName`): restored from `wCurPartySpeciesHi`, and the page clears both bytes at its exit. I2: `PlayCry`, both
palette id routines and `GetMonPointer` consume `wCurSpeciesHi` before their `EGG` return. I3: the three routines that return a word are listed in
[species16.md](species16.md), and a debug guard (`GX.guard_species_hi`, `GX_HI_GUARD=1`) plus `b114b_species16_rest.py` (overworld, party, status screen,
Pokédex page, battle, PC move, evolution) assert that the scratch bytes are 0 whenever the game is idle. I4: `DexIsReal` is `scf` for any number
of 1-255 once `NUM_DEX_SLOTS` reaches 255, and `SpeciesIsReal` asserts its 8-bit counts. I5: the checker pairs a name with its own high byte
(`wCurSpecies` with `wCurSpeciesHi`, `wPokedexNum` with `wPokedexNumHi`...) within 4 lines, not any high byte within 8; the lines that are converted
with the high byte further away carry an explicit `; species-lo ok (why)`; baseline 844 to 838 after the honest recount. **I6 for (b):** `wCurPartySpeciesHi` is
persistent, read by nine converted routines, and 53 lines write `wCurPartySpecies` without it: (b) converts all 53 writers in the same step.
Minors: the dead `jr c` after `FinishMigration` and the stale `MigrateToV6` comments are gone.

#### 11.4 as built: (b)

Sub-step (b) of §2.9: party, PC, Day Care, breeding, eggs. The rules every path follows are in [species16.md](species16.md#114-b-the-party-the-pc-the-day-care-the-eggs);
here are the numbers and the deviations. Tests: `tools/gx/tests/species16/b114c_party_pc.py`, `b114d_daycare_eggs.py`, `b114e_kanto_parity_pc_daycare.py`.

**What was converted.**
- **The species word of a member** is the list's low byte and struct byte 26 (an egg: `EGG`, high byte 0, the real species stays in its struct).
  `home/species16.asm` grew by 12 routines (ROM0 1,610 to 1,450 B free (160 B; (a)'s review fixes had taken 6 of the 1,616), floor 300): `GetPartyMonSpecies16` / `Enemy` / `Box`, `SetCurPartySpecies`,
  `GetCurPartySpecies`, `CurPartyToCurSpecies` / `NamedObject` / `PokedexNum`, `PlayCurPartyCry`, `SetListMenuMonSpecies`; `GivePokemon16` in `home/give.asm`.
- **Every writer of `wCurPartySpecies`** (all 53, plus `GetMonSpecies` and the aliases): from a list and a struct (`GetPartyMonSpecies16`), from a companion byte
  (`wEnemyMonSpeciesHi`, `wEnemyMonSpecies2Hi`, `wEvoOldSpeciesHi`, `wCurOpponentHi`, `wBattleMonSpecies2Hi`, `wRivalStarterHi`), or cleared (a constant, a table of 8-bit
  species, the credits, the title, the Hall of Fame, the wild data, the random trainer pool). `LoadMonData`, `PartyMenuChosen` and the list menu set both bytes for every
  reader downstream; the save-and-restore sites push the high byte too (`GiveCatchExperience`, `EvolveMon`, field moves, the ghost sprite).
- **Storage.** `InitMonGXBytes` writes byte 26 from `wCurPartySpeciesHi` (0 for a cable Pokémon) and passes the high byte to the ability-slot lookup; `_AddPartyMon`,
  `_AddEnemyMonToPlayerParty` (`SpeciesToDex`), `_MoveMon` (types by `SpeciesIsReal`), `SendNewMonToBox` and `_GivePokemon` (`wEnemyMonSpecies2Hi` for `LoadEnemyMonData`, cleared after)
  carry the word; `RemovePokemon`, the swap, the Day Care slots, a box switch copy structs whole. `RefreshMonTypes`, `CalcLevelFromExperience`, `GetMonAbility`,
  `CanLearnTM`, `CalcLoadedMonSpDef`, the exp bar of the status screen, `PrintMonType`, the evolution-stone party menu and the Day Care learnset read the header of the struct's word.
- **Menus.** The party menu icons (`WriteMonPartySpriteOAMByPartyIndex`: the high byte in `wCurSpeciesHi`, consumed by `GetMonIconPointer`), names, the status screen (number, page 2 and 3
  names, gender, star, cry, picture), the naming screen (name and icon), the cries of Bill's PC, the Day Care and the field-move messages, the debug naming.
- **Breeding.** `BM_SPECIES_HI` (parent scratch 10 B; `wEnemyMon` plus the battle's base stats, asserted), `BreedSpeciesArg`, `BreedIsDitto`, same species by both bytes, the
  egg species word and its fallback "itself" with the mother's high byte, `EnterGrannySlot` by `SpeciesIsReal`.
- **Link and trade (refusal rule until 11.6).** `CheckLinkTradeMon` and `CheckLinkBattleParty` refuse a word of 256 and above for every partner, by name; the NPC trade never matches it;
  `_AddEnemyMonToPlayerParty` / `InitMonGXBytes` write byte 26 = 0 for a received Pokémon.

**Checker.** `species_width.py` knows the helpers (a line next to `SetCurPartySpecies`, `CurPartyToCurSpecies`... is converted). Baseline **838 to 578** sites in 140 files (the lines
that are 8-bit on purpose, EGG tests of the list and the like, carry `; species-lo ok (why)`).

**Tests.** `b114c` (the test species through AddPartyMon, `GivePokemon16` to the party and the box, the party menu with its icons, the status screen, the swap, Bill's PC for real,
a box switch, the refusals, SAUVER and CONTINUE), `b114d` (the real Day Care, the old woman's slot, compatibility on words, eggs of a 256+ mother in a copy of the ROM whose `EggSpecies`
rows name the test species, the hatch, an egg in the PC, SAUVER and CONTINUE), `b114e` (Kanto parity: one seeded session of the PC, both keepers, `BreedingUpdate`, `CreateEgg` and a hatch on
the lot11-int build and on this one: party, box, slots, breeding state, Pokédex, money and texts equal). The full suite runs with `GX_HI_GUARD=1`.
Updated: `b64_reader_audit` (the readers of the lists: `GetListSpecies16` replaces three), `b66_compat_unit` (the parent scratch is 10 bytes, `BM_SIZE`), `b73_struct_audit` (the new
readers of byte 26), `b67_hatch_review` (the count of sprites ignores the two edge columns: a wandering NPC's place depends on every `Random` since the boot, which moved when
the debug boot's code did; the test passed on both builds after the change, and failed on this one before it only through that NPC).

**Deviations and what is left.**
1. **No evolution of a 256+ species until (d):** `TryEvolvingMon` sets `wEvoOldSpeciesHi` from the struct and skips such a Pokémon (without it the test species, clones of Kanto lines, evolved
   into a Kanto species with a stale high byte). One `jp nz` to remove in (d).
2. **The link refuses instead of encoding.** 11.6 sends the high byte; until then the refusal is the rule.
3. **Colours, follower and Hall of Fame stay 8-bit (g), (g), (f):** `wWholeScreenPaletteMonSpeciesHi` is set where the hatch and evolution scenes know the word.
4. **A cross-checked trap:** `PrintMonType`, `CalcEXPBarPixelLength` and `CalcLoadedMonSpDef` all called `GetMonHeader` / `CalcSpDef` with a bare low byte on the status screen
   and overwrote `wMonHIndexHi`, which showed as number 112 (RHYDON) for `$0101`; they now take the high byte from `wLoadedMon`.
5. **Battle Core (bank $0F):** +66 B for the writers that read a companion byte and the `LoadEnemyMonData` / exp bar / ghost sprite lines. Two figures, measuring different things:
   the pinned bank has 130 B of slack by the map (was 196), but it also holds "Moved from Home" (1,473 B, floating: only `rst $30` stubs and `farcall` reach it), which rgblink
   moves to another bank when the core outgrows the slack. `johto_budget.py`'s **1,603 B** (was 1,669) is the real room for (c), more than the plan's -350 to -450 B estimate asks for.
6. **Review C1: the link exchange wiped our own byte 26.** `EncodeLinkMon` squares the EVs over struct bytes 17-26 and `DecodeLinkMon` wrote byte 26 = 0 for our party too, before
   `CheckLinkTradeMon` / `CheckLinkBattleParty` ran: the refusal never fired and a 256+ Pokémon became the Kanto species of its low byte for good. Two fixes: (a) the Pokémon Center
   attendant (`CableClubNPC`, `PartyHasBigSpecies`) refuses a party that holds one, by name, before the connection, the save and the handshake ("... ne peut pas aller au Club Link.
   Dépose-le au PC d'abord."); (b) a link session never alters our party: `EncodeLinkMon` keeps the real byte 26 in **our** side channel (`wLinkOwnSideChannel`, entry byte 4),
   `EncodeLinkParty` zeroes it in the copy that goes on the wire (and its sum), and `DecodeLinkMon` puts it back for our party only (`wLinkSharedLastItem` =
   `LINK_ITEMS_TRUSTED`), the partner's staying 0. `DecodeLinkParties` runs on every path that leaves the exchange (a cable pulled in the middle hangs, as in the stock game). 11.6 sends
   the kept byte instead of 0. Test: `b114f_link_big_species.py` (the real `CableClub_DoBattleOrTrade` against a scripted partner: trade refused / cancelled / completed, Colosseum
   refused, our party byte for byte unchanged; a mutant that zeroes the byte again fails it).
7. **Review M2:** `ItemUseBall`'s transformed-enemy path (`DITTO`) clears `wEnemyMonSpecies2Hi`. **M3, for (g):** `SET_PAL_POKEMON_WHOLE_SCREEN` must read
   `wWholeScreenPaletteMonSpeciesHi`, and every writer of `wWholeScreenPaletteMonSpecies` must then set it: the hatch egg (`HatchSetColors` with `EGG`), `HoFShowMonOrPlayer`,
   `LeaguePCShowMon` and `Trade_LoadMonSprite` (today only `NightSetSpeciesPalette` reads it).
8. **The terminator has no high byte (found by `b512_gym_rematch`).** The harness' `ko_enemy_party` makes the game send out enemy mon number 6, past the party: the list entry is
   the `$FF` terminator and its "struct" is whatever follows `wEnemyMons`. Reading byte 26 there gave a high byte of `$84`, `GetMonHeader` read a row far past the table and a copy
   wiped Main Data. `GetListSpecies16` returns a high byte of 0 for `EGG` and for `$FF`.

#### 11.4 as built: (c)

Sub-step (c) of §2.9: the battle (core, AI, Transform, Mega, catch, exp, link). The rules are in [species16.md](species16.md#114-c-the-battle);
tests: `tools/gx/tests/species16/b114g_battle.py`, `b114g2_battle_special.py`, `b114h_kanto_parity_battle.py` (helpers: `tools/gx/battle16_tools.py`).

**What was converted.**
- **The battle's four words.** `wBattleMonSpecies` + `wBattleMonSpeciesHi` and `wEnemyMonSpecies` + `wEnemyMonSpeciesHi` are the species on the field (Transform
  changes them), `wBattleMonSpecies2` / `wEnemyMonSpecies2` + `Hi` its own species. Writers: `LoadBattleMonFromParty` and `LoadEnemyMonFromParty` (struct byte 26, so 0 for a
  cable partner), `LoadEnemyMonData` (from `wEnemyMonSpecies2Hi`, set by `InitOpponent`, `EnemySendOut`, `TryDoWildEncounter`), Transform (both ways, the name too),
  `InitBattleVariables` (clears the two, as it clears `wBattleMonSpecies`). `EndOfBattle` clears `wBattleMonSpeciesHi`, `wEnemyMonSpeciesHi`, `wEnemyMonSpecies2Hi` and `wCurOpponentHi` (they are 0 at rest); `wBattleMonSpecies2Hi` is persistent, like `wCurPartySpeciesHi` (the party menu and the egg check write it outside a battle).
- **Readers.** Seven small ROM0 routines (`BattleMonToCurSpecies` and its three siblings, `PlayBattleMonCry` / `PlayEnemyMonCry` / `PlayEnemyMon2Cry`, 88 B) hand a pair to
  `GetMonHeader` / `PlayCry`; the 28 header, cry, name and Pokédex sites of the core, the faint and send-out cries, the critical hit roll, `GetEnemyMonStat`, the Safari
  catch rate, `ChangeMonPic` (two new transient bytes carved from the spare, `wChangeMonPic{Enemy,Player}TurnSpeciesHi`), `IsCryMove`, the Sp. Def of both sides
  (`LoadBattleMonSpDef` reads struct byte 26, `LoadEnemyMonSpDef` the word), the enemy's ability (`CacheBattleAbility`), the gender of both sides in the HUD, the alpha roll,
  the infatuation check and the weight (`IvSpecies`), the held items (`HeldSpeciesOfSide` returns 0 for a species of 256 and above: every caller compares it with a Kanto
  species), the ghost tests (`InitWildBattle`, `PrintBeginningBattleText`, `ItemUseBall`: a 256+ species is never the restless soul), the battle colours' palette ids.
- **Experience.** `GainExperience` takes the word of the mon that gains (`GetPartyMonSpecies16`, `GetStructSpecies16`) for the level cap, the header at a level-up
  and `LearnMoveFromLevelUp` (which hands `wPokedexNum` / `wPokedexNumHi` back: the caller clears the high byte); `GiveCatchExperience` keeps `wPokedexNumHi` too.
  The EV yield and the exp bar were already words (`wEnemyMonSpecies2Hi`, `wBattleMonSpeciesHi`).
- **Mega.** `MegaForms` entries hold the species as a `dw` (so `MEGA_FORM_SIZE` and every offset after it moved by one: the constants and `gen_megas.py` were
  updated, the five tests that read `mega_forms.asm` follow), `MegaTrainers` rows are class, `dw` species, form, `NextMegaFormInBag` compares `d:b`. `ComputeMegaStats`
  takes the high byte in `wCurSpeciesHi` and no longer reloads the species' own header at its end (a second `GetMonHeader` would find the byte consumed): its two callers
  do it with the pair. The Mega of a Kanto species is unchanged; TEST_MON_2 (low byte KANGASKHAN) is not offered KANGASKHAN's form.
- **Catch.** `ItemUseBall` sets `wCurPartySpeciesHi` and `wPokedexNumHi` from the battle's word (the DITTO path was M2 of the (b) review), and sets
  `wCurPartySpeciesHi` again after the Pokédex page, which clears it (found by `b114g2`: without it the caught mon was added with the species of its low byte). The
  Pokédex flags are still the 8-bit code, marked for (e).
- **Debug data.** `data/trainers/parties.asm` has, in the debug ROM only, a YOUNGSTER party after the last one with two test species (30 each).
- **Harness guard.** `GX.guard_species_hi` also checks `wCurOpponentHi` and `wEnemyMonSpecies2Hi` at the overworld loop when no battle is requested or running (the (b) review's M4).

**Not converted, on purpose.** The colour sites that pass the species high byte to `LoadMonColors` (`engine/gfx/shiny.asm`, `color/*`: (g), they are marked, a 256+ species
gets its low byte's colours); the Pokédex seen / owned flags and the page (e); `TryDoWildEncounter` still stores 0 (the wild slots' high bytes `wGrassMonsHi` /
`wWaterMonsHi` are read by (f), which fills them); Rare Candy, stones and the evolution skip (d); the link carries 8 bits (11.6).

**Cost.** ROM0 1,450 to 1,362 B free (floor 300). Battle Core 1,603 to 1,575 B (johto_budget); the pinned bank has 102 B of slack (was 130), the floating
"Moved from Home" absorbs the rest. WRAM: no growth (2 of the 5 spare transient bytes). The battle stack: the deepest path is still 195 B (61 free; `stack_merged.py`).
`species_width.py` baseline 578 to **420** (the checker learned the battle pairs and the struct fields; 50 sites that are 8-bit on purpose carry `; species-lo ok (why)`).

**Tests.** The full suite with `GX_HI_GUARD=1`: 305/305. Updated for the new numbers: `b64_reader_audit`, `b73_struct_audit`, `p1_home_budget` (ROM0 floor 1,300), `b112_parity` and `b912_learnsets` (the debug party lives in `data/trainers/debug_parties.asm`, which they do not parse), `b114a` (the fossil and ghost pictures are shorter than the 64 bytes it compares), `b92_moved_effects` (`wNameListIndex` = `wMonHIndex` is volatile: the exp bar's `GetMonHeader` runs in the frames of the wait). `b114g_battle` (wild, trainer with two 256+ species, player lead / switch / faint / forced switch, level-up that teaches the move of the word's learnset,
exp and EVs of a 256+ species), `b114g2_battle_special` (Transform both ways with animations off so that `ChangeMonPic` draws, a catch into the party, into the box and of a
transformed one, Mega, `MegaTrainers`, held items, link loaders), `b114h_kanto_parity_battle` (the lot11-int release ROM and this one, in parallel, from the same v5 fixture:
337 log entries equal: 180 damage values, 133 battle menus, the level-up and evolution of a Magnemite, 12 wild species including a DITTO, a Mega PIDGEOT, a catch to the box,
3 trainers; the same 1,535 RNG draws). Four mutants (the high byte of `LoadBattleMonFromParty`, of Transform, of the level-up move, the Mega table read by byte) each
fail the tests. Updated: `b46_mega`, `b72_calcstat_golden`, `b74_battle`, `b106c_data`, `b113_mon_colors_data` (they parse `mega_forms.asm`).

**Deviations and what is left.**
1. **No ghost test with a real species:** the test species' low bytes are 1-3, so "a 256+ species whose low byte is MAROWAK" cannot be built in the debug ROM; the three ghost tests
   compare the high byte first and are read, not run.
2. **Stack:** `ChangeMonPic` pushes 2 more bytes (the saved `wBattleMonSpecies2Hi`); the measured deepest path does not go through it.
3. **For (g):** the colour sites of `ApplyBattleMonColors`, `ApplyStatusScreenColors`, `LoadShinyColors` and `ApplyBattleMegaColors` (a form's colours need no species).
   `SetPal_Battle_Common` sets `wCurSpeciesHi` for the two palette id routines already.

#### 11.4 as built: (d)

Sub-step (d) of §2.9: evolution, learnsets, tutor, relearner. Rules and the three base bugs fixed on the way: [species16.md](species16.md#114-d-evolution-learnsets-tutor-relearner).

- **Format.** Evolution entries lead to a species word (`evo_species`: low byte, high byte + 1, so that no byte of an entry is 0 and the six learnset readers that skip to the first 0 byte stay unchanged); entry sizes 4/5/4/5/4. +112 B of data in the release.
- **Engine.** `TryEvolvingMon` without the 256+ skip; level, item, trade, happiness, stat evolutions to and from 256+; the evolution screen's header, cries, names and the palette high byte; the struct's byte 26 follows; learnset at the evolution and at a level-up (the word, cleared after); Pokédex bits below 256 (the rest is (e)); Everstone and Day Care use the same code. Colours of 256+ stay (g).
- **Fixed bugs (base build):** default nicknames never followed an evolution (since 8.0); a Rare Candy taught the move of the last party member's species; vitamins read the low byte's header of a 256+ struct.
- **Debug chain** `data/pokemon/evos_moves_test.asm` (FARFETCHD, `$0101-$0103`), every method both ways. The Kanto release is untouched.
- **Tests:** `b114i`, `b114j`, `b114k` (release parity: the logs are equal but for the two documented differences); `species_width` 420 to 377; ROM0 1,362 B free, no WRAM.
- **Left:** colours (g), Pokédex flags and pages of 256+ (e: `pokedex_gx_pages.asm` reads `wCurPartySpeciesHi` for the evolution page only), wild/trainer data (f), the link (11.6).

#### 11.4 as built: (f)

Sub-step (f) of §2.9: gifts, trades, statics, wild data, generated trainers, the Hall of Fame. Rules and the format of each: [species16.md](species16.md#114-f-gifts-trades-statics-wild-data-generated-trainers-hall-of-fame).

- **Wild format.** Bit 7 of the level byte is the species' high byte (`wild_mon` macro), so the 1,899 Kanto rows are byte for byte what they were; RAM keeps the Gen 1 rows and the high bytes go to `wGrassMonsHi` / `wWaterMonsHi` (persistent, W1). `LoadWildData`, `TryDoWildEncounter`, `RodResponse` and the Pokédex area's reader take the word. Deviation from "a third byte per row": measured cost (+1,899 B, every stride changes) for nothing a Kanto row uses.
- **Statics.** `wCurOpponent` + `wCurOpponentHi` (since (c)); the Kanto statics are marked 8-bit, a 256+ static is a script that sets the pair. `object_event_mon` stays one byte (no spare bit: level and the Pokémon flag fill it).
- **Gifts.** `GivePokemon16` (since (b)), the VM's `givepoke16` (command `$30`), the fossil pair, the starters' `wPlayerStarterHi`; the Game Corner prize list stays Kanto (three bytes).
- **Trades.** 16-byte entries of words; the high bytes live in `wTradedPlayerMonSpeciesHi` / `wTradedEnemyMonSpeciesHi` for the dialogue and are cleared by a wrapper. The code moved out of the full bank `$1C` (as did the healing machine). Pictures, cries, colours (g) and the Pokédex marking (e) are theirs.
- **Generated trainers.** The pool is words, the duplicate test compares words; the random draws are unchanged, so the seeded Kanto parties are identical.
- **Hall of Fame.** Record offset 13 (`HOF_MON_SPECIES_HI`) holds the high byte, `wHoFMonSpeciesHi` is the first spare transient byte; the induction and the League PC pass the word to the picture, types, cry and palette byte. Old records (spare 0) are Kanto species; no migration.
- **Found, left to (e):** `DexRatingsTable` ends at `NUM_POKEMON + 1`: owning a number above it makes the induction crash into data.
- **Tests:** `b114f_wild_fishing`, `b114f_gifts_trades`, `b114f_trainers`, `b114f_hall_of_fame`, `b114f_kanto_parity` (including the base build's save opened by this one); `species_width` 377 to 282; ROM0 1,362 B free (unchanged), no WRAM.

#### 11.4 as built: (g)

Sub-step (g) of §2.9: follower, icons, cries, pictures and colours of a species of 256 and above. Rules and the bug found on the way: [species16.md](species16.md#114-g-follower-icons-cries-pictures-colours).

- **Colours.** The 8 sites of `LoadMonColors` OR the species high byte into `e` bits 5-7 (macro `or_species_hi_into_e`); `LoadShinyColors` takes the high byte in `b`; `SetPal_StatusScreen`, `SetPal_Pokedex`, the party menu and `SetPal_PokemonWholeScreen` hand the word to `DeterminePaletteID`; `LoadIconColors` / `LoadFollowerPalette` look the icon colours up by species slot (the new species follow the egg's row of `FollowerPalettes`). `MonColorsJohto` is generated from the staging palettes (`tools/gx/gen_mon_colors_johto.py` to `data/pokemon/mon_colors_johto.asm`, 94 rows) and included when `NUM_NEW_SPECIES` is 94 (Lot 13 flips it).
- **Follower.** `wFollowerTilesSpeciesHi` is set with the species, the lead is compared as a word every frame, the views come from `GetFollowerViewPointer` with the high byte, the talk script plays the word's cry.
- **Trade animation.** Both clocks: the names, numbers (a word, printed through `wSpecies16Tmp`), pictures, cries and the moving icon of each side take the traded pair's high bytes; the last spare transient byte became `wTradeAnimExternalClock` (which gameboy shows which mon).
- **Pictures, cries.** The lookups were already word-aware after (a)-(d); (g) closed the callers that remained: the trade animation, the Pokédex side menu's cry, the follower's.
- **Bug fixed on the way.** The whole-screen palette command (`SetPal_PokemonWholeScreen`) overwrites and consumes `wCurSpeciesHi`: a caller sets it **after** the command, before `GetMonHeader` (`Trade_LoadMonSprite` did it before: the picture of a 256+ species was its low byte's; found by `b114g_scenes`).
- **Tests:** `species16/b114g_follower_icons`, `b114g_screens`, `b114g_scenes`, `b114g_kanto_parity` (67 log entries equal to the build before), `b114g_johto_colors`; `species_width` 377 to 298, ROM0 1,362 B free (unchanged), Battle Core 1,572 B, one transient byte used.
- **Left:** the Hall of Fame and league PC (f) must set `wWholeScreenPaletteMonSpeciesHi` with the species and `wCurSpeciesHi` after the palette command; Pokédex numbers printed as words (e); `FollowerPalettes` and the other Johto tables are Lot 13's.

#### 11.5 as built

Step 11.5: 9-bit moves, I1 and the machines of a v5 file. The convention, the register rules and the flows are in [moves16.md](moves16.md); the as-built
numbers and decisions are here. Tests: `tools/gx/tests/moves16/` (`b115a` to `b115f`).

- **Move ids.** Low byte + high bit in struct byte 25 bits 4-7; the single variables got `*Hi` companions in W1's range (16 B: `wGXMoveReserve`, + `wMoveArgHi`
  and `wMoveSpare`, the 28 B behind them keep the battle state of the 70 moves for Lot 13; the Reminder's list of new moves overlays their first 15 bytes outside
  a battle). The checker `move_width.py` went **395 to 0** (the rule of the new ids is in it: a constant above `LAST_NEW_MOVE_LOW` is not a site; a site that is
  8 bits on purpose carries `; move-lo ok (why)`, about 130 of them), and the baseline is 0.
- **Deviation 1: the new moves are `$101-$146`, not `$100-$145`.** A move whose low byte is 0 would read as an empty slot in every move list (`and a` on the low byte
  ends them: the FIGHT menu's marks, the enemy's pick, `WriteMonMoves`, the learn code); `$100` stays "never a move" as `$0100` is never a species. Nothing named the
  range yet; `save-v6-plan.md` and the freeze test were updated.
- **Deviation 2: the packed high bits are in the layout of byte 25 (bits 4-7)**, not bits 0-3 as the plan said: a struct copies in and out with one byte and a mask.
- **Data.** `Moves` is followed by `NewMoves` (same bank: the ROM0 helpers read both with `BANK(Moves)`), `MoveNames` by `NewMoveNames` (name list type 3, in a bank of its
  own because bank `$2C` is full), `SpecialMoveFlags` by `NewSpecialMoveFlags`. A new move's row holds an **existing animation** in byte 0 (`GetMoveAnimation`); the
  loaded row's first byte becomes the move's low byte, so `wPlayerMoveNum` is always the id. The release has none of the 70 (Lot 13); the debug ROM has a clone row of the
  Kanto moves 1-70 for each (`ESSAI01-70`) and TEST_MON_1's learnset teaches three at levels 98-100.
- **Engine.** All sites of the 395 are converted or marked: the battle (selection, AI, execution, Mirror Move, Mimic, Transform, Disable, Struggle, Metronome, PP,
  Counter / priority / fixed-damage compares, the abilities through `AbilityMoveId` / `IvMoveId`), learning (`LearnMove`, the forget menu, `WriteMonMoves` with bit 7 of the
  level byte, `LearnMoveFromLevelUp`), the Move Reminder (entries `$F0+k`), the Deleter, PP Up / Ether / the Pokémon Center, the status screen, the field moves (a new move
  is never CUT) and the HM tests, breeding (new moves are not passed on) and the Day Care's repair, the generated and record trainers. **Not converted on purpose:** the
  tutor, the machines and the field moves are Kanto-id only; Metronome draws below `$100`; the abilities do not rate a move of 256+; `MoveFlags` has no row for one.
- **Link: every move of 256+ is refused for every partner** (`LinkMovesUnknown`, with the name in the text) until 11.6 writes payload byte 5; the shared maximum stays `$C5`.
- **I1 done.** The floors are an own list (`FLOOR_*` 1-14, `FloorNames`, `ELEVATORLISTMENU`, `GetFloorName`); 34 item ids (`$A2-$C3`) are free; `KeyItemFlags` covers every id below `HM01`.
- **Machines.** `MigrateMachinesToBits` moves the machines of an old bag and PC box into the bits at every load (idempotent, no version gate; real 9.0 saves in
  `b115d`). *Lot 15d: gated by the v7 stamp, `b15d_save_v7`.*
- **Deviation 3: the 55 machine item ids are NOT retired** (*retired in Lot 15d*). A data site that names a machine is one byte, so a machine-typed form needs a second byte or a mode: the
  gift scripts (`lb bc, ITEM_MACHINE, tmnum` would do), the 30 ground balls (a map table), the mart and the prizes (a machine list mode), `GetItemName` / price /
  `AddItemToInventory` and the TM case list (a mode flag in the list menu). Measured at 157 lines in 70 files and 12 code areas, with no way to test the
  lists mode cheaply; the migration above is what makes it safe to do later in one step, and the plan's fallback (34 ids for Johto's items) holds until then.
- **Room.** ROM0 1,362 to 864 B free (floor 300): the helpers (`home/moves16.asm`, a floating ROM0 section because the Home window below `$1665` is full); Battle Core 1,572 to
  1,236 B; WRAM: none (the 44 B were reserved); HRAM: none. The release ROM grew by the code only.
- **Risky spots for the review.** `WriteMonMoves` (stack discipline at `.writeMoveToSlot2`: the destination is the stack top on both paths), `SwapMoveHiBits` /
  `DeleteMoveSlot` / `CompactHiBits` (bit juggling, model-tested), `ReadMove` (the slot is derived from the caller's loop counter `b`), the Reminder remap (14 entries,
  `GetMoveName` remaps any id `>= $F0`), `GetMaxPP` (the source is read by `wMonDataLocation`), the stack depth of the battle (`ReadMove`, Mimic: not re-measured).

#### 11.6 as built

Step 11.6: the rest of save v6, link v6 and the fixtures. The reasoning and the deviations are in [save-v6-plan.md](save-v6-plan.md#as-built-in-116) and [link-protocol.md](link-protocol.md#link-v6-110);
this is the summary. Tests: `save-compat/b116_save_v6.py`, `natures/b116_link_unit.py`, `link-v6/b116_link_pair.py`, with the older save and link tests following the new layout.

- **Save.** The Johto block (`sGXJohto` `$b6fe`, `GX_JOHTO_SIZE` 256, kept twice with a checksum, valid by its format byte): built by every load that does not find one (idempotent, a v5 file just
  migrated, a v6 file of lot11-int, a file tailed with `$FF`), recovered from the play copy when the saved one is bad (a cut inside the copy, a bad checksum), emptied only when both copies are ill formed,
  made new by New Game, saved right after the PC block. 12.3's `GXJOHTO_PLAY` is now asserted equal to `sGXJohto`. The dex extension needs no write (zero in every older file). The downgrade rule is the
  version check that exists (a future stamp is refused untouched).
- **Link.** Entry byte 4 = (move bits << 3) | species high byte; extension block `n = 7` (bytes 5 and 6: the highest species and move above `$FF`, minus `$FF`; the release says 0 and 0 until Lot 13,
  the debug ROM 4 and `$47`); shared bounds in `wLinkSharedLastSpeciesHi` / `wLinkSharedLastMoveHi` (min of both builds, 0 without an `n >= 7` partner); the guards (`LinkBigSpeciesUnknown`,
  `LinkMovesUnknown`) in the trade and the Colosseum; received structs bounded (`LinkBoundBigIds`); our own party restored whole for every partner; `InitMonGXBytes` keeps byte 26 and the move bits for a cable
  Pokémon; the attendant's refusal removed (`PartyHasBigSpecies`, its text).
- **Review fixes (2026-12-04), details in [save-v6-plan.md](save-v6-plan.md#as-built-in-116).** I1 the link trade animation of a 256+ species (`TradeCenter_Trade` sets both `wTraded*SpeciesHi`; pair test asserts picture, cry and
  name on both Game Boys); I2 the stamp rule (the first release that writes anything 11.0 cannot read stamps v7 by an identity migration; a line in every release checklist, 11.7 included); M1 `MigrateToV6` zeroes both Johto
  format bytes; M2 `InvalidateGXJohtoSaved` right after `SaveMainData` (the old comment's window was wrong, the real one was about 2.4 ms); M3 low byte 0 is no id in the three link guards; M5 documented.
- **Deviation 1: `n = 7`, not 6.** 10.0 sent the data level at payload byte 4, so the plan's bytes 4 and 5 would have been read by a 10.0 as a data level (0 in the release: Gen 1 data, another battle).
- **Deviation 2: the Johto block is built by the load (`LoadGXJohto`), not inside `MigrateToV6`**, and saved right after the PC block (not last): see the save plan.
- **Not done: the Ghost id before the exchange.** `EncodeLinkParty` runs before any byte is exchanged and the stock random list tells Red from 9.0.1 and older GX no better than before (analysis in the link page).
  The known limit stays.
- **Fixtures.** `fixtures/v6/v6_lot11int_pc50` (a real lot11-int v6 file, no Johto block) and `v6_gx110_fullbox` (267 Pokémon, debug ROM); the v3 (6.8, 6.9), v4 (7.0, 8.0), v5 (9.0, 9.0.1, 10.0) ones go
  through the same model byte for byte (`b111_v6_migration`), power cut and downgrade tests unchanged but for the new block. Two emulated Game Boys: 11.0 with 11.0 (a trade and a battle with a 256+ species
  and moves), and 11.0 against the real 10.0, 9.0.1, 8.0 and pret's Red (refusals).
- **Room.** ROM0 572 B free (was 559); WRAM: 1 B of the W1 species range (the spare) named; HRAM none; the link bank grew by about 190 B (the guards, `LinkBoundBigIds`) and lost the 28-byte zeroing loop and the
  attendant's check; SRAM bank 1: 513 B from `$b6fe`, 1,793 B free from `$b8ff`.
- **Risky spots for the review.** (1) `SaveGXJohto` / `LoadGXJohto`: the order of the three stores (format byte 0, 255 bytes, format byte, checksum), `jp CloseGXExtSRAM` (SRAM left open would break the RTC),
  `LoadGXJohto` running on every load including a migrated one (after the commit). (2) `DecodeLinkMon`'s byte 25 / 26 composition (a nibble shifted by `add a`, the ball masked before the nibble is ORed in) and `FinishLinkMon`'s
  ball check (the whole byte 25 used to be compared with `NUM_BALL_CODES`: now only its low nibble). (3) `LinkBoundBigIds` (the trusted path skips it; a move bit is kept only if `bound > low`), `LinkMovesUnknown`'s
  carry (fixed: the `srl d` left a carry on the known-big path) and `LinkBigSpeciesUnknown`. (4) `FindLinkExtension`: `c` holds the data level across the bounds read, `n >= 7` only. (5) `InitMonGXBytes` for
  `NEW_MON_LINK` no longer writes byte 26. (6) The `Hi` bytes shared with W1's transient range are cleared by `EncodeLinkParty`, not by a load only. (7) The wire still carries our party's low bytes to an older
  partner (its trade list shows another species for a 256+ one; it cannot pick it, and our side refuses the pick, but the old partner never learns).

#### 11.4 as built: (e)

Sub-step (e) of §2.9: the Pokédex. Rules, routines and tests: [species16.md](species16.md#114-e-the-pokédex). Reused: the consume-and-clear
convention, `GetTableEntry16` and the dense dex-number arithmetic of (a). pokered-template (`SeekToSpeciesByte`, `AddToPokedex`, a 16-bit
`wMonDexNumber`) solves the same problem with flat bit arrays grown in WRAM; here the Main Data arrays are frozen by the v5 layout, so the
second range lives in the GX block's SRAM (nothing lifted: the shape of the code differs).

- **Flags.** Numbers 1-200 stay in `wPokedexOwned` / `wPokedexSeen`; 201-296 are the 12 + 12 bytes `sGXDexOwnedExt` / `sGXDexSeenExt` of the GX block
  (`$b56b` / `$b577`, [save-v6-plan.md](save-v6-plan.md)). `DexFlagAction` / `DexFlagActionNum` (ROM0 section "Dex Flags ROM0": the Home section is full)
  are the only path: wild battle, `AddPartyMon`, box, gift, hatch, evolution, capture, `DisplayPokedex`, the enemy HUD ball, the egg's flag restore.
- **Debug boundary.** `DEX_WRAM_FLAGS` is 195 in the debug ROM so that TEST_MON_3 (#196) is a flag of the SRAM range and the flows test both ranges; the
  release has 200. The harness reads flags through `GX.dex_flag`.
- **List.** 16-bit offset and highest-seen number (two bytes added inside the 1-byte union of `wDexMaxSeenMon`, no WRAM), 16-bit scroll arithmetic, the
  number printed through `wSpecies16Tmp`, the species word kept in `wCurPartySpecies` / `Hi` while the side menu waits (so `wPokedexNumHi` is 0 under
  every menu), INFO / CRY / AREA from it. The entry and the GX pages take the word (the base stats header and the Sp. Def lookup had not).
- **Counts.** `CountDexFlags` (16 bits), `CountDexOwnedSat` for the thresholds, the rating's counts are words in the WRAM union of the Hall of Fame
  (the text prints 2 bytes), the table is capped (owned count at 254, last row `$ff`), the CONTINUE box loads the saved copy of the GX block first.
- **Deviations.** (1) The brief's "flags 201-296: find where save-v6-plan.md puts them": there, SRAM bank 1, not WRAM; every access opens and closes SRAM
  (the rule of the GX accessors). (2) A glitch species whose number is above 200 no longer writes flags past the WRAM arrays (the old 8-bit code wrote
  bits into the bytes after them): a documented difference of the Kanto parity test, never reached by a real species. (3) `SavePartyAndDexData`
  (the trade's partial save) does not carry the second range, so the Cable Club calls the new `SaveGXDexExt` after it (one more power-cut window, species16.md). (4) The area screen of a 256+ species lists the
  maps of its low byte until (f).
- **Tests.** `b114e_dex_flags`, `b114e_dex_flows`, `b114e_dex_saves`, `b114e_kanto_parity_dex`; `species_width` 377 to 353; ROM0 1,128 B free
  (1,362 before), no WRAM, no HRAM.
- **Left.** The area list of 256+ species (f), the colours of the pages' pictures (g), the link trade of a number above 255 (11.6).

### 5.3 Lot 12: Engine II, invisible (no release; feeds 14.0)

| # | Step | Tests | Review | Lane |
|---|---|---|---|---|
| 12.0 (**done**, [as built](#120-as-built)) | **Johto map header v2 spec**: object flags and scripts, coord and bg events, scenes, callbacks, region tables, the gateway table, per-map sprite lists. The spec: [johto-map-header-v2.md](johto-map-header-v2.md) | `johto/b120_header_v2.py` (the spec's numbers and listings against pokecrystal) | Opus xhigh | none |
| 12.1 (**done**, [as built](#121-as-built)) | **Regions, complete**: every map-indexed table, Fly, Teleport, Dig, Escape Rope; **blackout with the saved region byte** (the nurse sets map and region together); the audit of the 82 `wCurMap` readers in 36 files; the CONTINUE guard of 10.2 routed through the region tables | region test folder; Kanto full suite unchanged | Opus xhigh | A |
| 12.2 (**done**, [as built](#122-as-built)) | **T1 in production**: the renderer of spike 10.5e as real code (attribute map in WRAM bank 2, bank-1 tiles at VRAM1 `$9000`, text-box precompute), **tileset reload at a connection** (`johto` to `johto_modern`: Routes 33 and 34, Azalea, Goldenrod), animated tiles per tileset, the **passable range check behind one hook** (the renumbering makes the passable ids contiguous, so 31 Johto lists do not cost 150-400 B of ROM0), the collision classes of §3.4 (ice, whirlpool, waterfall, pits, ledges, headbutt, Rock Smash) | VRAM read-back tests on every screen that touches the BG map, at 30 and 60 fps; frame-by-frame captures across each connection; `vblank_meter.py` | Opus xhigh | B |
| 12.3 (**done**, [as built](#123-as-built)) | **Full VM** (about 110 commands; the ladder of 10.5c reaches 88 % of scripts with about 25 more), std scripts (nurse, mart, PC, bookshelves), object visibility by event, coord and bg events, scenes, callbacks, movement conversion | one test per command; nurse, mart and PC in Johto | Opus xhigh | C |
| 12.4 (**done**, [as built](#124-as-built)) | **Converter T1-R complete**: all maps, the tile **renumbering for per-tile collision** built for all 35 tilesets (pins, roofs, joint numbering across connections), events, scripts, French text (charmap mapping, `check_text.py`), wild data by time of day, trainers, items, event allocation. Everything assembles into the debug ROM, and nothing is reachable in the release ROM. **Fallback**: B's quadrant collision (about 8-10 hook sites, 0.3-0.5 KiB) for any tileset where the renumbering fails | assemble-all; `check_text` 0 lines too wide; the 10.5b scripted walk (game collision against Crystal's class, every cell) on all maps; random-walk smoke test (no crash, no warp into void) | Opus high | C |
| 12.5 (**done**, [as built](#125-and-126-as-built)) | **Johto badge byte** (W4), trainer card page 2, badge gating, Johto town map, Fly and landmarks | badge and Fly tests, trainer card sheet | Opus high | A |
| 12.6 (**done**, [as built](#125-and-126-as-built)) | **Johto palettes**: Crystal's rows by environment and period for Johto, **Crystal's indoor colour 0** for Johto interiors (Kanto unchanged), roofs by map group | contact sheets by period | Opus high | B |

**Conflicts.**
- Lanes A and C both extend map loading. 12.0 fixes the interface first: A owns `home/overworld.asm`, and C adds new
  files only.
- B now owns `color/` changes for T1 (12.2, 12.6); every later colour feature is tested in both regions.
- Lot 13 (species data) runs in parallel once 11.0 has shipped. It touches `data/pokemon/` and `gfx/pokemon/`, so it
  does not conflict with Lot 12.

#### 12.2 as built

Full page: [t1-renderer.md](t1-renderer.md). The renderer of spike 10.5e as production code (attribute map in WRAM bank 2,
bank-1 tiles, text-box precompute), 32 renumbered tilesets from `tools/gx/crystal_import/t1.py`, the reload at a connection,
animated tiles, the passable window, class bands and Johto ledges. Six Crystal maps (Routes 32-35, Azalea, Goldenrod) are in the
debug ROM for the tests; the tilesets and rows are debug-only until Lot 14, the code is in every build.

- **Deviations.** (1) No "one hook" for passability: the renumbering puts passable numbers last, so `wTilesetCollisionPtr` is a
  window on a 17-byte identity list in ROM0 and the seven readers need no change. (2) Ice sliding, pits, waterfall and whirlpool
  movement, headbutt and Rock Smash are **not wired**: their classes are in the band tables and `JohtoT1TileClass` answers them
  (tested on every cell of the six maps), but no debug map holds them and the field-move scripts are Lot 15's; ledges are wired
  and tested. (3) 32 tilesets, not 35 (the ones region-1 maps use). (4) `Move Names` left pinned bank `$2C`: the colour bank
  overflowed by 477 B.
- **Fixed on the way.** The debug ROM did not link at the base (`NewBarkTownElmsLabSignText` defined twice: the VM test's copy
  renamed); a connection is not a warp (`wDestinationWarpID = $ff`); `hPreviousTileset` is a scratch byte outside `LoadMapHeader`.
- **Left for 12.4 / 12.6.** Roofs by map attribute (a sparse list now), all 224 maps, Crystal's periods and roof nights for
  Johto, the water-palette cycle. Lane A: the debug region tables take one macro line each (`data/maps/johto/t1_maps.inc`).

#### 12.0 as built

Docs and a report-only tool; no ROM change. The spec is [johto-map-header-v2.md](johto-map-header-v2.md); its §17 says what
12.1-12.6 build from it. `tools/gx/crystal_import/header_v2.py` measures every Crystal construct of the region-1 maps against
the v2 layout, writes any map out in it (`--emit`) and proves the limits (`--check`); `tools/gx/tests/johto/b120_header_v2.py`
pins the spec's numbers and checks that its three listings (New Bark, Azalea, Ecruteak) are the tool's output.

**The format in one paragraph.** A Johto map keeps pokered's header (10 B + 11 B a connection) and pokered's object data
(warps, arrival table, 6-byte objects), so `LoadMapHeader`, the WRAM tables and the CONTINUE refresh of 10.2 work unchanged:
0 B of WRAM0, 0 B of ROM0 for parsing. The header's text-pointer field points to an events block with Crystal's layouts:
8 B per object (script, event flag, palette and type, radius, sight or time, movement kind), scene scripts, callbacks, coord and
bg events, read from ROM. Per-object runtime state lives in the 5 spare bytes of the saved sprite state. Region tables (bank,
header, song, 4 bytes of attributes) are indexed by the region-1 id.

**Measured, for Lot 12** (224 maps, pokecrystal `96e5274`): at most 15 objects and 32 warps (after one dead warp), 31 bg events,
30 coord events; 52 maps with scenes for 56 slots; 926 event flags referenced for 2,003 free bits; 92 engine flags (39 parked with
the phone); 89 pictures, 14 walking and 5 still VRAM slots needed region-wide for 17 and 6 available with VRAM bank 1; map
structures 31,025 B (Crystal's 28,094 B), about +3.9 KiB with the sprite lists: the central margin goes from 209.0 to about
205 KiB.

**Deviations from the plan's text and findings** (each argued in the spec):
1. **224 region-1 maps, not 218 or 223**: Crystal's Victory Road Gate is GX's Route 22 hub (a Kanto map since 10.2), and the
   Route 40 gate and Battle Tower Outside join (the 10.6 decision draws them).
2. **Johto tileset ids are appended to GX's** (from 24), not aliased like map ids: the 43 `wCurMapTileset` readers then need no
   region check, and 10.5b's bit-7 trick in `LoadTilesetPalette` retires.
3. **Visibility is read at load, after the `OBJECTS` callback**, then changed only by `appear` / `disappear`, not tested live:
   44 Johto scripts write a visible object's flag without hiding it and rely on Crystal's timing.
4. **Bg and coord events stay in ROM**, not in pokered's sign table: the Game Corner has 31 bg events for 16 slots.
5. **Ecruteak Gym has 33 warps** for 32 saved slots: its warp 8 stands on a floor cell, never fires in Crystal and is named by
   nothing, so the converter drops it. 17 warps lead to places GX does not have (Pokémon Center 2F, Magnet Train, S.S. Aqua,
   Battle Tower inside, the mobile room); 5 are gateways (Routes 26 and 28 to the hub, the Indigo lobby, the Hall of Fame).
6. **Coord events fire when a step ends on the cell**, never on arrival by a warp or on CONTINUE (Crystal's `EnterMap`): 10.5c's
   cell memory is set to the arrival cell at every map setup.
7. **Sprite lists include the neighbours' pictures** (pokered and Crystal never load sprite tiles at a connection): up to 12
   walking and 5 still pictures, so VRAM bank 1's free `$8180-$8fff` becomes 8 more walking and 4 more still slots, with one slot
   per picture region-wide. Sprite ids past `$80` need a wider index in `LoadMapSpriteTilePatterns` (12.3).
8. **The follower's object palette 6 is Crystal's fruit-tree palette**: on the 17 maps that need it, the follower takes palette 7
   (recommended, Q5). Other open questions (Pokémon Center 2F, the train and the ship, decorations, parked phone flags, Johto
   item-ball TMs) are listed in the spec's §18.
9. `EVENT_BEAT_ELITE_FOUR`, `EVENT_GOT_BICYCLE`, `EVENT_GOT_ITEMFINDER` and `EVENT_MET_BILL` exist in GX with another meaning:
   Johto's become `EVENT_JOHTO_*`. Crystal's new-game initializer sets 104 Johto flags; GX runs it once behind
   `EVENT_JOHTO_EVENTS_INIT`, at the first map setup in Johto, so 9.0-era saves get it too.

#### 12.1 as built

Debug ROM only (the release ROM is byte-identical, ROM0 1,362 B free; debug ROM0 103 B, WRAM 0 B). Design, tables, audit and
tests: [regions.md](regions.md#121-regions-complete-as-built). In one paragraph: the heal point is a (region, map) pair
(`wLastBlackoutRegion`, the unnamed byte at `$d722`, set with the map by `SetLastBlackoutMap`); blackout, Teleport, Dig and
Escape Rope go to its region through `Region1FlyWarpDataPtr` (a point region 1 lacks goes to Pallet Town); Fly, Teleport,
Dig, Escape Rope, the bike, the dungeon transition and the encounter test read the map's environment in
`Region1MapAttributes` (Crystal's rules); the 92 readers of `wCurMap` are each `ld_kanto_map` (40, `NO_KANTO_MAP` in region 1),
region-aware (44) or Kanto-only with a reason (8), enforced by `tools/gx/region_audit.py` in `make check`; the CONTINUE guard
sends a lost map to the heal point through its region's tables (then Red's house) and resets `wLastMap`.

**Deviations and findings.**
1. **The audit found 92 readers in 40 files**, not 82 in 36 (10.2 to 11.4 added some); they are all converted or tagged.
2. **A readers-only audit is not enough**: `WarpFound2` compares the destination id (`hWarpDestinationMap`) with
   `ROCK_TUNNEL_1F`, which no `wCurMap` read shows; the sweep looked for every Kanto-id compare after a map-id load.
3. **`ld_kanto_map` is a `call` in the debug ROM** (3 B, the size of the load it replaces) instead of a hook (2 B but
   a trampoline through a bank switch, and wrong where the WRAM bank is not 1): `GetKantoMap` is 10 B of ROM0, the sites cost 0.
4. **No Johto connection is crossed** in 12.1's tests: none of the four debug maps has one that can be walked; 12.4's real
   routes do. A connection never writes `wCurRegion` (a test pins the writers).
5. **Fly into Johto** and Johto fly points stay 12.5's; Fly from Johto lands on Kanto's list, and the town map shows the
   player at the Route 22 end of Kanto's map.
6. **`wLastMap` is reset by the CONTINUE fallback in the debug ROM only**, so the release bytes stay unchanged; 14.0 removes
   the conditional (the latent Kanto case: a lost map that falls back to Red's house read a stale `wLastMap`).
7. The tests rewrite the environment byte of a map in the ROM image (PyBoy allows it) to cover CAVE, GATE and DUNGEON: the
   debug maps are a town and three buildings.
8. **Risky spots for the review**: the order in `PrepareForSpecialWarp` (the region is set inside `LoadSpecialWarpData`, before
   `LoadTilesetHeader` reads the tileset row, and the follower reset compares the region before and after); `RegionFlyWarpCopy`
   is a farcall (`d` carries the map id); the colour sites read `wCurRegion` in the WRAM bank-1 window beside `wCurMap`;
   `jp` instead of `jr` in `LoadSpecialWarpData` (the new code pushed two targets out of range).

#### 12.3 as built

The full script VM and the events of a Johto map, in the debug ROM (the release is byte-identical). The page is [script-vm.md](script-vm.md#lot-123-the-full-vm-and-the-events-of-a-johto-map-as-built);
in short: **112 opcodes** (the plan said about 110), std scripts (nurse, shelves, signs, PC, item ball, trainers, fruit trees; the phone, radio and
story ones are parked), `pokemart`, object visibility by event flag (the hidden bit in the sprite state's spare bytes, read at load after the OBJECTS
callback), coord events at the end of a step, bg events (READ, directional, hidden item, IFSET / IFNOTSET), scenes (slots in the Johto block's SRAM
play copy, a cache in WRAM), the four callbacks of the spec at the points of its §2, trainer talk and sight, Crystal's movement bytes, the engine flag
table (162 flags, generated from pokecrystal), `EVENT_JOHTO_EVENTS_INIT` and the four `EVENT_JOHTO_*` renames. Cost: 5 hook sites in HOME (about 20 B of
ROM0, debug only), 6.2 KB of the VM section and 1.3 KB of std scripts in floating banks, 0 B of WRAM.

**Deviations.** (1) The sprite lists and bank-1 VRAM slots of 12.0 §10 are not built (they belong with the renderer and 12.4's lists). (2) The Johto
block is 11.6's, which has not landed at this base: the accessors use its planned play-copy address and the tests initialise it. (3) 13 event bits
named (the spec's dry run says 1,990 free). (4) `setmapscene` takes a scene slot, `jumpstd` a byte, species arguments words. (5) `follow` /
`stopfollow`, `catchtutorial`, the menu headers, `trade`, `giveegg`, `elevator`, `pokepic` are not in the VM (the converter reports them). (6) Can-lose
battles and `warp MAP, x, y` keep 10.5c's behaviour. (7) The nurse leaves the Kanto heal point alone in region 1 until 12.1's region byte.

**For 12.4 and the review.** The converter writes `johto_map_header`, `johto_object_event`, `coord_event`, `johto_bg_event`, `johto_trainer` lines
(`macros/scripts/johto_maps.asm`), the `EVENT_*` allocation (the 8 temporary ones and 5 more are already named), `data/johto/initial_events.asm`,
`marts.asm` and `fruit_trees.asm`. Risky spots: `GXMapBank` clobbers `bc`; a text after `text_ram` needs `text_start`; the tick of a region-1 map must wait
for the loaded header (`wCurMap` changes at the start of a warp); callbacks save and restore the 22 VM bytes on the stack.

#### 12.5 and 12.6 as built

Debug ROM only (the release ROM is byte-identical to the base). The page is [johto-town-map.md](johto-town-map.md). In short: Johto badges
gate the field moves in region 1 by Crystal's rules (`GetFieldBadges`, 40 B of ROM0); the Town Map and the Fly menu have a Johto page
(Crystal's tiles, 46 landmarks with the official French names, 12 fly points, 13 spawn points as fly warps and heal points) and a Kanto page,
LEFT/RIGHT between them; Fly goes Johto to Kanto and back (`BIT_FLY_TO_JOHTO`); the trainer card has a second page of Johto badges;
Johto's palettes are Crystal's rows by environment and period (morning, day, night, the fixed modes, the special tilesets, roofs by
group), with the 10.6b fade following Johto's AUTO maps. Tests: `b125_badges`, `b125_fly`, `b125_townmap`, `b126_palettes`.

- **Deviations.** (1) Trainer card badges are background tiles in GX's card layout, not Crystal's flashing sprites. (2) The water-palette
  cycle is not built (not cheap: the animation program moves tiles, not colours). (3) Whirlpool and Waterfall gating exists
  (`BIT_FIELD_WHIRLPOOL/WATERFALL`) but their field moves are Lot 15's. (4) Johto's stat boosts and obedience by badge are not ported.
  (5) The Pokedex area page and the map-name sign are still Kanto-only / absent.
- **Room.** ROM0 debug 367 B free (40 B), WRAM bank 2 +4 B (`W2_T1MapAttr`, `W2_T1PalDst`, `W2_T1PalSrc`), no WRAM0, no HRAM; one unused bit of
  `wStatusFlags7`. Bank `$1C` was full to its pinned sections: the 896 B of place names moved to their own section in the same bank in the
  debug ROM. `JohtoT1Palettes` (1.8 KB) is replaced by `JohtoBgRows` + `JohtoEnvColors` (about 0.5 KB).
- **Found on the way.** The base's debug ROM did not link (`MartSignText` defined twice: the Johto copy is `JohtoMartSignText`). A `farcall`
  returns with `a` clobbered, so a helper that answers in `a` and is called with `hl` live must be in ROM0. A full screen drawn over a
  Johto map must stop the tile animations and reload the tile patterns on exit. A global suspension of `W2_T1Active` broke the
  evolution's return; only the town map and the trainer card suspend it.
- **Risky spots for the review.** `_RunPaletteCommand` (the two `cp`/`call z, GXT1Suspend`), `JohtoT1LoadPalettes` (no stack while bank 2 is
  mapped; scratch bytes `W2_T1Tmp`, `W2_T1PalDst`, `W2_T1PalSrc`), `IsTintedMap` (bank 2 window, flags), `LoadSpecialWarpData` (the Fly bit
  read before `.usedFlyWarp`), `ReloadTilesetTilePatterns` at every exit of the Johto pages.

#### 12.4 as built

The converter of all 224 region-1 maps, in the debug ROM only (the release ROM is byte-identical to the base). The page is
[johto-converter.md](johto-converter.md); in short: `tools/gx/crystal_import/r1*.py` writes, for every map, its header and object data in the
v2 layout, the events block, the scripts (Crystal's lines through the VM's macros), the official French text (found by label in
pokecrystal-mobile-fra, bottom lines re-wrapped to the 17 tiles of GX's arrow), movements and `.blk`; and the region tables, gateways,
scene slots, the event allocation (914 names, `data/johto/event_allocation.json`), the marts, fruit trees and new-game events, the wild
data by period, the trainers' parties, the outdoor sprite sets and the one table of placeholder names (`constants/johto_aliases.asm`).
`GXJ_TEST_A` / `GXJ_TEST_B` are ids 224 and 225.

- **Collision (the plan's renumbering).** 12.2's renumbering already covers the 32 tilesets, so 12.4 added nothing to it except a fact the
  scripted walk could not see: Crystal's `GetCoordTileCollision` answers "wall" for **block id 0** whatever the tileset's table says (the border
  of most maps, and the void inside some). `Crystal(block0_wall=True)` applies it for the T1 pipeline; without it the player walked out of
  gate maps. The quadrant fallback of B was not needed. The scripted walk compares the engine's verdict with Crystal's class on every cell of
  the 224 maps (`b124_walk`); the random walk found no crash and no warp into the void.
- **Engine and tileset fixes the real maps needed** (debug only): `RegionHeaderHook` doubled the map id in 8 bits; `LoadTilesetHeader` computed
  `tileset * 12` with one carry (ids reach 55 now); the door, warp and counter tiles of the Johto tilesets (no door of a T1 map fired, no nurse
  could be talked to); an NPC that starts off screen was hidden for good by `CheckSpriteAvailability` on a T1 map.
- **One map = one bank.** Each map is a section of its own; the two blocks Crystal shares between maps are copied into the map that names them.
  `GXRegion` no longer looks for a Kanto-style header (no such map is left).
- **Deviations.** Trainer classes: Johto's were mapped to the nearest GX class (332 parties appended after the Kanto ones); **replaced by real classes in Lot 14t** ([johto-trainers.md](johto-trainers.md): 53 classes appended from `$32`, Crystal pictures in two new sections, palettes, AI, named party numbers, `PARTY_MOVES_HI`; status: done). Species, moves, items,
  songs and pictures are placeholder aliases until 13a / 14. TMs and HMs are `POTION` (Q8). Wild data and the sprite lists have no engine
  side yet (Lot 14). Outdoor maps take an existing pokered sprite set, with 65 objects redrawn with a picture of it (the sets table sits in the
  full pinned bank 5). 25 texts have no French counterpart upstream and keep Crystal's English. 91 kinds of unsupported item, 242 uses, are listed
  by the converter (`follow` / `stopfollow`, the menu headers, `trade`, `giveegg`, `elevator`, `pokepic`, `catchtutorial`, 67 `special` routines).
- **Tests** (`tools/gx/tests/johto/`): `b124_converter`, `b124_walk`, `b124_scripts`. The 12.1 to 12.3 tests that named the old debug maps were
  re-pointed at Route 26 and the converted maps (`region_tools`, `gxvm_session`: the hub's east door is `GATEWAY_TO_ROUTE_26`).
- **Space.** Debug ROM, 2 MB: the converted data is 262,963 B of ROMX in 229 sections (the 224 maps 250 KB); ROMX free 782,891 B before,
  520,877 B after (508.7 KiB); ROM0 410 B free (unchanged: no ROM0 code). Release: ROM0 572 B and ROMX 951,699 B free, byte-identical (SHA-1
  `3743fdb5...`). `johto_budget`: central margin 194.9 KiB, worst case 76.3 KiB.

#### 12.5 (Lot 14 prep, "14v"): the VM's stubbed commands, as built (debug ROM only; the release is byte-identical)

12.4 left 91 kinds / 242 uses as no-op stubs. 14v writes the commands the Lot 14 maps reach and parks the rest on purpose; the commands, the specials,
the state (2 B from the v6 persistent reserve), the deviations and the tests are in [script-vm.md](script-vm.md) "Lot 14v". Now: `follow` /
`stopfollow`, the menu headers (`loadmenu`, `verticalmenu`, `_2dmenu`, `closewindow`), `trade`, `giveegg`, `elevator`, `pokepic`, `catchtutorial`,
`checkpoke`, `verbosegiveitemvar` and 11 specials; the converter takes the official French menus and Crystal's real small constants
([johto-converter.md](johto-converter.md)). Left: 12 stubbed uses (4 kinds: stone and command-queue tables, `credits`, none in a Lot 14 map), 6
unsupported lines, 74 parked special uses (`b14v_stubs` prints them per map). Room: VM section 6.9 -> 8.5 KB, ROM0 0 B. Status: done (the rest
of the Johto maps' commands wait for their lots: Kurt's Apricorns, the Move Tutor and the Bug-Catching Contest are the largest parked features).

#### Lot 14, part A ("14a"): from Kanto into Johto, New Bark to Azalea, as built (debug ROM only; the release is byte-identical)

The Route 22 hub's east door opens after Giovanni's rematch, a Kanto champion lands in New Bark Town, plays Elm, Mr. Pokemon, Silver, Violet
(Falkner, Sprout Tower), the Slowpoke Well with Jessie, James and Meowth, and Azalea (Bugsy): badges 1 and 2. GX's edits are overlay files of the
converter (`data/johto/story/`, see 14b and "Unified story patches" in [johto-story.md](johto-story.md)), so Crystal's scripts stay regenerable. Everything, the deviations (`VAR_BADGES` counts the Johto
badges, the nurse sets a Johto heal point, the Mystery Egg is an event, the base's `MartSignText` link error) and the tests (`b14a_*`) are in
[johto-story-a.md](johto-story-a.md). Room (debug): ROM0 410 -> 386 B free (the four heal points of `Region1FlyWarpDataPtr`), floating ROMX 371,004 B
free in all; WRAM 0, one appended toggle, one new event bit (1130 of the Johto allocation). Status: done.

#### 14b: the Goldenrod-Olivine story, as built (debug ROM; two key items in both)

Story patches over the generated maps (`data/johto/story/`, `r1_story.py`), Yellow in the Burned Tower and the Olivine Lighthouse, the Bug-Catching
Contest parked behind one line, French for the Pokecom, Bill's-sister and Battle Tower texts, `SQUIRTBOTTLE` / `SECRETPOTION` as real key items
(`$A6`-`$A7`), one engine fix (a scripted NPC may walk off screen), and `b14b_*` tests that play Whitney, Sudowoodo, Morty, the Lighthouse cure,
Jasmine and Chuck. Details, deviations and risky spots: [johto-story.md](johto-story.md). Status: done.

#### Lot 14i: the real items of the Lot 14 maps, as built (debug and release ROM)

28 items at the last free ids $A8-$C3 (key items, Apricorns, Lure Ball, status berries, Moomoo Milk, type boosters, treasures), 13 Crystal items spelled
as the closest GX item, 15 items and 35 machines still placeholders, the marts' mail dropped; effects in `held_items.asm`, `item_effects.asm`,
`modern_catch.asm`. No WRAM, ROM0 unchanged. Everything, with the list left for the coordinator, is in [johto-items.md](johto-items.md). Status: done.

#### Lot 15, part C ("15c"): Route 42 to the Radio Tower and the Giovanni / Silver arc, as built (debug ROM only)

Mahogany's HQ, Pryce, the Radio Tower takeover and the roadmap's arc: Giovanni answers the Rocket broadcast, Silver confronts him, chained fights Silver
then Giovanni with no healing (the true double battle is not built), Jessie / James / Meowth at the HQ's B1F and the Tower's 5F (Johto-saga teams), key
items without an id turned into story events (Basement Key, Card Key, Red Scale, Siphon), Peter greets the champion, Wesley's real Focus Band, and the two
parked Rocket std scripts made real. Everything, the deviations and `b15c_*` are in [johto-story-c.md](johto-story-c.md). Room: ROM0 0 B, WRAM 0; eight
event bits appended from the top of the free ones. Status: done.

#### Lot 16, part A ("16a"): the Johto League and what follows it, as built (debug ROM only)

The Johto Elite Four and Peter from the Kanto Indigo lobby (a gateway from the League door once the player has the eight Johto badges), the pair's surprise fight
after Peter (it can be lost: `BATTLETYPE_CANLOSE` made real), the Hall of Fame, the pair settled in the Viridian gym and the Mahogany HQ (lairs, once per League
won), the Kanto leaders' rematch behind the Johto League, Kanto's rumours and the invitation to see Yellow, a second, stronger Johto League. Everything, the
deviations and `b16a_*` are in [johto-league.md](johto-league.md). Room: ROM0 6 B *freed* (debug), WRAM 0, bank 3 relieved of `push_boulder`; eight event bits
and three toggles appended. Status: done; the release flip is Lot 16's. Lot 16b (Yellow's last fight, Route 28, Mt. Silver, Gold) sets `EVENT_L16A_YELLOW_FINAL_DONE`.

#### Lot 16, part B ("16b"): Mt. Silver, Gold and Yellow's last fight, as built (debug ROM only)

The hub's west guard steps away with the sixteen badges and the Johto League (Route 28, Mt. Silver); Gold, with a team of the manga (Typhlosion 82 ace), replaces Red at the
summit (class `J_RED` renamed and re-pictured); Yellow, with a feathered hat, waits beside Pryce in Mahogany's gym after the League and her second party (68-72) ends
the Kanto rumours (`EVENT_L16A_YELLOW_FINAL_DONE`). Everything, the deviations and `b16b_*` are in [johto-postgame.md](johto-postgame.md). Room: ROM0 0 B, WRAM 0;
one toggle (`$F8`) and two event bits appended. Status: done; the release flip is Lot 16's.

#### Lot 15, part D ("15d"): Route 44 to the legendary beasts, as built (debug ROM only)

Ice Path (carpet warps, Strength boulders falling through holes by a stone table), Blackthorn, the Dragon Shrine (Rising Badge, Dratini with Extremespeed),
Move Deleter, Tin Tower (Suicune, MonCheck / BeastsCheck, Rainbow Wing by event, Ho-Oh) and Crystal's roaming Raikou and Entei in the Johto block. Room: ROM0 0 B,
WRAM 0, bank 3 +2 B, hooks `$f2` and `$f7`, no event. Open point: the way from Mahogany to the Ice Path door. Everything is in [johto-story-d.md](johto-story-d.md). Status: done.

#### Lot 15, part D-bis ("15d-bis", branch name 15d): the machine ids retire, Crystal's 35 machines, the 13 missing items, save v7 (release ROM too)

The user's decision of 2026-12-05: the 55 Gen 1 machine item ids are retired and Johto gets its TMs and its missing items. A machine is a number (1-90) that
travels as `wCurItem = ITEM_MACHINE` (`$FD`) + `wMachineNum` and is listed by `MACHINELISTMENU`; the TM case grows to 90 bits (`wTMCaseFlags2`, 5 B of W1's
persistent reserve); `CanLearnTM` answers for the 33 Crystal TMs and HM06 / HM07 (Waterfall, Whirlpool) from pokecrystal's `tmhm` lines (`MachineCompat`, a row per
machine in the tutor's layout) or the tutor's rows; ids `$C4-$D0` are 13 items (five type boosters in a second `HeldTypeBoostTypes2` range, RAGECANDYBAR +20 HP,
the key items and treasures), and the Lot 15c story stand-ins (Basement Key, Red Scale, Wesley's belt) are real items again. The **v7 stamp** of the plan's rule is
implemented (`MigrateToV7`: machines to bits, then the stamp) because the ids can no longer be told apart without it. Deviation 3 of 11.5 is closed. Everything
is in [tm-case.md](tm-case.md), [johto-items.md](johto-items.md), [save-v6-plan.md](save-v6-plan.md) and [link-protocol.md](link-protocol.md); tests `b15d_*`.
Room: ROM0 542 to 483 B (floor 300; names / list-entry helpers, the machine loader hook, in two floating sections because the Home window below `$1665`
is full: 8 bytes over in the debug ROM, solved by moving the helpers out), bank 3 had no room (`IsKeyItem_` simplified, one `jr` made a `jp`), floating ROMX 1.9 KB,
WRAM 0 (the "already owned" byte of AddPartyMon became `wMachineNum`), HRAM 0. Status: done.

#### Lot 16, release enablement ("16r"): Johto in the release ROM, as built

The `IF DEF(_DEBUG)` gates that kept every Johto lane out of the release are gone; only test content stays debug-only. Merged with the machine lot (the
TM case, HM06 / HM07, items `$C4-$D0`, save v7), the two stand-in story patches dropped, Waterfall / Whirlpool need the HM and the badge, ledges follow
Crystal (Route 44's door can be walked), the Kanto side of the way (Prof. Oak's letter, the mother's call, the rumour, the guard), the Diploma counts Kanto only,
and three cross-lane faults fixed. Release ROM0 236 B free (below the 300 B floor: an open point), floating ROMX 309 KiB. Everything is in
[johto-release.md](johto-release.md) and [johto-chen-letter.md](johto-chen-letter.md). Status: done, pending the final review.

### 5.4 Lots 11-16 roadmap (revised at 10.6)

Option E, effort in agent-steps (one Sonnet session of about 1-1.5 h plus its Opus review). At most 3-4 Sonnet writers
at once, Opus for review only, one release per lot, resume rather than restart. At an effective parallelism of 2.5-3
this is about 6-9 five-hour quota windows.

```mermaid
flowchart LR
    L10["Lot 10 rest:<br/>10.5c merge, 10.6 (this record),<br/>10.6b Kanto nights, 10.7 release 10.0"] --> P1S["P1<br/>HOME to ROMX"]
    P1S --> L11["Lot 11 (11.0 release)<br/>W1 in 11.1, species H, 9-bit moves,<br/>save v6"]
    L11 --> L12["Lot 12<br/>engine II (no release)"]
    L11 --> L13["Lot 13 species<br/>(parallel with 12)"]
    L12 --> L14["Lot 14 (14.0)"]
    L13 --> L14
    L14 --> L15["Lot 15 (15.0)"] --> L16["Lot 16 (16.0)"]
```

| Lot | Steps | Content (lane, model) | Mainly lifted from |
|---|---:|---|---|
| 10 rest | 3-3.5 | 10.5c merge and finish; **10.6b Kanto night palettes** (Sonnet, Opus review); 10.6 (this record); 10.7 release 10.0 | pokecrystal palettes |
| P1 | (in 11) | HOME to ROMX, before 11.0 (**done**: ROM0 400 to 1,856 B free) | none |
| 11 | **13-15** | 11.0 freeze 0.5 · 11.1 **W1, P2**, R4 audit, checkers 1.5-2 · 11.2 trainers 1 · 11.3 RGB palettes 1 · 11.4 species, sub-steps a-g 4-5 · 11.5 moves, I1, TM bits 2-3 · 11.6 save v6 + link v6 + fixtures 1.5 · 11.7 release 1 · P1 0.5-1 | spike `9c1c57c0`, pokered-template |
| 12 | **13** | 12.0 header v2 0.5 · 12.1 regions, blackout 2 · 12.2 **T1 production**, reload at connections, animated tiles, passable hook 2.5 · 12.3 full VM + std scripts 3 · 12.4 converter T1-R, all maps 3 · 12.5 badges, card, town map, Fly 1.5 · 12.6 Johto palettes 0.5 | spikes `f6370595` and 10.5c; pokecrystal |
| 13 | 4-5 | about 94 species: data, pics, follower views, icons, cries, French names and Pokédex text; contact sheets | pokecrystal, pokecrystal16 (DanielOlivaw), RHH, mobile-fra |
| 14 | 8-9 | about 55 % of the maps (New Bark to Olivine and Ecruteak), Johto specials | converter output |
| 15 | 5-6 | about 30 % (Mahogany, Lake of Rage, Rocket HQ, Radio Tower, Ice Path, Blackthorn, Dragon's Den, roamers, Giovanni and Silver arc). The **true double battle** is costed and presented to the user at this lot's plan (chained battles are the default, decided 2026-12-03) | converter output |
| 16 | 4-5 | about 15 % (League, Routes 26-28, Mt. Silver, post-game, rematches by map, since phone calls are parked) | converter output |
| **11-16** | **47-53** | about 60 % lifted, 40 % new | |

**13.0 as built (import pipeline, done 2026-12-03).** `tools/gx/johto_species/` lifts the 94 species (78 Gen 2 + 16
relatives) into `data/pokemon/johto_staging/` and `gfx/pokemon/johto_staging/` in GX's formats, with pics, icons,
follower views, cries, French names and Pokédex text; nothing is linked until Lot 11. The decisions it leaves open (Crystal or
modern numbers, 17 abilities GX lacks, the relatives' evolutions) and the lists of missing moves and items are in
[johto-species-import.md](johto-species-import.md).

**13a as built (data wired in, done 2026-12-04, status: done; 13b below).** The 94 species are in every table of 11.4 / 11.5 in both ROMs
(`NUM_NEW_SPECIES` 94, 97 in the debug ROM whose 3 test species now follow the Johto ones, numbers 288-290), with their learnsets and evolutions in the word format, 9-bit moves,
tutor bits (rows of 37 B), the 4 new evolution items, the 17 stage V abilities (data only, effects inert) and the 70 new move constants (rows and effects still to write).
Pictures, icons, views and cries were placeholders (a Kanto stand-in per species) until 13b. Ids, tables, room, deviations and
tests: [johto-species-data.md](johto-species-data.md).

**13b as built (pictures, icons, views, cries, 2026-12-04, status: done).** Each of the 94 species points at its own front / back picture (Crystal, Polished Crystal, pokecrystal16 for Ursaluna),
party icon, follower views and cry header: sections in `gfx/pics_johto.asm`, `gfx/mon_icons_johto.asm`, `gfx/follower_views_johto.asm` (floating banks), rows in `data/pokemon/johto/`,
all generated by `tools/gx/johto_species/wire.py`. Cost about 100 KiB of floating ROMX (907 to 805 KiB free; the plan said 129 KiB for data + graphics, 13a measured 22 and 13b about 100); ROM0, WRAM and HRAM
unchanged, the ROM stays 2 MB. The budget's species item is `built: 94`. Details, the follower review pass and the audition of the 16 provisional cries:
[johto-species-data.md](johto-species-data.md#lot-13b-the-assets).

**13c as built (the 70 moves, status: done except the 17 abilities and the review).** Rows, French names, flags and split bits (`tools/gx/gen_johto_moves.py`), 43 new
effects behind one dispatch hook, 24 hook sites in the Battle Core, a priority hook that replaces the QUICK ATTACK / COUNTER tests, the trainer AI's layer for the new moves, the
egg moves of 256+ restored (`egg_move_hi`), the debug clone rows removed (the tests of 11.5 use the real moves). What each move does, the hooks, the state (28 B of W1) and every
deviation: [johto-moves.md](johto-moves.md).

**Lot 14 prep as built (2026-12-05, debug ROM only, release byte-identical, status: done).** Three engine pieces that the 224 converted maps were waiting for.
(w) Wild Pokemon: Johto grass by period, water, the 13 fishing groups with their day / night rows, Headbutt trees and Rock Smash, in the 11.4 f format, with the grass / water
decision made from the tile class: [johto-wild-engine.md](johto-wild-engine.md). (s) Sprites: every Johto object shows its own Crystal picture (83 sheets, ids appended after `$52`),
per-map lists and region-wide slots in both VRAM banks through one hook, the 65 redraws gone, the follower on object palette 7 on the 17 fruit-tree maps:
[johto-sprites.md](johto-sprites.md). (m) 12.2b: ice, pits, waterfall and whirlpool, the CASCADE / SIPHON party-menu entries and one HM-gate hook (`JohtoFieldMoveGate`) for 12.5's
badges: [johto-field-moves.md](johto-field-moves.md). The party menu has one table for all four region-1 field moves (`JohtoFieldMoveData`, names 10-13). Hook ids used: `$f4`, `$f5`
(field moves), `$f6` (sprites). ROM0 debug: 407 to 345 B free (the VRAM copy helper, the tick filter); Home has 4 B left below `$1665`.
Known fragility: the "no lag frame at 60 fps" assertion of `b122_render` for Route 32 flips with the sub-frame phase a map load ends at (0, 4 and 8 nops in the map-loaded hook
fail, 1 and 2 pass); the stall is one VBlank entered 72 cycles late, not a cost of the new code. `b101_dmg_error` fails at the base too (its floating-ROMX floor predates 13c).

Releases: 11.0 (invisible, save v6), 14.0, 15.0, 16.0. Lot 12 and 13 ship inside them. The options of a new game
(Nuzlocke, randomizer) stay a proposed **Lot 17**, outside this plan.

Risks carried into the lots (the study's §7, with their steps): ROM0 (P1, the passable hook, the floor in `make check`);
transient WRAM0 (W1, sized in 11.0); the second colour path of T1 (read-back tests, both regions); renumbering is a
bound and not yet a build (12.4, with B as fallback); tileset reload at a connection (12.2); map-id aliasing (12.1);
breadth of the conversions (the two checkers, test ids above 255); Kanto's look at night (10.6b, reviewed before
release); quota (the pacing above); licences (credit lines, nothing lifted from Polished Crystal without asking).

### Interfaces with Batch 9

The plan's assumptions about Batch 9, checked against 9.0 in 10.0. 11.0 checks them again before it freezes v6.

1. **As assumed, with one opening.** Save v5 uses struct bytes 24-26 and bits 5-6 of the nature byte. 9.0 keeps
   byte 26 and bits 4-7 of byte 25 at 0, "reserved for Batch 11" ([batch9-plan.md](batch9-plan.md)). 11.0 can
   put the species high byte in byte 26 instead of moving the fields up by one byte (§2.8).
2. **As assumed.** The 9.0 cable sends item, ball and ability per Pokémon. The bounds `wLinkSharedLastMove` and
   `wLinkSharedLastItem` decide what is refused ([link-protocol.md](link-protocol.md)). The v6 block follows the
   same pattern.
3. **Not as assumed.** Batch 9 took 11 of the 14 reserved WRAM0 bytes. W1 still does **not** move into Lot 10,
   because it changes the save format and Lot 10 keeps v5. Lot 10's real needs fit in 10.1b (W5 + W3), see §5.1.
   W2 was plan B, and 10.6 decided it is not needed (9-bit moves, model H): W1 moves into Lot 11 ([§5.2](#52-lot-11-engine-i-invisible-release-110-save-v6)).
4. **As assumed.** Batch 9 cost 26.7 KiB of floating ROMX (25 assumed). It records the ball in byte 25, bits 0-3
   (16 values, 5 used), so Kurt's balls (D3) have their record. Their item ids depend on D6.

## 6. Decisions for the user

**All decided on 2026-12-03** (the 10.6 go/no-go; the user validated the study's §9 with "OK pour tout"). Each row keeps
the question and records the outcome; details in the [decision record](#106-gono-go-decided-2026-12-03).

| # | Decision | Outcome |
|---|---|---|
| D1 | Tileset format: T2 (pokered format + converter) or T1 (Crystal's 192 tiles) | **Decided: T1 for all of Johto**, with converter renumbering for per-tile collision (all 35 tilesets fit). Both trials were run (10.5a, 10.5e), as decided on 2026-12-02. Reason: every map must be identical to Crystal's, 7 cannot be under T2, and a T1 path would be built anyway. Kanto keeps pokered's format |
| D2 | 16-bit go/no-go: full Johto or reduced Johto (at most 56 species, 8-bit) | **Decided: full Johto**, about 94 species, model H (high byte in struct byte 26) |
| D3 | Optional Johto features (§3.9) | **Decided in part.** Phone and radio: **parked, not now** (not rejected). Battle Tower challenge: **parked**; Battle Tower Outside is drawn. Pokécom admin office: **out**. Kurt and the Apricorn balls are no longer blocked: 89 free item ids against 70 needed. The remaining features (Unown beyond the outer ruins, Bug-Catching Contest, fruit trees, roamers, headbutt and Rock Smash) keep §3.9's recommendations and are confirmed by the plan of the lot that builds them; **Unown forms stay open** |
| D4 | Refuse non-Gen-1 species with Red/Blue/Yellow partners | **Decided as recommended** (11.6): species and moves above what the partner knows are refused, exactly as moves and items already are. Covered by "cable unchanged" in the study |
| D5 | TCG, TCG2 and Pinball songs (94 KiB) | **Decided: keep.** Option E leaves a 210 KiB margin, so the §4 order never reaches R3 |
| D6 | Id room for Johto's items and moves | **Decided: 9-bit moves** (high bit of each move slot in struct byte 25, bits 4-7, new moves at `$100-$145`; M1 not needed) and **I1 + TM bits** (elevator floors leave the item list; TMs and HMs become 7 B of bits): 89 free item ids for 70 needed. 16-bit items and moves are rejected (they would need W2) |

Other open decisions, closed at 10.6:

| Question | Outcome |
|---|---|
| W1 (PC items to SRAM) | **In v6**, in 11.1, as a prerequisite of the species conversion |
| W2 (current box in SRAM) | **Not needed** |
| P1 (at least 1 KiB of HOME to ROMX) | **Before Lot 11**, as its own step (**done**, 1,460 B) |
| Johto interiors' colour 0 (10.5a) | **Crystal's exact colours in Johto**; Kanto interiors unchanged (12.6) |
| Nights (10.5e, study §6.3) | **Crystal-style on Kanto and Johto**, Kanto in 10.0 (10.6b). Crystal's morning. RED/YELLOW styles and the follower keep GX's computed darkening |
| Blackout (10.5b, study §6.6) | **The last Johto Pokémon Center where the nurse healed**; a saved region byte names the point (v6, 12.1) |
| The 7 overflow maps (10.5a) | **All drawn identical to Crystal's** by T1. The admin office is left out as mobile-only; Battle Tower Outside is drawn without the Tower challenge |
| Save-layout break | **Only with a migration**: in-game at first boot preferred, otherwise an offline converter in the web page ([save-v6-plan.md](save-v6-plan.md)) |
| Rebasing on another engine | **Rejected** (pokecrystal: link battles lost, 85-110 steps; Polished Crystal: no room, no licence, English only) |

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
- **Polished Crystal (Rangi42):** reference only, if a map or tileset fix is needed. Measured at 10.6 as a rebase
  candidate and rejected: 13,288 B of ROMX free in a real build of 3.2.3, no licence, English only. Nothing is lifted
  from it without asking its author.

#### 11.1 as built: P2 and R4

Measured on `eb8d6773` (before) and this branch (after) with `make -j16` and `python3 tools/gx/bank_space.py --all`.

| Pool | Before | After | Change |
|---|---:|---:|---:|
| Battle Core, bank `$0f` (pinned) | 408 B room | **1,673 B room** | **+1,265 B** (target 1,024) |
| Bank `$1c` (pinned: sections of `palettes.asm`) | 3,202 B room | **4,369 B room** | **+1,167 B** |
| Floating ROMX pool | 963,216 B | 964,354 B | +1,138 B (P2 alone costs 29 B: 1,294 B moved in, 1,265 B out) |
| ROM0, WRAM0, HRAM, SRAM | | | unchanged |

### P2: the move menu and the experience bar leave Battle Core

- **What moved.** `engine/battle/move_menu.asm` (about 1,016 B): `MoveSelectionMenu` with the Mimic and the move
  reminder menus, `SelectMenuItem` and its cursor routines, `AnyMoveToSelect`, `SwapMovesInMenu`, `PrintMenuItem`,
  `PrintMoveCategory`, `PrintMovePower`, `PrintMoveAccuracy` and their strings. `engine/battle/exp_bar.asm` (276 B):
  `PrintEXPBar`, `CalcEXPBarPixelLength`, `SubThreeByteNum`, `BattleMonPartyAttr` (still inside `IF GEN_2_GRAPHICS`).
  Both files sit in one floating section `"Move Menu"` (`main.asm`, 1,294 B; bank `$22` in this build). Nothing in
  them is time-critical: the menu waits for buttons and the bar is drawn once per HUD redraw.
- **Why these.** They are closed sets. A call-graph pass over `core.asm` and the files it includes (`effects.asm`,
  `battle_rules.asm`) listed every routine with its callers, its callees and the bank of each. These two groups only
  call HOME, text banks (`text_far`), predefs and routines that are already `callfar` targets. Their entry points were
  already reached with `callfar` from other banks (`effects_gx.asm` for Mimic, `item_effects.asm` for the reminder,
  `color/status_screen.asm` and `color/exp_bar.asm` for the bar), so only two call sites in the Battle Core changed.
  After the move, a token audit of the two new files (every symbol that lives in a ROMX bank, checked against the
  `.sym`) finds only `callfar`, `predef` and `text_far` targets.
- **Calls that stay far.** Three Battle Core routines are reached with `callfar` from the moved code:
  `PrintMoveEffectivenessMarks` (109 B: it needs `TypeEffects`' bank), `GetCurrentMove`, and the new
  `IsSpecialAttackFar` (`battle_rules.asm`, 6 B, falls through into `IsSpecialAttack`: callfar overwrites `hl` and
  `a`, which `IsSpecialAttack` takes as input, so the wrapper loads the player's move type and number itself; the
  carry comes back, callfar keeps flags). `MainInBattleLoop` calls `callfar MoveSelectionMenu`: it reads only Z after
  the call (`push af` / `pop af`, `a` is not used) and `Bankswitch` returns with `pop bc` / `ld` only, so the flags
  survive. That site became `jp nz` (the `jr` no longer reached). `PrintEXPBarAt1711` stays as `coord de, 17, 11` +
  `jpfar PrintEXPBar` (keeps `de`).
- **The stubs cost 29 B in the Battle Core** (the move frees 1,294 B, the net is the measured +1,265 B).
- **Audited and left in place** (so 11.4 and 11.5 know): `GiveExpForEnemyMon` (the end of `FaintEnemyPokemon` falls
  into it), `CalculateModifiedStat` (reads `StatModifierRatios`, which lives in the bank), `TypeEffects` (361 B, read
  by pointer from the hot `AdjustDamageForMoveType`), `LoadPlayerBackPic` (shares `CopyUncompressedPicToTilemap` with
  `InitWildBattle`), `LinkBattleExchangeData`. Next candidates if more room is needed: the `DisplayBattleMenu` cluster
  (`BagWasSelected`, `UseBagItem`, `PartyMenuOrRockOrRun`, about 830 B, but with six outward calls) and
  `TrainerBattleVictory` / `HandlePlayerBlackOut` (about 160 B with their texts).
- **Width baselines.** `species_width_baseline.json`: `core.asm` 67 to 65, new `exp_bar.asm` 3.
  `move_width_baseline.json`: `core.asm` 94 to 81, `move_menu.asm` 12, `battle_rules.asm` 1 (same total, 272). Four
  other files make `species_width.py` fail (`color/time_of_day.asm`, `engine/menus/list_menu_entries.asm`,
  `engine/pokemon/add_mon.asm`, `engine/pokemon/natures.asm`): they already failed at `eb8d6773` and are not part of
  this step. `make check` stops there; the checks after it were run one by one (`move_width`, `unreferenced_labels`).
- **Tests.** `battle-rules/b111_p2_core_diet.py` runs the same scenarios on this build and on a debug build of
  `eb8d6773` (made once from `git archive` in `$GX_WORKDIR/p2-before`, or `$GX_REF_P2_DIR`; skipped when the commit is
  missing, as in CI) and drives the routines on a live battle menu:
  1. 56 menu runs: the regular menu on both rule sets (5 foe types, 5 move sets, every key, swaps with a disabled
     move, no-PP and disabled texts, Struggle, transformed, low PP), the Mimic menu, the reminder menu,
     `AnyMoveToSelect` patterns. Compared: the whole tile map at each wait for a key (109 screens and texts), the WRAM
     and HRAM delta of the call, Z, C and `a`.
  2. 23 experience bar runs (3 levels, experience values read from `CalcExperience`, transformed, keep-full flag, the
     status-screen branch, `DrawPlayerHUDAndHPBar` for the `PrintEXPBarAt1711` stub): tile map, delta, bar length.
  3. 5 real turns from the same RNG state (back out of FIGHT, a move without PP, Struggle, a swap, three turns with
     HUD redraws): texts and battle state.
  4. The stack: the menu routine 93 B deep in both builds, the experience bar 75 B, the deepest real turn 105 B (151 B
     free; B9.8 asks for 32). The two new far calls sit on shallow paths.

### R4: SGB code on a CGB-only cartridge

**The call-graph proof.** Roots: `LoadSGB` (`predef` in `home/init.asm`, every boot), `_RunPaletteCommand` (the palette
hijack: `SetPalFunctions`), `InitPartyMenuBlkPacket` (`farcall` in `engine/menus/party_menu.asm`) and every name that
a `.asm`, `.inc` or `.py` file of the repository writes (macros and tests included). Reachability follows "X names Y",
the relation `tools/gx/unreferenced_labels.py` uses, checked again by a token search over the whole tree.

- **`wOnSGB` is set, always.** `LoadSGB` is HAXed: it writes 0, calls `CheckSGB`, ignores the result and writes 1.
  Nothing else writes `wOnSGB` (searched in sources and tests). So the "SGB" branches of the animations
  (`SetAnimationPalette`, `AnimationFlashScreenLong`, `SetAnimationBGPalette`) and of `GetAnimationSpeed` are the live
  ones, and the monochrome branches are the dead ones (`FlashScreenLongMonochrome` 49 B, the `.notSGB` tail of
  `SetAnimationPalette`, a few `jr z`). **Not removed**: about 90 B, and the proof is an invariant on one RAM byte
  rather than a missing reference. A follow-up can take them together with a test that pins `wOnSGB`.
- **Live and kept.** `LoadSGB`, `CheckSGB`, `SendMltReq1Packet`, `Wait7000`, `SendSGBPacket`, `MltReq1Packet`,
  `MltReq2Packet`: `CheckSGB` really writes `rJOYP` and waits about 13 x 63,000 cycles at every boot (about 0.2 s, with
  interrupts on). Dropping it shortens the boot and moves the frame at which every test starts: a behaviour change,
  not dead code. `BlkPacket_PartyMenu` (48 B, copied to `wPartyMenuBlkPacket`, which `color/color.asm` reads),
  `InitPartyMenuBlkPacket`, `UpdatePartyMenuBlkPacket`, `SuperPalettes` and the `SetPal_*` commands are the colour path.
- **Removed, nothing reaches it.**
  - `PrepareSuperNintendoVRAMTransfer` and its nine packet pointers (no caller anywhere);
  - `CopyGfxToSuperNintendoVRAM` (no caller), `CopySGBBorderTiles` (only that one calls it);
  - `SendSGBPackets` (no caller), `InitCGBPalettes` and `EmptyFunc3` (only `SendSGBPackets` calls them);
  - `WaitForVBlank` (8 B, only its own loop names it);
  - in `data/sgb/sgb_packets.asm`: the nine other `BlkPacket_*` tables and the "unused" raw tails after each, the
    eleven `PalPacket_*`, `PalTrnPacket`, `ChrTrnPacket`, `PctTrnPacket`, `MaskEnFreezePacket`, `MaskEnCancelPacket`,
    the eight `DataSndPacket*` SNES-code packets and the macros only they used. What is left: `ATTR_BLK`,
    `ATTR_BLK_DATA`, `MLT_REQ`, `BlkPacket_PartyMenu`, `MltReq1Packet`, `MltReq2Packet`.
- **Bytes.** Section `PrepareSuperNintendoVRAMTransfer` `$0708` to `$0281` B (-1,159 B), section
  `BattleTransition_BlackScreen` -8 B (`WaitForVBlank`): **bank `$1c` +1,167 B of room**. The plan's "1,799 B" was the
  whole section, which also holds live code and `data/pokemon/palettes.asm`, and its "2,000-3,000 B" estimate for R4
  does not exist on this build: 1,167 B is everything that is provably dead. `unreferenced_labels.py`: 155 never
  referenced ROM labels (3,049 B) became 129 (2,181 B); no allowlist change, no stale line.
- **Follow-ups left by this audit.** `wCopyingSGBTileData` (`ram/wram.asm`) is now never read: one WRAM byte to take
  (`tests/tooling/b101b_room.py` names it: update that assert with it). The `wOnSGB` monochrome branches (about 90 B).
  `CheckSGB` (about 130 B) if a shorter boot is ever accepted.
- **Check.** The parity test above also ran on the R4 build (the debug ROM of this branch carries both changes);
  the colour paths are covered by the battle, `status-screen` and `move-info-box` folders run for this step.

### Deviations and risky spots

- The move frees 1,265 B, more than the 1,024 B target, with the two closed sets that need no new hook and no WRAM:
  `DisplayBattleMenu` and the others were not touched. The sites are `callfar` / `jpfar` on cold paths, so the
  `gxhook` table did not grow.
- `MoveSelectionMenu` now returns to `MainInBattleLoop` with `a` clobbered (flags kept). A later edit that reads `a`
  after that call must not rely on it.
- `IsSpecialAttackFar` must stay directly above `IsSpecialAttack` (it falls into it): code inserted between them
  breaks the P / S / - letter of the menu.
- The floating section `"Move Menu"` is not pinned: the linker may put it in another bank on a later link. That is
  harmless (every outside reference is a `callfar` through `BANK()`), but the bank named above is only today's.
- R4 removes nothing that runs at boot or draws a screen; the only RAM left unused is `wCopyingSGBTileData`.
- **`b81_used_move_text.py` was timing-fragile** and failed on this build (Mirror Move turn): its `to_menu` pressed A
  for 4 frames, and when the battle menu came up inside that press the A selected FIGHT, ran two more Metronome turns
  and EXPLOSION fainted the lead. The same test also fails on `eb8d6773` once the boot is shifted by 19 frames (a
  Metronome pick it does not expect), so the cause is the frame alignment, not this change. Fix of the setup, no
  assertion loosened: `to_menu` presses for 1 frame (`hold=1`) and `restart_battle` heals the lead.
