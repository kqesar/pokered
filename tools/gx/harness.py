#!/usr/bin/env python3
"""Headless test harness for the GX ROMs (PyBoy).

Usage (from a venv with `pip install pyboy pillow numpy`):

    import sys; sys.path.insert(0, "tools/gx")
    from harness import GX
    gx = GX("league", video=True)      # copies the debug ROM to a work dir
    gx.boot_debug()                     # Pallet Town, debug party
    gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
    ...
    gx.snap("01_something")             # PNG in ~/Images/pokemon-gx-tests/<feature>/ (or $GX_OUT)
    gx.close()                          # writes the MP4 next to the PNGs

<feature> is the folder of the running script (tools/gx/tests/<feature>/x.py),
named after the docs/ page of the feature, or the `feature` argument.

The ROM is always copied to a scratch work dir: PyBoy writes the cartridge RAM
(<rom>.ram) and the MBC3 clock (<rom>.rtc) next to the ROM it runs, and once
overwrote the user's debug save.

The cartridge is MBC3+TIMER: PyBoy's real-time clock counts emulated CPU cycles (1 s =
4194304 cycles), so tests are deterministic and need no real waiting; gx.wait_seconds()
runs the game for some clock seconds (the game is in CGB double speed: about 30 frames
per clock second, see there). gx.set_rtc() / gx.get_rtc() read and write the clock,
gx.reboot() power-cycles the cartridge keeping RAM and clock.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw
from pyboy import PyBoy

REPO = Path(__file__).resolve().parents[2]
# GX_OUT overrides it (the CI writes into its workspace and uploads the folder)
OUT_DIR = Path(os.environ.get("GX_OUT") or Path.home() / "Images" / "pokemon-gx-tests")

# called each time a text waits for A/B (para, prompt, cont scroll)
PROMPT = "WaitForTextScrollButtonPress"


def _parse_sym(path):
    syms = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            syms[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    return syms


def _script_feature():
    """Folder of the running test script below tools/gx/tests/, else "misc"."""
    script = Path(sys.argv[0]).resolve()
    if script.parent.parent.name == "tests":
        return script.parent.name
    return "misc"


def _species_names():
    names = {}
    for line in open(REPO / "constants/pokemon_constants.asm"):
        m = re.match(r"\s*const (\w+)\s*; \$([0-9A-F]+)", line)
        if m:
            names[int(m.group(2), 16)] = m.group(1)
    return names


def _species_word_names():
    """_species_names plus the species of 256 and above (Lot 13a: the 94 Johto ones, the debug ROM's three test species), keyed by the word."""
    names = _species_names()
    for line in open(REPO / "constants/johto_species_constants.asm"):
        m = re.match(r"DEF (\w+) EQU FIRST_NEW_SPECIES \+ \d+ ; \$([0-9A-F]+)", line)
        if m:
            names[int(m.group(2), 16)] = m.group(1)
    for line in open(REPO / "constants/pokemon_constants.asm"):
        m = re.match(r"DEF (TEST_MON_\d) EQU .*; \$([0-9A-F]+)", line)
        if m:
            names[int(m.group(2), 16)] = m.group(1)
    return names


class GX:
    def __init__(self, name, debug=True, video=False, workdir=None, sav=None, rtc=None, feature=None,
                 rom_dir=None, own_consts=False):
        # own_consts: const() reads the constants of rom_dir's own sources only. By default rgbasm looks in the current directory (this tree)
        # first, so the constants are this tree's (b103c_old_saves relies on it); a build with other ids (pret's Red: GHOST) needs True
        self.own_consts = own_consts
        self.name = name
        self.out_dir = OUT_DIR / (feature or _script_feature())
        # GX_VIDEO=0 turns the recording off (CI: faster, no ffmpeg needed)
        video = video and os.environ.get("GX_VIDEO", "1") != "0"
        # GX_MEDIA_CLEAN=1: showcase clips, no caption bar (the frame is the bare 160x144 screen)
        self.clean_media = os.environ.get("GX_MEDIA_CLEAN") == "1"
        self.frame_h = 144 if self.clean_media else 160
        self.video_path = None
        rom = "pokered_debug" if debug else "pokered"
        # scratch dir: $GX_WORKDIR (e.g. the session scratchpad) or the system temp
        self.work = Path(workdir or tempfile.mkdtemp(prefix=f"gx_{name}_",
                                                     dir=os.environ.get("GX_WORKDIR")))
        self.work.mkdir(parents=True, exist_ok=True)
        # rom_dir / $GX_ROM_DIR: another build of the game (an older commit: to make a save
        # with it, or to tell a regression from a failure that was already there); const()
        # reads the constants of that build's sources too
        src = self.src = Path(rom_dir or os.environ.get("GX_ROM_DIR") or REPO)
        shutil.copy(src / f"{rom}.gbc", self.work / f"{rom}.gbc")
        shutil.copy(src / f"{rom}.sym", self.work / f"{rom}.sym")
        self.rom_path = self.work / f"{rom}.gbc"
        self._cgb = bool(self.rom_path.read_bytes()[0x143] & 0x80)  # pret's Red / Blue are DMG: flat WRAM, no bank argument
        # PyBoy loads <rom file>.ram (cartridge RAM) and <rom file>.rtc (clock) if present
        self.ram_path = self.work / f"{rom}.gbc.ram"
        self.rtc_path = self.work / f"{rom}.gbc.rtc"
        if sav:
            shutil.copy(sav, self.ram_path)
        if rtc:
            shutil.copy(rtc, self.rtc_path)
        self.sym = _parse_sym(self.work / f"{rom}.sym")
        self.species = _species_names()
        self._consts = {}
        self._sound = video
        self.pb = self._new_pyboy()
        self.caption = ""
        self._in_list = 0
        # False: no wild / trainer battle can start while walking (step())
        self.encounters = True
        self.hits = {}
        self._stopped = False
        self.watch(PROMPT)
        self._prompts_done = 0  # text waits already answered by a press
        self._mark = {}
        self._tick_start = None  # monotonic time when the running pb.tick began (the watchdog thread)
        self._asyncs = []  # call_async: the done() functions still waiting for their routine's return
        self._watchdog()
        self._ff = None
        self._audio = None
        self._frame = 0
        self.hi_violations = []
        self._hi_points = set()
        if os.environ.get("GX_HI_GUARD") == "1":
            self.guard_species_hi()
        self.out_dir.mkdir(parents=True, exist_ok=True)
        if video:
            # video (30 fps, every 2nd frame) and sound (every frame, s8 stereo)
            # are recorded separately and muxed in close()
            self.video_path = self.out_dir / f"{name}.mp4"
            self._video_tmp = self.work / "video.mp4"
            self._audio_path = self.work / "audio.raw"
            self._audio = open(self._audio_path, "wb")
            self._ff = subprocess.Popen(
                ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo",
                 "-pix_fmt", "rgb24", "-s", f"160x{self.frame_h}", "-r", "30", "-i", "-",
                 "-vf", f"scale=480:{3 * self.frame_h}:flags=neighbor", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", "-crf", "20", str(self._video_tmp)],
                stdin=subprocess.PIPE)

    def _new_pyboy(self):
        pb = PyBoy(str(self.rom_path), window="null", sound_emulated=self._sound)
        pb.set_emulation_speed(0)
        return pb

    def reboot(self, save=True):
        """Power-cycle the cartridge: write the cartridge RAM and the clock
        (ram_path, rtc_path), boot again from them. Watched labels stay watched;
        PyBoy adds the real time spent meanwhile to the clock (a few seconds)."""
        self.pb.stop(save=save)
        self.pb = self._new_pyboy()
        self._stopped = False
        watched = list(self.hits)
        self.hits = {}
        for label in watched:
            self.watch(label)
        self._prompts_done = 0
        self._mark = {}

    # --------------------------------------------------------------- RTC
    # The MBC3 clock is reached like the game does: write $0a to $0000 (enable), $08-$0c
    # to $4000 (select S, M, H, DL, DH), $00 then $01 to $6000 (latch), read / write
    # $a000. The game selects its own SRAM bank / register before every access, so
    # leaving a register selected is harmless; do it between frames, not mid-save.
    def _rtc_regs(self, write=None):
        mem = self.pb.memory
        mem[0x0000] = 0x0A
        if write is None:
            mem[0x6000] = 0
            mem[0x6000] = 1
            out = []
            for reg in (0x08, 0x09, 0x0A, 0x0B, 0x0C):
                mem[0x4000] = reg
                out.append(mem[0xA000])
        else:
            out = None
            for reg, val in zip((0x0C, 0x08, 0x09, 0x0A, 0x0B, 0x0C), write):
                mem[0x4000] = reg
                mem[0xA000] = val
        mem[0x0000] = 0
        return out

    def set_rtc(self, day, hours, minutes, seconds=0):
        """Set the MBC3 clock: day counter 0-511, hours, minutes, seconds. The clock
        is halted while it is written and runs afterwards, overflow flag clear."""
        self._rtc_regs(write=(0x40 | (day >> 8 & 1), seconds, minutes, hours, day & 0xFF,
                              day >> 8 & 1))

    def get_rtc(self):
        """(day, hours, minutes, seconds) of the MBC3 clock (latched read)."""
        sec, minute, hour, dl, dh = self._rtc_regs()
        return ((dh & 1) << 8 | dl, hour, minute, sec)

    def rtc_flags(self):
        """(carry, halt) bits of the MBC3 day-high register."""
        dh = self._rtc_regs()[4]
        return bool(dh & 0x80), bool(dh & 0x40)

    def set_rtc_raw_dh(self, dh):
        """Write the day-high register as is (halt $40, overflow $80), to test a
        lost clock."""
        mem = self.pb.memory
        mem[0x0000] = 0x0A
        mem[0x4000] = 0x0C
        mem[0xA000] = dh
        mem[0x0000] = 0

    def rtc_frames(self, seconds):
        """Frames that make `seconds` of the MBC3 clock. PyBoy counts the clock in CPU
        cycles of 1/4194304 s; the game runs in CGB double speed (the colour hack, KEY1
        bit 7), where it ticks twice as fast as a real cartridge's crystal would: a clock
        second is about 30 frames, not 60. (Real hardware and the other emulators clock
        the RTC from its own 32 kHz crystal, whatever the CPU speed.)"""
        double = self.pb.memory[0xFF4D] & 0x80
        return round(seconds * 4194304 / 70224 / (2 if double else 1))

    def wait_seconds(self, seconds):
        """Run the emulator for this many seconds of the MBC3 clock."""
        self.tick(self.rtc_frames(seconds))

    def clock(self):
        """The game's own time (UpdateTime): (weekday 0-6 Sunday first, hour, minute,
        second, wTimeOfDay), read from RAM after the overworld loop refreshed it."""
        return (self.r8("wCurDay") % 7, self.r8("hHours"), self.r8("hMinutes"),
                self.r8("hSeconds"), self.r8("wTimeOfDay"))

    # ------------------------------------------------------------ clock-set UI
    def _clock_pick(self, index, target, count):
        """UP / DOWN (shortest way round) until the clock-set value `index` (weekday,
        hour, minute: wStartDay, wStartHour, wStartMinute, edited in place) equals
        `target`. Waits for the screen to read the D-pad first: a press made while the
        question is still printing would be lost."""
        self.watch("ClockSetInput")
        polls = self.hits["ClockSetInput"]
        assert self.wait_until(lambda: self.hits["ClockSetInput"] > polls, 900), "no clock input"
        for _ in range(count):
            cur = self.r8("wStartDay", index)
            if cur == target:
                return
            up = (target - cur) % count
            self.press("up" if up <= count - up else "down", hold=3, after=3)
        assert self.r8("wStartDay", index) == target, "clock value not reached"

    def _clock_text(self, text, max_frames=1200):
        """Press A through texts until the question `text` is at the top of the
        text box (a confirmation question, then its YES / NO box)."""
        assert self.until(lambda: self.screen_text(1, 14, len(text)) == text, "a", max_frames), \
            f"no {text!r}: {self.screen_text(1, 14, 18)!r}"

    def clock_ui(self, hour, minute, weekday, no_first=False):
        """Drive the clock-set screens (engine/rtc/timeset.asm): the hour, the minute
        and the weekday (0 = Sunday) with UP / DOWN, A, YES. no_first: answer NO to
        the hour confirmation once (back to the hour screen). Returns once the clock
        is set (wRTCFlags bit 0); the response text may still be on screen."""
        # (each confirmation question ends in a YES / NO box: wait for it before answering)
        pick = lambda idx, val, n, question: (self._clock_pick(idx, val, n), self.press("a", after=0),
                                              self._clock_text(question),
                                              self.until_called("HandleMenuInput", None, max_frames=600))
        self._clock_text("Quelle heure")
        pick(1, hour, 24, "Il est ")
        if no_first:
            self.press("down", after=6)  # NO
            self.press("a", after=0)
            self._clock_text("Quelle heure")
            pick(1, hour, 24, "Il est ")
        self.press("a", after=0)  # YES
        self._clock_text("Et combien de")
        pick(2, minute, 60, "Ah, ")
        self.press("a", after=0)
        self._clock_text("Et quel jour")
        pick(0, weekday, 7, "Nous sommes bien")
        self.press("a", after=0)
        return self.until(lambda: self.r8("wRTCFlags") & 1, None, 600)

    def new_game_clock(self, hour=10, minute=0, weekday=1, snap=None):
        """Release ROM, NEW GAME just chosen: the clock-set screens come before Oak's
        speech (B5.6). Answers them (default Monday 10:00); `snap`: capture the first
        question under that name. Returns True once the clock is set."""
        self.watch("InitClock")
        assert self.until_called("InitClock", max_frames=3000), "no clock screen"
        if snap:
            self._clock_text("Quelle heure")
            self.tick(30)
            self.snap(snap)
        return self.clock_ui(hour, minute, weekday)

    # ---------------------------------------------------------------- frames
    def _frame_image(self):
        img = Image.new("RGB", (160, self.frame_h), (16, 16, 24))
        img.paste(self.pb.screen.image.convert("RGB"), (0, 0))
        if self.caption and not self.clean_media:
            ImageDraw.Draw(img).text((2, 146), self.caption[:32], fill=(240, 240, 240))
        return img

    def tick(self, n=1):
        for _ in range(n):
            for poll in self._asyncs[:]:  # call_async routines that returned: restore them now
                if poll() and poll.cleaned:
                    self._asyncs.remove(poll)
            self._tick_start = time.monotonic()
            self.pb.tick(1, True)
            self._tick_start = None
            self._frame += 1
            if self._ff:
                self._audio.write(self.pb.sound.ndarray.tobytes())
                if self._frame % 2 == 0:
                    self._ff.stdin.write(self._frame_image().tobytes())

    def hold_still(self, seconds):
        """Pad the video so a screen can be read."""
        self.tick(int(seconds * 60))

    def snap(self, label):
        path = self.out_dir / f"{self.name}_{label}.png"
        self._frame_image().resize((480, 480), Image.NEAREST).save(path)
        return path

    # 11.4 (docs/species16.md): the scratch high bytes of a species are 0 at rest. A converted routine consumes them; a leak
    # makes the next 8-bit lookup read a species of 256 and above. The guard looks at them wherever the game is idle.
    HI_GUARD_POINTS = ("OverworldLoop", "DisplayTextID", "DisplayBattleMenu", "HandleMenuInput", "MainInBattleLoop")
    # (11.5) the argument bytes of the move lookups (consumed by GetMoveName, MoveRowPointer, the animation lookup...) and the scratch
    # byte of the move flows: 0 at every idle point, like the species ones. A build without them (an older ROM of a parity run) skips them.
    HI_GUARD_BYTES = ("wCurSpeciesHi", "wPokedexNumHi", "wMoveArgHi", "wMoveSpare")
    HI_GUARD_BATTLE_BYTES = ("wCurOpponentHi", "wEnemyMonSpecies2Hi", "wBattleMonSpeciesHi", "wEnemyMonSpeciesHi",
                             "wCapturedMonSpeciesHi")  # (11.4 c) at the overworld loop with no battle requested or running

    def guard_species_hi(self):
        """Debug-only guard: record every moment the game reaches one of HI_GUARD_POINTS with a scratch high byte set
        (self.hi_violations: (label, byte, value)). With GX_HI_GUARD=1 every test turns it on, and close() prints a FAIL line
        for the first violations (run_tests.sh counts it)."""
        self.hi_violations = []
        if "wCurSpeciesHi" not in self.sym:
            return
        # the same hooks as watch(): one hook per address, so the labels are watched, and _hit does the check
        self._hi_points = {l for l in self.HI_GUARD_POINTS if l in self.sym}
        self.watch(*sorted(self._hi_points))

    def close(self):
        if getattr(self, "hi_violations", None):
            print("FAIL species high bytes not 0 at rest:", self.hi_violations[:5])
        if self._ff:
            self._ff.stdin.close()
            self._ff.wait()
            self._audio.close()
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-y", "-i", str(self._video_tmp),
                 "-f", "s8", "-ar", str(self.pb.sound.sample_rate), "-ac", "2",
                 "-i", str(self._audio_path), "-c:v", "copy", "-c:a", "aac",
                 "-b:a", "128k", "-shortest", str(self.video_path)], check=True)
            self._ff = None
        if not self._stopped:
            self.pb.stop(save=False)

    def stop_save(self, path, rtc_path=None):
        """Stop the emulator and write the cartridge RAM (the .sav) to `path`, and the
        MBC3 clock to `rtc_path` (else next to the ROM copy); call close() afterwards
        for the video. GX(sav=path, rtc=rtc_path) loads them again."""
        with open(path, "wb") as f:
            if rtc_path:
                with open(rtc_path, "wb") as g:
                    self.pb.stop(save=True, ram_file=f, rtc_file=g)
            else:
                self.pb.stop(save=True, ram_file=f)
        self._stopped = True

    # ---------------------------------------------------------------- cartridge RAM
    # SRAM as the emulator holds it (the game's saved data), read and written directly:
    # the game selects its bank before every access, so nothing is left to restore.
    def sram(self, bank, addr, n=1):
        """`n` bytes of SRAM bank `bank` from the address `addr` ($a000-$bfff), as bytes."""
        return bytes(self.pb.memory[bank, addr + i] for i in range(n))

    def set_sram(self, bank, addr, data):
        for i, b in enumerate(data):
            self.pb.memory[bank, addr + i] = b

    # The PC item list lives in SRAM since save v6 (Lot 11.1): a play copy the menus use and a saved copy + checksum that only
    # a save writes (sGXPCItems, sGXPCItemsSaved, sGXPCItemsChecksum). Not for the builds before it (the list is in WRAM there).
    PC_ITEMS_SIZE = 102

    def pc_items(self, saved=False):
        """The PC items as [(item id, quantity)], from the play copy (or the saved copy)."""
        bank, a = self.sym["sGXPCItemsSaved" if saved else "sGXPCItems"]
        raw = self.sram(bank, a, self.PC_ITEMS_SIZE)
        return [(raw[1 + 2 * i], raw[2 + 2 * i]) for i in range(raw[0])]

    def pc_items_raw(self, saved=False):
        bank, a = self.sym["sGXPCItemsSaved" if saved else "sGXPCItems"]
        return self.sram(bank, a, self.PC_ITEMS_SIZE)

    def set_pc_items(self, items, saved=True):
        """The PC items = [(id, quantity)] in the play copy, and in the saved copy with its checksum (saved=True)."""
        raw = bytearray(self.PC_ITEMS_SIZE)
        raw[0] = len(items)
        for i, (item, qty) in enumerate(items):
            raw[1 + 2 * i], raw[2 + 2 * i] = item, qty
        raw[1 + 2 * len(items)] = 0xFF
        bank, a = self.sym["sGXPCItems"]
        self.set_sram(bank, a, raw)
        if saved:
            self.set_sram(bank, self.sym["sGXPCItemsSaved"][1], raw)
            self.set_sram(bank, self.sym["sGXPCItemsChecksum"][1], [(~sum(raw)) & 0xFF])

    # ---------------------------------------------------------------- memory
    def addr(self, name):
        return self.sym[name][1] if isinstance(name, str) else name

    # $d000-$dfff is switchable WRAM on the GBC: the game data lives in bank 1, but
    # the color code maps bank 2 (palettes) for a while, sometimes across a frame
    # boundary. Reading through the mapped bank then returned palette bytes (a battle
    # looked over: wIsInBattle read 0), so game RAM is always read in bank 1.
    def mem(self, a):
        return self.pb.memory[1, a] if self._cgb and 0xD000 <= a < 0xE000 else self.pb.memory[a]

    def set_mem(self, a, val):
        if self._cgb and 0xD000 <= a < 0xE000:
            self.pb.memory[1, a] = val & 0xFF
        else:
            self.pb.memory[a] = val & 0xFF

    def r8(self, name, off=0):
        return self.mem(self.addr(name) + off)

    def w8(self, name, val, off=0):
        self.set_mem(self.addr(name) + off, val)

    def r16(self, name, off=0):
        a = self.addr(name) + off
        return self.mem(a) << 8 | self.mem(a + 1)

    def w16(self, name, val, off=0):
        a = self.addr(name) + off
        self.set_mem(a, val >> 8)
        self.set_mem(a + 1, val)

    def screen_text(self, col, row, length=20):
        """Text of the tile map (wTileMap) from (col, row), decoded with the
        game's charmap; unknown tiles read as '?'."""
        if not hasattr(self, "_chars"):
            # latin charmap only (the Japanese one reuses the codes); a later
            # definition wins ($ed is the town map's ▲ first, then the menu ▶)
            self._chars = {}
            for line in open(REPO / "constants/charmap.asm"):
                m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
                if m and ord(m.group(1)[0]) < 0x3000:
                    self._chars[int(m.group(2), 16)] = m.group(1)
        base = self.addr("wTileMap") + row * 20 + col
        return "".join(self._chars.get(self.pb.memory[base + i], "?") for i in range(length))

    def tile(self, col, row):
        """Tile id of wTileMap at (col, row) (screen_text decodes "'s" to 2 chars)."""
        return self.pb.memory[self.addr("wTileMap") + row * 20 + col]

    def box_borders_intact(self, rows=(14, 16)):
        """True if the text box sides (│, $7c) are intact on these rows."""
        return all(self.tile(0, r) == 0x7C and self.tile(19, r) == 0x7C for r in rows)

    def const(self, *names):
        """Value of assembler constants (resolved by rgbasm, cached)."""
        missing = [n for n in names if n not in self._consts]
        if missing:
            src = self.work / "const.asm"
            src.write_text('INCLUDE "includes.asm"\n' + "".join(
                f'PRINTLN "{n}=", {n}\n' for n in missing))
            # the debug ROM's own constants (hook ids, region 1's maps and songs) exist only under _DEBUG
            flags = ["-D", "_DEBUG"] if "debug" in self.rom_path.name else []
            out = subprocess.run(["rgbasm", *flags, "-I", str(self.src), "-o", str(self.work / "const.o"),
                                  str(src)], capture_output=True, text=True, check=True,
                                 cwd=self.src if self.own_consts else None).stdout
            for line in out.splitlines():
                k, v = line.split("=")
                self._consts[k] = int(v.strip().lstrip("$"), 16) if v.strip().startswith("$") else int(v)
        vals = [self._consts[n] for n in names]
        return vals[0] if len(vals) == 1 else vals

    def set_opponent_trainer(self, cls):
        """Request a trainer battle of class `cls` (a name or an id) as the game's set_opponent_trainer does
        (Lot 11.2): the class in wTrainerClass, wCurOpponent = OPPONENT_TRAINER."""
        self.w8("wTrainerClass", self.const(cls) if isinstance(cls, str) else cls)
        self.w8("wCurOpponent", self.const("OPPONENT_TRAINER"))

    def event(self, name):
        v = self.const(name)
        return bool(self.r8("wEventFlags", v // 8) >> (v % 8) & 1)

    def set_event(self, name, on=True):
        v = self.const(name)
        b = self.r8("wEventFlags", v // 8)
        b = b | (1 << v % 8) if on else b & ~(1 << v % 8)
        self.w8("wEventFlags", b, v // 8)

    # ---------------------------------------------------------------- Pokédex flags (11.4 e)
    def dex_flag_where(self, which, n):
        """Where the flag of Pokédex number n is: ("w", address, mask) in wPokedexOwned / wPokedexSeen, or ("s", sram address, mask) in the GX
        block's arrays (sGXDexOwnedExt / sGXDexSeenExt, bank 1), or None for a number outside the flags. `which` is "owned" or "seen"
        (or the WRAM symbol's name). The first range ends at DEX_WRAM_FLAGS: 200 in the release, 195 in the debug ROM (a build of before
        11.4 e has no such constant: 200)."""
        which = "owned" if "wned" in which else "seen"
        try:
            wf, ext = self.const("DEX_WRAM_FLAGS", "DEX_EXT_FLAGS")
        except Exception:
            wf, ext = 200, 0
        if 1 <= n <= wf:
            return ("w", self.addr("wPokedexOwned" if which == "owned" else "wPokedexSeen") + (n - 1) // 8, 1 << ((n - 1) % 8))
        if wf < n <= wf + ext:
            k = n - wf - 1
            return ("s", self.sym["sGXDexOwnedExt" if which == "owned" else "sGXDexSeenExt"][1] + k // 8, 1 << (k % 8))
        return None

    def dex_flag(self, which, n):
        """1 if the Pokédex flag of number n is set (either range), else 0."""
        w = self.dex_flag_where(which, n)
        if not w:
            return 0
        kind, a, mask = w
        byte = self.mem(a) if kind == "w" else self.sram(1, a)[0]
        return 1 if byte & mask else 0

    def clear_dex_flags(self):
        """Every Pokédex flag off, owned and seen, both ranges (the WRAM arrays and the GX block's)."""
        for i in range(50):
            self.set_mem(self.addr("wPokedexOwned") + i, 0)
        self.set_sram(1, self.sym["sGXDexOwnedExt"][1], bytes(24))

    def fill_dex_flags(self):
        """Every Pokédex flag on, both ranges: the 25 + 25 bytes of WRAM and the GX block's 24 (a list then runs to the last flag)."""
        for i in range(50):
            self.set_mem(self.addr("wPokedexOwned") + i, 0xFF)
        if "sGXDexOwnedExt" in self.sym:
            self.set_sram(1, self.sym["sGXDexOwnedExt"][1], bytes([0xFF] * 24))

    def set_dex_flag(self, which, n, on=True):
        w = self.dex_flag_where(which, n)
        kind, a, mask = w
        if kind == "w":
            self.set_mem(a, self.mem(a) & ~mask | (mask if on else 0))
        else:
            self.set_sram(1, a, [self.sram(1, a)[0] & ~mask | (mask if on else 0)])

    def set_bit(self, name, bit, on=True):
        b = self.r8(name)
        self.w8(name, b | (1 << bit) if on else b & ~(1 << bit))

    REGS = ("A", "F", "B", "C", "D", "E", "HL", "SP", "PC")

    def call(self, label, regs=None, max_frames=600, button="a", on_return=None, on_start=None):
        """Run a ROM routine as a unit test: `call label` from the current point,
        then put every register back so the interrupted code resumes as if
        nothing happened (a hook on the return address restores them at the
        exact instruction). For a ROMX routine the ROM bank is switched before
        the call, so every register reaches the routine unchanged; the ROM bank
        is always restored on return, even if the routine changed it. Texts
        waiting for a button get `button`.
        regs: registers to set on entry ({"A": 1, "HL": 0xd000...}).
        on_start / on_return: called at the instant the routine is entered / returns (the game runs
        frames of its own before and after, up to the next DelayFrame).
        Returns the registers on exit (dict)."""
        done = self.call_async(label, regs, on_return, on_start)
        prompts = self.hits[PROMPT]
        for _ in range(max_frames):
            if done():
                return done.result
            if button and self.hits[PROMPT] > prompts:
                prompts = self.hits[PROMPT]
                self.press(button, after=0)
            self.tick()
        rf = self.pb.register_file
        raise TimeoutError(f"gx.call({label}): no return after {max_frames} frames "
                           f"(PC {rf.PC:04x} SP {rf.SP:04x} bank {self.r8('hLoadedROMBank'):02x})")

    def _watchdog(self):
        """Daemon thread: a single pb.tick(1) that lasts more than $GX_TICK_SECONDS (default 60) wall seconds is a
        wedged PyBoy (a breakpoint stepped over with an interrupt pending, docs/tooling.md). It never returns to
        Python, so no exception can be raised: print `FAIL ...` with PC / SP and exit 3, instead of silence until
        run_tests.sh's 1800 s timeout."""
        import threading
        import time
        limit = float(os.environ.get("GX_TICK_SECONDS", 60))

        def run():
            while True:
                time.sleep(2)
                start = self._tick_start
                if not self._stopped and start is not None and time.monotonic() - start > limit:
                    rf = self.pb.register_file
                    sys.stdout.flush()
                    os.write(2, (f"FAIL {self.name}: PyBoy wedged, no frame ended in {limit:.0f} s "
                                 f"(PC {rf.PC:04x} SP {rf.SP:04x}; see docs/tooling.md, "
                                 f"'Pitfall: gx.call that never ends')\n").encode())
                    os._exit(3)
        threading.Thread(target=run, daemon=True).start()

    def timing_random_caller(self):
        """For the parity tests that replace `Random` by a seeded generator: returns f(ret) -> True when the call whose
        return address is `ret` comes from the VBlank handler or from the NPC walking code (UpdateNPCSprite ..
        GetTileSpriteStandsOn). Those calls happen when a frame or a step ends, so how many there are depends on the exact frame
        timing of the build (12.1 shifted one by a frame); the test makes them no-ops and counts the others, the ones
        the game's rules draw."""
        vb_lo, vb_hi = self.sym["VBlank"][1], self.sym["DelayFrame"][1]
        npc_bank, npc_lo = self.sym["UpdateNPCSprite"]
        npc_hi = self.sym["GetTileSpriteStandsOn"][1]
        bank_addr = self.addr("hLoadedROMBank")
        mem = self.pb.memory

        def f(ret):
            return vb_lo <= ret < vb_hi or (npc_lo <= ret < npc_hi and mem[bank_addr] == npc_bank)
        return f

    STUB = 0x0038  # ROM0 pad bytes (the crash vector): no game code runs here, call_async's routine returns to it

    def call_async(self, label, regs=None, on_return=None, on_start=None):
        """Start `call label` like call(), but return at once: the test keeps
        driving the game (button presses...) while the routine runs. Returns a
        function that is true once the routine has returned (its registers on
        exit in .result); everything is restored at that point.

        The call is made from DelayFrame's halt or the entry of Joypad, which
        the game reaches every frame: home bank (the ROM bank can be switched
        for the routine and put back) and interrupts enabled (from an interrupt
        handler, the routine would never see the next VBlank). The routine returns
        to an address no game code runs (STUB), where one hook catches the return at
        the exact instruction. The two entry hooks are removed as soon as they are
        not needed (PyBoy cannot remove the hook that is running: its own one goes at
        the return): the routine never returns onto a hooked `halt`, a combination
        that wedged PyBoy for good on ReadTrainer (docs/tooling.md)."""
        rf = self.pb.register_file
        # home-bank points the game reaches every frame with interrupts on (DelayFrame.check is the di of its wait loop, the halt keeps IME off):
        # DelayFrame's halt (overworld) and Joypad (menus that poll the pad)
        spots = [(self.sym.get("DelayFrame.check") or self.sym["DelayFrame.halt"])[1], self.sym["Joypad"][1]]  # .halt: builds before the race fix
        bank, target = self.sym[label]
        state = {"step": 0, "spots": list(spots)}
        result = {}

        def switch(b):
            self.w8("hLoadedROMBank", b)
            self.pb.memory[0x2000] = b  # MBC3 ROM bank register (rROMB)

        def unhook(addr):
            if addr in state["spots"]:
                try:
                    self.pb.hook_deregister(0, addr)
                    state["spots"].remove(addr)
                except ValueError:  # the hook that is running right now: done() takes it off at the next frame
                    state.setdefault("late", []).append(addr)

        def at_spot(spot):
            if state["step"] != 0:
                return
            state["spot"] = spot
            state["saved"] = {r: getattr(rf, r) for r in self.REGS}
            state["bank"] = self.r8("hLoadedROMBank")
            if bank:
                switch(bank)
            for r, v in (regs or {}).items():
                setattr(rf, r, v)
            sp = state["saved"]["SP"] - 2
            self.pb.memory[sp] = self.STUB & 0xFF
            self.pb.memory[sp + 1] = self.STUB >> 8
            state["sp"] = sp
            rf.SP = sp
            rf.PC = target
            state["step"] = 1
            for s in spots:
                unhook(s)
            if on_start:
                on_start()

        def at_stub(_):
            if state["step"] != 1 or rf.SP != state["sp"] + 2:
                return  # not our return (a crash into the vector): the original opcode runs
            result.update({r: getattr(rf, r) for r in self.REGS})
            for r in self.REGS:
                setattr(rf, r, state["saved"][r])
            if state["spot"] == spots[0] and self.pb.memory[0, spots[0] - 1] == 0x00:  # spots[0] is the halt
                # PyBoy single-steps the instruction at PC after a hook, and it never finishes a `halt`
                # that waits for an interrupt: resume on the `nop` before DelayFrame's halt instead
                rf.PC = state["spot"] - 1
            # whatever the routine's bank: a routine injected in WRAM (bank 0) may
            # switch the ROM bank itself and return without putting it back
            switch(state["bank"])
            state["step"] = 2
            for s in spots:
                unhook(s)
            if on_return:
                on_return()

        self.pb.hook_register(0, self.STUB, at_stub, None)
        for spot in spots:
            self.pb.hook_register(0, spot, at_spot, spot)

        def done():
            state["polls"] = state.get("polls", 0) + 1
            # a routine that runs for good (an exchange routine of a link pair): the spot hook that could not leave while it
            # ran keeps firing on every halt cycle, which makes every frame slow; short calls clear it at the stub as before.
            # A call injected at DelayFrame's halt (spots[0]) is cleared by the first poll while it runs: the hook is
            # then no longer running, and left registered it fires on every later `halt`, which PyBoy never finishes
            # single-stepping after a hook: any call outlasting a frame wedged the emulator (b87_evolution_screen, 12.2
            # shifted the frame phase onto it). The Joypad hook is not a halt: it stays for 300 polls as before.
            if state["step"] == 1 and state["spot"] == spots[0]:
                for addr in state.pop("late", []):
                    try:
                        self.pb.hook_deregister(0, addr)
                    except ValueError:  # at_stub's unhook took it off already (never touch it after: the next call may own it)
                        pass
                    if addr in state["spots"]:
                        state["spots"].remove(addr)
            for addr in state.get("late", [])[:] if state["polls"] > 300 else []:
                try:
                    self.pb.hook_deregister(0, addr)
                except ValueError:
                    continue
                state["late"].remove(addr)
                if addr in state["spots"]:
                    state["spots"].remove(addr)
            if state["step"] == 2 and not done.cleaned:
                # outside any hook now: the stub's own hook can go
                self.pb.hook_deregister(0, self.STUB)
                done.cleaned = True
            return state["step"] == 2
        done.cleaned = False
        done.result = result
        self._asyncs.append(done)
        return done

    STACK_FLOOR = 0xDF00  # the stack is $df00-$dfff
    STACK_PAINT = 0xA5

    def stack_paint(self):
        """Start a stack low-water-mark measurement: fill the unused stack (below SP) with a
        pattern. Call it at a frame boundary, then run the scenario, then stack_low() /
        stack_depth(). The bytes below SP are dead, so painting them changes nothing."""
        sp = self.pb.register_file.SP
        for a in range(self.STACK_FLOOR, min(sp, 0xE000)):
            self.pb.memory[a] = self.STACK_PAINT

    def stack_low(self):
        """The lowest stack address written since stack_paint() (a pushed byte equal to the
        pattern at the very bottom would be missed: one byte at most). 0xE000 when the stack
        never went below the point of the paint."""
        for a in range(self.STACK_FLOOR, 0xE000):
            if self.pb.memory[a] != self.STACK_PAINT:
                return a
        return 0xE000

    def stack_depth(self):
        """Bytes of stack used at the deepest point since stack_paint() ($e000 - stack_low())."""
        return 0xE000 - self.stack_low()

    def stub(self, label):
        """Context manager: `label` returns at once while active (e.g. skip
        PrintText in a unit test that calls a routine thousands of times)."""
        import contextlib
        bank, addr = self.sym[label]
        rf = self.pb.register_file

        def ret(_):
            sp = rf.SP
            rf.PC = self.pb.memory[sp] | self.pb.memory[sp + 1] << 8
            rf.SP = sp + 2

        @contextlib.contextmanager
        def ctx():
            self.pb.hook_register(bank, addr, ret, None)
            try:
                yield
            finally:
                self.pb.hook_deregister(bank, addr)
        return ctx()

    # ---------------------------------------------------------------- hooks
    def watch(self, *labels):
        """Count the calls of code labels (menus: DisplayTwoOptionMenu,
        DisplayListMenuID, DisplayPartyMenu...). Only hook code, never data:
        a hook patches the ROM byte at its address."""
        for label in labels:
            if label not in self.hits:
                bank, addr = self.sym[label]
                self.hits[label] = 0
                self.pb.hook_register(bank, addr, self._hit, label)

    def _hit(self, label):
        self.hits[label] += 1
        if label in self._hi_points:
            for n in self.HI_GUARD_BYTES:
                v = self.r8(n) if n in self.sym else 0
                if v:
                    self.hi_violations.append((label, n, v))
            # (11.4 c) the battle's words are 0 in the overworld, once no battle is requested or running
            if label == "OverworldLoop" and "wCurOpponentHi" in self.sym and not self.r8("wIsInBattle") and not self.r8("wCurOpponent"):
                for n in self.HI_GUARD_BATTLE_BYTES:
                    v = self.r8(n)
                    if v:
                        self.hi_violations.append((label, n, v))

    def until(self, cond, button="a", max_frames=1800):
        """Wait for cond(), pressing `button` once for each text that waits
        for a button meanwhile."""
        for _ in range(max_frames):
            if cond():
                return True
            if button and self.hits[PROMPT] > self._prompts_done:
                self.tick(6)
                self.press(button, after=0)
            self.tick()
        return cond()

    def until_called(self, label, button="a", blind=False, max_frames=1800, gap=30):
        """Wait until `label` is called again (e.g. the next YES/NO box).
        By default `button` is pressed once for each text waiting for a button
        (see press()), so no press can fall on the menu itself. blind=True
        presses `button` every `gap` frames instead (to leave a menu that is
        already open, e.g. B in a party menu)."""
        self.watch(label)
        # count from the last press: the menu may already be open
        start = self._mark.get(label, self.hits[label])
        for i in range(max_frames):
            if self.hits[label] > start:
                self.tick(20)  # let the menu draw
                return True
            if button and blind and i % gap == gap - 1:
                self.press(button, after=0)
            elif button and not blind and self.hits[PROMPT] > self._prompts_done:
                self.tick(6)
                self.press(button, after=0)
            self.tick()
        return False

    # ---------------------------------------------------------------- input
    def press(self, button, hold=4, after=8):
        # a press answers the text waits seen so far, and marks the hook
        # counters for until_called()
        self._prompts_done = self.hits[PROMPT]
        self._mark = dict(self.hits)
        self.pb.button_press(button)
        self.tick(hold)
        self.pb.button_release(button)
        self.tick(after)

    def talk_to_object(self, index):
        """Talk to object `index` of the map through the game's own overworld path: press A with IsSpriteOrSignInFrontOfPlayer
        answering "that object" wherever the player stands (as if he faced it), so the text script, the battle start and the map
        script run in the loop's real order. call_async("DisplayTextID") injects the call from a DelayFrame, at an arbitrary point
        of the loop: the map script step that follows the text could run before the battle that the text starts."""
        rf = self.pb.register_file
        if not hasattr(self, "_talk"):
            self._talk = {"index": None}
            bank, addr = self.sym["IsSpriteOrSignInFrontOfPlayer"]

            def hook(_):
                if self._talk["index"] is None:
                    return
                self.w8("hTextID", self._talk["index"])
                self.w8("hSpriteIndex", self._talk["index"])
                self._talk["index"] = None
                sp = rf.SP
                rf.PC = self.pb.memory[sp] | self.pb.memory[sp + 1] << 8  # `ret`, carry clear (no bg event)
                rf.SP = sp + 2
                rf.F = rf.F & ~0x10

            self.pb.hook_register(bank, addr, hook, None)
        self._talk["index"] = index
        self.wait_until(lambda: not self.r8("wStatusFlags5") & 0x24, max_frames=600)  # the half second of ignored input after a map load
        self.press("a", after=0)

    def a_until(self, cond, max_presses=60, button="a", gap=12):
        for _ in range(max_presses):
            if cond():
                return True
            self.press(button, after=gap)
        return cond()

    def wait_until(self, cond, max_frames=600):
        for _ in range(max_frames):
            if cond():
                return True
            self.tick()
        return cond()

    def pos(self):
        return self.r8("wXCoord"), self.r8("wYCoord")

    def cur_map(self):
        return self.r8("wCurMap")

    def step(self, direction, timeout=40):
        """One tile in a direction. False if blocked (wall, NPC, map change)."""
        start, m = self.pos(), self.cur_map()
        no_battles = self.const("BIT_NO_BATTLES")
        if not self.encounters:
            self.set_bit("wStatusFlags4", no_battles)
        self.pb.button_press(direction)
        moved = False
        for _ in range(timeout):
            self.tick()
            if self.pos() != start or self.cur_map() != m:
                moved = True
                break
        self.pb.button_release(direction)
        # let the walk animation finish before the next input
        self.wait_until(lambda: self.r8("wWalkCounter") == 0, 30)
        self.tick(2)
        if not self.encounters:
            self.set_bit("wStatusFlags4", no_battles, False)
        return moved

    def _passable_tiles(self):
        ptr = self.r8("wTilesetCollisionPtr") | self.r8("wTilesetCollisionPtr", 1) << 8
        passable = set()
        while self.pb.memory[ptr] != 0xFF:
            passable.add(self.pb.memory[ptr])
            ptr += 1
        return passable

    def map_tiles(self):
        """{(x, y): tile id} for every cell of the current map: the bottom-left
        tile of the cell, the one the game tests for collisions. Read from the
        map blocks in wOverworldMap (MAP_BORDER = 3 blocks around the map) and
        the tileset blocks in ROM."""
        w, h = self.r8("wCurMapWidth"), self.r8("wCurMapHeight")
        bank = self.r8("wTilesetBank")
        blocks = self.r8("wTilesetBlocksPtr") | self.r8("wTilesetBlocksPtr", 1) << 8
        stride = w + 6
        tiles = {}
        for cy in range(2 * h):
            for cx in range(2 * w):
                block = self.r8("wOverworldMap", (cy // 2 + 3) * stride + cx // 2 + 3)
                addr = blocks + block * 16 + ((cy % 2) * 2 + 1) * 4 + (cx % 2) * 2
                tiles[(cx, cy)] = self.pb.memory[bank, addr]
        return tiles

    def _sprite_cells(self):
        cells = set()
        for n in range(1, 16):
            if self.r8("wSpriteStateData1", n * 16) and self.r8("wSpriteStateData1", n * 16 + 2) != 0xFF:
                cells.add((self.r8("wSpriteStateData2", n * 16 + 5) - 4,
                           self.r8("wSpriteStateData2", n * 16 + 4) - 4))
        return cells

    def _walk_grid(self):
        """{(x, y): walkable} for the whole map: tile in the tileset collision
        list (the game's own test) and no sprite on it."""
        passable = self._passable_tiles()
        grid = {c: t in passable for c, t in self.map_tiles().items()}
        for c in self._sprite_cells():
            if c in grid:
                grid[c] = False
        return grid

    def walk_to(self, tx, ty, max_steps=400):
        """Walk to a map cell: BFS over the whole map (collision tiles + sprites),
        replanned after every step (NPCs move, ledges and invisible walls are
        marked when a step fails). Returns True once there, or as soon as a
        warp changes the map."""
        from collections import deque
        moves = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}
        start_map = self.cur_map()
        blocked = set()
        for _ in range(max_steps):
            if self.pos() == (tx, ty):
                return True
            grid = self._walk_grid()
            src = self.pos()
            prev = {src: None}
            queue = deque([src])
            while queue and (tx, ty) not in prev:
                c = queue.popleft()
                for d in moves:
                    n = (c[0] + d[0], c[1] + d[1])
                    if n in prev or n in blocked:
                        continue
                    # the target itself may be a warp / counter: always allow it
                    if grid.get(n) or n == (tx, ty):
                        prev[n] = c
                        queue.append(n)
            if (tx, ty) not in prev:
                return False
            cell = (tx, ty)
            while prev[cell] != src:
                cell = prev[cell]
            if self.in_battle():
                return False  # a wild battle: let the caller handle it
            if not self.ready():
                self.settle(stable=10, max_frames=600)
                continue
            if not self.step(moves[(cell[0] - src[0], cell[1] - src[1])]) and self.ready():
                blocked.add(cell)
            if self.cur_map() != start_map:
                return True
        return False

    def find_water_spot(self, water=(0x14,)):
        """Nearest reachable cell facing water: returns (x, y, direction)."""
        from collections import deque
        tiles = self.map_tiles()
        grid = self._walk_grid()
        moves = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}
        src = self.pos()
        seen = {src}
        queue = deque([src])
        while queue:
            c = queue.popleft()
            for d, name in moves.items():
                n = (c[0] + d[0], c[1] + d[1])
                if tiles.get(n) in water:
                    return c[0], c[1], name
            for d in moves:
                n = (c[0] + d[0], c[1] + d[1])
                if n not in seen and grid.get(n):
                    seen.add(n)
                    queue.append(n)
        return None

    def walk(self, path):
        """path: 'u3 l2 d1 r4' (direction letter + tile count)."""
        names = {"u": "up", "d": "down", "l": "left", "r": "right"}
        for tok in path.split():
            for _ in range(int(tok[1:] or 1)):
                if not self.step(names[tok[0]]):
                    return False
        return True

    # ---------------------------------------------------------------- boot
    def boot_debug(self):
        """Debug ROM: skip the title screen into Pallet Town with the debug party."""
        self.tick(600)
        in_game = lambda: self.r8("wCurMap") == 0 and self.r8("wJoyIgnore") == 0 and self.r8("wIsInBattle") == 0 \
            and self.r8("wWalkCounter") == 0 and self.pb.memory[0xFF4A] >= 0x90  # window hidden: no menu
        for _ in range(6):
            if in_game():
                break  # one more START would open the START menu (it showed in the videos)
            self.press("start", after=40)
        ok = self.wait_until(lambda: self.r8("wCurMap") == 0 and self.r8("wJoyIgnore") == 0, 900)
        self.tick(30)
        return ok

    def make_egg(self, slot, cycles=20, species="PIKACHU", where="party"):
        """Turn party mon `slot` into an egg of `species` as Gen 2 does (B6.4): the species
        list holds EGG, the struct keeps the real species, 0 HP, the hatch counter (cycles
        left) in the happiness byte, the name OEUF. where="box": the same in the current box."""
        lst, mon, size, nicks = {"party": ("wPartySpecies", "wPartyMon1", 44, "wPartyMonNicks"),
                                 "box": ("wBoxSpecies", "wBoxMon1", 33, "wBoxMonNicks")}[where]
        self.set_mem(self.addr(lst) + slot, self.const("EGG"))
        m = self.addr(mon) + slot * size
        self.set_mem(m, self.const(species))
        self.set_mem(m + 1, 0)  # HP
        self.set_mem(m + 2, 0)
        self.set_mem(m + self.const("MON_HAPPINESS"), cycles)
        n = self.addr(nicks) + slot * 11
        for i, ch in enumerate("OEUF"):
            self.set_mem(n + i, 0x80 + ord(ch) - ord("A"))
        self.set_mem(n + 4, 0x50)

    def on_screen(self, text):
        """True if `text` appears on one line of the screen (tile map)."""
        return any(text in self.screen_text(0, r) for r in range(18))

    def boot_main_menu(self):
        """Debug ROM with a save: the boot jumps straight to the debug new game (home/init.asm), so CONTINUE is out of
        reach. Redirect that jump to MainMenu: continue_game() then works as on the release ROM. Call it right after the
        constructor, before any tick."""
        rf = self.pb.register_file
        bank, addr = self.sym["DebugMenu"]
        target_bank, target = self.sym["MainMenu"]
        done = []

        def cb(_):
            if done:
                return
            done.append(1)
            self.w8("hLoadedROMBank", target_bank)
            self.pb.memory[0x2000] = target_bank  # MBC3 ROM bank register
            rf.PC = target

        self.pb.hook_register(bank, addr, cb, None)

    def continue_game(self, max_frames=3600):
        """Release ROM with a save: title screen, CONTINUE, then A through whatever
        follows (the player box, and any one-time screen a later build adds on
        CONTINUE, e.g. setting the clock: A confirms its default) until the
        overworld is playable. Returns False on timeout."""
        start = self._frame
        self.watch("OverworldLoop")
        loops = self.hits["OverworldLoop"]
        while not self.on_screen("CONTINUE") and self._frame - start < max_frames:
            self.press("a", after=40)  # logo, title screen
        calm = 0
        while self._frame - start < max_frames:
            # the loaded save makes ready() true before the map runs (e.g. on the clock screens)
            in_game = self.hits["OverworldLoop"] > loops
            info_box = self.on_screen("JOUEUR") or self.on_screen("PLAYER")  # (an English build)
            if in_game and self.ready() and not self.on_screen("CONTINUE") and not info_box:
                calm += 1
                if calm >= 30:
                    return True
                self.tick()
            else:
                calm = 0
                self.press("a", after=60)
        return False

    def save_game(self, label="SAUVER"):
        """START > SAVE: A through every prompt (YES, overwrite) until the game
        data is written (SaveGameData called). Returns True once it was. `label`: the
        menu entry ("SAVE" on a build older than the French text, rom_dir=...)."""
        self.watch("SaveGameData")
        n = self.hits["SaveGameData"]
        self.start_menu(label)
        self.a_until(lambda: self.hits["SaveGameData"] > n, 12, gap=90)
        self.tick(180)
        self.press("b", after=30)
        self.settle()
        return self.hits["SaveGameData"] > n

    def ready(self):
        """Player controllable on the overworld (no script, text or walk running).
        wFontLoaded bit 0 is set while a text box uses the font tiles."""
        return (self.r8("wJoyIgnore") == 0 and self.r8("wWalkCounter") == 0
                and self.r8("wFontLoaded") & 1 == 0
                and self.r8("wSimulatedJoypadStatesIndex") == 0 and not self.in_battle()
                and self.r8("wStatusFlags6") & (1 << self.const("BIT_FLY_WARP")) == 0)

    def wait_ready(self, max_frames=900, extra=20):
        ok = self.wait_until(self.ready, max_frames)
        self.tick(extra)
        return ok

    def settle(self, stable=60, max_frames=3000, button="b"):
        """Close texts (pressing B) until the player stays controllable for
        `stable` frames: map scripts that run after a battle or a warp often
        open a text box a few frames later."""
        calm = 0
        start = self._frame
        while self._frame - start < max_frames:
            if self.ready():
                calm += 1
                if calm >= stable:
                    return True
                self.tick()
            else:
                calm = 0
                self.press(button, after=20)
        return False

    def menu_select(self, index, max_presses=60):
        """Move the cursor of the current menu to `index` (list menus: index in
        the whole list, scroll included)."""
        def cur():
            return self.r8("wListScrollOffset") * self._in_list + self.r8("wCurrentMenuItem")
        for _ in range(max_presses):
            c = cur()
            if c == index:
                return True
            self.press("down" if c < index else "up", after=6)
        return cur() == index

    def list_select(self, index):
        self._in_list = 1
        try:
            return self.menu_select(index)
        finally:
            self._in_list = 0

    def wait_text_box(self, box_const, max_presses=10, gap=40):
        """Press A through texts until the text box `box_const` (e.g.
        TWO_OPTION_MENU, LIST_MENU_BOX) is the last one drawn."""
        return self.a_until(lambda: self.r8("wTextBoxID") == self.const(box_const), max_presses, gap=gap)

    def fly_to(self, map_const):
        """Warp to a town / fly destination through the fly-warp path."""
        target = self.const(map_const)
        self.w8("wDestinationMap", target)
        self.set_bit("wStatusFlags6", self.const("BIT_FLY_WARP"))
        ok = self.wait_until(lambda: self.cur_map() == target, 900)
        return self.wait_ready(extra=40) and ok

    def warp_door(self, index, dest_map, dest_warp):
        """Teleport helper: rewrite warp `index` (0-based) of the current map in
        RAM so it leads to warp `dest_warp` (1-based, as in warp_event) of
        `dest_map`, and return its (x, y) to walk into. Reloaded on map change,
        so nothing persists."""
        base = index * 4
        y, x = self.r8("wWarpEntries", base), self.r8("wWarpEntries", base + 1)
        self.w8("wWarpEntries", dest_warp - 1, base + 2)
        self.w8("wWarpEntries", self.const(dest_map), base + 3)
        return x, y

    def give_item(self, item, qty=1):
        """Append an item to the bag (memory edit)."""
        n = self.r8("wNumBagItems")
        self.w8("wBagItems", self.const(item), 2 * n)
        self.w8("wBagItems", qty, 2 * n + 1)
        self.w8("wBagItems", 0xFF, 2 * n + 2)
        self.w8("wNumBagItems", n + 1)
        return n  # index in the bag list

    def bag_index(self, item):
        """Index of `item` in the bag list, or None."""
        c = self.const(item)
        for i in range(self.r8("wNumBagItems")):
            if self.r8("wBagItems", 2 * i) == c:
                return i
        return None

    def machine_number(self, item):
        """The machine number (1-90) of "TM_X" / "HM_X" (a name) or of a number (Lot 15d: a machine is not an item id)."""
        if isinstance(item, int):
            return item
        return self.const(item) - self.const("MACHINE_BASE")

    def _machine_bit(self, item):
        """(address of the byte, bit) of a machine in the TM case: bits 0-55 in wTMCaseFlags, 56 and above in wTMCaseFlags2."""
        i = self.machine_number(item) - 1
        if i < 56:
            return self.addr("wTMCaseFlags") + i // 8, i % 8
        return self.addr("wTMCaseFlags2") + (i - 56) // 8, i % 8

    def give_machine(self, item):
        """Put a TM / HM in the TM case (memory edit), with the TM CASE in the bag."""
        a, bit = self._machine_bit(item)
        self.pb.memory[a] = self.pb.memory[a] | 1 << bit
        if self.bag_index("TM_CASE") is None:
            self.give_item("TM_CASE")

    def game_give_machine(self, item):
        """GiveItem of a machine the way the game does it (b = ITEM_MACHINE, c = its number); returns the registers."""
        return self.call("GiveItem", {"B": self.const("ITEM_MACHINE"), "C": self.machine_number(item)})

    def has_machine(self, item):
        a, bit = self._machine_bit(item)
        return bool(self.pb.memory[a] >> bit & 1)

    def machine_bits(self):
        """The 90 machines of the TM case as a set of numbers."""
        return {n for n in range(1, 91) if self.has_machine(n)}

    def open_tm_case(self):
        """From the overworld: START > ITEM > TM CASE > USE, until the case list."""
        self.watch("DisplayListMenuID", "HandleMenuInput")
        self.start_menu("OBJET")
        assert self.until_called("DisplayListMenuID", None), "no bag"
        self.tick(10)
        assert self.bag_index("TM_CASE") is not None, "no TM CASE in the bag"
        self.list_select(self.bag_index("TM_CASE"))
        self.press("a")
        assert self.until_called("HandleMenuInput", None), "no USE / TOSS"
        lists = self.hits["DisplayListMenuID"]
        self.press("a")
        assert self.until(lambda: self.hits["DisplayListMenuID"] > lists, None, max_frames=600), "no TM case"
        self.tick(20)

    def enter(self, direction, max_frames=300):
        """Step through a door / warp and wait until the new map is playable."""
        m = self.cur_map()
        self.step(direction)
        ok = self.wait_until(lambda: self.cur_map() != m, max_frames)
        return self.wait_ready(extra=30) and ok

    # ---------------------------------------------------------------- EVs and natures (save version 4)
    def mon_addr(self, slot, where="party"):
        """Address of the struct of party / current box mon `slot` ("party", "box"), the Day Care mon
        ("daycare", slot ignored) or the enemy party ("enemy")."""
        if where == "daycare":
            return self.addr("wDayCareMon")
        base, size = {"party": ("wPartyMon1", 44), "box": ("wBoxMon1", 33), "enemy": ("wEnemyMon1", 44)}[where]
        return self.addr(base) + slot * size

    def evs(self, slot, where="party"):
        """The 6 EVs (HP, Atk, Def, Spe, SpA, SpD) of a mon, bytes 17-22 of its struct."""
        a = self.mon_addr(slot, where) + self.const("MON_EVS")
        return [self.mem(a + i) for i in range(6)]

    def set_evs(self, slot, evs, where="party"):
        a = self.mon_addr(slot, where) + self.const("MON_EVS")
        for i, v in enumerate(evs):
            self.set_mem(a + i, v)

    def nature_byte(self, slot, where="party"):
        return self.mem(self.mon_addr(slot, where) + self.const("MON_NATURE"))

    def nature(self, slot, where="party"):
        """The nature (0-24) of a mon; the marker bit is checked separately (assert_v4_structs)."""
        return self.nature_byte(slot, where) & self.const("NATURE_MASK")

    def struct33(self, slot, where="party"):
        a = self.mon_addr(slot, where)
        return bytes(self.mem(a + i) for i in range(33))

    def v4_struct_failures(self):
        """Every Pokémon struct of WRAM (party, current box, Day Care slot 1) that is not a well-formed v5 struct
        (nature_tools.is_v5_struct: a v4 struct, or one with an ability slot, an item or a ball). Returns [(where, slot, raw bytes)]."""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import nature_tools as N
        bad = []
        lists = [("party", self.r8("wPartyCount"), 6), ("box", self.r8("wBoxCount"), 20)]
        if self.r8("wDayCareInUse"):
            lists.append(("daycare", 1, 1))
        for where, n, cap in lists:
            for i in range(min(n, cap)):
                raw = self.struct33(i, where)
                if not N.is_v5_struct(raw):
                    bad.append((where, i, raw))
        return bad

    def assert_v4_structs(self):
        """True if every Pokémon struct of WRAM passes the v4 test (prints the first failures)."""
        bad = self.v4_struct_failures()
        for where, i, raw in bad[:3]:
            print(f"  not v4: {where} {i}: {raw.hex()}")
        return not bad

    # ---------------------------------------------------------------- battle
    def in_battle(self):
        return self.r8("wIsInBattle") != 0

    def enemy_party(self):
        n = self.r8("wEnemyPartyCount")
        out = []
        for i in range(min(n, 6)):
            species = self.r8("wEnemyPartySpecies", i) | self.r8("wEnemyMon1Species", i * 44 + 26) << 8  # byte 26: the species high byte (11.4)
            level = self.r8("wEnemyMon1Level", i * 44)
            out.append((_species_word_names().get(species, hex(species)), level))
        return out

    def start_menu_entries(self):
        """Labels of the START menu on screen, top to bottom."""
        return [self.screen_text(12, row, 7).rstrip() for row in range(2, 18, 2)
                if self.screen_text(10, row, 1) == "│"]

    def start_menu(self, entry):
        """Open the START menu and choose `entry`: a label ("OBJET", "PC"...) or an
        index. Labels follow the optional entries (POKéDEX, PC BOX)."""
        self.watch("DisplayStartMenu", "HandleMenuInput")
        self.settle(stable=10)
        self.press("start")
        assert self.until_called("HandleMenuInput", None), "no start menu"
        if isinstance(entry, str):
            self.tick(4)
            entries = self.start_menu_entries()
            assert entry in entries, f"{entry} not in the START menu {entries}"
            entry = entries.index(entry)
        self.menu_select(entry)
        self.press("a")

    def options_page(self, page):
        """From the overworld: open OPTION and move to `page` (0-2)."""
        self.watch("DisplayOptionMenu")
        self.start_menu(5)
        assert self.until_called("DisplayOptionMenu", None), "no options"
        self.tick(20)
        for _ in range(10):
            if self.r8("wOptionsPage") == page:
                return True
            while self.r8("wTopMenuItemY") != 16:  # OPTIONS_BOTTOM_Y
                self.press("down", after=6)
            while self.r8("wTopMenuItemX") != 11:  # OPTIONS_NEXT_X
                self.press("right", after=6)
            self.press("a", after=30)
        return False

    def battle_menu(self):
        """Wait until the battle menu (FIGHT / PKMN / ITEM / RUN) takes input."""
        self.watch("DisplayBattleMenu", "HandleMenuInput")
        ok = self.until_called("DisplayBattleMenu")
        self.until_called("HandleMenuInput", None, max_frames=120)
        self.tick(10)
        return ok

    def battle_turn(self, slot=0):
        """From the battle menu: FIGHT, move `slot` (0 = the first; the move menu counts from 1), then play the turn until the
        next battle menu (True) or the end of the battle (False)."""
        n = self.hits["DisplayBattleMenu"]
        self.press("a", after=10)  # FIGHT
        self.until_called("HandleMenuInput", None, max_frames=120)
        self.tick(10)
        self.menu_select(slot + 1)
        self.press("a", after=10)
        self.until(lambda: self.hits["DisplayBattleMenu"] > n or not self.in_battle(),
                   max_frames=4000)
        if self.in_battle():
            self.until_called("HandleMenuInput", None, max_frames=120)
            self.tick(10)
        return self.in_battle()

    def run_away(self, tries=3):
        """Wild battle, from the battle menu: RUN until the battle is over."""
        self.watch("DisplayBattleMenu", "HandleMenuInput")
        for _ in range(tries):
            n = self.hits["DisplayBattleMenu"]
            self.press("right", after=10)
            self.press("down", after=10)
            self.press("a", after=30)
            self.until(lambda: not self.in_battle() or self.hits["DisplayBattleMenu"] > n,
                       max_frames=1500)
            if not self.in_battle():
                self.settle(stable=30, max_frames=900)
                return True
            self.until_called("HandleMenuInput", None, max_frames=120)
            self.tick(10)
        return False

    def ko_enemy_party(self):
        """Faint the whole enemy party so the end of the player's next turn ends
        the battle. Only call it once the first enemy mon is out
        (wEnemyMonSpecies set): with every HP at 0 before the send-out, the game
        finds no mon to send and reads garbage."""
        n = self.r8("wEnemyPartyCount")
        for i in range(n):
            self.w16("wEnemyMon1HP", 0, i * 44)
        self.w16("wEnemyMonHP", 0)

    def win_battle(self, max_presses=120):
        """Wait for the first send-out, faint the enemy party, then press A
        through FIGHT / move / texts until the battle is over."""
        self.a_until(lambda: self.r8("wEnemyMonSpecies") != 0, 30, gap=20)
        self.tick(60)
        self.ko_enemy_party()
        self.press("up", after=6)  # cursor back on FIGHT
        self.press("left", after=6)
        ok = self.a_until(lambda: not self.in_battle(), max_presses, gap=20)
        return self.settle() and ok
