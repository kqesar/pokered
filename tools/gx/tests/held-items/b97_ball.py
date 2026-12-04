"""B9.7: the ball recorded at capture (docs/status-page3.md, docs/batch9-plan.md "Capture ball", D14).

  capture    ItemUseBall in a real wild battle with each of the 5 balls: the caught Pokemon is in the party with
             MON_BALL = its code (POKE 0, SUPER 1, HYPER 2, MASTER 3, SAFARI 4), bits 4-7 of the byte and byte 26 zero,
             the nature byte, the item and the ability slot untouched by it; both rule sets
  box        the party full: the Pokemon goes to the current box and keeps the ball, for every ball
  safari     a Safari battle (wBattleType, a Safari ball thrown): the code 4
  leftover   wCaptureBall is used up by the new Pokemon (a later gift does not take the ball of the last capture).
             A failed throw (HYPER BALL breaks free), the player runs away, then a gift with the party full goes to the box
             through SendNewMonToBox (the CAUGHT origin, outside a wild battle): byte 25 = 0 (POKE BALL), wCaptureBall cleared
  origins    GetNewMonBall: 0 for a gift, an egg, a trade, a trainer's, a boss's, a cable one; CAUGHT outside a wild battle
             (wIsInBattle != 1: a gift sent to a box) is 0 and uses wCaptureBall up; a CAUGHT origin in a wild battle with an
             item that is no ball is a POKE BALL too; bc and de kept; every other new-Pokemon writer still writes byte 25 as 0
  egg        GetEggBall (the routine B9.6 / B9.10 call by HOOK_EGG_BALL): the parent's code, MASTER -> POKE, a code past
             the table -> POKE, the reserved nibble ignored; every register but a kept
  old        a Pokemon of save v4 (ball byte 0) and any gift or in-game trade is a POKE BALL"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b97_ball", video=False, feature="b97")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


MON_BALL, MON_ITEM, MON_NATURE, MON_RESERVED = C("MON_BALL", "MON_ITEM", "MON_NATURE", "MON_SPECIES_HI")
BIT_GEN1 = C("BIT_GEN1_BATTLE_RULES")
BALLS = [("POKE_BALL", 0), ("GREAT_BALL", 1), ("ULTRA_BALL", 2), ("MASTER_BALL", 3), ("SAFARI_BALL", 4)]
RATTATA = C("RATTATA")


def byte(addr_off):
    return gx.mem(addr_off)


def new_battle():
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 5)
    gx.w8("wCurOpponent", RATTATA)
    gx.encounters = True
    assert gx.battle_menu(), "no battle"
    # RATTATA already in the Pokedex: no entry page to wait for
    dex = gx.addr("wPokedexOwned") + (C("RATTATA") - 1) // 8
    gx.set_mem(dex, gx.mem(dex) | 1 << ((C("RATTATA") - 1) % 8))


def end_battle():
    gx.run_away()
    gx.settle()
    gx.encounters = False


def run_item_use_ball(max_frames=3000):
    """ItemUseBall as a unit: texts get A, the nickname question gets B (NON)."""
    done = gx.call_async("ItemUseBall")
    prompts = gx.hits["WaitForTextScrollButtonPress"]
    for _ in range(max_frames):
        if done():
            return
        if gx.hits["WaitForTextScrollButtonPress"] > prompts:
            prompts = gx.hits["WaitForTextScrollButtonPress"]
            gx.press("a", after=0)
        elif gx.screen_text(14, 8, 4) == "│▶OUI" or "surnom" in gx.screen_text(1, 14, 18):
            if gx.screen_text(11, 10, 8).strip("│ ") == "NON" or "NON" in gx.screen_text(10, 10, 9):
                gx.press("b", after=0)
        gx.tick()
    raise TimeoutError("ItemUseBall: no return")


def throw(ball, tries=40):
    """ItemUseBall with `ball` until the Pokemon is caught (HP 1, asleep, the highest catch rate)."""
    gx.give_item(ball, 99)
    for k in range(tries):
        gx.w16("wEnemyMonHP", 1)
        gx.w8("wEnemyMonStatus", 0x02)             # asleep
        gx.w8("wEnemyMonActualCatchRate", 255)
        gx.w8("wCurItem", C(ball))
        gx.w8("wEnemyBattleStatus3", 0)              # a capture sets TRANSFORMED (the game's Ditto quirk): a fresh RATTATA
        gx.w8("wEnemyMonSpecies2", RATTATA)
        gx.w8("wEnemyMonSpecies", RATTATA)
        run_item_use_ball()
        if gx.r8("wCapturedMonSpecies") == RATTATA:
            gx.w8("wCapturedMonSpecies", 0)
            return k + 1
        gx.tick(30)
    raise AssertionError(f"{ball}: never caught")


def caught_checks(label, where, index, code, count_attr, count_before):
    base = gx.mon_addr(index, where)
    ball, item, res, nat = byte(base + MON_BALL), byte(base + MON_ITEM), byte(base + MON_RESERVED), byte(base + MON_NATURE)
    check(f"{label}: byte 25 = {code}, bits 4-7 and byte 26 zero", ball == code and res == 0, (ball, res))
    check(f"{label}: in the {where}, count {count_before} -> {gx.r8(count_attr)}", gx.r8(count_attr) == count_before + 1)
    check(f"{label}: the nature byte keeps its marker and a slot", nat & 0x80 and 1 <= nat >> 5 & 3 <= 3 and nat & 0x1F < 25, hex(nat))


new_battle()                                           # one wild battle: the rule set is read at each throw
for gen1 in (False, True):
    gx.set_bit("wOptions2", BIT_GEN1, gen1)
    rules = "GEN 1" if gen1 else "MODERN"
    # ------------------------------------------------------------ the party
    for ball, code in BALLS:
        # a safari ball in a normal battle is a ball like another: the code comes from the item
        gx.w8("wPartyCount", 1)
        tries = throw(ball)
        caught_checks(f"{rules} party, {ball} ({tries} throws)", "party", 1, code, "wPartyCount", 1)
        check(f"{rules} {ball}: wCaptureBall used up", gx.r8("wCaptureBall") == 0, gx.r8("wCaptureBall"))
    # ------------------------------------------------------------ the party full: the box keeps the ball
    for ball, code in BALLS:
        gx.w8("wPartyCount", 6)
        gx.w8("wBoxCount", 3)
        throw(ball)
        caught_checks(f"{rules} party full, {ball}", "box", 0, code, "wBoxCount", 3)
        check(f"{rules} party full, {ball}: the party untouched", gx.r8("wPartyCount") == 6)
    gx.w8("wPartyCount", 1)
    gx.w8("wBoxCount", 0)

# ---------------------------------------------------------------- the Safari
gx.set_bit("wOptions2", BIT_GEN1, False)
gx.w8("wBattleType", C("BATTLE_TYPE_SAFARI"))
gx.w8("wNumSafariBalls", 30)
gx.w8("wPartyCount", 1)
throw("SAFARI_BALL")
caught_checks("Safari battle", "party", 1, 4, "wPartyCount", 1)
check("Safari: a Safari ball less", gx.r8("wNumSafariBalls") < 30, gx.r8("wNumSafariBalls"))
gx.w8("wBattleType", 0)

# ---------------------------------------------------------------- a failed throw, a flight, then a gift for a full party
gx.set_bit("wOptions2", BIT_GEN1, False)
gx.give_item("ULTRA_BALL", 99)
gx.w8("wPartyCount", 1)
gx.w16("wEnemyMonHP", 100)
gx.w16("wEnemyMonMaxHP", 100)
gx.w8("wEnemyMonStatus", 0)
gx.w8("wEnemyMonActualCatchRate", 0)                   # the ball always breaks free
gx.w8("wCurItem", C("ULTRA_BALL"))
gx.w8("wCapturedMonSpecies", 0)
# catch rate 0 only fails a throw when the draw is not 0 (the ball succeeds if rate >= draw): Random is frame-timed, and a build
# whose boot is a frame away rolled that 1 in 256. Pinned to $FF for the throw.
rf, mem = gx.pb.register_file, gx.pb.memory
rnd_bank, rnd_addr = gx.sym["Random"]


def draw_ff(_):
    sp = rf.SP
    rf.PC = mem[sp] | mem[sp + 1] << 8
    rf.SP = sp + 2
    rf.A = 0xFF


gx.pb.hook_register(rnd_bank, rnd_addr, draw_ff, None)
run_item_use_ball()
gx.pb.hook_deregister(rnd_bank, rnd_addr)
check("failed throw: no capture, the ball stays in wCaptureBall (until a new Pokemon uses it)",
      gx.r8("wCapturedMonSpecies") != RATTATA and gx.r8("wCaptureBall") == C("ULTRA_BALL") and gx.r8("wPartyCount") == 1,
      (gx.r8("wCapturedMonSpecies"), gx.r8("wCaptureBall"), gx.r8("wPartyCount")))
gx.w8("wIsInBattle", 0)                                # the flight (ItemUseBall ran as a unit: the menu is not there to RUN)
check("after the flight: not in a battle, wCaptureBall still set", gx.r8("wIsInBattle") == 0 and gx.r8("wCaptureBall") == C("ULTRA_BALL"),
      (gx.r8("wIsInBattle"), gx.r8("wCaptureBall")))
for sp, lvl in (("LAPRAS", 15), ("EEVEE", 25)):
    gx.w8("wCaptureBall", C("ULTRA_BALL"))
    gx.w8("wPartyCount", 6)
    gx.w8("wBoxCount", 3)
    gx.w8("wCurPartySpecies", C(sp))
    gx.w8("wCurEnemyLevel", lvl)
    with gx.stub("AskName"):
        gx.call("_GivePokemon", max_frames=3000)
    base = gx.mon_addr(0, "box")
    check(f"gift {sp} for a full party after a failed throw: in the box, byte 25 = 0 (POKE BALL), byte 26 = 0",
          gx.r8("wBoxCount") == 4 and byte(base) == C(sp) and byte(base + MON_BALL) == 0 and byte(base + MON_RESERVED) == 0,
          (gx.r8("wBoxCount"), byte(base), byte(base + MON_BALL)))
    check(f"gift {sp} for a full party: wCaptureBall used up", gx.r8("wCaptureBall") == 0, gx.r8("wCaptureBall"))
gx.w8("wPartyCount", 1)
gx.w8("wBoxCount", 0)

# ---------------------------------------------------------------- GetNewMonBall by origin
gx.w8("wIsInBattle", 1)                                 # a capture is a wild battle's
ORIGINS = {n: C(n) for n in ("NEW_MON_GIFT", "NEW_MON_EGG", "NEW_MON_TRAINER", "NEW_MON_BOSS", "NEW_MON_TRADE",
                             "NEW_MON_CAUGHT", "NEW_MON_LINK")}
for origin, c in ORIGINS.items():
    for ball, code in BALLS:
        gx.w8("wCaptureBall", C(ball))
        regs = gx.call("GetNewMonBall", regs={"A": 0x55, "B": RATTATA, "C": c, "D": 0x12, "E": 0x34, "HL": 0xC0DE})
        want = code if origin == "NEW_MON_CAUGHT" else 0
        if regs["A"] != want or (regs["B"], regs["C"], regs["D"], regs["E"]) != (RATTATA, c, 0x12, 0x34):
            check(f"GetNewMonBall {origin}, wCaptureBall {ball}", False, regs)
            break
    else:
        check(f"GetNewMonBall {origin}: {'the ball thrown' if origin == 'NEW_MON_CAUGHT' else 'POKE BALL'} "
              f"for each of the 5 balls, bc and de kept", True)
    gx.w8("wCaptureBall", C("SAFARI_BALL"))
    gx.call("GetNewMonBall", regs={"B": RATTATA, "C": c})
    check(f"GetNewMonBall {origin}: wCaptureBall {'used up' if origin == 'NEW_MON_CAUGHT' else 'left alone'}",
          gx.r8("wCaptureBall") == (0 if origin == "NEW_MON_CAUGHT" else C("SAFARI_BALL")), gx.r8("wCaptureBall"))
for ball, code in BALLS:                                   # CAUGHT outside a wild battle (a gift sent to a box, a trainer battle, none)
    for in_battle in (0, 2, 0xFF):
        gx.w8("wIsInBattle", in_battle)
        gx.w8("wCaptureBall", C(ball))
        regs = gx.call("GetNewMonBall", regs={"B": RATTATA, "C": ORIGINS["NEW_MON_CAUGHT"], "D": 0x12, "E": 0x34})
        if regs["A"] != 0 or gx.r8("wCaptureBall") != 0 or (regs["B"], regs["C"], regs["D"], regs["E"]) != (RATTATA, ORIGINS["NEW_MON_CAUGHT"], 0x12, 0x34):
            check(f"GetNewMonBall CAUGHT, wIsInBattle {in_battle}, wCaptureBall {ball}", False, (regs, gx.r8("wCaptureBall")))
            break
    else:
        continue
    break
else:
    check("GetNewMonBall CAUGHT outside a wild battle (wIsInBattle 0, 2, $ff): POKE BALL, wCaptureBall used up, bc and de kept", True)
gx.w8("wIsInBattle", 1)
for junk in (0, C("POTION"), C("SOOTHE_BELL"), 0xFF, C("MASTER_BALL") + 5):
    gx.w8("wCaptureBall", junk)
    regs = gx.call("GetNewMonBall", regs={"B": RATTATA, "C": ORIGINS["NEW_MON_CAUGHT"]})
    check(f"GetNewMonBall CAUGHT, wCaptureBall ${junk:02x} (no ball): POKE BALL", regs["A"] == 0, regs["A"])

gx.w8("wIsInBattle", 0)
gx.w8("wCaptureBall", 0)

# ---------------------------------------------------------------- GetEggBall
all_ok, regs_ok = True, True
for a in range(256):
    regs = gx.call("GetEggBall", regs={"A": a, "B": 0x11, "C": 0x22, "D": 0x33, "E": 0x44, "HL": 0xD123})
    code = a & 0x0F
    want = 0 if code == 3 or code >= 5 else code
    all_ok &= regs["A"] == want
    regs_ok &= (regs["B"], regs["C"], regs["D"], regs["E"], regs["HL"]) == (0x11, 0x22, 0x33, 0x44, 0xD123)
check("GetEggBall: the parent's code (0-2, 4), MASTER BALL and codes 5-15 -> POKE BALL, the reserved nibble ignored "
      "(all 256 bytes)", all_ok)
check("GetEggBall: bc, de and hl kept", regs_ok)

# ---------------------------------------------------------------- InitMonGXBytes: a gift after a capture
scratch = gx.mon_addr(5)                                # a struct nobody uses: the sixth party slot
gx.set_mem(scratch, RATTATA)
for origin in ("NEW_MON_GIFT", "NEW_MON_EGG", "NEW_MON_TRADE", "NEW_MON_TRAINER"):
    gx.w8("wCaptureBall", C("MASTER_BALL"))             # a stale ball
    for off in (MON_ITEM, MON_BALL, MON_RESERVED):
        gx.set_mem(scratch + off, 0x77)
    gx.call("InitMonGXBytes", regs={"A": 5, "C": C(origin), "D": (scratch + MON_NATURE) >> 8, "E": (scratch + MON_NATURE) & 0xFF})
    check(f"InitMonGXBytes {origin} after a stale wCaptureBall: POKE BALL, byte 26 zero, marker in the nature byte",
          byte(scratch + MON_BALL) == 0 and byte(scratch + MON_RESERVED) == 0 and byte(scratch + MON_NATURE) & 0x80
          and byte(scratch + MON_NATURE) & 0x1F == 5, (byte(scratch + MON_BALL), byte(scratch + MON_NATURE)))
gx.w8("wIsInBattle", 1)
gx.w8("wCaptureBall", C("GREAT_BALL"))
gx.call("InitMonGXBytes", regs={"A": 5, "C": C("NEW_MON_CAUGHT"), "D": (scratch + MON_NATURE) >> 8, "E": (scratch + MON_NATURE) & 0xFF})
check("InitMonGXBytes CAUGHT: the ball thrown", byte(scratch + MON_BALL) == 1 and gx.r8("wCaptureBall") == 0, byte(scratch + MON_BALL))

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
