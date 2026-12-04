"""11.2: a trainer is a class in wTrainerClass plus wCurOpponent = OPPONENT_TRAINER, no longer a species id >= 200.
The readers of the old encoding, one by one:
  constants   OPP_ID_OFFSET and the OPP_* aliases are gone, OPPONENT_TRAINER is $FF and above every species id; a species
              id of 200 and above is a species (the wild / static path takes it)
  engage      EngageMapTrainer + InitBattleEnemyParameters: a trainer object gives the marker, its class and number;
              a Pokémon object (object_event_mon: OBJECT_MON_FLAG on the level) gives its species and level and no class,
              even when the species number equals a class id; the Elite Four's rematch party after the League
  music       PlayBattleMusic: wild, a trainer, the gym leader theme (Lance, a gym), the final battle (the Champion)
  battle      the overworld loop starts a trainer battle from the marker: TRAINER_BATTLE, the class, the trainer name and
              pic, the prize money; a wild battle from a species; both of the Pokémon that are 200 and above
  staging     ReadTrainer leaves nothing staged for the next party record"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b112_flow", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


MARK = C("OPPONENT_TRAINER")
check("constants: OPPONENT_TRAINER is $FF, above every species", MARK == 0xFF and C("EGG") < MARK)
src = (REPO / "constants/trainer_constants.asm").read_text()
check("constants: OPP_ID_OFFSET and the OPP_ aliases are gone", "OPP_ID_OFFSET" not in src.replace("before 11.2", "")
      and "DEF OPP_" not in src)

# ---------------------------------------------------------------- engage
def extra(index, cls, num):
    """The extra data of sprite `index` (1-based), as the map loader writes it, and the engage + battle parameters."""
    a = gx.addr("wMapSpriteExtraData") + (index - 1) * 2
    gx.set_mem(a, cls)
    gx.set_mem(a + 1, num)
    gx.w8("wSpriteIndex", index)


def engage():
    """EngageMapTrainer + InitBattleEnemyParameters, then the parameters. They are read and wCurOpponent cleared at the instant
    the routine returns: the game runs frames of its own after the return, and a wCurOpponent left set makes its overworld loop
    start the battle (the transition writes the union byte of wTownMapSpriteBlinkingEnabled and leaves the game half way)."""
    gx.call("EngageMapTrainer")
    got = {}

    def read_and_clear():
        got.update({n: gx.r8(n) for n in ("wCurOpponent", "wTrainerClass", "wTrainerNo", "wCurEnemyLevel", "wEnemyMonOrTrainerClass")})
        gx.w8("wCurOpponent", 0)
    gx.call("InitBattleEnemyParameters", on_return=read_and_clear)
    return got


for name, no in (("BROCK", 1), ("YOUNGSTER", 3), ("JESSIE_JAMES", 2)):
    gx.w8("wTrainerClass", 0)
    extra(1, C(name), no)
    g = engage()
    check(f"engage: a {name} object -> marker, class, number {no}, class kept for the sprite test",
          g["wCurOpponent"] == MARK and g["wTrainerClass"] == C(name) and g["wTrainerNo"] == no
          and g["wEnemyMonOrTrainerClass"] == C(name), g)

for species, level in (("VOLTORB", 40), ("ZAPDOS", 50), ("MEWTWO", 70)):
    gx.w8("wTrainerClass", 0)
    extra(1, C(species), level | C("OBJECT_MON_FLAG"))
    g = engage()
    check(f"engage: a {species} object -> its species and level {level}, no trainer",
          g["wCurOpponent"] == C(species) and g["wCurEnemyLevel"] == level and g["wTrainerClass"] == 0
          and g["wEnemyMonOrTrainerClass"] == 0, g)

# a Pokémon object whose species number is also a class id must not be read as that class (the engage music, the rival rule)
gx.w8("wTrainerClass", 0)
extra(1, C("RIVAL1"), 12 | C("OBJECT_MON_FLAG"))  # species 25 = a class id's number
g = engage()
check("engage: a Pokémon object with a species equal to a class id stays a Pokémon", g["wCurOpponent"] == C("RIVAL1") and g["wTrainerClass"] == 0, g)
for flag, expect in ((0, C("RIVAL1")), (C("OBJECT_MON_FLAG"), 0)):
    extra(1, C("RIVAL1"), 3 | flag)
    gx.call("EngageMapTrainer", on_return=lambda: None)
    a = gx.call("GetEngagedTrainerClass")["A"]
    check(f"GetEngagedTrainerClass: {'a Pokémon object -> 0' if flag else 'a trainer -> its class'}", a == expect, a)

# the Elite Four's rematch party: the next one once the League is beaten
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
extra(1, C("LANCE"), 1)
before = engage()["wTrainerNo"]
gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
extra(1, C("LANCE"), 1)
after = engage()["wTrainerNo"]
extra(1, C("YOUNGSTER"), 1)
other = engage()["wTrainerNo"]
check("engage: Lance's party 1 becomes 2 after the League, a Youngster's does not", (before, after, other) == (1, 2, 1), (before, after, other))
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)

# ---------------------------------------------------------------- music
def music(cls, gym=0, marker=MARK):
    gx.w8("wGymLeaderNo", gym)
    gx.w8("wTrainerClass", cls)
    gx.w8("wCurOpponent", marker)
    gx.call("PlayBattleMusic", on_return=lambda: gx.w8("wCurOpponent", 0))
    gx.w8("wGymLeaderNo", 0)
    return gx.r16("wMusicID")


def song(name):
    """wMusicID once the game plays MUSIC_<name> itself: the reference to compare PlayBattleMusic with."""
    gx.call("PlayMusic", regs={"A": C(name)})
    return gx.r16("wMusicID")


check("music: wild", music(0, marker=C("PIKACHU")) == song("MUSIC_WILD_BATTLE"))
check("music: a species of 200 and above is wild too", music(0, marker=0xC8) == song("MUSIC_WILD_BATTLE"))
check("music: a trainer", music(C("YOUNGSTER")) == song("MUSIC_TRAINER_BATTLE"))
check("music: Lance plays the gym leader theme", music(C("LANCE")) == song("MUSIC_GYM_LEADER_BATTLE"))
check("music: the Champion (RIVAL3): the final battle", music(C("RIVAL3")) == song("MUSIC_FINAL_BATTLE"))
check("music: a gym leader", music(C("BROCK"), gym=1) == song("MUSIC_GYM_LEADER_BATTLE"))

# ---------------------------------------------------------------- the battle itself
def battle(setup, label):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    setup()
    if not gx.battle_menu():
        return None
    st = {"in": gx.r8("wIsInBattle"), "class": gx.r8("wTrainerClass"), "opp": gx.r8("wCurOpponent"),
          "pic": gx.r16("wTrainerPicPointer"), "names": bytes(gx.r8("wTrainerName", i) for i in range(13)),
          "money": [gx.r8("wAmountMoneyWon", i) for i in range(3)], "party": gx.enemy_party()}
    gx.win_battle() if label != "wild" else gx.run_away()
    gx.settle()
    gx.wait_ready(extra=20)
    return st


def trainer(cls, no):
    def f():
        gx.w8("wTrainerNo", no)
        gx.set_opponent_trainer(cls)
    return f


for name, no in (("BROCK", 1), ("YOUNGSTER", 1), ("RIVAL3", 1), ("LANCE", 1)):
    st = battle(trainer(name, no), name)
    check(f"battle: {name}: a trainer battle of class {name}, pic, name, prize money, party",
          st and st["in"] == C("TRAINER_BATTLE") and st["class"] == C(name) and st["pic"] != 0
          and st["names"][0] != 0x50 and any(st["money"]) and st["party"], st)

st = battle(lambda: (gx.w8("wCurEnemyLevel", 20), gx.w8("wCurOpponent", C("PIKACHU"))), "wild")
check("battle: a species starts a wild battle, no class", st and st["in"] == C("WILD_BATTLE") and st["class"] == 0, st)

# ---------------------------------------------------------------- nothing staged after a party
for cls, no in (("BROCK", 2), ("LANCE", 1), ("YOUNGSTER", 1)):
    gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer(cls), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0))
    check(f"staging: nothing left after ReadTrainer {cls} {no}", gx.r8("wTrainerMonNature") == 0 and gx.r8("wTrainerMonItem") == 0)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
