"""G3: trainer AI move choice (unit tests of AIEnemyTrainerChooseMoves): the moves
the AI may pick (the lowest scores) in constructed situations."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from harness import GX

gx = GX("g3_trainer_ai")
gx.boot_debug()
ok = True
C = gx.const


def setup(trainer, moves, types, status=0, enemy_status3=0, player_status2=0,
          enemy_mods=None, modern=True):
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not modern)
    gx.w8("wTrainerClass", C(trainer))
    for i in range(4):
        gx.w8("wEnemyMonMoves", C(moves[i]) if i < len(moves) else 0, i)
    gx.w8("wBattleMonType1", C(types[0]))
    gx.w8("wBattleMonType2", C(types[-1]))
    gx.w8("wBattleMonStatus", status)
    for name in ("wPlayerBattleStatus1", "wPlayerBattleStatus3", "wEnemyBattleStatus1",
                 "wEnemyBattleStatus2"):
        gx.w8(name, 0)
    gx.w8("wPlayerBattleStatus2", player_status2)
    gx.w8("wEnemyBattleStatus3", enemy_status3)
    gx.w8("wEnemyDisabledMove", 0)
    gx.w8("wAILayer2Encouragement", 0)
    for i in range(7):
        gx.w8("wEnemyMonStatMods", (enemy_mods or {}).get(i, 7), i)
        gx.w8("wPlayerMonStatMods", 7, i)
    gx.w16("wEnemyMonHP", 100)
    gx.w16("wEnemyMonMaxHP", 200)
    gx.w16("wEnemyMonSpeed", 100)
    gx.w16("wBattleMonSpeed", 50)


def choice():
    r = gx.call("AIEnemyTrainerChooseMoves")
    hl = r["HL"]
    names = {C(m): m for m in ALL}
    return sorted(names.get(gx.r8(hl, i), hex(gx.r8(hl, i))) for i in range(4) if gx.r8(hl, i))


ALL = ["EARTHQUAKE", "THUNDERBOLT", "ICE_BEAM", "SLAM", "DREAM_EATER", "PSYCHIC_M",
       "HYPNOSIS", "REFLECT", "TACKLE", "LEECH_SEED", "AMNESIA", "THUNDER_WAVE",
       "FISSURE", "RECOVER", "BODY_SLAM"]
CASES = [
    ("immune move avoided, 2x chosen", dict(trainer="LANCE",
        moves=["EARTHQUAKE", "THUNDERBOLT", "ICE_BEAM", "SLAM"], types=["FIRE", "FLYING"]),
        ["THUNDERBOLT"]),
    ("4x move chosen", dict(trainer="LANCE",
        moves=["EARTHQUAKE", "THUNDERBOLT", "ICE_BEAM", "SLAM"], types=["DRAGON", "FLYING"]),
        ["ICE_BEAM"]),
    ("no Dream Eater on an awake target", dict(trainer="SABRINA",
        moves=["DREAM_EATER", "PSYCHIC_M", "HYPNOSIS"], types=["NORMAL"]),
        ["HYPNOSIS", "PSYCHIC_M"]),
    ("Dream Eater on a sleeping target", dict(trainer="SABRINA",
        moves=["DREAM_EATER", "PSYCHIC_M", "HYPNOSIS"], types=["NORMAL"], status=3),
        ["DREAM_EATER", "PSYCHIC_M"]),
    ("no Reflect when it is up", dict(trainer="LORELEI", moves=["REFLECT", "BODY_SLAM"],
        types=["NORMAL"], enemy_status3=1 << C("HAS_REFLECT_UP")), ["BODY_SLAM"]),
    ("Reflect when it is down", dict(trainer="LORELEI", moves=["REFLECT", "BODY_SLAM"],
        types=["NORMAL"]), ["BODY_SLAM", "REFLECT"]),
    ("no Leech Seed on a Grass type", dict(trainer="ERIKA", moves=["LEECH_SEED", "TACKLE"],
        types=["GRASS", "POISON"]), ["TACKLE"]),
    ("no Amnesia at +6 Sp. Def (modern)", dict(trainer="LORELEI", moves=["AMNESIA", "BODY_SLAM"],
        types=["NORMAL"], enemy_mods={6: 13}), ["BODY_SLAM"]),
    ("Amnesia at +6 Sp. Def is fine with Gen 1 rules (raises Special)", dict(trainer="LORELEI",
        moves=["AMNESIA", "BODY_SLAM"], types=["NORMAL"], enemy_mods={6: 13}, modern=False),
        ["AMNESIA", "BODY_SLAM"]),
    ("no Thunder Wave on a Ground type", dict(trainer="LT_SURGE",
        moves=["THUNDER_WAVE", "BODY_SLAM"], types=["ROCK", "GROUND"]), ["BODY_SLAM"]),
    ("no Fissure against a faster target", dict(trainer="GIOVANNI",
        moves=["FISSURE", "BODY_SLAM"], types=["NORMAL"]), ["BODY_SLAM"]),
    ("no Recover at full HP", dict(trainer="SABRINA", moves=["RECOVER", "PSYCHIC_M"],
        types=["NORMAL"]), None),  # filled below
]
for name, kw, expect in CASES:
    setup(**kw)
    if name.startswith("no Fissure"):
        gx.w16("wBattleMonSpeed", 150)
    if name.startswith("no Recover"):
        gx.w16("wEnemyMonHP", 200)
        expect = ["PSYCHIC_M"]
    got = choice()
    ok &= got == expect
    print(f"{'OK  ' if got == expect else 'FAIL'} {name}: {got}" + ("" if got == expect else f" (expected {expect})"))

# ---------------------------------------------------------------- party ratings
def mon(slot, species, types, moves, hp=100):
    base = slot * 44
    gx.w8("wEnemyMon1", C(species), base)
    gx.w16("wEnemyMon1HP", hp, base)
    gx.w8("wEnemyMon1Type1", C(types[0]), base)
    gx.w8("wEnemyMon1Type2", C(types[-1]), base)
    for i in range(4):
        gx.w8("wEnemyMon1Moves", C(moves[i]) if i < len(moves) else 0, base + i)


def party(trainer, active):
    gx.w8("wTrainerClass", C(trainer))
    gx.w8("wEnemyPartyCount", 3)
    mon(0, "DRAGONITE", ["DRAGON", "FLYING"], ["SLAM", "DRAGON_RAGE"])
    mon(1, "VENUSAUR", ["GRASS", "POISON"], ["RAZOR_LEAF", "GROWTH"])
    mon(2, "GYARADOS", ["WATER", "FLYING"], ["HYDRO_PUMP", "BITE"])
    gx.w8("wEnemyMonPartyPos", active)
    gx.w8("wBattleMonType1", C("FIRE"))
    gx.w8("wBattleMonType2", C("FLYING"))   # a Charizard
    gx.w16("wEnemyMonHP", 100)
    gx.w16("wEnemyMonMaxHP", 100)


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


party("LANCE", 0)                           # Dragonite fainted
gx.w16("wEnemyMon1HP", 0)
r = gx.call("SmartAIChooseSendOut")
check("replacement after a faint", r["D"] == 1,
      f"starts after index {r['D']:#x} -> Gyarados (index 2); Gen 1 would send Venusaur")
check("ratings", (gx.r8("wBuffer", 5), gx.r8("wBuffer", 6), gx.r8("wBuffer", 7)) == (2, 74, 64),
      f"best {gx.r8('wBuffer', 5)}, best score {gx.r8('wBuffer', 6)}, active {gx.r8('wBuffer', 7)}")
party("BUG_CATCHER", 0)
gx.w16("wEnemyMon1HP", 0)
r = gx.call("SmartAIChooseSendOut")
check("normal trainers keep the Gen 1 order", r["D"] == 0xFF, f"d = {r['D']:#x}")
party("LANCE", 0xFF)
r = gx.call("SmartAIChooseSendOut")
check("the lead is always the first mon", r["D"] == 0xFF, f"d = {r['D']:#x}")

switches = 0
with gx.stub("SwitchEnemyMon"):
    for _ in range(200):
        party("LANCE", 1)                   # Venusaur out against a Charizard
        r = gx.call("SmartAIConsiderSwitch")
        switches += bool(r["F"] & 0x10)
check("Lance switches Venusaur out about half the time", 70 <= switches <= 130, f"{switches}/200")
switches = 0
with gx.stub("SwitchEnemyMon"):
    for _ in range(50):
        party("LANCE", 2)                   # Gyarados out: good matchup
        r = gx.call("SmartAIConsiderSwitch")
        switches += bool(r["F"] & 0x10)
check("no switch out of a good matchup", switches == 0, f"{switches}/50")
switches = 0
with gx.stub("SwitchEnemyMon"):
    for _ in range(50):
        party("LANCE", 1)
        gx.w16("wEnemyMonHP", 40)           # below half HP: stays in
        r = gx.call("SmartAIConsiderSwitch")
        switches += bool(r["F"] & 0x10)
check("no switch below half HP", switches == 0, f"{switches}/50")
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
switches = 0
with gx.stub("SwitchEnemyMon"):
    for _ in range(50):
        party("ERIKA", 1)
        r = gx.call("SmartAIConsiderSwitch")
        switches += bool(r["F"] & 0x10)
check("gym leaders don't switch before the Hall of Fame", switches == 0, f"{switches}/50")

gx.close()
print("ALL OK" if ok else "FAILURES")
