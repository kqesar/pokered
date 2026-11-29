"""B6.5: the two Day Care slots through the real scripts (debug ROM).

The gentleman keeps slot 1 (WRAM), the old woman slot 2 (the SRAM play copy of the extension block);
her script swaps the slots around the gentleman's code, so a mon in slot 2 has everything a mon in
slot 1 has. Run twice with the roles swapped (a KADABRA and a PIDGEY are kept, each by one keeper):
  - deposit: the party loses the mon, only the keeper's slot changes, the other one byte for byte;
  - growth: both slots gain 1 + badges exp per step;
  - withdrawal: level from the exp, "Son niveau a augmente de N", the fee ((N + 1) x 100), HP at max, the
    other slot untouched, the missed moves with the forget choice and the evolution (PIDGEY 5 -> 20);
  - the level cap (HARD + cap option) lowers the level and the exp of a slot 2 mon too."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import daycare_tools as D

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def medium_slow(n):
    return (6 * n ** 3) // 5 - 15 * n * n + 100 * n - 140


def run(kadabra_with, pidgey_with):
    tag = f"{kadabra_with}_{pidgey_with}"
    gx = GX(f"b65_two_slots_{tag}", video=False, feature="breeding")
    gx.boot_debug()
    gx.encounters = False
    D.watch(gx)
    C = gx.const
    P = lambda *a: print(f"[{tag}]", *a)
    D.enter(gx)
    # Pidgey knows SURF in the debug party and the Day Care refuses HM moves: GUST, SAND-ATTACK, TACKLE
    gx.w8("wPartyMon1Moves", C("TACKLE"), 5 * 44 + 2)
    gx.w8("wPartyMon1PP", 35, 5 * 44 + 2)
    D.set_money(gx, 99999)
    badges = bin(gx.r8("wObtainedBadges")).count("1")
    k, p = kadabra_with, pidgey_with
    other = {"gentleman": "granny", "granny": "gentleman"}

    check(f"[{tag}] both slots empty at the start", D.slot1(gx)["in_use"] == 0 and D.slot2(gx)["in_use"] == 0)

    # ---------------------------------------------------------------- deposits
    before = D.party_names(gx)
    kad_row = before.index("KADABRA")
    texts = D.converse(gx, k, ["yes", kad_row])
    s = D.slot(gx, k)
    check(f"[{tag}] KADABRA kept by the {k}: slot in use, species, level 100, name, party {len(before)} -> {len(before) - 1}",
          s["in_use"] == 1 and s["species"] == C("KADABRA") and s["level"] == 100
          and s["name"][:7] == bytes([0x8A, 0x80, 0x83, 0x80, 0x81, 0x91, 0x80])
          and "KADABRA" not in D.party_names(gx) and gx.r8("wPartyCount") == len(before) - 1, D.joined(texts)[-120:])
    check(f"[{tag}] the other slot is still empty", D.slot(gx, other[k])["in_use"] == 0)
    kad_raw = D.slot(gx, k)["raw"]
    check(f"[{tag}] the {k}'s texts", ("Moi aussi" in D.joined(texts)) == (k == "granny")
          and ("veille" in D.joined(texts)) == (k == "granny"), D.joined(texts)[:100])

    before = D.party_names(gx)
    pid_row = before.index("PIDGEY")
    D.converse(gx, p, ["yes", pid_row])
    sp = D.slot(gx, p)
    check(f"[{tag}] PIDGEY kept by the {p}: slot in use, species, level 5",
          sp["in_use"] == 1 and sp["species"] == C("PIDGEY") and sp["level"] == 5, sp["name"].hex())
    check(f"[{tag}] KADABRA's slot untouched byte for byte by the other keeper", D.same_but_exp(gx, D.slot(gx, k)["raw"], kad_raw))
    check(f"[{tag}] both mons are out of the party", "KADABRA" not in D.party_names(gx) and "PIDGEY" not in D.party_names(gx)
          and gx.r8("wPartyCount") == 4, D.party_names(gx))

    # ---------------------------------------------------------------- growth: 1 + badges per step, both slots
    e1, e2 = D.slot1(gx)["exp"], D.slot2(gx)["exp"]
    x0, y0 = gx.pos()
    x1 = 4 if x0 == 2 else 3
    gx.walk_to(x1, y0)
    gx.walk_to(x0, y0)
    steps = 2 * abs(x1 - x0)
    d1, d2 = D.slot1(gx)["exp"] - e1, D.slot2(gx)["exp"] - e2
    check(f"[{tag}] exp per step: both slots +{1 + badges} x {steps} steps", d1 == d2 == steps * (1 + badges), (d1, d2, badges))

    # ---------------------------------------------------------------- withdrawals
    # Kadabra was level 100 in the box: make it level 20 (medium slow, exp 5460) then 30 (21760)
    box_level = gx.const("MON_BOX_LEVEL")
    if k == "gentleman":
        gx.w8("wDayCareMon", 20, box_level)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + box_level, bytes([20]))
    D.set_slot_exp(gx, k, medium_slow(30))
    D.set_slot_exp(gx, p, medium_slow(20))
    kad_raw = D.slot(gx, k)["raw"]
    money0 = D.money(gx)
    n = gx.r8("wPartyCount")
    texts = D.converse(gx, p, ["yes", "yes"], forget=2)
    t = D.joined(texts)
    mon = (gx.r8("wPartyCount") - 1) * 44
    moves = [gx.r8("wPartyMon1Moves", mon + i) for i in range(4)]
    check(f"[{tag}] PIDGEY back from the {p}: level 20, evolved (PIDGEOTTO), party {n} -> {n + 1}",
          gx.r8("wPartyCount") == n + 1 and gx.species.get(gx.r8("wPartySpecies", n)) == "PIDGEOTTO"
          and gx.r8("wPartyMon1Level", mon) == 20, D.party_names(gx))
    check(f"[{tag}] fee ¥1600 for 15 levels (price text and money)",
          "1600¥" in t and money0 - D.money(gx) == 1600, (money0 - D.money(gx), t[:200]))
    check(f"[{tag}] its missed move: WHIRLWIND replaced TACKLE, QUICK ATTACK learned",
          moves == [C("GUST"), C("SAND_ATTACK"), C("WHIRLWIND"), C("QUICK_ATTACK")], moves)
    check(f"[{tag}] growth text for the {p}", "augmenté de 15" in t, t[:200])
    check(f"[{tag}] the {p}'s slot is empty again, KADABRA's untouched", D.slot(gx, p)["in_use"] == 0 and D.same_but_exp(gx, D.slot(gx, k)["raw"], kad_raw))

    money0 = D.money(gx)
    texts = D.converse(gx, k, ["yes"])
    t = D.joined(texts)
    n = gx.r8("wPartyCount")
    mon = (n - 1) * 44
    check(f"[{tag}] KADABRA back from the {k}: level 30, full HP, fee ¥1100",
          gx.species.get(gx.r8("wPartySpecies", n - 1)) == "KADABRA" and gx.r8("wPartyMon1Level", mon) == 30
          and gx.r16("wPartyMon1HP", mon) == gx.r16("wPartyMon1MaxHP", mon) and "1100¥" in t
          and money0 - D.money(gx) == 1100, (D.party_names(gx), money0 - D.money(gx)))
    exp_ = gx.r8("wPartyMon1Exp", mon) << 16 | gx.r8("wPartyMon1Exp", mon + 1) << 8 | gx.r8("wPartyMon1Exp", mon + 2)
    check(f"[{tag}] its exp is the slot's (level 30 and the steps walked since)", medium_slow(30) <= exp_ < medium_slow(31), exp_)
    check(f"[{tag}] both slots empty", D.slot1(gx)["in_use"] == 0 and D.slot2(gx)["in_use"] == 0)
    gx.snap("back")

    # ---------------------------------------------------------------- level cap: the slot 2 mon too
    gx.w8("wGameSettings", 0b11)               # HARD, level cap
    gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
    cap = gx.call("GetLevelCapFar", {"E": 20})["D"]
    n = gx.r8("wPartyCount")
    kad_row = D.party_names(gx).index("KADABRA")
    D.converse(gx, k, ["yes", kad_row])
    D.set_slot_exp(gx, k, medium_slow(60))
    texts = D.converse(gx, k, ["yes"])
    n = gx.r8("wPartyCount")
    mon = (n - 1) * 44
    exp_ = gx.r8("wPartyMon1Exp", mon) << 16 | gx.r8("wPartyMon1Exp", mon + 1) << 8 | gx.r8("wPartyMon1Exp", mon + 2)
    check(f"[{tag}] level cap {cap} (7 badges, HARD) applies to the {k}'s mon: level and exp",
          cap == 55 and gx.r8("wPartyMon1Level", mon) == cap and exp_ == medium_slow(cap), (gx.r8("wPartyMon1Level", mon), exp_))
    gx.close()


run("granny", "gentleman")
run("gentleman", "granny")
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
