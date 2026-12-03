# GX tooling

Checks that run without an emulator, and the headless test harness. Everything is
Python 3 with no dependency except the harness (PyBoy, Pillow, NumPy).

```sh
make check        # builds the ROMs, then check_text.py and bank_space.py
```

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
(on 2026-11-17: the tilesets banks and `bank31`, the GBC color data, are full, and Battle Core
has 14 bytes of room: hooks there stay `callfar`s into their own sections).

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

Cause, found by bisecting the harness: `call_async` injected the call at `DelayFrame.halt` and made the routine
return onto that same address, which carries the PyBoy hook. After a hook, PyBoy single-steps the instruction at `PC`,
and it never finishes a `halt` that waits for an interrupt: the frame never ends. It only wedges when no interrupt is
pending at that instant, so it depends on the boot phase and on every cycle the game spends.

Fix, in the harness (`call_async`):
- the routine returns to `$0038` (ROM0 pad bytes, the crash vector: no game code runs there), which carries the
  hook that catches the return at the exact instruction;
- when that hook restores the caller, `PC` goes to the `nop` before `DelayFrame`'s `halt`, so PyBoy never has to
  single-step the `halt`;
- the two entry hooks (`DelayFrame.halt`, `Joypad`) are removed as soon as the call is injected (PyBoy cannot remove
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
| `make check` in `build` | The text width linter fails the job on a text wider than its box; the ROM space report only warns. Both need the `.map` / `.sym` files the build just wrote. |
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
