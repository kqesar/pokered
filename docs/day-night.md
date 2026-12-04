# Day / night clock (Batch 5, B5.6)

The game knows the time of day: the cartridge has a real-time clock (MBC3 + TIMER), the
player sets it once, and the game keeps `wTimeOfDay` (morning / day / night) up to date
as pokecrystal does. This step is the **clock**; its users come after (B5.7 palettes,
B5.8 wild encounters, B5.9 evolutions, B5.11 trainer card, grooming).

Ported from pret/pokecrystal: `home/time.asm` (`GetClock`, `FixDays`, `FixTime`,
`SetClock`), `engine/rtc/rtc.asm` (`GetTimeOfDay`, `StartClock`, `_InitTime`),
`engine/rtc/timeset.asm` (`InitClock`, `SetDayOfWeek`). The texts are French.

## Hard constraint: old saves

A save written by the game before Batch 5 (commit `b54ff977`) must load and play. The
clock therefore takes **no new saved byte**: it uses bytes that were `ds` filler inside
`wMainData` (the saved WRAM block), which every older save holds as 0. The byte map is in
[happiness.md](happiness.md#saved-data) (stated once, there): the clock owns the 5 bytes of the
former `ds 5` after `wOverworldFpsFlags` (`wStartDay` .. `wRTCFlags`, 0 = "no clock set") and, in the
7-byte block before `wPlayTimeHours`, `wTimeOfDay` and `wCurTimeOfDay` (0 = morning, refreshed at
once); the other bytes of that block belong to the happiness step and the daily flags.

Why they read 0: `Init` clears all of WRAM at power-on, `PrepareOakSpeech` clears
`wPlayerName`..`wBoxDataEnd` at New Game, and nothing in the game before B5.6 wrote there
(they were unused filler, no label). `tools/gx/tests/save-compat/b5_old_save.py` checks it
on a real old save (`save-compat/fixtures/b54ff977.sav`, written by the `b54ff977` release
ROM with `make_old_save.py`; the `day-night` tests use the same file): the 12 bytes are 0,
the checksum is good, the time is asked exactly once, and the file rewritten after the
time question differs from it only by the clock's bytes, the save version and the
happiness bytes (B5.5 migration) and what a running game changes (music channels, play
time). `b56_layout.py` pins the layout: sizes and SRAM addresses of
`wMainData`, `sGameData`, party, box are those of `b54ff977`.

Transient bytes (not saved) went to free space:

| Where | Label | Use |
|-------|-------|-----|
| HRAM `$fffc-$fffe` (the `ds 3` at the end) | `hHours`, `hMinutes`, `hSeconds` | the in-game time (Crystal's names; also where the raw RTC reading is staged) |
| WRAM0 `$defa` | `wCurDay` | in-game day number; weekday = `wCurDay % 7`, 0 = Sunday |
| WRAM0 `$defb` | `wRTCBootStatus` | bit 0 `BIT_RTC_LOST`: the clock was halted / overflowed / impossible at power-on |

These are the last free bytes of HRAM (0 left) and nearly of WRAM0 (4 left) in this
build. `wCurDay` and `wRTCBootStatus` live in section `"Clock State"` (`layout.link`,
under the stack, with `wFollowerMap`). Mind that `$d000-$dfff` is switchable WRAM on the
GBC: the main thread always has bank 1 mapped when it reads them.

## The clock

The MBC3 chip counts seconds, minutes, hours and a 9-bit day counter, on its own battery.
The in-game time is **the RTC plus a start offset** chosen by the player:

```
in-game time = RTC + (wStartDay, wStartHour, wStartMinute, wStartSecond)     (carries run from seconds up to the day)
```

The offset is saved (`wMainData`), so the player's wall clock and the game's may differ and
the game still reads right after a power cycle.

```mermaid
flowchart LR
    RTC[(MBC3 RTC<br/>S M H DL DH)] -->|GetClock: latch, read| RAW[hSeconds hMinutes<br/>hHours wCurDay]
    RAW -->|FixDays: DL mod 140,<br/>rewrite the RTC if changed| RAW
    RAW -->|FixTime: + wStart*| TIME[in-game time<br/>hHours hMinutes hSeconds wCurDay]
    TIME -->|GetTimeOfDay| TOD[wTimeOfDay<br/>MORN_F DAY_F NITE_F]
```

Hardware notes (also as comments in `engine/rtc/rtc.asm`):

- `rRAMG = $0a` enables SRAM *and* the RTC registers; `rRAMB = $08-$0c` maps one RTC
  register (S, M, H, DL, DH) at `$a000` instead of a SRAM bank; writing `$00` then `$01`
  to `rRTCLATCH` (`$6000`) snapshots the running counters so the five reads agree. Every
  access sets `rRAMB` itself and leaves `rRAMG` disabled.
- DH: bit 0 day counter bit 8, bit 6 halt, bit 7 overflow (more than 511 days).
- `SetClock` halts the clock while it writes the registers, so no tick or carry lands in
  the middle of an update (Crystal does not; Pan Docs ask for it), then writes DH as given
  (halted or running).
- **Access timing.** Pan Docs recommend 4 µs between two RTC accesses, "4 M-cycles in
  Normal Speed Mode". This game runs in CGB double speed (the colour hack), where 4 µs are
  8 M-cycles, while Crystal's code was timed for normal speed: its latch writes were 5
  M-cycles apart here (2.4 µs). `LatchClock` has 3 `nop`s and every access of `GetClock` /
  `SetClock` is 8+ M-cycles after the previous one; `b56_rtc_timing.py` walks the machine
  code and checks it (no emulator models this).
- Only the main thread touches this. VBlank never uses SRAM, but `UpdateTime` must not
  run while a SRAM-based copy is pending (sprite buffers are copied within their own call).

**140 days.** Day 0 is whatever day the cartridge's counter was at; `FixDays` keeps it in
0-139 (and rewrites the RTC), 140 being 20 whole weeks, so the weekday never shifts at the
wrap. The 256 bit is folded the same way as Crystal (two subtractions).

**Times of day** (`constants/time_constants.asm`): night 00:00-03:59, morning 04:00-09:59,
day 10:00-17:59, night 18:00-23:59. `MORN_F` 0, `DAY_F` 1, `NITE_F` 2, as in Crystal.

## Flows

```mermaid
sequenceDiagram
    participant Boot as Init (power-on / soft reset)
    participant New as New Game (Oak's speech)
    participant Cont as CONTINUE
    participant Title as Title screen
    participant World as Overworld loop
    participant Save as Save file (SRAM)

    Boot->>Boot: StartClock: read the RTC, halted, overflowed or impossible?<br/>set wRTCBootStatus, reset it to 0 and keep it halted
    Title->>Title: Down+Select+B held: ResetClockCombo
    Title->>Save: load, InitClock, SaveGameData
    New->>New: InitClock (hour, minute, weekday), before Oak's first word
    New->>Save: (in WRAM; written by the first SAUVER)
    Cont->>Cont: wRTCFlags bit 0 = 0 (old save) or wRTCBootStatus bit 0?
    Cont->>Save: InitClock, then SaveGameData at once (asked once)
    World->>World: OverworldLoopDelay: farcall UpdateTime, every iteration
```

- **`StartClock`** (`home/init.asm`, after the WRAM clear): reads the clock; a halted
  clock (battery lost), the overflow bit (left off for over 511 days) or a time no clock
  can show (S or M 60-63, H 24-31: registers of a blank chip) sets `BIT_RTC_LOST`: the
  stored offset no longer matches. Such a clock is reset to day 0, 00:00:00 and **left
  halted** until the player sets the time (`InitTime` starts it). The halt bit is what
  carries the loss to the next boot if the game is turned off before the question (Crystal
  writes `RTC_RESET` in `sRTCStatusFlags`, SRAM, for that); the reset gives the new offset
  valid registers to count from (an hour register at 30 would wrap to 0 without a day).
  A healthy clock is only folded by `FixDays`.
- **New Game** (`engine/movie/oak_speech/oak_speech.asm`, after the debug-mode check):
  `InitClock` before Oak's picture. The debug ROM skips it.
- **CONTINUE** (`engine/menus/main_menu.asm`, after the "A" on the save info):
  `ContinueClockCheck` asks the time if `wRTCFlags` bit 0 is 0 (a save older than B5.6, or
  a New Game never answered) or the clock was lost. The answer is **written to the save
  at once** (`SaveGameData` of exactly what was loaded, plus the clock), so the question
  is asked once, not at every session; the party, boxes and the rest are byte for byte the
  loaded ones.
- **Down + Select + B** on the title screen: `ResetClockCombo` loads the saved game, asks
  the time again and saves it, with no password. `CheckForUserInterruption` ends the title screen when these three are
  held, as it does for Up + Select + B (the save-erase dialogue). Without a save it does
  nothing.
- **Overworld**: `OverworldLoopDelay` (`engine/overworld/overworld_fps.asm`) calls
  `UpdateTime` at every iteration, 30 or 60 times a second: about 400 cycles of 70224 per
  frame (0.5 %). Crystal does the same (`UpdateTimeAndPals`). Menus and battles do not
  refresh; code that needs a fresh value there calls `UpdateTime` itself.

`InitTime` solves `offset = wanted - RTC` field by field with borrows (seconds, minutes,
hours, days: a day borrow adds 140, then the weekday offset is reduced to 0-6, as
Crystal's `_InitTime`). On a lost clock it first resets the RTC to day 0, 00:00:00,
running, which also clears the overflow bit (Crystal's `SaveRTC`). The screens
edit `wStartDay..wStartSecond` in place as the chosen weekday / hour / minute / 0; `InitTime`
replaces them by the offsets, each field read before it is written.

## Clock-set screens (French)

`engine/rtc/timeset.asm`: "...Zzz... Hein? Quoi? Tu m'as réveillé! Tu peux regarder l'horloge
pour moi?", then the hour (`NUIT` / `MATIN` / `JOUR` and a 24-hour value), the minute and
the weekday (`LUNDI` … `DIMANCHE`), each in a small box centered on the screen (columns
3-16) with ▲ ▼ on its border right above and below the value (the first digit): UP / DOWN
change (wrapping, auto-repeat when held), A confirms, an OUI / NON box asks "c'est bien ça?"
(NON goes back to that value). The default is Monday 10:00, as Crystal's default hour. A
response by period closes it (Crystal's overslept / yikes / so dark). The ▲ tile is the
town map's `up_arrow.1bpp`, copied to BG tile `$01`; ▼ is the font's.

## What other steps use

| Need | Use |
|------|-----|
| Fresh time | `farcall UpdateTime` (clobbers all registers). Sets `hHours`, `hMinutes`, `hSeconds`, `wCurDay`, `wTimeOfDay` |
| Period of the day | `wTimeOfDay` (`MORN_F` / `DAY_F` / `NITE_F`); `MORN`, `DAY`, `NITE` are the bit masks |
| Palettes (B5.7) | `wCurTimeOfDay`: the period the outdoor palettes were last tinted for (saved, 0 = morning); written by `SetOverworldTint` and the fade, see Colors |
| Weekday | `GetWeekday`: `a` = `wCurDay % 7`, 0 = Sunday, by a plain `call` from the "Clock" section (B5.11's code is included there for that reason). Names: `GetWeekdayName` (`a` = weekday, `de` = 9-byte buffer, `@` terminated; unused so far), `WeekdayAbbreviations` (DIM..SAM, trainer card) |
| "Once a day" (B5.11) | `wDailyFlags` bits + `wDailyFlagsDay`, cleared lazily by `RefreshDailyFlags` when `wCurDay` changed (see [happiness.md](happiness.md#daily-flags)). The 140-day wrap is a change like any other; the same day number 140 days later is the one blind spot |
| Trainer card | `DrawTrainerCardClock` (`UpdateTime`, then weekday and `HH:MM` on row 9) |
| Hour edges | `MORN_HOUR` 4, `DAY_HOUR` 10, `NITE_HOUR` 18 |
| Wild grass (B5.8) | `wGrassRate` / `wGrassMons` hold the current period's table: see Encounters below |

## Colors (B5.7, Crystal's own nights since 10.6b)

Outdoor maps follow the time of day with two mechanisms, chosen by the COLOR PALETTE option:

| Style | Outdoor BG palettes 0-6, objects | Follower (object palette 6) |
|-------|----------------------------------|-----------------------------|
| GBC (default) | **Crystal's own rows** of the period, written as palette data by the map loader | computed filter |
| RED, YELLOW | one palette copied everywhere, then the computed filter (Crystal has no colours for them) | computed filter |

BG palette 7 (the text box) is never touched. Code: `color/time_of_day.asm` (the selector, the filter, the fade), the data in
`color/data/period_palettes.asm`, `roofpalettes.asm` and `spritepalettes.asm`, all in `bank2C`. No ROM0 byte, no saved byte.

### GBC style: Crystal's rows

`tools/gx/gen_period_palettes.py` lifts the rows from pokecrystal's `gfx/tilesets/bg_tiles.pal` (credit: pret/pokecrystal; a test runs
it with `--check` against the clone and compares the ROM with the files). GX's day colours already were Crystal's day rows (5 of the
6 overworld rows equal, the water row is Crystal's "overworld water"), so **the day is unchanged** (the palette data of 15 outdoor
maps at noon is byte-identical to the 9.0.1 build's).

| Period | Gray, red, yellow, brown, roof: colour 0 | Green | Water | Colour 3 |
|--------|------------------------------------------|-------|-------|----------|
| Morning | (28,31,16), a pale yellow-green | day's | day's | day's (7,7,7) |
| Day | (27,31,27), the old data | | | |
| Night | (15,14,24), blue-grey (yellow: (30,30,11)) | Crystal's night green | Crystal's "overworld water" night row | (0,0,0) |

- **Lit windows and doors.** The YELLOW row's night colour 0 is (30,30,11). The window glass (tile `$0a`) and the door's upper half (tiles
  `$0b-$0c`) are on YELLOW in `color/tilesets/overworld.asm`, so they glow with no new palette slot. Real Crystal lights a door's glass
  pane only, with a dim frame (compare `b106b_contact_sheet`). GX's door art drew the highlight line down both sides of the frame in
  colour 0, the lit colour, so the door had two bright yellow strips Crystal does not have. The 8 highlight pixels of `$0b-$0c`
  (`gfx/tilesets/overworld.png`: column 1 and column 6, rows 4-7) are now colour 1: dim grey-violet at night, and by day the same
  yellow as the window reflections instead of the pale it was (the only day or morning change: 8 pixels per door, checked by diffing
  all 12 places at every period). A test checks every door in view is on YELLOW and shows no more lit pixels than its pane has
  (10 + 4). New Bark Town draws with Crystal's own tiles, so its doors already match.
- **Roofs.** `RoofPalettes` points at a struct of two pairs per town: the day pair (GX's own, unchanged), then Crystal's night pair of
  the same town (Pallet 13, Viridian 23, Pewter 14, Cerulean 7, Lavender 18, Vermilion 12, Celadon 21, Fuchsia 17, Cinnabar 6,
  Indigo 16, Saffron 25; New Bark 24 in the debug ROM). The morning keeps the day pair (Crystal's morning pair is the day's). Where
  GX's roof hue differs from Crystal's (Vermilion, Indigo), the night pair is still Crystal's pair for that town.
- **Objects.** Object colour 0 is transparent, so Crystal's morning changes nothing visible on an NPC; at night `SpritePalettesNite`
  (Crystal's night rows, already in the ROM for caves) is loaded, which only changes the tree and rock palettes.
- **Viridian Forest** (its palettes 1 and 6 are green-topped brown and green) has its own tables: at night they take Crystal's brown
  and green night rows, in the morning they stay as by day.
- **Plateau** (Route 23, Indigo Plateau) uses the standard tables.
- **Caves and interiors** keep their colours at every hour, as in Crystal: caves always use the dark cave rows, houses the indoor rows.

How it is wired (`W2_PeriodRows`, in WRAM bank 2: 0 = the day's, 1 morning, 2 night, 3 and 4 the same in Viridian Forest):

```mermaid
flowchart LR
    ow[SetPal_Overworld] --> sot[SetOverworldTint<br/>UpdateTime, SetPeriodState]
    sot -->|W2_PeriodRows, W2_TintPalMask,<br/>W2_TintOn + tables| st[(WRAM bank 2)]
    ow --> sp[LoadOverworldSpritePalettes<br/>SpritePalettesNite when the rows say night]
    ow --> ltp[LoadTilesetPalette]
    ltp --> apr[ApplyPeriodRows: BG 0-6 = the period's rows]
    ltp --> roof[LoadTownPalette: roof pair, night pair when the rows say night]
    cmd[any other palette command] -->|ClearTimeTint| st
```

`SetPeriodState` (a period in, the state of this map out) is the one place that decides. Untinted map or day: nothing. GBC style: the
rows number and a mask that reaches only the follower's palette. RED / YELLOW: no rows, a mask that reaches every palette but the
text. The loaders then write the colours; nothing runs per frame. `SetColor` reads `W2_TintPalMask` (16 bytes, one per BG / object
palette) instead of testing "not palette 7", so the same hook serves both mechanisms.

### Computed filter (RED and YELLOW styles, the follower)

```
new = ((old * k) >> 5) + o        per channel, on the 5-bit RGB555 value, one (k, o) per channel
```

| Period | kR, oR | kG, oG | kB, oB | White 31,31,31 becomes |
|--------|--------|--------|--------|------------------------|
| Morning | 32, 0 | 31, 0 | 27, 0 | 31,30,26 (warm) |
| Day | 32, 0 | 32, 0 | 32, 0 | unchanged (the tint is off) |
| Night | 17, 0 | 16, 0 | 21, 5 | 16,15,25 |

Calibrated on Crystal's night (white 27,31,27 -> 15,14,24, grey 21 -> 11,11,19, dark grey 13 -> 7,7,12) before 10.6b used the rows
themselves; it stays for the styles and the follower that Crystal has no colours for. The palette data is never modified: `SetColor`
runs the colours of the palettes named by the mask through three 32-byte tables (`W2_TintTables`) only when something asks for a
refresh (a map load, a fade), so anything that reloads colours later (the follower's, the shiny palette,
`LoadClassicOverworldPalettes`) is tinted for free and the 60 fps overworld pays nothing.

```mermaid
flowchart LR
    data[W2_BgPaletteData / W2_SprPaletteData] --> sc[SetColor<br/>pre-VBlank, only on a refresh]
    tab[W2_TintTables<br/>3 x 32 bytes] -.->|W2_TintOn and W2_TintPalMask| sc
    sc --> buf[W2_*PaletteDataBuffer] --> hw[BGPD / OBPD in VBlank]
```

The white / black fades of `rBGP` (warps, battle start) bypass `SetColor`'s colour path (`SetWhiteColor` / `SetBlackColor`), so they
still end on pure white / black, and their steps use the colours of the screen they leave or enter.

**Which maps.** `IsTintedMap`: tileset `OVERWORLD` (towns and routes), `FOREST` (Viridian
Forest, which is open air) and `PLATEAU` (Route 23, Indigo Plateau). `CheckIfInOutsideMap`
(the Fly / Dig test) lists only the first and last; the forest is added here. Everything
else keeps the day colours, as in Crystal: houses, shops, Pokémon Centers, gyms, gates,
caves (they have their own dark palettes), the Pokémon Tower, ships, the mansion, the
museum and the lobby of the Plateau (tileset `MART`).

**Off outside the overworld.** `_RunPaletteCommand` calls `ClearTimeTint` for every command
but `SET_PAL_OVERWORLD` (battle, Pokédex, party menu, status screen, trainer card,
town map, slots...). Overlays drawn on the map (START menu, bag, OPTION, dialogue) never
run a palette command: they stay over the tinted map, and show only palette 7, untouched.
The tint is applied back by `SetPal_Overworld`.

**Map load and warps.** `SetPal_Overworld` starts with `SetOverworldTint`: it refreshes the
clock (`UpdateTime`, a save's or a battle's `wTimeOfDay` may be hours old), stores
`wCurTimeOfDay = wTimeOfDay` and sets the tables and `W2_TintOn` for this map (off at day or
indoors) **before** the palette data is reloaded, and the refresh is requested only at the
end of `SetPal_Overworld`, as it already was. A warp fades to white in the old colours,
loads the map while the screen is white, and fades back in the new ones: into a house at
night the screen never shows the street in day colours nor the house in night colours (checked
frame by frame, `b57_transitions.py`). Map connections (walking from Viridian City to Route 1)
reload the palette without a white fade and stay tinted all along.

**The fade.** `UpdateTimeAndPals` replaces `UpdateTime` in `OverworldLoopDelay`. When `wTimeOfDay != wCurTimeOfDay` it fades if the
player stands (`wWalkCounter` = 0, so between two steps, never mid-step) on a tinted map: 7 steps of 4 frames, then the new state: 32
frames, about half a second, as Crystal. It blocks the loop (it calls `UpdateTime` after each step; a second change of period is picked
up by the next call, `wCurTimeOfDay` being set to the period faded to). Each step does two things:

- the computed filter moves `step / 8` of the way (`TintFadeRows`, built by the assembler: `(old * (8 - step) + new * step) / 8` per
  parameter): the whole fade in the RED and YELLOW styles, and the follower's fade in every style;
- in the GBC style, `BlendPalettes` sets the 128 bytes of palette data to the blend of two snapshots, per colour and per 5-bit channel,
  with the same integer average: `W2_FadeFrom` (the palette data on screen when the fade begins) and `W2_FadeTo` (the data the loaders
  write for the new period, which `BeginPeriodFade` obtains by running `LoadTilesetPalette` itself and copying the object list). Colours
  equal in both are copied, so only the changed ones cost time (about 20 BG colours); a step finishes well inside its 4 frames. The
  follower's palette 6 is taken from the screen in both snapshots (it is filtered, not blended). Step 8 is the exact target.

On an untinted map the new period is just noted (`wCurTimeOfDay`), nothing is faded, and the street is right when the player comes out.
Several steps can be equal when two periods are close (day to morning moves colour 0 only: red rises by one at the last step, because
the average rounds down); that is rounding, not a missing step.

| Cost | |
|------|---|
| Steady state | 0: `UpdateTimeAndPals` adds a 2-byte compare to the clock refresh already done each iteration; no VBlank code changed in 10.6b |
| VBlank headroom | measured as 10.5e did (`git show f6370595:docs/t1-spike.md`, `vblank_meter.py`; the VBlank is 2,280 M-cycles): Pallet Town walking, day or night, the worst frame ends its VRAM work at 1,827 (30 fps, 453 free) and 1,632 (60 fps, 648 free), identical to the base commit; walking across the day-to-night boundary: 1,632 (648 free) at 60 fps, against 2,053 (227 free) before 10.6b, whose filter pushed palettes in VBlank; no overrun anywhere |
| A refresh with the tint on | `SetColor` looks up the mask (~45 cycles a colour, 64 colours, ~3 k cycles); `TintColor` (~160 cycles) runs only for the palettes the mask names: the follower's 4 colours in the GBC style (it ran for all 64, ~10 k cycles, before 10.6b), every colour in RED / YELLOW |
| A fade step | rebuilding the tables: ~3 k cycles, 9 times per period change (the new state, 7 steps, the final state); GBC style: `BlendPalettes`, up to ~25 k cycles, outside any VBlank |
| ROM / WRAM | ~740 bytes in `bank2C` for the filter (378 the fade rows), +0.8 KiB for 10.6b (data 0.27 KiB, code 0.53 KiB; `bank2C` has 2.6 KiB left in the debug ROM); 0 B of ROM0; WRAM bank 2: `$d800`, `$d900-$d95f` (filter), `$d801-$d82f` (rows, flags, mask, scratch), `$db00-$dc7f` (the two fade snapshots), none saved |

**Pitfall: the stack lives in switchable WRAM** (see `docs/options.md`). `ApplyTintParams`
pushes `bc` after mapping bank 2 and pops it before mapping the caller's bank back, and
`BuildTintTables` and its `push` / `call` all run with bank 2 mapped.

**Tests** (`tools/gx/tests/day-night/b57_*.py`, the model of the formula is
`tools/gx/tint.py`): `b57_filter` (ROM = formula, buffers, palette 7, data), `b57_styles`,
`b57_fade` (per-frame sampling, every boundary and period pair), `b57_transitions`,
`b57_menus`, `b57_follower`, `b57_fps60`, `b57_maps`, `b57_palette_commands`,
`b57_showcase` (45 captures and a contact sheet in `~/Images/pokemon-gx-tests/day-night/`). 10.6b adds `b106b_crystal_nights` (every period on Pallet, Viridian, Celadon, a route, the Plateau, Viridian Forest, a cave, an interior; the styles; the follower; walking across a boundary; a battle), `b106b_crystal_data` (the rows against pokecrystal and the ROM; the day against the 9.0.1 build), `b106b_old_save` (real 9.0.1 saves, saved-region layout) and `b106b_contact_sheet` (twelve places, GX against real Crystal, morning / day / night plus a 3x night-only sheet of each half; no door tile on the lit-window palette; `tools/gx/crystal_shots.py`). The model of the GBC style is in `tools/gx/tint.py`; the filter test that needs the formula everywhere (`b57_filter`) runs in the RED style.

**Left out.** Crystal's `DARKNESS` palette (Flash caves), a fade when the time changes
under a text box or a menu (it happens when the loop resumes), and tinting during a battle
(Crystal does not).

**`callfar` loses `a`, `b` and `c` on return.** `Bankswitch` (`home/bankswitch.asm`) loads
the bank into `a` before jumping to the routine, and returns through `.Return: pop bc /
ld a, b`: a routine reached with `callfar` / `farcall` gets no argument in `a` and cannot
return its result in `a`, `b` or `c` (`hl` and `de` pass through both ways; carry is
kept). Read from the code while writing B5.11, whose first draft returned the weekday in
`a` across a bank; an earlier version of this table said `callfar GetWeekday` returned
`a`, which was wrong. Pass arguments in `de` and return in `de` / `hl`, or put the caller
in the same section.

## Left out of Crystal

- `sRTCStatusFlags`, `ClockContinue`, `ClearDailyTimers`, `wRTC` staging at save: they feed
  Crystal's daily timers (Mom's call, the Bug-Catching Contest...) which this game does
  not have; the once-a-day services it does have (haircuts, grooming, B5.11) use
  `wDailyFlags` cleared lazily on a day change instead of at midnight. A lost clock is handled by asking the time again; it stays halted
  until then, which replaces `sRTCStatusFlags`' `RTC_RESET` bit.
- The `RestartClock` screen (day / hour / minute with LEFT / RIGHT) is replaced by the
  same screens as New Game.
- The 12-hour display and the DST questions of the Pokégear.

## Encounters (B5.8)

Wild grass encounters follow the time of day, as in Crystal: the same route holds
different species in the morning, by day and at night, and some maps change their
encounter rate too. Surf and fishing do not change (Crystal neither).

### Data

`def_grass_wildmons` now takes **three encounter rates** (morning, day, night) and is followed by
**three tables of 10 slots** (`db level, species`), in that order. A map with no grass is
`def_grass_wildmons 0, 0, 0` and has no table. The ten slot odds
(`data/wild/probabilities.asm`) are unchanged: slot 8 is still the 4 % one.

```
Route1WildMons:
	def_grass_wildmons 25, 25, 25 ; encounter rates: morning, day, night
	; morning
	db  3, PIDGEY
	...
	; day
	...
	; night
	...
	end_grass_wildmons

	def_water_wildmons 0 ; encounter rate     (not time-based)
	end_water_wildmons
```

The macros assert the size of each block (3 bytes, or `GRASSDATA_LENGTH` = 63). The records
moved out of bank 3, which was full, into their own section `Wild Data`
(`data/wild/maps.asm`, included by `main.asm`); `WildDataPointers` (`data/wild/grass_water.asm`)
stays in bank 3 and the code there reads the records with `GetFarByte`
(`ReadWildByte`, `engine/overworld/wild_mons.asm`).

**Generated, then reviewed by hand.** `tools/gx/gen_timed_wild.py` rewrites the grass block of
`data/wild/maps/*.asm`. Our table that existed before the step is the **day** table (the
script reads the middle table of a file that already has three, so it can be run again and
changes nothing); the morning and night tables are made from it with per-species rules taken
from pokecrystal's `data/wild/kanto_grass.asm`. Levels never change, the species pairs follow
the evolution stage the level calls for (Zubat below level 22, Golbat from it...), and the
**GX 4 % slot** (slot 8: Pichu, Cleffa, Igglybuff, Tyrogue, ... from `new-pokemon.md`) holds the
same species in the three tables. `gen_timed_wild.py --verify` fetches Crystal's file (or reads one)
and prints the rates and the swaps Crystal makes, to compare with the rules.

| Rule (day species to night species) | Crystal evidence (day to night, same slot) |
|---|---|
| Pidgey, Pidgeotto, Fearow, Doduo, Dodrio to Zubat (below level 22) / Golbat | Route 1, 2, 5, 11, 25: Pidgey / Pidgeotto to Hoothoot / Noctowl (not in this game: the bat takes the night bird's place); Route 9: Fearow to Zubat; Route 26-28: Doduo to Noctowl / Golbat |
| Spearow to Rattata (below 20) / Raticate; Ekans, Sandshrew to the same; Arbok, Sandslash to Raticate | Route 3, 4, 22: Spearow to Rattata, Ekans to Raticate, Arbok to Rattata; Route 26: Sandslash to Raticate |
| Caterpie, Weedle to Venonat / Venomoth; Metapod, Kakuna to Oddish / Gloom; Butterfree to Gloom; Beedrill to Venomoth | Route 24, 25: Caterpie to Venonat / Oddish, Butterfree to Gloom |
| Nidorino, Nidorina to Venonat / Venomoth | Route 13-15: Nidorino to Venonat, Nidorina to Quagsire |
| Ponyta to Meowth (below 28) / Persian; Rapidash to Persian | Meowth / Persian are Crystal's night mons on Route 5-8 (Rattata to Meowth, Raticate to Persian); Route 22: Ponyta to Rattata; Route 28: Ponyta to Poliwhirl |
| Growlithe to Gastly / Haunter (from level 25); Arcanine to Haunter | Route 8: Growlithe to Haunter |
| Rock Tunnel: Cubone to Zubat, Machop to Geodude, Graveler to Haunter | Rock Tunnel 1F / B1F: Cubone to Zubat, Machop to Geodude, Zubat / Marowak to Haunter |
| Victory Road: Graveler to Golbat, Rhydon to Golem | Victory Road: Graveler to Golbat, Rhyhorn / Rhydon / Sandslash to Graveler |
| Morning, Route 2 only: Pidgey to Caterpie, Pidgeotto to Butterfree | Route 2: Pidgey to Ledyba, Pidgeotto to Ledian (morning only) |
| Encounter rates 4 : 2 : 8 in Diglett's Cave | Diglett's Cave: 4 % / 2 % / 8 % |

Crystal's other morning differences are a lower level or a species absent here (Sunkern,
Slugma); the morning table is therefore the day table everywhere but Route 2. Maps with no
pattern in Crystal (towers, mansion, Power Plant, Seafoam, Safari Zone, Cerulean Cave,
Viridian Forest) keep one table for the three periods, and so do Mt. Moon (Crystal's one
change, Sandshrew to Clefairy, has nothing to act on here) and the routes whose species have no
rule (Route 3, 5, 8, 9, 10, 14, 21, 23, 24). Route 12 (no grass in Crystal) follows Route 13
and Route 23 (no such route) Route 26.

Per map, as generated (`gen_timed_wild.py --table`; "same" = the day table):

| Map | Pattern from | Rates (M / D / N) | Morning vs day | Night vs day |
|-----|--------------|-------------------|----------------|--------------|
| CeruleanCave1F | none (same table) | 7 / 7 / 7 | same | same |
| CeruleanCave2F | none (same table) | 8 / 8 / 8 | same | same |
| CeruleanCaveB1F | none (same table) | 10 / 10 / 10 | same | same |
| DiglettsCave | DIGLETTS_CAVE | 20 / 10 / 40 | same | same |
| MtMoon1F | MOUNT_MOON | 5 / 5 / 5 | same | same |
| MtMoonB1F | MOUNT_MOON | 7 / 7 / 7 | same | same |
| MtMoonB2F | MOUNT_MOON | 7 / 7 / 7 | same | same |
| PokemonMansion1F | none (same table) | 8 / 8 / 8 | same | same |
| PokemonMansion2F | none (same table) | 8 / 8 / 8 | same | same |
| PokemonMansion3F | none (same table) | 8 / 8 / 8 | same | same |
| PokemonMansionB1F | none (same table) | 10 / 10 / 10 | same | same |
| PokemonTower3F | none (same table) | 10 / 10 / 10 | same | same |
| PokemonTower4F | none (same table) | 10 / 10 / 10 | same | same |
| PokemonTower5F | none (same table) | 10 / 10 / 10 | same | same |
| PokemonTower6F | none (same table) | 15 / 15 / 15 | same | same |
| PokemonTower7F | none (same table) | 15 / 15 / 15 | same | same |
| PowerPlant | none (same table) | 10 / 10 / 10 | same | same |
| RockTunnel1F | ROCK_TUNNEL_1F | 5 / 5 / 5 | same | CUBONE to ZUBAT, GRAVELER to HAUNTER, MACHOP to GEODUDE |
| RockTunnelB1F | ROCK_TUNNEL_B1F | 5 / 5 / 5 | same | CUBONE to ZUBAT, MACHOP to GEODUDE |
| Route1 | ROUTE_1 | 25 / 25 / 25 | same | PIDGEY to ZUBAT |
| Route10 | ROUTE_10_NORTH | 30 / 30 / 30 | same | same |
| Route11 | ROUTE_11 | 20 / 20 / 20 | same | PIDGEY to ZUBAT, SPEAROW to RATTATA |
| Route12 | ROUTE_13 (no grass in Crystal) | 40 / 40 / 40 | same | ARBOK to RATICATE, EKANS to RATICATE |
| Route13 | ROUTE_13 | 40 / 40 / 40 | same | BEEDRILL to VENOMOTH, BUTTERFREE to GLOOM |
| Route14 | ROUTE_14 | 40 / 40 / 40 | same | same |
| Route15 | ROUTE_15 | 20 / 20 / 20 | same | SANDSHREW to RATICATE, SANDSLASH to RATICATE |
| Route16 | ROUTE_16 | 40 / 40 / 40 | same | DODUO to GOLBAT, DODUO to ZUBAT |
| Route17 | ROUTE_17 | 25 / 25 / 25 | same | DODRIO to GOLBAT, DODUO to GOLBAT, PONYTA to MEOWTH, PONYTA to PERSIAN |
| Route18 | ROUTE_18 | 25 / 25 / 25 | same | FEAROW to GOLBAT, PONYTA to MEOWTH, SPEAROW to RATICATE |
| Route2 | ROUTE_2 | 40 / 40 / 40 | PIDGEY to CATERPIE | CATERPIE to VENONAT, EKANS to RATTATA, GROWLITHE to GASTLY, PIDGEY to ZUBAT, SPEAROW to RATTATA |
| Route21 | ROUTE_21 | 25 / 25 / 25 | same | same |
| Route22 | ROUTE_22 | 40 / 40 / 40 | same | DODUO to ZUBAT, SPEAROW to RATTATA |
| Route23 | ROUTE_26 (no Route 23 in Crystal) | 40 / 40 / 40 | same | same |
| Route24 | ROUTE_24 | 30 / 30 / 30 | same | same |
| Route25 | ROUTE_25 | 40 / 40 / 40 | same | METAPOD to ODDISH |
| Route3 | ROUTE_3 | 40 / 40 / 40 | same | same |
| Route4 | ROUTE_4 | 30 / 30 / 30 | same | PIDGEOTTO to ZUBAT, SANDSHREW to RATTATA |
| Route5 | ROUTE_5 | 25 / 25 / 25 | same | same |
| Route6 | ROUTE_6 | 25 / 25 / 25 | same | KAKUNA to ODDISH |
| Route7 | ROUTE_7 | 40 / 40 / 40 | same | GROWLITHE to GASTLY, GROWLITHE to HAUNTER |
| Route8 | ROUTE_8 | 50 / 50 / 50 | same | same |
| Route9 | ROUTE_9 | 50 / 50 / 50 | same | same |
| SafariZoneCenter | none (same table) | 20 / 20 / 20 | same | same |
| SafariZoneEast | none (same table) | 15 / 15 / 15 | same | same |
| SafariZoneNorth | none (same table) | 15 / 15 / 15 | same | same |
| SafariZoneWest | none (same table) | 30 / 30 / 30 | same | same |
| SeafoamIslands1F | none (same table) | 8 / 8 / 8 | same | same |
| SeafoamIslandsB1F | none (same table) | 8 / 8 / 8 | same | same |
| SeafoamIslandsB2F | none (same table) | 8 / 8 / 8 | same | same |
| SeafoamIslandsB3F | none (same table) | 8 / 8 / 8 | same | same |
| SeafoamIslandsB4F | none (same table) | 8 / 8 / 8 | same | same |
| VictoryRoad1F | VICTORY_ROAD | 6 / 6 / 6 | same | GRAVELER to GOLBAT |
| VictoryRoad2F | VICTORY_ROAD | 6 / 6 / 6 | same | RHYDON to GOLEM |
| VictoryRoad3F | VICTORY_ROAD | 6 / 6 / 6 | same | same |
| ViridianForest | none (same table) | 8 / 8 / 8 | same | same |

### Engine

`wGrassRate` / `wGrassMons` keep their Gen 1 layout and size (1 + 20 bytes, saved in
`wMainData`): they always hold the rate and the table **of the current period**, so nothing
that reads them changed (`TryDoWildEncounter`, the Old Man glitch, the link code) and **no
saved byte was added**: a save made before Batch 5 loads as before. Two events fill them:

```mermaid
flowchart LR
    MAP["map loads<br/>LoadWildData"] -->|wTimeOfDay| BUF["wGrassRate, wGrassMons<br/>(period's rate + table)"]
    CLK["UpdateTime: wTimeOfDay<br/>changed since last call"] -->|ReloadGrassWildData| BUF
    BUF --> ENC["TryDoWildEncounter<br/>(unchanged)"]
    ROM[("Wild Data bank<br/>3 rates + 3 tables per map")] --> MAP
    ROM --> CLK
```

- `LoadWildData` (every map load) reads the record of the map: the rate of the current
  `wTimeOfDay`, then the 20 bytes of its table into `wGrassMons`; the surf block as before.
- `UpdateTime` remembers `wTimeOfDay` before the refresh; when the period changed it calls
  `ReloadGrassWildData`, the same load for the map the player stands in. No stamp byte is
  needed: the old value is the one on the stack for the length of the call. It happens once at
  each of 04:00, 10:00 and 18:00, standing still or walking, with no map change.
- A map with **no grass** is skipped by the reload, so what lives in `wGrassRate` there (the
  Old Man's name, a link trainer's name: the `wLinkEnemyTrainerName` union) is not overwritten.
- After CONTINUE the save's `wTimeOfDay` is stale (0 in an old save): the map loads with it
  and the first refresh of the loop reloads when the real period differs.
- Alphas are rolled after `TryDoWildEncounter` picked the species: they work at every time of
  day and are a species of the period's table (+5 levels).

Why not a Crystal-style lookup in ROM at every roll: the buffers are read by other code (the
Old Man glitch, the link code) and `TryDoWildEncounter` would have needed far reads at each
step; a reload at the three daily changes costs nothing.

### Pokédex AREA

As in Crystal (`.ScanMapForMon` indexes the nest table with `wTimeOfDay`), the AREA screen shows a
grass nest only where the species lives **now**; surf and fishing nests are always shown.
A night-only species (a Zubat on Route 1) is not listed on that route by day (and reads "ZONE INCONNUE" if no map lists it at that hour). This is
`CheckGrassForMon` in `engine/items/item_effects.asm`; `FindWildLocationsOfMon` reads the new
format with `ReadWildByte`. `tools/gx/audit_dex.py` (which species can be obtained) reads every
table of every period: a species is obtainable if it appears at some time of day.

### A bug found on the way

`data/wild/maps/SeaRoutes.asm` (Routes 19 and 20) had `def_water_wildmons 5` and **no table**
(the fix `bf49a3d3` meant to remove the MissingNo. *grass* entries and removed the surf ones
too). The engine therefore copied the 20 bytes that follow in the ROM, the first bytes of the
next record (Seafoam Islands 1F), as the surf table: nonsense species. With the new record
layout those bytes would have changed again, so the original Gen 1 table (Tentacool, Horsea,
Staryu, Magikarp, Gyarados, Tentacruel) was restored, with the rate of 7 the file had before
`bf49a3d3` (`git show bf49a3d3^:data/wild/maps/SeaRoutes.asm`); the 5 left in place was an
artefact of that commit (default, decided by the merge).

### Tests (`tools/gx/tests/day-night/`)

| Script | Checks |
|---|---|
| `b58_data.py` | the sources: 3 rates + 3 x 10 slots with valid species / levels on every grass map, the 4 % slot, levels equal, the day table = the one before the step (git), the files = the generator's output, rates 1 : 1 : 1 but Diglett's Cave, surf single, the Crystal patterns (Route 1, 2) |
| `b58_layout.py` | wGrassRate / wGrassMons layout and saved size (1941 bytes), the ROM bytes of all 248 maps = the sources, both ROMs |
| `b58_tables.py` | for every grass map at 07:00, 12:00, 22:00 and 03:00: `LoadWildData` and the `UpdateTime` reload give the period's rate and table; the same period leaves the buffer alone; surf data and no-grass maps untouched; seven named routes |
| `b58_clock_switch.py` | on Route 1, standing and walking: 17:59 to 18:00, 3:59 to 4:00, 9:59 to 10:00, 23:59 to 0:00 switch (or not) the table without leaving the map; a marker survives inside a period |
| `b58_encounters.py` | 360 `TryDoWildEncounter` calls per period: night species only (Zubat, never Pidgey) and the reverse by day, shares within 12 points of the slot odds, the rate; real battles at night (plain and forced alpha) |
| `b58_dex_area.py` | `FindWildLocationsOfMon` of 12 species at 3 periods against the tables; the town map of Zubat |
| `b58_water_fishing.py` | surf tables identical at every period (21 maps), surf encounters, Super / Good Rod |
| `b58_old_save.py` | a save of the game before Batch 5 (release ROM): loads, Route 1 tables and encounters; the same save patched as made on Route 1 by the old engine gets the night table after CONTINUE |

## Header and the banking mode

`Makefile`: `-m MBC3+TIMER+RAM+BATTERY` (type `$10`, was `$13`). The game wrote `$6000`
(MBC1's banking mode) 50 times around SRAM accesses (`engine/menus/save.asm`,
`main_menu.asm`); on MBC3 that address is the clock latch, so a `1` after a `0` would have
latched the clock for nothing. All were removed (`ld a, BANK("Save Data")` replaces the
`ld a, BMODE_ADVANCED` that doubled as the bank number; `RAMG_SRAM_DISABLE` replaces
`BMODE_SIMPLE`). The only `$6000` writes are now `LatchClock`'s (checked by
`b56_layout.py`).

A cartridge needs the RTC battery for the clock to run while off. Emulators that do not
save the clock (a core without RTC support) restart it at each launch; the question is
then asked at every CONTINUE only if the emulator reports it halted (or with impossible
values), otherwise the time simply restarts from the offset.

## Tests

`tools/gx/tests/day-night/` (see the README there for the one-line list). Everything runs
on the PyBoy harness, deterministic: the RTC counts emulated cycles.

- `b56_layout.py`: header, no `$6000` write, WRAM / HRAM layout, old-save sizes.
- `b56_time_of_day.py`: 24 hours, the 4 boundaries crossed by the running clock, the
  offset carries, refresh while walking at 30 and 60 fps, `UpdateTime` called from a test.
- `b56_days.py`: midnight, weekday, `wStartDay`, 140-day cycle, 256 bit, 511.
- `b56_clock_set_screen.py`: New Game on the release ROM (video): texts, boxes, wrap-
  around, NON, offsets, Oak goes on.
- `b56_clock_variants.py`: ~50 scripted answers against awkward RTC values, all weekdays
  and hours, the response text by period.
- `b56_rtc_timing.py`: the 4 µs between two RTC accesses, from the machine code.
- `b56_save_reload.py`, `b56_title_reset.py`, `b56_rtc_lost.py` (halted, overflowed and
  impossible clocks, off before the answer); the old save itself:
  `save-compat/b5_old_save.py`.
- `b511_trainer_card_clock.py` (B5.11): weekday and `HH:MM` on the trainer card at all
  weekdays and 25 times, the start offset, the wrap, static while open.

PyBoy facts the tests rely on (read from `pyboy/core/cartridge/rtc.py`, 2.9.0):

- The RTC exists for cartridge types `$0f` and `$10`, and is saved to `<rom>.rtc` (the
  save RAM is `<rom>.ram`, not `.sav`: the harness used to copy a `.sav` PyBoy never
  read). `gx.set_rtc(day, h, m[, s])` / `gx.get_rtc()` go through the MBC registers like
  the game; `gx.reboot()` stops PyBoy (writing both files) and starts it again.
- **It counts CPU cycles, and this game runs in CGB double speed** (the colour hack): the
  clock runs twice as fast as a real cartridge, about 30 frames per clock second.
  `gx.wait_seconds()` / `gx.rtc_frames()` read KEY1 to account for it. Real hardware
  clocks the RTC from its own crystal.
- A halted or overflowed clock survives `reboot()`, which is how the lost-clock test works.
- **PyBoy 2.8.1 mis-executes `GetWalkScrollDeltas`** when it sits at the very end of ROM0
  (`$3ff6-$3fff`, `sla b / sla c / ret`): the CPU ran off into `$4000+` and the game
  crashed one step after the title screen. The routine is unchanged; adding 8 bytes to
  `Init` of the *previous* tree (so the same routine moved to the end of the bank)
  reproduced it, PyBoy 2.9.0 does not have it. `requirements.txt` is on 2.9.0 (released
  2026-10-30, PyPI). Real hardware is not affected.
