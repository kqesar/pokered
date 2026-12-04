"""G8: post-game battles in the Indigo Plateau lobby (video): a random trainer
(6 different species of the pool around the player's best level) and Prof. Oak's
mirror match (the player's own party)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ROOT = pathlib.Path(__file__).resolve().parents[4]
pool = set(re.findall(r"\b([A-Z_0-9]+)\b", (ROOT / "data/trainers/random_pool.asm").read_text().split("RandomTrainerPool:")[1]))
gx = GX("g8_post_game_battles", video=True)
gx.boot_debug()
gx.encounters = False
gx.watch("DisplayTwoOptionMenu", "HandleMenuInput")
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def enemy_party16():
    """enemy_party() with the species word: the debug pool holds TEST_MON_1..3 ($0101..$0103), whose low byte names
    RHYDON / KANGASKHAN / NIDORAN_M (the low byte alone made a legitimate draw look like a species outside the pool)."""
    out = []
    for i, (name, level) in enumerate(gx.enemy_party()):
        if gx.r8("wEnemyMon1Species", i * 44 + C("MON_SPECIES_HI")):
            name = f"TEST_MON_{gx.r8('wEnemyPartySpecies', i)}"
        out.append((name, level))
    return out


def challenge(cell, face, label):
    gx.caption = label
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=20)
    assert gx.until_called("DisplayTwoOptionMenu"), "no YES/NO"
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.press("a")                           # YES
    assert gx.a_until(gx.in_battle, 40, gap=20), "no battle"
    gx.wait_until(lambda: gx.r8("wEnemyPartyCount") > 0, 300)
    party = enemy_party16()
    print(label, "class", gx.r8("wTrainerClass"), party)
    gx.battle_menu()
    gx.snap(label.lower().replace(" ", "_"))
    return party


gx.fly_to("INDIGO_PLATEAU")
gx.enter("up")
for _ in range(2):
    party = challenge((13, 9), "right", "Random trainer")
    names = [s for s, _ in party]
    check("6 different species of the pool", len(party) == 6 and len(set(names)) == 6
          and all(s in pool for s in names), names)
    check("levels 97-100 (best: 100)", all(97 <= l <= 100 for _, l in party), [l for _, l in party])
    gx.win_battle()
    gx.settle()
    check("trainer flags cleared after the battle", gx.r8("wStatusFlags3") & 0b11000000 == 0,
          f"{gx.r8('wStatusFlags3'):#04x}")

mine = [(gx.species.get(gx.r8("wPartySpecies", i)), gx.r8("wPartyMon1Level", i * 44))
        for i in range(gx.r8("wPartyCount"))]
my_moves = [[gx.r8("wPartyMon1Moves", i * 44 + k) for k in range(4)] for i in range(len(mine))]
gx.set_event("EVENT_GOT_KEY_STONE")                # (OAK gives it first: tested in b46_mega)
party = challenge((3, 10), "left", "Mirror match")
check("mirror: same species and levels", party == mine, f"{party} vs {mine}")
their_moves = [[gx.r8("wEnemyMon1Moves", i * 44 + k) for k in range(4)] for i in range(len(party))]
check("mirror: same moves", their_moves == my_moves)
gx.win_battle()
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
