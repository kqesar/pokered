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
| 6 of the 7 before `wPlayTimeHours` | `wGXSaveVersion`, `wHappinessStepCount` (B5.5), **`wTimeOfDay`, `wCurTimeOfDay`**, `wDailyFlags`, `wDailyFlagsDay` (B5.11), then `ds 1` | `ds 7` | 0: morning, refreshed at once; nothing done today |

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
    New->>Save: (in WRAM; written by the first SAVE)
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
| Palettes (B5.7) | `wCurTimeOfDay`: the period the palettes were last tinted for (saved, 0 = morning). Owned by B5.7: nothing writes it yet |
| Weekday | `GetWeekday`: `a` = `wCurDay % 7`, 0 = Sunday, by a plain `call` from the "Clock" section (B5.11's code is included there for that reason). Names: `GetWeekdayName` (`a` = weekday, `de` = 9-byte buffer, `@` terminated; unused so far), `WeekdayAbbreviations` (DIM..SAM, trainer card) |
| "Once a day" (B5.11) | `wDailyFlags` bits + `wDailyFlagsDay`, cleared lazily by `RefreshDailyFlags` when `wCurDay` changed (see [happiness.md](happiness.md#daily-flags)). The 140-day wrap is a change like any other; the same day number 140 days later is the one blind spot |
| Trainer card | `DrawTrainerCardClock` (`UpdateTime`, then weekday and `HH:MM` on row 9) |
| Hour edges | `MORN_HOUR` 4, `DAY_HOUR` 10, `NITE_HOUR` 18 |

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
  around, NO, offsets, Oak goes on.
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
