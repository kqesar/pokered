"""B5.6 review: the MBC3 clock's access timing, read from the build (no emulator).

Pan Docs (MBC3): "it is recommended to wait 4 us (4 M-cycles in Normal Speed Mode)
between any separate accesses" of the RTC. This game runs in CGB double speed (the
colour hack, color/init.asm), where 4 us are 8 M-cycles, while Crystal's routines were
written for normal speed. Emulators do not model it, so this test walks the machine
code of GetClock (with its call to LatchClock) and SetClock and counts the M-cycles
between two accesses: a $6000 latch write, or a read / write of the mapped RTC register
at $a000 (through de or an absolute address). Selecting the register ($4000) and
enabling RAM ($0000) are MBC registers, not RTC accesses."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym

MIN_GAP = 8  # M-cycles: 4 us in double speed
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# opcode -> (length, M-cycles), the instructions these routines use; an unknown one
# fails the test (add it here with its Pan Docs timing)
OPS = {0x00: (1, 1), 0x3E: (2, 2), 0x06: (2, 2), 0x0E: (2, 2), 0x01: (3, 3), 0x11: (3, 3),
       0x21: (3, 3), 0x36: (2, 3), 0x1A: (1, 2), 0x12: (1, 2), 0x7E: (1, 2), 0x77: (1, 2),
       0xEA: (3, 4), 0xFA: (3, 4), 0xE0: (2, 3), 0xF0: (2, 3), 0xAF: (1, 1), 0x3C: (1, 1),
       0x3D: (1, 1), 0xE6: (2, 2), 0xFE: (2, 2), 0x47: (1, 1), 0x78: (1, 1), 0x4F: (1, 1),
       0x79: (1, 1), 0xCB: (2, 2), 0xCD: (3, 6), 0xC9: (1, 4), 0x18: (2, 3)}
RTC = lambda a: 0xA000 <= a < 0xC000
LATCH = lambda a: 0x6000 <= a < 0x8000

for rom in ("pokered", "pokered_debug"):
    data = (REPO / f"{rom}.gbc").read_bytes()
    sym = _parse_sym(REPO / f"{rom}.sym")

    def walk(label, t=0, events=None, regs=None):
        """Run the routine linearly: (time, what) of each RTC access; stops at a jr / ret."""
        bank, pc = sym[label]
        events = [] if events is None else events
        regs = {} if regs is None else regs
        while True:
            op = data[bank * 0x4000 + pc - 0x4000 if bank else pc]
            arg = lambda i: data[(bank * 0x4000 + pc - 0x4000 if bank else pc) + i]
            assert op in OPS, f"{label}: opcode {op:02x} at {pc:04x} not in the table"
            length, cycles = OPS[op]
            if op == 0xCB and arg(1) & 7 == 6:  # bit / set / res on [hl]
                cycles = 3 if 0x40 <= arg(1) < 0x80 else 4
            nn = arg(1) | arg(2) << 8 if length == 3 else None
            if op == 0xCD:
                target = next(k for k, v in sym.items() if v == (bank, nn) and "." not in k)
                t = walk(target, t + cycles, events, regs)
                pc += length
                continue
            t += cycles
            if op in (0x11, 0x21):
                regs["de" if op == 0x11 else "hl"] = nn
            elif op in (0xEA, 0xFA) and (RTC(nn) or LATCH(nn)):
                events.append((t, f"{'write' if op == 0xEA else 'read'} {nn:04x}"))
            elif op in (0x1A, 0x12) and RTC(regs.get("de", 0)):
                events.append((t, f"{'read' if op == 0x1A else 'write'} [de]"))
            elif op in (0x7E, 0x77, 0x36) and RTC(regs.get("hl", 0)):
                events.append((t, "[hl]"))
            if op in (0xC9, 0x18):
                return t
            pc += length

    for routine in ("GetClock", "SetClock"):
        events = []
        walk(routine + ".rtc", events=events)  # the chip's path, after the soft clock test (docs/ezflash-goomba.md)
        gaps = [b[0] - a[0] for a, b in zip(events, events[1:])]
        check(f"{rom} {routine}: {len(events)} RTC accesses, each {MIN_GAP}+ M-cycles after the previous",
              len(events) >= 5 and min(gaps) >= MIN_GAP, f"gaps {gaps}: {[e[1] for e in events]}")

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
