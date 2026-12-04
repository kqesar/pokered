"""EZ-Flash IV / Goomba Color (docs/ezflash-goomba.md): the header, the Goomba detection at entry (InitGbcMode),
single speed only under Goomba, the soft clock (play time as the raw clock) only under Goomba with a frozen RTC.

PyBoy has no Goomba, so the entry registers are forced before the first instruction: Goomba's (A $11, C $13,
DE $00D8, HL $014D) against a real CGB's (C 0, DE $FF56, HL $000D). The frozen RTC of an EZ-Flash IV is PyBoy's
rtc_lock_experimental. Both ROMs (release and debug)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

ok = True
GOOMBA, SOFT, CHECKED = 1, 2, 4


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


import re
# an EQU is not in the .sym: read it from the source
W2_EZ_FLAGS = int(re.search(r"DEF W2_EzFlags EQU \$([0-9a-f]+)", (REPO / "color/wram.asm").read_text()).group(1), 16)


def flags(gx):
    return gx.pb.memory[2, W2_EZ_FLAGS]


def speed(gx):
    return gx.pb.memory[0xFF4D] >> 7  # KEY1 bit 7: 1 = double speed


def boot(name, debug, regs=None, freeze=False, frames=700):
    gx = GX(name, debug=debug)
    if regs:
        # PyBoy runs its boot ROM first: set the registers at InitializeColor, the first code the entry jumps to
        def force(pb):
            rf = pb.register_file
            rf.C, rf.D, rf.E, rf.HL = regs
        gx.pb.hook_register(*gx.sym["InitializeColor"], force, gx.pb)
    if freeze:
        gx.pb.rtc_lock_experimental(True)
    gx.tick(frames)
    return gx


def play_time_cap(gx):
    """Play time one frame short of 255 h, the timer running: the state after the next frame."""
    for name, val in (("wPlayTimeHours", 254), ("wPlayTimeMinutes", 59), ("wPlayTimeSeconds", 59), ("wPlayTimeFrames", 59),
                      ("wPlayTimeMaxed", 0)):
        gx.set_mem(gx.addr(name), val)
    gx.set_bit("wStatusFlags6", gx.const("BIT_GAME_TIMER_COUNTING"))
    gx.tick(3)
    return gx.r8("wPlayTimeHours"), gx.r8("wPlayTimeMaxed")


# ---------------------------------------------------------------- the header
for rom in ("pokered", "pokered_debug"):
    d = (REPO / f"{rom}.gbc").read_bytes()
    chk = (-sum(d[0x134:0x14D]) - 0x19) & 0xFF
    check(f"{rom}: header", d[0x143] == 0xC0 and d[0x146] == 0 and d[0x147] == 0x10 and d[0x148] == 6 and d[0x149] == 3
          and d[0x14D] == chk, f"CGB only {d[0x143]:02x}, SGB flag {d[0x146]:02x} (Goomba reads $03 as 'SGB first'), "
          f"MBC {d[0x147]:02x}, ROM {d[0x148]:02x}, RAM {d[0x149]:02x}, checksum {d[0x14D]:02x} / {chk:02x}")

GOOMBA_REGS = (0x13, 0x00, 0xD8, 0x014D)
for debug in (False, True):
    tag = "debug" if debug else "release"
    # ---- a real CGB (PyBoy's default entry registers): double speed, no flag, the RTC read as before
    gx = boot(f"bez_real_{tag}", debug)
    check(f"{tag} real CGB: double speed, flags 0", speed(gx) == 1 and flags(gx) == 0, (speed(gx), flags(gx)))
    check(f"{tag} real CGB: the play time stops at 255 h (wPlayTimeMaxed), as in the original", play_time_cap(gx) == (255, 0xFF))
    gx.watch("GetSoftClock")
    gx.set_rtc(2, 12, 30, 0)
    gx.tick(8)
    gx.wait_seconds(5)
    d, h, m, s = gx.get_rtc()
    check(f"{tag} real CGB: the real RTC runs and is what the game reads", gx.hits["GetSoftClock"] == 0 and (d, h, m) == (2, 12, 30) and 3 <= s <= 8,
          (gx.hits["GetSoftClock"], (d, h, m, s), gx.clock()))
    gx.close()

    # ---- Goomba with a frozen RTC (EZ-Flash IV, no clock chip): single speed, soft clock
    gx = boot(f"bez_goomba_{tag}", debug, GOOMBA_REGS, freeze=True)
    check(f"{tag} Goomba, frozen RTC: single speed, flags GOOMBA + SOFT + CHECKED", speed(gx) == 0 and flags(gx) == GOOMBA | SOFT | CHECKED,
          (speed(gx), flags(gx)))
    # the play time counts frames while the game runs; GetClock hands it over as the raw clock
    for name, val in (("wPlayTimeHours", 26), ("wPlayTimeMinutes", 7), ("wPlayTimeSeconds", 41),
                      ("wStartHour", 0), ("wStartMinute", 0), ("wStartSecond", 0), ("wStartDay", 0)):
        gx.set_mem(gx.addr(name), val)
    gx.call("UpdateTime")
    day, hr, mn, sc = gx.r8("wCurDay"), gx.r8("hHours"), gx.r8("hMinutes"), gx.r8("hSeconds")
    check(f"{tag} Goomba: raw clock = play time (26 h = 1 day 2 h)", (day, hr, mn, sc) == (1, 2, 7, 41), (day, hr, mn, sc))
    # the soft clock must not freeze at 255 h: the play time wraps by 10 days (255 h -> 15 h, the same time of day) and goes on
    check(f"{tag} Goomba: at 255 h the play time wraps to 15 h, not maxed (the time of day goes on)", play_time_cap(gx) == (15, 0))
    gx.call("UpdateTime")
    check(f"{tag} Goomba: ... and the raw clock reads 15:00 of day 0 (254 h was 14:xx of day 10)", (gx.r8("wCurDay"), gx.r8("hHours")) == (0, 15),
          (gx.r8("wCurDay"), gx.r8("hHours")))
    for name, val in (("wPlayTimeHours", 26), ("wPlayTimeMinutes", 7), ("wPlayTimeSeconds", 41), ("wPlayTimeFrames", 0)):
        gx.set_mem(gx.addr(name), val)  # (back to the state the checks below start from)
    gx.call("UpdateTime")
    check(f"{tag} Goomba: 02:07 is the night (0000-0359)", gx.r8("wTimeOfDay") == gx.const("NITE_F"), gx.r8("wTimeOfDay"))
    # it advances with the frames and carries
    gx.set_mem(gx.addr("wPlayTimeMinutes"), 59)
    gx.set_mem(gx.addr("wPlayTimeSeconds"), 58)
    gx.set_mem(gx.addr("wPlayTimeFrames"), 0)
    gx.set_mem(gx.addr("wStatusFlags6"), gx.r8("wStatusFlags6") | 1 << gx.const("BIT_GAME_TIMER_COUNTING"))
    gx.tick(190)  # 3.1 s at 60 frames a second of play time
    gx.call("UpdateTime")
    t = (gx.r8("hHours"), gx.r8("hMinutes"), gx.r8("hSeconds"))
    check(f"{tag} Goomba: the clock advances with the frames and carries (02:59:58 + 3 s = 03:00:01)", t == (3, 0, 1) or t == (3, 0, 0), t)
    # the clock-set offset still sets it: wanted 17:58 now, 18:00 two play minutes later
    for i, v in enumerate((3, 17, 58, 0)):
        gx.set_mem(gx.addr("wStartDay") + i, v)
    gx.call("InitTime")
    gx.call("UpdateTime")
    check(f"{tag} Goomba: InitTime sets the soft clock (17:58, day)",
          gx.r8("hHours") == 17 and gx.r8("hMinutes") == 58 and gx.r8("wTimeOfDay") == gx.const("DAY_F"), gx.clock())
    gx.set_mem(gx.addr("wPlayTimeMinutes"), (gx.r8("wPlayTimeMinutes") + 2) % 60)
    gx.call("UpdateTime")
    check(f"{tag} Goomba: 18:00 is the night", gx.r8("hHours") == 18 and gx.r8("wTimeOfDay") == gx.const("NITE_F"), gx.clock())
    # a soft reset keeps the flags and single speed, and does not wait for the freeze check again
    f0 = flags(gx)
    for b in ("a", "b", "start", "select"):
        gx.pb.button_press(b)
    gx.tick(8)
    for b in ("a", "b", "start", "select"):
        gx.pb.button_release(b)
    gx.tick(300)
    check(f"{tag} Goomba: a soft reset keeps the flags and single speed", flags(gx) == f0 and speed(gx) == 0, (flags(gx), speed(gx)))
    gx.close()

    # ---- Goomba with a ticking RTC (a cartridge with a clock chip, e.g. an EZ-Flash Omega): single speed, real RTC
    gx = boot(f"bez_goomba_live_{tag}", debug, GOOMBA_REGS)
    check(f"{tag} Goomba, ticking RTC: single speed, flags GOOMBA + CHECKED (no soft clock)", speed(gx) == 0 and flags(gx) == GOOMBA | CHECKED,
          (speed(gx), flags(gx)))
    gx.watch("GetSoftClock")
    gx.call("UpdateTime")
    check(f"{tag} Goomba, ticking RTC: GetSoftClock never runs", gx.hits["GetSoftClock"] == 0, gx.hits["GetSoftClock"])
    gx.close()

    # ---- one of the checks alone is not Goomba
    for label, regs in (("C=$13 only", (0x13, 0xFF, 0x56, 0x000D)), ("E=$D8 only", (0x00, 0x00, 0xD8, 0x000D)),
                        ("C=$13, E=$D8, D=$FF", (0x13, 0xFF, 0xD8, 0x000D))):
        gx = boot(f"bez_partial_{tag}", debug, regs, frames=300)
        check(f"{tag} {label}: still a real CGB (double speed, flags 0)", speed(gx) == 1 and flags(gx) == 0, (speed(gx), flags(gx)))
        gx.close()

sys.exit(0 if ok else 1)
