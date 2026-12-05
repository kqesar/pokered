# GX tooling

Checks that run without an emulator, and the headless test harness. Everything is
Python 3 with no dependency except the harness (PyBoy, Pillow, NumPy).

```sh
make check        # builds the ROMs, then check_text.py, bank_space.py, list_pointer_audit.py, johto_budget.py, species_width.py, move_width.py, unreferenced_labels.py, region_audit.py
```

Four kinds can fail the build: a text wider than its box (`check_text.py`), a Johto projection that no
longer fits in the free ROM (`johto_budget.py`), a file that gains a species or move id site that still reads 8 bits
(`species_width.py`, `move_width.py`), and a `wListPointer` list placed in a ROMX bank (`list_pointer_audit.py`,
docs/home-budget.md). The others are reports.

## Text width linter — `tools/gx/check_text.py`

A text box has 18 columns. When a line on the bottom row is followed by a button
wait (`cont`, `para`, `prompt`, `text_promptbutton`), the blinking ▼ is drawn on its
18th column, so that line has 17. Gen 1 does not wrap: a longer line overwrites the
box border. The PyBoy tests see only the texts they play through; the linter reads
every text of the repository in a second.

| Rule | Detail |
|------|--------|
| widths | charmap tiles (`'s`, French elisions such as `l'` and `<M>` are one tile), `#` = "POKé" (4), `<PLAYER>` / `<RIVAL>` = 7, `<USER>` / `<TARGET>` = 10 |
| state machine | a label starts a text on the top row (a text that starts with `text_ram` or `text_start` starts it there too); `text` continues the current line (after `text_ram`...), `line` goes to the bottom row, `cont` / `para` / `prompt` / `text_promptbutton` are waits |
| variables | `text_ram` uses `RAM_WIDTHS` (nicknames 10, item / move names 13: `wNameBuffer`, `wStringBuffer`, `wcd6d`, `wTempMoveNameBuffer`, `wOaksAideRewardItemName`; player 7), `text_decimal` its digit count, `text_bcd` 2 digits per byte |
| trailing spaces | ignored (a space under the ▼ is invisible) |
| `text_end` | the byte is also the string terminator (`@`): a text that ends with `text_end` right after a string, without an `@` in it, runs on into whatever follows in the ROM (B6.6: the old man's "reçoit un OEUF!" and the next text were printed over each other). The linter reports `text_end after a string without "@"`; write `line "un OEUF!@"` then `text_end`, or end with `done` / `prompt` |

`tools/gx/check_text_baseline.txt` lists the accepted findings with the reason:
lines of the original game that already touch the ▼, and buffers that hold
something shorter than the table says (a coin count in `wStringBuffer`). A finding
is matched by file, label and first string of the line, so it survives line moves and one entry cannot hide another text (it was file + first string until the B8.1/B8.2 review: `"@"` hid every other line starting with `@`).
`--verbose` shows them and the `text_ram` buffers counted as 0.

B8.2 counts every buffer that can hold an item or a move name at 13 tiles (the longest name). Where such a
buffer holds a Pokémon name (10) or a stat name in a given text ("Pas de SURF sur <mon> ici!", "gagne <stat>"),
the line is in the baseline with that reason; the two texts a 13-letter name really broke were reworded
(`PP déjà au max.` / `PP augmentés.` after the move name, `Jeter:` / `<item>?`).

The first run found four GX texts wider than the box, which the scripted tests had
missed (they checked the ▼ column, not the border): the level cap question, the
alpha page of the GX guide, the Move Deleter confirmation with a 12-letter move, and
Prof. Oak's lobby challenge. The guide and Shiny Charm tests now also check that the
border tiles are intact.

## ROM space report — `tools/gx/bank_space.py`

Reads `pokered.map` and `layout.link`.

```mermaid
flowchart LR
    L[layout.link] -->|pinned sections per bank| R[room = 16 KiB - pinned sections]
    M[pokered.map] -->|sections, EMPTY, TOTAL EMPTY| R
    M --> F[free ROMX total, empty banks]
    M --> Z[ROM0 gaps before each org]
    R & F & Z --> W[warnings under the threshold]
```

- **Pinned sections** (named in `layout.link`) can only grow inside their bank. Their
  room is the bank size minus the pinned sections of that bank: the bank's free
  bytes are misleading, because floating sections fill them and move elsewhere on
  the next link when a pinned section grows.
- **Floating sections** go wherever there is room: only the total free ROMX space
  matters (63 KiB and 3 empty banks on 2026-10-14; 27 KiB and 1 empty bank on 2026-11-17,
  after the French text, the clock and the colors; the 2 MB ROM of Batch 6 adds 1 MiB in
  banks `$40-$7f`, see below). The report splits the free bytes in banks `$01-$3f` (the old
  1 MB, the ones that run out) and `$40-$7f`, and lists the empty banks as ranges.
- **ROM0**: each gap before the next `org` (76 bytes free in total on 2026-11-17, mostly
  in two gaps of 31 bytes: after `rst18` and at the end, after the "Overworld FPS" section).

The ROM size shown is the one the map implies (highest bank, rounded to a power of two)
with the header size byte it gives (`$06` = 2 MB).

`--threshold N` (default 64) sets the warning level, `--all` lists every bank. The
report never fails the build: it says where the next addition will break first
(on 2026-11-17: the tilesets banks and `bank31`, the GBC color data, were full; `bank31` was a dead blob, removed in Lot 10.1; and Battle Core
has 14 bytes of room: hooks there stay `callfar`s into their own sections).

## Johto budget — `tools/gx/johto_budget.py` (Lot 10.0)

Keeps the space audit of [johto-engine-plan.md §1](johto-engine-plan.md#1-space-audit) measurable: every
`make check` re-measures the room left and compares it with what Johto still costs.

```mermaid
flowchart LR
    B[pokered.map / .sym<br>layout.link] --> R[room: floating ROMX, ROM0,<br>pinned banks, WRAM0, WRAMX, HRAM, SRAM]
    S[ram/*.asm, color/wram.asm,<br>rgbasm state of includes.asm] --> R
    S --> I[free ids: events, toggles,<br>hooks, items, moves, species]
    J[johto_budget.json<br>rates per map, per species, per lot] --> P[projection: what is not built yet]
    R & P --> M["margin = free ROMX - projection - 96 KiB reserve"]
    M -->|central < 0| X[exit 1]
    C[--crystal: read-only clones<br>pokecrystal, pokecrystal-mobile-fra] -.->|--write| J
```

- **Room.** Floating ROMX and ROM0 as `bank_space.py` counts them (the module is imported, so the two never
  disagree); the Battle Core (`$0F`) room; WRAM0's empty bytes, the `free (GX)` bytes and the size of `wGXScriptState` (Lot 10.1b); the unnamed top-level `ds`
  runs of each WRAM0 / HRAM section (bytes no code names: a label alone on its line names the `ds` under it, and a
  `ds` inside a `UNION` is padding of a branch, not free); each WRAMX bank from the table in the tool, checked
  against `color/wram.asm` (a mismatch is printed); SRAM per bank and the reserved gaps. Constants come from an
  rgbasm state file (`-s equ,var:`) of `includes.asm`, so every `const_next` and `DEF` is resolved by the assembler
  itself (`RGBASM` overrides the assembler; `make check` passes the Makefile's).
- **Projection.** `johto_budget.json` holds the plan's §4 rates, low / central / high. An item is a fixed cost
  (Lot 10's content), a per-unit cost (`per`: 94 species, 223 maps, with a `built` count), or a gain. A step that
  lands Johto content marks its item `built` (or raises the count), because the bytes are then inside the measured
  room; forgetting it only makes the margin smaller. A gain needs a probe instead (`built_if: "nosection:bank31"`):
  R1's 16 KiB count until the section is really gone, and never twice.
- **Rule.** The only failure: the central projection plus the 96 KiB reserve does not fit in the free floating
  ROMX (`FAIL`, exit 1). A worst case that does not fit is a `WARNING`. The 96 KiB is the reserve of the 10.6
  go/no-go criterion: room for the content that no rate covers yet.
- **Crystal** (`--crystal`, not run by `make check`, skips when the clones are missing): re-measures Johto in
  `~/wd/pokecrystal` and `~/wd/pokecrystal-mobile-fra` without building them: maps (Johto landmarks without the
  Battle Tower, plus Routes 26-28, Tohjo Falls, the Victory Road Gate and the five Elite Four rooms, minus the mobile
  room: 223), `.blk` bytes, events at Crystal's encoded sizes, script and movement bytes (macro sizes read from
  Crystal's macros, the larger branch of an `if`), French text bytes, tilesets. `--write` stores it in the JSON;
  `tooling/b100_johto_budget.py` checks that the stored copy is current.

`make check` prints three lines; `--full` adds the projection per item, the pinned banks under 1 KiB, the WRAM runs,
each WRAMX bank's holes, SRAM, and the hook blocks. The ROM0 floor shown (300 B) is the one
`natures/b72_calcstat_golden.py` enforces.

## Id width checkers — `species_width.py`, `move_width.py` (Lot 11.0 skeletons, grown in 11.1)

Species ids become 16 bits in 11.4 and move ids 9 bits in 11.5 ([save-v6-plan.md](save-v6-plan.md)). A site that still
reads one byte is wrong for an id of 256 or more, silently. Each checker scans every `.asm` / `.inc` outside `ram/`,
`constants/`, `docs/` and `tools/` (`width_sites.py`) and counts the lines that name a symbol carrying the id: every
`w...Species...` and `MON_SPECIES`, `wPokedexNum`, `wNamedObjectIndex`, `wCurOpponent` (a species or the trainer marker since 11.2), `wMonHIndex` for species; the
struct field `Moves`, the selected, used, disabled and charging moves, `MON_MOVES` for moves. A line with the marker
`; species-lo ok` / `; move-lo ok` is an 8-bit access that is meant.

**Grown in 11.1** (the 11.0 review's M10): two more kinds of site. A **constant used as an operand of an instruction** (`cp PIKACHU`,
`ld a, MEW`, `cp NUM_POKEMON_INDEXES`; `cp TACKLE`, `ld a, SURF`): it compares only the low byte, so it would also match a Johto species
or a new move whose low byte is the same. A `db` or `dw` of a data table is not counted (a format decision of 11.4 and 11.5, not an
access). And **the routines that take an id** (`GetMonHeader`, `GetMonName`, `PlayCry`, `GetCryData`, `IndexToPokedex`,
`PokedexToIndex`; `GetMoveName`), because a caller can reach them without naming a listed symbol on the same line.

- Baselines `tools/gx/species_width_baseline.json` (976 sites in 168 files since 11.1, 701 in 133 before) and `move_width_baseline.json` (401 in 44, 272 in 38 before) hold
  the sites per file. `make check` **fails when a file gains a site** and says when the count went down (`--write`
  refreshes the baseline). They are name heuristics (they still miss reads relative to `hl` and a `wNamedObjectIndex` that is a move id outside a `GetMoveName` call): 0 sites is a gate, not a proof. The target is 0 at the end of 11.4 (species) and 11.5 (moves), when the rule becomes "any site".
- `--list` prints every site, `--files` the count per file. `tests/tooling/b110_v6_freeze.py` tests the symbol lists, the
  marker and the scan on synthetic sources, and checks the frozen save v6 addresses against `pokered.sym`.

## Species colours — `convert_mon_colors.py`, `mon_colors_sheet.py` (Lot 11.3)

`convert_mon_colors.py` built `data/pokemon/mon_colors.asm` once from the 10.0 tables (`--base-rev`), with Crystal's normal
pairs where Crystal has the species; the file is edited by hand since. `mon_colors_sheet.py BEFORE AFTER OUT` draws the
before / after contact sheets of all species (normal, shiny, the RED and YELLOW styles, which must not change) from two built ROMs.
See [mon-colors.md](mon-colors.md).

## The wCurMap audit — `tools/gx/region_audit.py` (Lot 12.1)

A Johto map id aliases a Kanto one, so each read of `wCurMap` must know the region or say why it need not
([regions.md](regions.md#the-wcurmap-audit-lot-121)). The checker scans the sources (not `ram/`, `docs/`, `tools/`) for
code lines that name `wCurMap`, plus the uses of the `ld_kanto_map` macro, and fails (exit 1, `UNMARKED file:line`) on
a reader with no `; region: aware|Kanto id|Kanto-only, <why>` tag in its line or in the comment right above. It runs in
`make check`; `--list` prints every reader with its kind, `--root DIR` scans another tree (the test's scratch tree).

## Unreferenced labels — `tools/gx/unreferenced_labels.py` (Lot 10.0)

Lists the labels of the release build that no source names: dead code or data, the reclaim candidates of
[johto-engine-plan.md §1.6](johto-engine-plan.md#16-reclaim-list). It reads `pokered.sym` (the debug `.sym` tells
debug-only code apart), `pokered.map` for the sizes (a label runs to the next global label of its bank), and the
tokens of every `.asm` / `.inc` file and of the Python in `tools/gx/`.

| Kind | Meaning |
|---|---|
| referenced | named anywhere but its own definition (an `assert` does not count), or run into by the code above it (an instruction that is not an unconditional `ret` / `jp` / `jr`; in the audio data of `crysaudio/`, a stream not ended by `sound_ret`, `sound_jump` or `sound_loop 0`) |
| tests only | named only by `tools/gx/*.py`: a test entry point, kept |
| built | a name a macro or an interpolation makes (`\1_Blocks`, `ToggleData_{...}`): the tool cannot tell, so it never reports it |
| allowed | matches `tools/gx/unreferenced_allowlist.txt` (regex, then `#` and the reason): tables reached by pointer arithmetic |
| candidate | defined and never named again |
| reached | named, but only by dead code: no root reaches it (roots: allowed, tests only, built, names written outside any label). Cycles of dead labels are dead too (the channels of a song nobody plays) |
| debug only | named only under code that only the debug ROM links |
| alias | dead by name, but a live label starts at the same address, so the bytes are live |

`make check` prints two lines: counts and bytes, then the largest dead directories. `--list` prints every candidate
and reached label with its file, size and address. The report never fails the build; an allowlist line that
matches no label prints a `WARNING` (stale). What it cannot see:
- a label reached by a computed address from another label (a table indexed past its first entry): allowlist it;
- a table entry that is named but never used: every Crystal song is in `crysaudio/music_pointers.asm`, so an unplayed
  song is "referenced". Songs nobody plays stay a manual audit (R2 of the plan);
- code that runs into the next label through a macro the fall-through rule does not know (`falls_through` lists
  the code macros it knows).

## ROM size — 2 MB (Batch 6, B6.0c)

The ROM grew from 1 MB (64 banks) to **2 MB (128 banks, `$00-$7f`)** to leave about 1 MiB of
free ROMX for the follower views and breeding ([next-batch-plan.md](next-batch-plan.md#batch-6-validated-2026-11-17)).
MBC3 addresses up to 128 banks with its 7-bit `rROMB` register, so the cartridge type
`MBC3+TIMER+RAM+BATTERY` (`$10`) is unchanged; only header byte `$0148` changes, from `$05` to `$06`.

| Piece | What changed |
|-------|--------------|
| `main.asm`, section `"ROM size"` | 3 bytes (`Rom2MBCheck`: `ldh a, [hLoadedROMBank]` / `ret`) pinned at `ROMX[$7ff0]` of bank `$7f`. `rgblink` writes the file up to the last bank that holds a section, padding the gaps with `-p`; `rgbfix` then derives the size byte from the file size (it only pads up to a *valid* size, it cannot grow a ROM past its last section). Without the section the ROM would stay 1 MB until the first section spilled into bank `$40`, and its size would then jump without notice. |
| `Makefile` | nothing: `-p 0x00` / `-p 0xff` pad the empty banks, `rgbfix` sets the size byte and both checksums. |
| `layout.link` | nothing: it pins sections to banks; floating sections go to any bank with room, `rgblink` knows no maximum bank other than the MBC limit. B6.8 pinned the four `"Follower Backs"` sections to banks `$40-$41`; B6.8b replaced them by five `"Follower Views"` sections in banks `$40-$44` (empty sections included: a pinned section must exist). Checked by temporary sections: 27 sections of one bank each went to `$2d` ... `$52` and ran through `gx.call`. |
| `tools/gx/bank_space.py` | reads the empty banks (`ROMX bank #N: EMPTY` in the map), reports the ROM size, the free bytes below / above `$40` and the empty banks as ranges. |
| `roms.sha1` | **not updated**: it holds the hashes of the original pokered / pokeblue ROMs and is used only by `make compare`, which the CI runs for the `pret` organization only (`if: github.repository_owner == 'pret'`). In this fork the ROM has differed from those hashes since the first GX batch, so `make compare` fails and is not part of any check. |
| CI (`.github/workflows/main.yml`) | nothing: it builds with `make`, uploads whatever size the ROMs are. |
| Tests | `tooling/b60c_rom_size.py` (below); `day-night/b56_layout.py` now expects size byte `$06`. |

A 2 MB ROM costs nothing at run time (the bank switch is the same write), but flash
cartridges and some emulators need the matching header: `$0148 = $06` and the file size are
checked by `tooling/b60c_rom_size.py`, with both checksums.

## Test harness — `tools/gx/harness.py`

See [tools/gx/tests/README.md](../tools/gx/tests/README.md). Tests live in
`tools/gx/tests/<feature>/` (the folder is named after the `docs/` page of the
feature) and write their screenshots and videos (with sound) to
`~/Images/pokemon-gx-tests/<feature>/`. The game is French: tests assert the
labels the game prints (`OBJET`, `SAUVER`, `ATTAQ`...), see [french.md](french.md).

**Setup.** One venv with the pinned requirements (`tools/gx/requirements.txt`:
PyBoy **2.9.0**, Pillow 12.3.0, NumPy 2.5.4; 2.9.0 is the latest on PyPI, released
2026-10-30, and the version that runs the end of ROM0 correctly, see below):

```sh
python -m venv /tmp/gxvenv && /tmp/gxvenv/bin/pip install -r tools/gx/requirements.txt
make                                          # both ROMs (the tests need the .gbc and the .sym)
GX_PYTHON=/tmp/gxvenv/bin/python GX_WORKDIR=/tmp/gxwork tools/gx/run_tests.sh [tests]   # default: all of them
```

`run_tests.sh` runs `tools/gx/tests/*/*.py`, 171 scripts after Batch 7 (the 4 `make_*` fixture generators among them only print SKIP), `GX_JOBS` (4) at a time,
one log each, and prints a table with the exit status, the FAIL count and the time of
every test. Most scripts take seconds to a couple of minutes; the long one is
`battle-rules/t12_battle_rules.py` (about 10 minutes, thousands of rolls per rule), and
recording videos is what makes the others slow, hence `GX_VIDEO=0` (the CI sets it).
Never run two suites with the same `GX_WORKDIR`, and never edit `run_tests.sh` while it runs.

**Helpers added by Batch 5** (all in `harness.py`):

| Helper | Use |
|--------|-----|
| `set_rtc(day, h, m[, s])`, `get_rtc()`, `rtc_flags()`, `set_rtc_raw_dh()` | write / read the MBC3 clock through its registers, as the game does (halted, overflowed clocks too) |
| `wait_seconds(s)`, `rtc_frames(s)` | run for some clock seconds (a second is about 30 frames: CGB double speed) |
| `clock()` | the game's own time `(weekday, h, m, s, wTimeOfDay)` after the loop refreshed it |
| `reboot()` | power-cycle the cartridge, keeping the cartridge RAM and the clock |
| `clock_ui(hour, minute, weekday)` | answer the clock-set screens (New Game, CONTINUE on an old save, title-screen reset) |
| `continue_game()`, `save_game(label="SAUVER")` | release ROM: title screen, CONTINUE, A through the one-time screens; START > SAUVER until `SaveGameData` has run |
| `GX(..., rom_dir=...)` / `$GX_ROM_DIR` | run another build of the game (an older commit, to make a save with it or to tell a regression from an old failure); `const()` reads that build's sources |
| `GX(..., sav=..., rtc=...)` | start from a cartridge RAM file (and clock file) |
| `sram(bank, addr, n)`, `set_sram(bank, addr, data)` | read / write the cartridge RAM as the emulator holds it (the game selects its bank before each access); `tools/gx/save_tools.py` has the matching helpers on `.sav` bytes (file offsets, the game's checksum, the GX extension block of B6.3) |
| `give_machine()`, `start_menu()`, `battle_menu()`, `screen_text()`, `call_async()` | see the docstrings: TMs go to the BOITE CT, the menus are driven by their French labels |

**Fixtures.** `tools/gx/tests/save-compat/fixtures/b54ff977.sav` + `.json` is a save
written by the **release ROM of the build before Batch 5** (commit `b54ff977`: English,
no clock, no happiness), with the expected RAM regions read from that build. It is rebuilt
by `save-compat/make_old_save.py --regenerate` (it rebuilds the old commit outside the
repo). `day-night/fixtures/save_before_b56.ram` is a save of the same build (Pallet Town; the
time-based encounter test patches it into a Route 1 save) for `b58_old_save.py`. A newer build must keep loading them: this is the guard of the
"no save layout change" rule ([day-night.md](day-night.md#hard-constraint-old-saves)).

`save-compat/fixtures/v2_205ed4d4.sav` + `.json` + `.rtc` is the same for **save version 2**, written
by the release ROM of commit `205ed4d4` (the build just before B6.3: happiness bytes that are not 70, a
Bulbasaur nicknamed `BULBASAUR`, a Day Care mon, no SRAM extension block). Rebuilt by
`save-compat/make_v2_save.py --regenerate`. `b63_v3_migration.py`, `b63_corruption.py`, `b63_new_game.py`
and `b63_power_cut.py` ([breeding.md](breeding.md#save-v3-b63)) derive their saves from it. Each later save version gets
its own fixture the same way, made from the commit just before the change: `save-compat/fixtures/v3_14480da6.sav` + `.rtc` + `.json`
(made by `make_v3_save.py --regenerate` from the release 6.9 build, 87 Pokémon, 9 eggs, both Day Care slots, two Hall of Fame teams) is the input of every
Batch 7 migration test ([natures.md](natures.md#migration-save-version-4)).

**Helpers added by Batch 7.** Two Python modules write the rules again, independently of the assembly, so that a test compares the ROM
with a model and not with itself: `tools/gx/nature_tools.py` (the stat formula with EVs and nature, the EV gain and vitamins, `DerivedNature`, the trainer hash,
the v3 to v4 struct conversion, and `run_in_wram` for the small test programs) and `tools/gx/link_tools.py` (the Cable Club wire format and the scripted `Partner`
of the harness); `save_tools.py` gains the keyed checksum (plain or keyed, read from `GX_V4_CHECKSUM_KEY`) and the struct walkers. `gen_ev_yields.py` is a generator like the others (`python -I`,
writes only `data/pokemon/ev_yields.asm`), with one difference worth knowing: it reads PokeAPI's `pokemon_stats.csv` **pinned at a commit**
(`POKEAPI_REF`), so a re-run gives the same table on any day. `GX_POKEAPI=<csv dir>` makes `natures/b71_data.py` compare the ROM with
that CSV through an independent unpacking; without it the comparison is skipped.

### Pitfall: the MBC3 clock in PyBoy

The cartridge has a real-time clock (`docs/day-night.md`). `gx.set_rtc` / `gx.get_rtc` /
`gx.wait_seconds` / `gx.reboot` drive it; PyBoy counts it in CPU cycles, so with the
game in CGB double speed a clock second is about 30 frames. PyBoy 2.8.1 also
mis-executed code at the very end of ROM0 (`$3ff6-$3fff`) and crashed the game after a
code shift; the requirement is 2.9.0. Cartridge RAM is `<rom>.ram` (the harness's `sav=`
copies there; an older build's `.sav` is the same bytes), the clock `<rom>.rtc` (`rtc=`).

### Pitfall: switchable WRAM

On the GBC, `$d000-$dfff` is switchable WRAM: the game data lives in bank 1 and the
color code maps bank 2 (palettes) for a while, sometimes across a frame boundary. The
harness used to read RAM through the mapped bank: once a frame ended inside
`ColorNonOverworldSprites`, `wIsInBattle` read 0 (it shares its address with the
sprite palettes of bank 2) and a battle test thought the battle was over. `r8`,
`w8`, `r16`, `w16` and `mem()` now always access bank 1 for that range; use
`gx.mem(addr)` instead of `gx.pb.memory[addr]` in tests.

### Pitfall: the debug party and the RNG depend on the code's timing

`boot_debug()` runs the game's own New Game, and `AddPartyMon` rolls the DVs from `rDIV`, so any code
that changes the number of cycles before it (B6.3 added a `callfar` to `InitPlayerData`) gives the
debug party other DVs, and the battle RNG another sequence. A test that assumed Haunter was male, that
its mon was faster than a level 100 foe, that 4 Ultra Balls out of 5 catch, or that an alpha's
Attack DV is 15 failed for that reason only (`b62_hud`, `type-chart/t11`, `t12`, `b58_encounters`).
Write the DVs, speed and HP a check depends on, retry what is random, and keep statistical checks loose.

### Pitfall: `gx.call` of a routine that prints text

`BattleTransition` copies `wTileMap` into the window map and shows the window
(`hWY = 0`) for the whole battle-start flash. In the game, every text box is closed by
`CloseTextDisplay`, which rebuilds `wTileMap` from the map (`LoadCurrentMapView`). A
routine run with `gx.call` returns without it: `gx.call("_GivePokemon")` (the media
scripts' `give_mon` / `add_mon`) leaves its "... obtient ...!" box in `wTileMap`, and the
next battle shows that box during the flash, its letters drawn with tileset tiles once the
font is unloaded (garbage glyphs). Real gameplay never does this (checked frame by frame:
wild battles in Route 1 grass and a Route 3 trainer, day and night, follower on and off,
release ROM, same as the pre-Batch 5 build). After such a call, run
`gx.call("LoadCurrentMapView")` before recording, or add the party with `AddPartyMon`,
which prints nothing.

### Pitfall: `gx.call` that never ends, and no TimeoutError

Symptom: a test that loops over `gx.call` / `call_async` (for example `ReadTrainer` over every party) stops at one
call, prints no `FAIL` line, and only dies at `run_tests.sh`'s 1800 s `timeout`. A `tick()` that never returns cannot
be interrupted from Python, so `max_frames` does not help. Seen in B9.1: `ReadTrainer` of YOUNGSTER 10 on the B9.1
ROM, an ENGINEER party before it (the timing of the game decides which call it hits).

Cause, found by bisecting the harness: `call_async` injected the call at `DelayFrame.check` and made the routine
return onto that same address, which carries the PyBoy hook. After a hook, PyBoy single-steps the instruction at `PC`,
and it never finishes a `halt` that waits for an interrupt: the frame never ends. It only wedges when no interrupt is
pending at that instant, so it depends on the boot phase and on every cycle the game spends.

Fix, in the harness (`call_async`):
- the routine returns to `$0038` (ROM0 pad bytes, the crash vector: no game code runs there), which carries the
  hook that catches the return at the exact instruction;
- when that hook restores the caller, `PC` goes to the `nop` before `DelayFrame`'s `halt`, so PyBoy never has to
  single-step the `halt`;
- the two entry hooks (`DelayFrame.check`, `Joypad`) are removed as soon as the call is injected (PyBoy cannot remove
  the hook that is running: it goes at the return), and the return hook is removed by the next `done()` or `tick()`;
- a call that nobody polls is restored by the next `gx.tick()`.

If a PyBoy still wedges, a watchdog thread of the harness notices a single `tick()` that lasts more than
`$GX_TICK_SECONDS` (default 60) wall seconds: it prints `FAIL <test>: PyBoy wedged ... (PC, SP)` and exits with status 3,
instead of the 30 minute silence. A routine
that merely does not return raises `TimeoutError` after `max_frames`, with the `PC`, `SP` and ROM bank in the message.
`tooling/b91_gx_call.py` is the regression test (the party reads that wedged, at four boot phases, and the timeout).

### Stack low-water mark

`gx.stack_paint()` fills the unused stack (`$df00` up to `SP`) with a pattern; run the scenario; then
`gx.stack_low()` is the lowest stack address written and `gx.stack_depth()` the bytes used at the deepest point
(`$e000 - low`, the stack in use at the paint included). The stack is 256 bytes. Each `gxhook` level keeps 6 bytes
for as long as the hook runs, and the dispatch needs 16 at its peak, so a test of abilities that trigger items (B9.8,
B9.11) paints at the start of a scripted battle and asserts `gx.stack_low() > 0xDF20` at the end. A pushed byte equal
to the pattern (`$a5`) at the very bottom is missed: at most one byte.

### Pitfall: PyBoy hooks and interrupts

A PyBoy hook (`hook_register`, `gx.watch`, `gx.stub`) is a breakpoint. PyBoy puts the original opcode back, runs
the callback, single-steps one instruction and re-arms the breakpoint. If an interrupt is taken during that step,
for example because the callback wrote `IF`, and the handler then runs into another hooked address, the emulator
can wedge: no frame ends and `gx.call` never times out (see the two sections above for the other cause and the guard). This was observed in B9.1 when forcing a VBlank from hooks
on every dispatcher instruction while `SetRomBank` and `$0040` were hooked too. Two ways to avoid it:
- never request an interrupt from a hook callback while other hooks sit on the interrupt path;
- interrupt with the hardware instead. `tooling/b91_hook_dispatch.py` arms the timer (`DIV` reset, then `TIMA`
  set to overflow after k steps of 4 M-cycles) and reads the interrupted PC from a hook on `Timer`, which runs
  with IME off.

## Continuous integration — `.github/workflows/main.yml`

The workflow comes from pret (build on Linux and macOS, `checkdiff.sh`); batch 4
added the GX checks and the scripted tests to it. It runs on every push to `master`,
on every pull request, and by hand (Actions tab → CI → *Run workflow*). Pushing a
feature branch alone does not run it: open a pull request.

```mermaid
flowchart LR
    T["push master / pull request /<br>workflow_dispatch"] --> B & M
    subgraph B[build · ubuntu-26.04]
        B1[rgbds from source] --> B2[make + checkdiff.sh] --> B3[make check] --> B4[upload artifact<br>roms]
    end
    subgraph M[build-macos · macos-latest]
        M1[rgbds from source] --> M2[make + checkdiff.sh]
    end
    B4 -->|needs: build| S
    subgraph S[tests · ubuntu-26.04]
        S1[rgbds release binaries<br>SHA-256 checked] --> S2[download roms] --> S3[Python 3.14 +<br>requirements.txt] --> S4[run_tests.sh] --> S5[upload logs<br>screenshots on failure]
    end
```

### What each piece is for

| Piece | Why |
|-------|-----|
| `make check` in `build` | The text width linter fails the job on a text wider than its box, and the Johto budget on a projection that no longer fits; the ROM space and unreferenced-label reports only warn. All need the `.map` / `.sym` files the build just wrote. |
| artifact `roms` | The tests run on the ROMs the build job produced, not on a second build: *build once, test what was built*. Jobs run on separate machines, so files pass between them as artifacts (kept 7 days). |
| `needs: build` | The tests job waits for the build and is skipped when it fails. |
| rgbds release binaries in `tests` | The harness resolves constants with `rgbasm` (`GX.const`). Building rgbds again would cost a minute; the official Linux binaries of the same version are downloaded instead, and their SHA-256 is compared with the one pinned in the workflow (`rgbds_linux_sha256`), so a replaced file on the release page fails the job instead of running. |
| `tools/gx/requirements.txt` | Exact versions of PyBoy, Pillow and NumPy: the CI and a local venv install the same thing. `setup-python` caches the pip downloads, keyed on this file. |
| Python 3.14 | The latest Python with wheels for every dependency: 3.15.0 came out on 2026-10-09 and PyBoy 2.9.0 has no 3.15 wheel yet (checked on PyPI on 2026-11-16). Move to 3.15 when PyBoy publishes one. |
| `GX_VIDEO=0`, `GX_OUT` | No videos in CI (faster, no ffmpeg); screenshots go to the workspace and are uploaded only when a test failed. The logs (one per test, with every OK / FAIL line) are always uploaded. |
| `GX_JOBS=4` | Four tests at a time: GitHub's standard Linux runners have 4 vCPUs for public repositories (2 for private ones: lower it there). |
| `timeout-minutes: 60` | A test stuck in a loop stops the job instead of using minutes up to the 6-hour default. |

Measured locally (2026-10-16, `GX_VIDEO=0`, 4 at a time, when there were 29 scripts): 0-5 s
each, `t12_battle_rules` (4000 rolls per rule, statistical checks) about 10 minutes, so
the job lasts as long as that test. The suite had 150 scripts after B6.8b (171 after Batch 7) (many of them
play menus and clocks, a few tens of seconds each); read the table of `run_tests.sh` for
the current times. Recording videos is what makes the local runs
slow: every other frame goes through Pillow and ffmpeg.

### Security choices

- **`permissions: contents: read`** at the top: the automatic `GITHUB_TOKEN` of every
  job can only read the repository. Nothing in this fork needs more. (pret's steps
  that push symbols run only in `pret/pokered` and would need `contents: write`.)
- **Actions pinned by commit SHA** (`actions/checkout@3d3c42e… # v7.0.1`): a tag such
  as `v7` can be moved to other code by whoever controls the action's repository; a
  commit SHA cannot. The comment keeps the version readable. pret's
  `EndBug/add-and-commit@v10` is left as is: it never runs here.
- **No secrets** are used. Pull requests from forks get a read-only token and no
  secrets anyway; the workflow does not use `pull_request_target`, which would run
  fork code with the base repository's rights.
- **`concurrency`** cancels the previous run of the same branch or pull request when
  a new commit arrives: only the last commit is worth testing.

### Reading a run

The summary of the tests step is the table of `run_tests.sh`: one line per test with
its exit status, its FAIL count and its time. On a failure, download the
`test-logs` artifact (the test's log shows which check failed and the values it
read) and `test-screenshots` (the PNGs the test took, `fail.png` when it stopped on
an assertion). The same run locally:

```sh
GX_VIDEO=0 GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch> tools/gx/run_tests.sh
```

### Updating versions

Versions were checked when the workflow was written (2026-10-16): rgbds v1.0.4
(latest release), actions/checkout v7.0.1, actions/setup-python v7.0.0,
actions/upload-artifact v7.0.2, actions/download-artifact v8.0.2, Ubuntu 26.04
runners (latest LTS; actionlint 1.7.12 does not know this label yet), PyBoy 2.8.1 (2.9.0 since Batch 5),
Pillow 12.3.0, NumPy 2.5.4. To update an action, take the commit of its new release
tag (`gh api repos/<owner>/<action>/commits/<tag> --jq .sha`) and change the SHA and
the comment together. Dependabot can open these pull requests by itself (it
understands SHA pins with a version comment) with a `.github/dependabot.yml`.

## Crystal map converter — `tools/gx/crystal_import/` (Lot 10.5a)

Not part of `make check` or the build: a developer tool that reads `~/wd/pokecrystal` and writes committed sources
under `gfx/tilesets/johto/` and `maps/johto/`. Pipeline, format and collision mapping, limits and its two tests
(`tests/johto/b105a_converter.py`, `b105a_johto_render.py`): [crystal-import.md](crystal-import.md).

`python3 -m crystal_import.header_v2` (Lot 12.0, report only) measures the Johto maps against the map header v2 layout, writes
a map out in it (`--emit`) and checks the limits (`--check`); `tests/johto/b120_header_v2.py` pins the numbers of
[johto-map-header-v2.md](johto-map-header-v2.md).

## Battle stack depth — `tools/gx/stack_merged.py`

Plays the deepest entry-ability and bounce paths (AI withdrawal into an entry ability, Magic Bounce on status moves, wild
and trainer, both sides) in real turns with the stack `$df00-$dfff` painted, and prints the bytes used. The rule is at
least 32 bytes free; the script exits 1 below it. Run it after any change that deepens a battle path:
`GX_WORKDIR=<scratch> GX_VIDEO=0 $GX_PYTHON tools/gx/stack_merged.py` on a built tree (`GX_TREE` measures another
checkout). Last measured: 195 bytes used in the deepest path (AI withdrawal into Imposter against a Defiant player).

## Claude Code setup — `.claude/`

`.claude/CLAUDE.md`, `rules/` (loaded by path), `skills/` (`gx-test`, `gx-brief`, `gx-integrate`, `gx-release`, `gx-map`,
`gx-ideas`), `agents/` (`gx-worker`, `gx-reviewer`, `Explore`) and `hooks/` (session context, a bash guard for commands that
burned the project, the text-width check after an `.asm` edit, a stop guard for dirty agent worktrees) are public: no
private path or id. Private notes live in `CLAUDE.local.md` and `.claude/settings.local.json` (not in git).
`tests/tooling/claude_setup.py` checks the files and replays JSON fixtures through every hook; `run_tests.sh` refuses a
`GX_WORKDIR` inside a checkout or under `/tmp`.
