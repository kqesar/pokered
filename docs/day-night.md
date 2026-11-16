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
`wMainData` (the saved WRAM block), which every older save holds as 0.

| Bytes | Label(s) | Was | In an old save |
|-------|----------|-----|----------------|
| 5 after `wOverworldFpsFlags` | `wStartDay`, `wStartHour`, `wStartMinute`, `wStartSecond`, `wRTCFlags` | `ds 5` | 0: "no clock set" |
| 4 of the 7 before `wPlayTimeHours` | `wGXSaveVersion`, `wHappinessStepCount` (B5.5), **`wTimeOfDay`, `wCurTimeOfDay`**, then `ds 3` | `ds 7` | 0: morning, refreshed at once |

Why they read 0: `Init` clears all of WRAM at power-on, `PrepareOakSpeech` clears
`wPlayerName`..`wBoxDataEnd` at New Game, and nothing in the game before B5.6 wrote there
(they were unused filler, no label). `tools/gx/tests/day-night/b56_old_save.py` checks it
on a real old save (`fixtures/save_before_b56.ram`, written by the `b54ff977` debug ROM
with `tools/gx/gen_old_save.py`): the 12 bytes are 0, the checksum is good, the loaded
party / box / main data equal the saved bytes, and the file rewritten after the time
question differs from it only by the clock's bytes and what a running game changes
(music channels, play time). `b56_layout.py` pins the layout: sizes and SRAM addresses of
`wMainData`, `sGameData`, party, box are those of `b54ff977`.

Transient bytes (not saved) went to free space:

| Where | Label | Use |
|-------|-------|-----|
| HRAM `$fffc-$fffe` (the `ds 3` at the end) | `hHours`, `hMinutes`, `hSeconds` | the in-game time (Crystal's names; also where the raw RTC reading is staged) |
| WRAM0 `$defa` | `wCurDay` | in-game day number; weekday = `wCurDay % 7`, 0 = Sunday |
| WRAM0 `$defb` | `wRTCBootStatus` | bit 0 `BIT_RTC_LOST`: the clock was halted / overflowed at power-on |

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
  the middle of an update (Crystal does not; it is cheap and safe).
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

    Boot->>Boot: StartClock: read the RTC, halted or overflowed?<br/>set wRTCBootStatus, clear the halt bit
    Title->>Title: Down+Select+B held: ResetClockCombo
    Title->>Save: load, InitClock, SaveGameData
    New->>New: InitClock (hour, minute, weekday), before Oak's first word
    New->>Save: (in WRAM; written by the first SAVE)
    Cont->>Cont: wRTCFlags bit 0 = 0 (old save) or wRTCBootStatus bit 0?
    Cont->>Save: InitClock, then SaveGameData at once (asked once)
    World->>World: OverworldLoopDelay: farcall UpdateTime, every iteration
```

- **`StartClock`** (`home/init.asm`, after the WRAM clear): reads the clock; a halted
  clock (battery lost) or the overflow bit (left off for over 511 days) sets
  `BIT_RTC_LOST`: the stored offset no longer matches. It then starts the clock.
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
Crystal's `_InitTime`), then clears the overflow bit (Crystal's `SaveRTC`). The screens
edit `wStartDay..wStartSecond` in place as the chosen weekday / hour / minute / 0; `InitTime`
replaces them by the offsets, each field read before it is written.

## Clock-set screens (French)

`engine/rtc/timeset.asm`: "…Zzz… Hein? Quoi? Tu m'as réveillé! Tu peux regarder l'horloge
pour moi?", then the hour (`NUIT` / `MATIN` / `JOUR` and a 24-hour value), the minute and
the weekday (`LUNDI` … `DIMANCHE`), each in a small box with ▲ ▼ on its border: UP / DOWN
change (wrapping, auto-repeat when held), A confirms, a YES / NO box asks "c'est bien ça?"
(NO goes back to that value). The default is Monday 10:00, as Crystal's default hour. A
response by period closes it (Crystal's overslept / yikes / so dark). The ▲ tile is the
town map's `up_arrow.1bpp`, copied to BG tile `$01`; ▼ is the font's.

## What other steps use

| Need | Use |
|------|-----|
| Fresh time | `farcall UpdateTime` (clobbers all registers). Sets `hHours`, `hMinutes`, `hSeconds`, `wCurDay`, `wTimeOfDay` |
| Period of the day | `wTimeOfDay` (`MORN_F` / `DAY_F` / `NITE_F`); `MORN`, `DAY`, `NITE` are the bit masks |
| Palettes (B5.7) | `wCurTimeOfDay`: the period the outdoor palettes were last tinted for (saved, 0 = morning); written by `SetOverworldTint` and the fade, see Colors |
| Weekday | `callfar GetWeekday`: `a` = `wCurDay % 7`, 0 = Sunday. Names: `callfar GetWeekdayName` (`a` = weekday, `de` = 9-byte buffer, `@` terminated; trainer card) |
| "Once a day" (grooming, B5.11) | store `wCurDay` in a saved byte and compare. It wraps at 140 days, so a stored day equals the current one again after 140 days: cheap and good enough, or add a saved flag |
| Hour edges | `MORN_HOUR` 4, `DAY_HOUR` 10, `NITE_HOUR` 18 |

## Colors (B5.7)

Outdoor maps are tinted by a **computed filter**, not by hand-drawn palettes: morning a
little warm, day unchanged, night dark and blue, as in Crystal. One mechanism covers the 3
COLOR PALETTE styles (GBC, RED, YELLOW), every object palette (so the follower's, OBJ 6,
and the emotes) and the 7 map palettes (BG 0-6); BG palette 7, the text box, is never
touched (RED / YELLOW copy the town's palette into it, so the text keeps the day colours
there too). Code: `color/time_of_day.asm`, in `bank2C` next to the palette refresh.

```
new = ((old * k) >> 5) + o        per channel, on the 5-bit RGB555 value, one (k, o) per channel
```

| Period | kR, oR | kG, oG | kB, oB | White 31,31,31 becomes |
|--------|--------|--------|--------|------------------------|
| Morning | 32, 0 | 31, 0 | 27, 0 | 31,30,26 (warm) |
| Day | 32, 0 | 32, 0 | 32, 0 | unchanged (the tint is off) |
| Night | 17, 0 | 16, 0 | 21, 5 | 16,15,25 |

The night is calibrated on pokecrystal's `gfx/tilesets/bg_tiles.pal` (white 27,31,27 ->
15,14,24; grey 21 -> 11,11,19; dark grey 13 -> 7,7,12): red and green halved, blue kept
and lifted by 5 (a black becomes 0,0,5, a night-blue ink). Our filter gives 16,15,25 /
11,10,18 / 6,6,13 on those inputs. The morning is deliberately slighter than Crystal's
(which drops blue to 16): the blue only goes to 84 %.

```mermaid
flowchart LR
    data[W2_BgPaletteData / W2_SprPaletteData<br/>never modified] --> sc[SetColor<br/>pre-VBlank, only on a refresh]
    tab[W2_TintTables<br/>3 x 32 bytes] -.->|W2_TintOn, BG 0-6 + OBJ| sc
    sc --> buf[W2_*PaletteDataBuffer] --> hw[BGPD / OBPD in VBlank]
    cmd[_RunPaletteCommand] -->|any command but<br/>SET_PAL_OVERWORLD| off[ClearTimeTint: W2_TintOn = 0]
    ow[SetPal_Overworld] -->|SetOverworldTint| tab
    loop[OverworldLoopDelay<br/>UpdateTimeAndPals] -->|period changed,<br/>standing, outdoors| fade[7 steps, 4 frames each]
    fade --> tab
```

**Where it hooks, and why there.** `SetColor` builds the hardware palette buffers from
the palette data, **only when something asks for a refresh** (a map load, a fade, a
`W2_Force*Update`). Tinting there means the data is never rewritten, so anything that
reloads colours later (the follower's palette, the shiny palette, `LoadClassicOverworldPalettes`)
is tinted for free, and a fade only has to rebuild 96 bytes of tables and ask for a
refresh. In the steady state (walking at 30 or 60 fps, standing) **nothing runs**: no
refresh is requested, so the 60 fps overworld pays nothing. The white / black fades of
`rBGP` (warps, battle start) bypass `SetColor`'s colour path (`SetWhiteColor` /
`SetBlackColor`), so they still end on pure white / black, and their steps use the
tinted colours of the screen they leave or enter.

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

**The fade.** `UpdateTimeAndPals` replaces `UpdateTime` in `OverworldLoopDelay`. When
`wTimeOfDay != wCurTimeOfDay` it fades if the player stands (`wWalkCounter` = 0, so
between two steps, never mid-step) on a tinted map: 7 steps, each the filter `step / 8` of
the way from the old period to the new (`TintFadeRows`, built by the assembler:
`(old * (8 - step) + new * step) / 8` per parameter), 4 frames per step, then the new
filter itself (the day turns the tint off): 32 frames, about half a second, as Crystal
(7 steps). It blocks the loop, as Crystal's (it calls `UpdateTime` after each step, so the clock and `wTimeOfDay` stay fresh and a second change of period is picked up at the end). On an untinted map the new period is just
noted (`wCurTimeOfDay`), nothing is faded, and the street is right when the player comes
out. Several steps can be equal when two filters are close (morning to day moves only the
blue); that is rounding, not a missing step.

| Cost | |
|------|---|
| Steady state | 0: `UpdateTimeAndPals` adds a 2-byte compare to the clock refresh already done each iteration |
| Tinting one colour | ~160 cycles (`TintColor`), only while a refresh runs: up to 64 colours, ~10 k cycles, inside the pre-VBlank time that the refresh already uses |
| A fade step | rebuilding the tables: ~3 k cycles, 8 times per period change |
| ROM / WRAM | ~740 bytes in `bank2C` (378 of them the fade rows; the bank has room), 1 + 96 bytes in WRAM bank 2 (`$d800`, `$d900`) |

**Pitfall: the stack lives in switchable WRAM** (see `docs/options.md`). `ApplyTintParams`
pushes `bc` after mapping bank 2 and pops it before mapping the caller's bank back, and
`BuildTintTables` and its `push` / `call` all run with bank 2 mapped.

**Tests** (`tools/gx/tests/day-night/b57_*.py`, the model of the formula is
`tools/gx/tint.py`): `b57_filter` (ROM = formula, buffers, palette 7, data), `b57_styles`,
`b57_fade` (per-frame sampling, every boundary and period pair), `b57_transitions`,
`b57_menus`, `b57_follower`, `b57_fps60`, `b57_maps`, `b57_palette_commands`,
`b57_showcase` (45 captures and a contact sheet in `~/Images/pokemon-gx-tests/day-night/`).

**Left out.** Crystal's `DARKNESS` palette (Flash caves), a fade when the time changes
under a text box or a menu (it happens when the loop resumes), and tinting during a battle
(Crystal does not).

## Left out of Crystal

- `sRTCStatusFlags`, `ClockContinue`, `ClearDailyTimers`, `wRTC` staging at save: they feed
  Crystal's daily timers (Mom's call, the Bug-Catching Contest, haircuts...) which this
  game does not have. A lost clock is handled by asking the time again.
- The `RestartClock` screen (day / hour / minute with LEFT / RIGHT) is replaced by the
  same screens as New Game.
- The 12-hour display and the DST questions of the Pokégear.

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
then asked at every CONTINUE only if the emulator reports it halted, otherwise the time
simply restarts from the offset.

## Tests

`tools/gx/tests/day-night/` (see the README there for the one-line list). Everything runs
on the PyBoy harness, deterministic: the RTC counts emulated cycles.

- `b56_layout.py`: header, no `$6000` write, WRAM / HRAM layout, old-save sizes.
- `b56_time_of_day.py`: 24 hours, the 4 boundaries crossed by the running clock, the
  offset carries, refresh while walking at 30 and 60 fps, `UpdateTime` called from a test.
- `b56_days.py`: midnight, weekday, `wStartDay`, 140-day cycle, 256 bit, 511.
- `b56_clock_set_screen.py`: New Game on the release ROM (video): texts, boxes, wrap-
  around, NO, offsets, Oak goes on.
- `b56_clock_variants.py`: ~50 scripted answers against awkward RTC values, all weekdays
  and hours, the response text by period.
- `b56_old_save.py`, `b56_save_reload.py`, `b56_title_reset.py`, `b56_rtc_lost.py`.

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
