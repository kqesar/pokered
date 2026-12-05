# GX on a GBA flash cartridge: Goomba Color (EZ-Flash IV / 3in1)

A GBA cartridge such as the EZ-Flash IV cannot run a Game Boy Color ROM natively. The ROM is packed behind a
GBA-side emulator, Goomba Color (Jagoomba Color v0.5 is the build tested), and the GBA draws the picture. The test
report with the measurements is `~/Pokemon-GX/ezflash-iv-report.md`; this page says what the game does about it and
why. Test: `tools/gx/tests/ezflash/bez_goomba.py`.

## What was wrong, what changed

| Problem measured under Goomba | Cause | Change |
|---|---|---|
| The game showed "Ce jeu ne marche que sur la Game Boy Color" | The header said SGB-capable (`$146 = $03`, `$14B = $33`). Goomba's default "Game Boy" setting is "prefer SGB over GBC", so it gave the game a DMG's `A = $01` | `rgbfix` no longer gets `-s`: `$146 = $00`. A CGB-only header cannot run on a Super Game Boy anyway, and the SGB code went in 11.1 R4 |
| 33 to 45 frames per second in menus and battles | CGB double speed: Goomba emulates twice the CPU cycles per frame | Under Goomba the speed switch is skipped (single speed): 59.7 fps measured everywhere |
| The clock never moved, so no day/night | An EZ-Flash IV has no clock chip. Goomba answers the MBC3 registers from the GBA cartridge's clock chip and ignores every write | Soft clock: the play time is the raw clock when the chip is frozen |

Nothing changes on a real Game Boy Color, a Game Boy Advance in Game Boy Color mode, BGB, mGBA, PyBoy or RetroArch:
they never match the detection below.

## Detecting Goomba

At the first instruction after the entry jump, Goomba (Dwedit 2019 and Jagoomba v0.5, measured with a probe ROM that
stores its entry registers) holds `A = $11`, `C = $13`, `DE = $00D8`, `HL = $014D`: the registers a DMG leaves. A real CGB
in colour mode, which is what a GBA runs a GBC game as, holds `A = $11`, `C = $00`, `DE = $FF56`, `HL = $000D` (the GBA
adds `B = 1`). The game requires **both** `C == $13` and `DE == $00D8`; a single match is not enough.

- `home.asm` `InitializeColor` (ROM0, 7 bytes): `jpfar` clobbers `b` and `c`, so `C` is tested there, and any `C` other
  than `$13` sets `D = $ff`.
- `color/init.asm` `InitGbcMode` (bank `$2c`): tests `D == 0` and `E == $d8`. A match skips `ldh [rSPD], a` / `stop`
  and sets `BIT_EZ_GOOMBA`. Nothing else looks at the speed; the RTC access gap of `rtc.asm` is longer, not shorter, at
  single speed.
- The flags live in **`W2_EzFlags` (WRAM bank 2, `$d7fe`, 1 byte, not saved)**, because `Init` clears WRAM0 and HRAM
  after the detection and a soft reset runs `Init` again without the entry registers. `ClearGbcMemory` (boot and
  soft reset) saves and restores that byte, so the flags survive a soft reset. The byte is read through a short
  bank switch (`SoftClockOn`: the VBlank handler restores its own bank, as in `LoadTownPalette`; the stack, `wStack` at `$dfff`, is in WRAMX: the code between the two bank switches uses no stack, and the VBlank handler restores its own bank).
  New WRAM0 or HRAM: none.

This detection is a heuristic: another emulator that also boots with a DMG's registers in colour mode would be taken for
Goomba. It is the price of not being able to ask Goomba anything. A probe ROM at the entry is the way to re-check a new
Goomba build (`/var/tmp/gx/ezflash/regtest/t.asm` in the test session).

## Why single speed only under Goomba

Double speed gives the game 2,280 M-cycles of VBlank instead of 1,140. GX's worst frame ends its VRAM work at 1,827
M-cycles (`docs/day-night.md`, VBlank headroom), so at single speed the work no longer fits in the VBlank. On a real
console the overflow writes VRAM while the picture is drawn: the writes are lost and tiles are corrupted. Goomba does not
emulate the VRAM lock (a write always lands), so the overflow is invisible there, and it is Goomba that pays for the
double CPU speed. That is why single speed is safe under Goomba and **only** under Goomba: never on hardware, and
never for another emulator that does model the lock. Cost seen: the CPU-heavy moments (map loads, scripted cutscenes)
last more frames at single speed, and walking is about 6 % slower: the first iteration of each step is CPU-heavy (about
100-130k cycles against a 70k-cycle frame at single speed), so one frame is held per step (a four-cell walk takes 68-71
frames instead of 64-66, at 30 and at 60 fps; measured with PyBoy at single speed, not on Goomba itself). It does not
come from the DelayFrame fix: 11.0 behaves the same.

## The soft clock

Goomba reads the GBA cartridge's clock chip for the MBC3 registers `$08-$0c` (and returns day 0), and ignores all
writes. With no chip the four registers never change, so `hHours` froze at the time the player had set.

- **Detection** (`CheckSoftClock`, `engine/rtc/rtc.asm`, run first by `StartClock`): only when `BIT_EZ_GOOMBA` is set and
  the check has not been made (`BIT_EZ_CHECKED`), read the raw clock, wait 130 frames (2.2 s), read again. Equal readings
  (seconds, minutes, hours, day): `BIT_EZ_SOFT_CLOCK`. A ticking chip (an EZ-Flash Omega, a GBA cartridge with its own clock)
  leaves it off. Boot takes 2.2 s longer under Goomba, once; a soft reset does not repeat it.
- **Raw clock**: with the flag, `GetClock` returns the play time in place of the chip: `hSeconds`, `hMinutes` from
  `wPlayTimeSeconds` and `wPlayTimeMinutes`, `hHours` = `wPlayTimeHours` mod 24, `wCurDay` = the days of it, `b` = 0.
  `SetClock` does nothing. `FixTime`, `InitTime` and the clock-set screen are unchanged: the in-game time is still the raw
  clock plus the saved start offset (`wStart*`), so the player sets the time as before and it moves on from there.
- **Why the play time**: it is already counted by the VBlank handler (`TrackPlayTime`) while the game runs, saved, and stopped
  while the console is off. That is the behaviour wanted ("advances while playing, pauses while off") with no new counter,
  no per-frame hook and no WRAM. It counts 60 frames per second of play time (the console runs 59.7), a 0.46 % drift:
  about 6 minutes a day.
- **Limits**: the play time would stop at 255 h (`wPlayTimeMaxed`, 10 days of raw clock) and freeze the time of day; under the soft clock `TrackPlayTime` wraps it by 10 days instead (255 h -> 15 h: same time of day, the day counter runs 0-10 again; the Maxed flag stays for real clock chips). Time in the title screen, the
  intro and the clock-set screens does not count (the timer is off). A save made on a console with a real clock and
  continued under the soft clock keeps its offset against another clock: the time of day jumps. The clock-set screen
  (Down + Select + B on the title screen, `docs/day-night.md`) fixes it.
- **Real clocks untouched**: with the flags at 0, `GetClock` and `SetClock` run the chip's path as before, after a read
  of the flag byte. `b56_rtc_timing` walks the chip's accesses from `GetClock.rtc` and `SetClock.rtc`.

## Not changed, because the game cannot

- **Saving**: for a 32 KB SRAM, Goomba writes the save to the GBA cartridge's SRAM only when its menu (L+R) is opened.
  The player must press L+R after SAUVER (the player note says so). Nothing in the ROM can trigger it.
- **Brightness**: Goomba's Gamma setting (menu, Display) is the lever; the game does not know the screen.

## Constraints for later lots

1. Keep MBC3+TIMER+RAM+BATTERY, 2 MB, 32 KB of SRAM (`$149 = 3`): Goomba has no MBC30 and handles 32 KB at most.
2. Do not put an SGB flag back in the header.
3. Never write the clock and rely on reading it back: only the start offset is trustworthy. Read the time through
   `UpdateTime` (soft or chip), never the MBC3 registers directly.
4. Do not move the 2-byte detection (`InitializeColor` and `InitGbcMode` entry) or let code run before it that touches
   `d` or `e`. Do not use `W2_EzFlags` for anything else, and keep `ClearGbcMemory` preserving it.
5. Under Goomba the game now has half the CPU of a real console per frame (single speed): remeasure the battle menu, the
   START menu and a battle start there after a lot that adds per-frame work (the harness is in `/var/tmp/gx/ezflash/work`
   during the session; the budget is the VBlank work of `docs/day-night.md`); avoid busy-wait loops on `rLY` / `rSTAT`
   (every instruction is emulated), use `halt`.
6. Do not rely on the VRAM lock or on the end of VBlank for correctness: a wrong order hides under Goomba.
7. Play time is now also the clock under Goomba: do not reset or scale `wPlayTime*` outside a new game.
