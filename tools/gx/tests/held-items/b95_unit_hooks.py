"""B9.5: the held-item routines that need no whole battle turn, called one by one (gx.call) on a live battle:
accuracy (POUDRE CLAIRE), critical stages (LENTILSCOPE, POING CHANCE, BATON; GEN 1 threshold doubling), VIVE GRIFFE
(forced draws), BOULE FUMEE, OEUF CHANCE, PIECE RUNE (the flag at send-out, the doubled prize), and the link battle:
with wLinkState = LINK_STATE_BATTLING every hook does nothing, whatever the items (both sides)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from held_battle import BattleRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = BattleRun("b95_unit_hooks")
gx = r.gx
C = r.C
CARRY = 0x10


def arm(kind="trainer", modern=True, **kw):
    r.setup(kind, modern, **kw)
    gx.w8("wLinkState", 0)


def call(label, held_rnd=(), **regs):
    r.held_rnd = list(held_rnd)
    r.held_draws = []
    return gx.call(label, regs=regs or None)


# ---------------------------------------------------------------- POUDRE CLAIRE: the defender's item lowers the accuracy
for turn in (0, 1):
    foe_item = "e_item" if turn == 0 else "p_item"
    for acc, want in ((255, 233), (100, 91), (16, 15), (0, 0)):
        arm(**{foe_item: "BRIGHTPOWDER"})
        gx.w8("hWhoseTurn", turn)
        got = call("HeldAccuracy", B=acc, C=0x12, D=0x34, E=0x56, HL=0xC123)
        report(got["B"] == want and (got["C"], got["D"], got["E"], got["HL"]) == (0x12, 0x34, 0x56, 0xC123),
               f"POUDRE CLAIRE, hWhoseTurn {turn}: accuracy {acc} -> {got['B']} (want {want}), other registers kept")
    arm(**{("p_item" if turn == 0 else "e_item"): "BRIGHTPOWDER"})   # the attacker holds it: no effect
    gx.w8("hWhoseTurn", turn)
    report(call("HeldAccuracy", B=255)["B"] == 255, f"POUDRE CLAIRE held by the attacker, hWhoseTurn {turn}: 255")

# ---------------------------------------------------------------- critical stages
CASES = (("SCOPE_LENS", "RATTATA", 1), ("LUCKY_PUNCH", "CHANSEY", 2), ("LUCKY_PUNCH", "RATTATA", 0),
         ("STICK", "FARFETCHD", 2), ("STICK", "CHANSEY", 0), ("THICK_CLUB", "CHANSEY", 0), (0, "CHANSEY", 0))
for turn in (0, 1):
    for item, species, stage in CASES:
        mine = "p_" if turn == 0 else "e_"
        arm(**{mine + "item": item, mine + "species": species})
        gx.w8("hWhoseTurn", turn)
        got = call("HeldCritBonus", B=0x77, C=0x66, HL=0xC456)
        report(got["A"] == stage and (got["B"], got["C"], got["HL"]) == (0x77, 0x66, 0xC456),
               f"critical bonus, hWhoseTurn {turn}: {item} on {species} = {got['A']} (want {stage}), bc and hl kept")
        gx.w8("hWhoseTurn", turn)
        got = call("HeldCritGen1", B=20, C=0x66, HL=0xC456)
        report(got["B"] == min(255, 20 << stage) and got["C"] == 0x66 and got["HL"] == 0xC456,
               f"GEN 1 threshold, hWhoseTurn {turn}: {item} on {species}: 20 -> {got['B']} (stage {stage})")
        gx.w8("hWhoseTurn", turn)
        got = call("HeldCritGen1", B=200)
        report(got["B"] == (255 if stage else 200), f"GEN 1 threshold capped, {item} on {species}: 200 -> {got['B']}")

# ---------------------------------------------------------------- VIVE GRIFFE: 20 % (51/256), cancels out when both roll it
for p_item, e_item, rnd, want in (
        ("QUICK_CLAW", 0, (50,), 1), ("QUICK_CLAW", 0, (51,), 0), (0, "QUICK_CLAW", (50,), 2),
        (0, "QUICK_CLAW", (51,), 0), ("QUICK_CLAW", "QUICK_CLAW", (50, 50), 0),
        ("QUICK_CLAW", "QUICK_CLAW", (50, 51), 1), ("QUICK_CLAW", "QUICK_CLAW", (51, 50), 2),
        ("QUICK_CLAW", "QUICK_CLAW", (51, 51), 0), (0, 0, (), 0), ("KINGS_ROCK", "FOCUS_BAND", (), 0)):
    arm(p_item=p_item, e_item=e_item)
    got = call("HeldQuickClaw", held_rnd=rnd, B=0x11, D=0x22, HL=0xC789)
    report(got["A"] == want and (got["B"], got["D"], got["HL"]) == (0x11, 0x22, 0xC789),
           f"VIVE GRIFFE player {p_item}, enemy {e_item}, draws {rnd}: {got['A']} (want {want}), draws used {r.held_draws}")
# ---------------------------------------------------------------- BOULE FUMEE, OEUF CHANCE
for item, want in (("SMOKE_BALL", True), (0, False), ("QUICK_CLAW", False)):
    arm(p_item=item)
    report(bool(call("HeldEscape")["F"] & CARRY) == want, f"BOULE FUMEE: player holds {item}: escape {want}")
arm(e_item="SMOKE_BALL")
report(not call("HeldEscape")["F"] & CARRY, "BOULE FUMEE held by the foe: no escape")
for slot in (0, 1, 2):
    for item, want in (("LUCKY_EGG", True), (0, False), ("AMULET_COIN", False), (0xFF, False)):
        arm()
        for i in range(3):
            gx.w8("wPartyMon1Item", C("LUCKY_EGG") if i != slot else (C(item) if isinstance(item, str) else item),
                  i * gx.const("PARTYMON_STRUCT_LENGTH"))
        gx.w8("wWhichPokemon", slot)
        got = call("HeldLuckyEgg", B=0x31, C=0x32, HL=0xC321)
        report(bool(got["F"] & CARRY) == want and (got["B"], got["C"], got["HL"]) == (0x31, 0x32, 0xC321),
               f"OEUF CHANCE: slot {slot} holds {item} (the others the egg): carry {want}")

# ---------------------------------------------------------------- PIECE RUNE
PLEN = gx.const("PARTYMON_STRUCT_LENGTH")
for slot in (0, 1):
    for item, want in (("AMULET_COIN", 1), (0, 0), ("LEFTOVERS", 0)):
        arm()
        gx.w8("wBattleGXFlags", 0)
        for i in range(2):
            gx.w8("wPartyMon1Item", C(item) if i == slot and isinstance(item, str) else 0, i * PLEN)
        gx.w8("wPlayerMonNumber", slot)
        call("HeldLoadPlayer")
        flag = (gx.r8("wBattleGXFlags") >> C("BIT_BATTLE_AMULET_COIN")) & 1
        report(flag == want and r.item(0) == (C(item) if isinstance(item, str) else item),
               f"PIECE RUNE: slot {slot} holds {item}: flag {flag} (want {want}), wBattleMonItem ${r.item(0):02X}")
for flag, want in ((1, 0x000200), (0, 0x000100)):
    arm()
    gx.w8("wBattleGXFlags", flag << C("BIT_BATTLE_AMULET_COIN"))
    for i, b in enumerate((0x00, 0x01, 0x00)):
        gx.w8("wAmountMoneyWon", b, i)
    call("HeldPrize")
    got = gx.r8("wAmountMoneyWon") << 16 | gx.r8("wAmountMoneyWon", 1) << 8 | gx.r8("wAmountMoneyWon", 2)
    report(got == want, f"PIECE RUNE prize money, flag {flag}: ${got:06X} (want ${want:06X})")

# ---------------------------------------------------------------- the link battle: nothing
arm(p_item="LEFTOVERS", e_item="LEFTOVERS", p_hp=100, e_hp=100)
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
call("HeldEndTurn")
report(r.hp(0) == 100 and r.hp(1) == 100, "link: RESTES does nothing")
for item, label_, regs in (("LIFE_ORB", "HeldDamage", {}), ("SHELL_BELL", "HeldAfterDamage", {}),
                           ("KINGS_ROCK", "HeldAfterDamage", {})):
    for turn in (0, 1):
        arm(p_item=item, e_item=item, p_hp=100, e_hp=100, p_species="PIKACHU", e_species="PIKACHU")
        gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
        gx.w8("hWhoseTurn", turn)
        gx.w16("wDamage", 50)
        call(label_)
        report(gx.r16("wDamage") == 50 and r.hp(0) == 100 and r.hp(1) == 100 and gx.r8("wPlayerBattleStatus1") == 0
               and gx.r8("wEnemyBattleStatus1") == 0, f"link: {item} {label_}, hWhoseTurn {turn}: nothing")
for turn in (0, 1):
    arm(p_item="FOCUS_BAND", e_item="FOCUS_BAND", p_hp=5, e_hp=5)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    gx.w16("wDamage", 50)
    call("HeldSurvivePlayer" if turn == 0 else "HeldSurviveEnemy", held_rnd=(0,))
    report(gx.r16("wDamage") == 50 and not r.held_draws, f"link: BANDEAU side {turn}: the hit stays {gx.r16('wDamage')}, no draw")
arm(p_item="QUICK_CLAW", e_item="QUICK_CLAW")
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
report(call("HeldQuickClaw", held_rnd=(0, 0))["A"] == 0 and not r.held_draws, "link: VIVE GRIFFE: 0, no draw")
arm(p_item="SMOKE_BALL")
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
report(not call("HeldEscape")["F"] & CARRY, "link: BOULE FUMEE: no escape")
arm(p_item="BRIGHTPOWDER", e_item="BRIGHTPOWDER")
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
report(call("HeldAccuracy", B=255)["B"] == 255, "link: POUDRE CLAIRE: 255")
arm(p_item="SCOPE_LENS", e_item="SCOPE_LENS")
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
report(call("HeldCritBonus")["A"] == 0 and call("HeldCritGen1", B=20)["B"] == 20, "link: LENTILSCOPE: no stage")
arm()
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wPartyMon1Item", C("LUCKY_EGG"))
gx.w8("wWhichPokemon", 0)
report(not call("HeldLuckyEgg")["F"] & CARRY, "link: OEUF CHANCE: no bonus")
arm()
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_AMULET_COIN"))
for i, b in enumerate((0x00, 0x01, 0x00)):
    gx.w8("wAmountMoneyWon", b, i)
call("HeldPrize")
report(gx.r8("wAmountMoneyWon", 1) == 1, "link: PIECE RUNE: prize unchanged")

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
