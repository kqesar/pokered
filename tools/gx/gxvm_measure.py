"""Cycle cost of the script VM's commands (docs/script-vm.md, "Measured"): run a micro-script of N copies of one command in
the debug ROM, with the interrupts off, and read DIV (one tick per 64 machine cycles) before and after. The cost of a command
is (ticks * 64 - the overhead of an empty script) / N. Resolution is 64 / N cycles per command.

  GX_WORKDIR=/var/tmp/gx/x /var/tmp/gx/gxvenv/bin/python tools/gx/gxvm_measure.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX
import gxvm_tools as T

gx = GX("gxvm_measure", video=False)
gx.boot_debug()
gx.encounters = False
SCR = gx.addr("wOverworldMap") + 1000
N = 20  # the 8-bit DIV wraps at 16384 cycles: N commands of up to ~300 cycles stay below it
RESULT = {}


def put(addr, data):
    for i, b in enumerate(data):
        gx.set_mem(addr + i, b)


def timed(label, regs=None, setup=None):
    """DIV ticks of one `call label`, interrupts off (IE saved and put back). `setup` runs at the instant the routine is
    entered: the game's own tick runs frames before that, and would run a script that is already waiting."""
    box = {}

    def start():
        if setup:
            setup()
        box["ie"] = gx.pb.memory[0xFFFF]
        gx.pb.memory[0xFFFF] = 0
        gx.pb.memory[0xFF04] = 0

    def stop():
        box["div"] = gx.pb.memory[0xFF04]
        gx.pb.memory[0xFFFF] = box["ie"]

    gx.call(label, regs=regs, on_start=start, on_return=stop)
    return box["div"]


def script(build, copies):
    a = T.Asm(gx, SCR)
    for _ in range(copies):
        build(a)
    a.end()
    put(SCR, a.out + bytes(8))
    return len(a.out) - 1


def run_script():
    def setup():
        gx.w8("wGXScriptBank", 1)
        gx.w8("wGXScriptPos", SCR & 0xFF)
        gx.w8("wGXScriptPos", SCR >> 8, 1)
        gx.w8("wGXScriptDepth", 0)
        gx.w8("wGXScriptWait", 0)
        gx.w8("wGXScriptFlags", 1)

    return timed("GXScriptRun", setup=setup)


# calibration: CopyData costs 13 machine cycles per byte (ld a,[hli] 2, ld [de],a 2, inc de 2, dec bc 2, ld a,b 1, or c 1, jr nz 3)
ticks = timed("CopyData", {"HL": 0xC000, "D": 0xC4, "E": 0x00, "B": 3, "C": 0xE8})
RESULT["calibration"] = f"CopyData 1000 B: {ticks * 64} cycles measured, 13000 expected"

base = script(lambda a: None, 0)
overhead = run_script() * 64
RESULT["empty script (end only)"] = overhead

cases = {
    "setval": lambda a: a.setval(1),
    "addval": lambda a: a.addval(1),
    "setevent": lambda a: a.setevent(("w", gx.const("EVENT_GXVM_0"))),
    "clearevent": lambda a: a.clearevent(("w", gx.const("EVENT_GXVM_0"))),
    "checkevent": lambda a: a.checkevent(("w", gx.const("EVENT_GXVM_0"))),
    "readvar (party count)": lambda a: a.readvar("VAR_PARTYCOUNT"),
    "iftrue (not taken)": lambda a: a.setval(0).iftrue(("w", SCR)),
    "ifequal (not taken)": lambda a: a.setval(0).ifequal(1, ("w", SCR)),
    "sjump (to the next byte)": lambda a: a.sjump(("w", a.here() + 3)),
    "turnobject": lambda a: a.turnobject(2, ("d", "LEFT")),
    "faceplayer": lambda a: a.faceplayer(),
    "special (nop)": lambda a: a.special(0),
    "setscene": lambda a: a.setscene(1),
}
setval_cost = None
for name, build in cases.items():
    # the cases that build on setval pay for it: measured alone, then subtracted
    ln = script(build, N)
    raw = run_script()
    total = raw * 64 - overhead
    RESULT[name] = total / N
for name in ("iftrue (not taken)", "ifequal (not taken)"):
    RESULT[name + ", minus its setval"] = RESULT[name] - RESULT["setval"]

# the hook with no script, and with a pause waiting: a loop in WRAM (bank $14 switched in by gx.call) calls GXScriptTick K
# times; the 17 cycles of push / call / pop / dec / jr per round are taken off
K = 50
LOOP = gx.addr("wOverworldMap") + 1500
tick_addr = gx.sym["GXScriptTick"][1]
put(LOOP, bytes([0x06, K, 0xC5, 0xCD, tick_addr & 0xFF, tick_addr >> 8, 0xC1, 0x05, 0x20, 0xF8, 0xC9]))
gx.sym["GXMeasureLoop"] = (gx.sym["GXScriptTick"][0], LOOP)


def per_tick(flags, wait=0, joy=0):
    def setup():
        gx.w8("wGXScriptFlags", flags)
        gx.w8("wGXScriptWait", wait)
        gx.w8("wJoyIgnore", joy)

    cycles = (timed("GXMeasureLoop", setup=setup) * 64) / K - 17
    gx.w8("wGXScriptFlags", 0)
    gx.w8("wJoyIgnore", 0)
    return cycles


RESULT["GXScriptTick, no script, joypad free (coord table scan)"] = per_tick(0)
RESULT["GXScriptTick, no script, joypad locked (a text, a menu)"] = per_tick(0, joy=0xFF)
gx.w8("wStatusFlags5", 0x80)  # BIT_SCRIPTED_MOVEMENT_STATE: the player's simulated joypad list is still running
RESULT["GXScriptTick, a walk waiting"] = per_tick(1 | (gx.const("GXS_WAIT_PLAYER") << gx.const("GXS_WAIT_SHIFT")))
gx.w8("wStatusFlags5", 0)

for k, v in RESULT.items():
    print(f"{k}: {v if isinstance(v, str) else round(v, 1)}")
gx.close()
