"""B9.1 review M5/M6: the harness's `gx.call`.

  wedge     `gx.call("ReadTrainer")` over YOUNGSTER 10 (and its neighbours) of the release ROM used to wedge
            PyBoy for good when the call was injected from DelayFrame's halt and returned onto it: no frame ended,
            no TimeoutError. call_async now removes its hooks once injected and returns to a `jr @` stub: the
            parties are read for several boot phases and come back.
  timeout   a routine that never returns raises TimeoutError (with PC / SP / bank), not a hang.
  restore   the registers, the ROM bank and SP are the caller's again after the call; a call_async that the test
            never polls is restored by the next gx.tick().
  stack     stack_paint / stack_depth: the depth of a known push is measured; an untouched stack reads 0 deeper."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read_party(gx, cls, no):
    gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", gx.const("OPP_ID_OFFSET") + cls),
                                             gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0), max_frames=300)
    return gx.r8("wEnemyPartyCount")


for phase in (0, 1, 7, 33):
    gx = GX(f"b91_gx_call_{phase}", debug=False, video=False)
    gx.tick(600 + phase)
    try:
        counts = [read_party(gx, 1, no) for no in (9, 10, 11)]  # YOUNGSTER 9-11
        check(f"wedge, boot phase +{phase}: YOUNGSTER 9, 10 and 11 are read and come back", all(counts), counts)
    except TimeoutError as e:
        check(f"wedge, boot phase +{phase}: YOUNGSTER 9, 10 and 11 are read and come back", False, e)
    gx.close()

gx = GX("b91_gx_call", debug=False, video=False)
gx.tick(600)
rf = gx.pb.register_file
before = (rf.PC, rf.SP, gx.r8("hLoadedROMBank"))
try:
    # a text that waits for a button, with no button given: it never returns
    gx.call("WaitForTextScrollButtonPress", button=None, max_frames=40)
    raised = None
except TimeoutError as e:
    raised = str(e)
check("timeout: a routine that never returns raises TimeoutError after max_frames", raised and "40 frames" in raised and
      "PC" in raised, raised)

gx2 = GX("b91_gx_call2", debug=False, video=False)
gx2.tick(600)
rf2 = gx2.pb.register_file
bank, sp0 = gx2.r8("hLoadedROMBank"), None
gx2.tick(1)
sp0 = rf2.SP
regs = gx2.call("Random", regs={"B": 0x12, "C": 0x34})
check("restore: SP and hLoadedROMBank are the caller's after gx.call", rf2.SP == sp0 and gx2.r8("hLoadedROMBank") == bank,
      (hex(rf2.SP), hex(sp0)))
done = gx2.call_async("Random")
gx2.tick(3)  # never polled by the test: tick() restores it
check("restore: a call_async that nobody polls is restored by gx.tick", done.result and rf2.SP >= sp0 - 8,
      (bool(done.result), hex(rf2.SP)))

# stack low-water mark
gx2.tick(2)
gx2.stack_paint()
floor = gx2.stack_low()
check("stack: right after the paint, the low-water mark is the stack in use", 0xDF80 <= floor <= 0xE000, hex(floor))
used = gx2.stack_depth()
gx2.call("ReadTrainer", on_start=lambda: (gx2.w8("wCurOpponent", gx2.const("OPP_ID_OFFSET") + 1),
                                          gx2.w8("wTrainerNo", 1), gx2.w8("wLinkState", 0)),
         on_return=lambda: gx2.w8("wCurOpponent", 0))
grown = gx2.stack_depth()
check("stack: a ReadTrainer call is deeper than the idle stack and still shallow", used < grown < 128, (used, grown))
gx2.pb.memory[0xDF40] = 0x5A  # a push far below
check("stack: a byte written at $df40 is the new low-water mark", gx2.stack_low() == 0xDF40 and gx2.stack_depth() == 0xC0,
      (hex(gx2.stack_low()), gx2.stack_depth()))
gx2.close()
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
