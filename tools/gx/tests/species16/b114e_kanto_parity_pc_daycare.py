"""11.4 (b), Kanto parity: the same scripted session of the PC, the Day Care, the breeding and the hatching on the build before
this sub-step (lot11-int, `GX_BASE_DIR`, default /var/tmp/gx/114/base: pokered_debug.gbc and its .sym) and on this one gives the same
bytes. The game's `Random` is a seeded generator (the call from VBlank is a no-op), so the run does not depend on the timing of the
two builds. Logged after each step: the party, the box, the Day Care slots, the breeding state, the Pokédex, the money and every
text the Day Care keepers and the old routines said.

  PC          STOCKER x2, RETIRER, RELACHER, through the menus
  Day Care    a KADABRA (gentleman) and a PIDGEY (old woman) kept, the exp, both withdrawn with the missed moves and the evolution
  breeding    BreedingUpdate on two parents, CreateEgg (the Day Care's egg), the egg cycles and the hatch with NON to the nickname
Skipped (exit 0) when the base build is missing."""
import json
import os
import sys
import pathlib

os.environ["GX_HI_GUARD"] = "0"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import breeding_tools as B
import daycare_tools as D
import hatch_tools as H

BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114/base"))
if not (BASE / "pokered_debug.gbc").exists():
    print(f"SKIP: no base build in {BASE}")
    sys.exit(0)


def medium_slow(n):
    return (6 * n ** 3) // 5 - 15 * n * n + 100 * n - 140


def run(rom_dir, tag):
    g = GX(f"b114e_{tag}", rom_dir=rom_dir, feature="species16", video=False)
    C = g.const
    M = "HandleMenuInput"
    log = []
    state = {"x": 0x2468ACE, "n": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)
    g.boot_debug()  # (the generator is in place before the boot: the debug party's DVs are the same on both builds)
    g.encounters = False
    D.watch(g)

    def blk(a, b):
        return bytes(g.mem(x) for x in range(g.addr(a), g.addr(b))).hex()

    def snap(tag_):
        log.append([tag_, blk("wPartyDataStart", "wPartyDataEnd"), blk("wBoxDataStart", "wBoxDataEnd"), blk("wDayCareInUse", "wMainDataEnd"),
                    bytes(g.sram(1, g.addr("sGXDayCare2InUse"), 56 + 4)).hex(), bytes(g.mem(g.addr("wPokedexOwned") + i) for i in range(50)).hex(),
                    bytes(g.mem(g.addr("wPlayerMoney") + i) for i in range(3)).hex(), state["n"]])

    # ---- the party: six Kanto members made by AddPartyMon (random DVs from the seeded generator)
    g.w8("wPartyCount", 3)
    g.w8("wPartySpecies", 0xFF, 3)
    for sp, lv in (("PIDGEY", 5), ("KADABRA", 40), ("SNORLAX", 33)):
        g.w8("wCurPartySpecies", C(sp))
        g.w8("wCurEnemyLevel", lv)
        g.w8("wMonDataLocation", 0x40)
        g.call("AddPartyMon")
        g.w8("wMonDataLocation", 0)
    for k in range(4):
        g.w8("wPartyMon1Moves", [C("TACKLE"), 0, 0, 0][k], 3 * 44 + k)  # (the PIDGEY: one move, the Day Care teaches the rest)
    g.w8("wPartyMon1Moves", C("TACKLE"), 0 * 44 + 0)
    for k in range(1, 4):
        g.w8("wPartyMon1Moves", 0, k)
    snap("party")

    # ---- the PC, through its menus
    def open_pc():
        g.set_event("EVENT_GOT_BOX_LINK", True)
        g.start_menu("PC")
        g.until_called(M, None, max_frames=900)
        g.tick(20)
        g.press("a", after=30)
        g.a_until(lambda: g.on_screen("STOCKER"), 20, gap=40)
        g.tick(20)

    def list_of(entry):
        g.menu_select(entry)
        g.press("a", after=1)
        g.until_called(M, None, max_frames=300)
        g.tick(30)

    def leave():
        for _ in range(6):
            if g.on_screen("RELACHER") and g.on_screen("SALUT") and not g.on_screen("Niveau"):
                return
            g.press("b", after=40)

    def pick(index):
        g.list_select(index)
        g.press("a", after=1)
        g.until_called(M, None, max_frames=300)
        g.tick(20)
        g.press("a", after=1)

    def wait_change(field, n0):
        g.until(lambda: g.r8(field) != n0, button="a", max_frames=1500)
        g.tick(200)
        leave()

    open_pc()
    for index in (2, 0):
        n0 = g.r8("wBoxCount")
        list_of(1)
        pick(index)
        wait_change("wBoxCount", n0)
        snap(f"deposit {index}")
    n0 = g.r8("wBoxCount")
    list_of(0)
    pick(0)
    wait_change("wBoxCount", n0)
    snap("withdraw")
    n0 = g.r8("wBoxCount")
    list_of(2)
    g.list_select(0)
    g.press("a", after=1)
    g.until_called("DisplayTwoOptionMenu", "a", max_frames=900)
    g.press("a", after=1)
    g.until(lambda: g.r8("wBoxCount") != n0, button="a", max_frames=1500)
    g.tick(200)
    leave()
    snap("release")
    g.press("b", after=40)
    g.settle(stable=30, button="b")

    # ---- breeding: both slots, the compatibility, the egg, the hatch
    B.clear_slots(g)
    g.w8("wPartyCount", 5)
    g.w8("wPartySpecies", 0xFF, 5)
    B.put_slot(g, 1, "PIKACHU", dvs=(0x00, 0x00), otid=0x1111)
    B.put_slot(g, 2, "DITTO", dvs=(0x23, 0x45), otid=0x2222)
    g.w8("wDayCareInUse", 1)
    g.set_sram(1, g.addr("sGXDayCare2InUse"), bytes([1]))
    g.call("BreedingUpdate")
    snap("breeding update")
    g.call("CreateEgg")
    snap("egg")
    slot = g.r8("wPartyCount") - 1
    g.w8("wPartyMon1", 1, slot * 44 + C("MON_HAPPINESS"))
    hatch = H.Hatch(g)
    g.w8("wHappinessStepCount", 0x7F)
    way = next(d for d in ("down", "right", "left", "up") if g.step(d))
    assert hatch.run(("no",)), "the hatch scene did not end"
    g.settle(stable=30, button="b")
    snap("hatched")
    B.clear_slots(g)
    g.w8("wPartyCount", 5)
    g.w8("wPartySpecies", 0xFF, 5)
    g.w8("wDayCareInUse", 0)

    # ---- the Day Care: a KADABRA with the gentleman, a PIDGEY with the old woman (the PC session moved some of the party)
    g.w8("wPartyCount", 1)
    g.w8("wPartySpecies", 0xFF, 1)
    for sp, lv in (("KADABRA", 40), ("PIDGEY", 5), ("RATTATA", 7)):
        g.w8("wCurPartySpecies", C(sp))
        g.w8("wCurEnemyLevel", lv)
        g.w8("wMonDataLocation", 0x40)
        g.call("AddPartyMon")
        g.w8("wMonDataLocation", 0)
    g.w8("wPartyMon1Moves", C("TACKLE"), 2 * 44)
    for k in range(1, 4):
        g.w8("wPartyMon1Moves", 0, 2 * 44 + k)
    snap("party for the Day Care")
    D.enter(g)
    D.set_money(g, 99999)
    names = D.party_names(g)
    texts = []
    texts += D.converse(g, "gentleman", ["yes", names.index("KADABRA")])
    snap("gentleman deposit")
    names = D.party_names(g)
    texts += D.converse(g, "granny", ["yes", names.index("PIDGEY")])
    snap("granny deposit")
    g.walk_to(3, 2)
    g.walk_to(4, 2)
    snap("steps")
    D.set_slot_exp(g, "gentleman", medium_slow(45))
    D.set_slot_exp(g, "granny", medium_slow(20))
    texts += D.converse(g, "gentleman", ["yes"], forget=2)
    snap("gentleman withdraw")
    texts += D.converse(g, "granny", ["yes"], forget=2)
    snap("granny withdraw")
    log.append(["texts", texts])

    g.close()
    return log


a = run(BASE, "base")
b = run(pathlib.Path(__file__).resolve().parents[4], "branch")
ok = True
print(f"{len(a)} log entries on the base build, {len(b)} on this one")
for x, y in zip(a, b):
    same = x == y
    ok &= same
    print(f"{'OK  ' if same else 'FAIL'} {x[0]}")
    if not same and isinstance(x[0], str) and x[0] != "texts":
        for i, (p, q) in enumerate(zip(x, y)):
            if p != q:
                print(f"     field {i} differs: {str(p)[:160]} / {str(q)[:160]}")
ok &= len(a) == len(b)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
