"""B4.6: Mega Evolution (video). With the KEY STONE and MEWTWONITE X / Y in the bag,
START in the FIGHT menu shows "◆MEGA X", then "◆MEGA Y", then nothing; a move with
MEGA X on: the sparkles, the form's pic and colors, "has MEGA EVOLVED!", the ◆ mark
in the HUD; its stats are the form's base stats through the Gen 1 formula (level,
DVs, stat exp; HP unchanged), its types the form's; START is refused afterwards
(once per battle); it is mega again when sent back in; the party data never
changes. Without the KEY STONE, START is refused. A post-game Champion mega evolves
his starter."""
import math
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b46_mega", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "CyclePlayerMegaChoice", "MegaTurnStart", "PlaySound")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


forms = {}
src = (REPO / "data/pokemon/mega_forms.asm").read_text()
for m in re.finditer(r"; (MEGA_\w+)\n\tdb (\w+), (\w+)\n\tdb\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+).*\n\tdb (\w+), (\w+)", src):
    forms[m.group(1)] = dict(species=m.group(2), stats=[int(m.group(i)) for i in range(4, 9)], types=(m.group(9), m.group(10)))


def party_mon(slot=0):
    base = gx.addr("wPartyMon1") + slot * 44
    exp = [gx.mem(base + 0x11 + 2 * i) << 8 | gx.mem(base + 0x12 + 2 * i) for i in range(5)]  # MON_HP_EXP..
    dv = gx.mem(base + 0x1B) << 8 | gx.mem(base + 0x1C)
    level = gx.mem(base + 0x21)
    return exp, dv, level


def gen1_stat(base, dv, statexp, level):
    return ((base + dv) * 2 + math.ceil(math.isqrt(statexp) if math.isqrt(statexp) ** 2 == statexp else math.sqrt(statexp)) // 4) * level // 100 + 5


def expected_stats(form, slot=0):
    exp, dv, level = party_mon(slot)
    atk_dv, def_dv, spd_dv, spc_dv = dv >> 12, dv >> 8 & 15, dv >> 4 & 15, dv & 15
    a, d, s, sa, sd = forms[form]["stats"]
    # stat exp: HP, Atk, Def, Spd, Spc (the Special one also feeds Sp. Def)
    return [gen1_stat(a, atk_dv, exp[1], level), gen1_stat(d, def_dv, exp[2], level),
            gen1_stat(s, spd_dv, exp[3], level), gen1_stat(sa, spc_dv, exp[4], level),
            gen1_stat(sd, spc_dv, exp[4], level)]


def battle_stats():
    return [gx.r16("wPlayerMonUnmodifiedAttack", 2 * i) for i in range(4)] + [gx.r16("wPlayerMonUnmodifiedSpDef")]


def open_fight():
    gx.press("a", after=10)
    gx.until_called(MENU, None, max_frames=120)
    gx.tick(20)


def indicator():
    return gx.screen_text(11, 12, 8)


def start_battle(mon, level=100):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", C(mon))
    assert gx.battle_menu(), "no battle"
    gx.w8("wBattleMonMoves", C("GROWL"))           # the enemy survives
    gx.w8("wBattleMonPP", 40)


def party_fixed(data=None):
    """The party struct without HP, status and PP (they change in battle)."""
    d = data or bytes(gx.mem(gx.addr("wPartyMon1") + i) for i in range(44))
    return d[0:1] + d[5:8] + d[0x0E:0x1D] + d[0x21:0x2C]


party0 = bytes(gx.mem(gx.addr("wPartyMon1") + i) for i in range(44))

# ---------------------------------------------------------------- without the KEY STONE
gx.caption = "No KEY STONE: START refused"
gx.give_item("MEWTWONITE_X")
start_battle("RATTATA", 5)
open_fight()
gx.press("start", after=20)
check("START refused without the KEY STONE", gx.r8("wPlayerMegaChoice") == 0 and indicator().startswith("─"), indicator())
gx.press("b", after=20)
gx.battle_menu()
gx.run_away()
gx.settle()

# ---------------------------------------------------------------- choosing
gx.caption = "FIGHT menu: START cycles MEGA X / Y"
gx.give_item("KEY_STONE")
gx.give_item("MEWTWONITE_Y")
start_battle("SNORLAX")
open_fight()
gx.press("start", after=20)
check("◆MEGA X", indicator().startswith("◆MEGA X") and gx.r8("wPlayerMegaChoice") == C("MEGA_MEWTWO_X"), indicator())
gx.snap("1_mega_x")
gx.press("start", after=20)
check("◆MEGA Y", indicator().startswith("◆MEGA Y") and gx.r8("wPlayerMegaChoice") == C("MEGA_MEWTWO_Y"), indicator())
gx.press("start", after=20)
check("then nothing (border back)", indicator() == "─" * 8 and gx.r8("wPlayerMegaChoice") == 0, indicator())
gx.press("start", after=20)                         # MEGA X again

# ---------------------------------------------------------------- mega evolving
gx.caption = "Mega Evolution: MEWTWO X"
hp_before = gx.r16("wBattleMonHP")
gx.press("a")                                       # GROWL
gx.until(lambda: "reacting" in gx.screen_text(1, 16, 18), "a", max_frames=600)
gx.snap("2_reacting")
gx.until(lambda: "MEGA EVOLVED" in gx.screen_text(1, 16, 18), "a", max_frames=1500)
gx.tick(10)
gx.snap("3_mega_evolved")
f = forms["MEGA_MEWTWO_X"]
check("form recorded, used once", gx.r8("wPlayerMegaForm") == C("MEGA_MEWTWO_X") and gx.r8("wPlayerMegaSlot") == 1
      and gx.r8("wMegaFlags") & 1)
exp = expected_stats("MEGA_MEWTWO_X")
check("stats: the form's base stats through the Gen 1 formula", battle_stats() == exp, f"{battle_stats()} expected {exp}")
check("HP unchanged", gx.r16("wBattleMonHP") == hp_before and gx.r16("wBattleMonMaxHP") == gx.r16("wPartyMon1MaxHP"))
check("types PSYCHIC / FIGHTING", (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")) == tuple(C("PSYCHIC_TYPE", "FIGHTING")),
      (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")))
check("◆ before its name in the HUD", gx.tile(9, 7) == 0xDD, hex(gx.tile(9, 7)))
gx.until_called("DisplayBattleMenu", "a", max_frames=2000)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
gx.snap("4_after_turn")
check("party data untouched (species, types, DVs, stat exp, level, stats)", party_fixed() == party_fixed(party0))

gx.caption = "Once per battle"
open_fight()
gx.press("start", after=20)
check("START refused after a mega", gx.r8("wPlayerMegaChoice") == 0, gx.r8("wPlayerMegaChoice"))
gx.press("b", after=20)
gx.battle_menu()

gx.caption = "Switch out and back: still mega"
gx.press("right", after=10)                          # PKMN
gx.press("a")
gx.until(lambda: "Choose a" in gx.screen_text(0, 14) + gx.screen_text(0, 16), None, max_frames=900)
gx.tick(20)
gx.menu_select(1)
gx.press("a")
gx.until_called(MENU, None, max_frames=300)
gx.press("a")                                       # SWITCH
gx.until_called("DisplayBattleMenu", "a", max_frames=3000)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
check("another mon: not mega", not gx.tile(9, 7) == 0xDD and gx.r8("wPlayerMonNumber") == 1)
gx.press("right", after=10)
gx.press("a")
gx.until(lambda: "Choose a" in gx.screen_text(0, 14) + gx.screen_text(0, 16), None, max_frames=900)
gx.tick(20)
gx.menu_select(0)
gx.press("a")
gx.until_called(MENU, None, max_frames=300)
gx.press("a")
gx.until_called("DisplayBattleMenu", "a", max_frames=3000)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
check("MEWTWO back: mega stats, types and mark", battle_stats() == exp and gx.tile(9, 7) == 0xDD
      and gx.r8("wBattleMonType2") == C("FIGHTING"), battle_stats())
gx.snap("5_back_in")
gx.run_away()
gx.settle()
check("after the battle: party data untouched", party_fixed() == party_fixed(party0))

# ---------------------------------------------------------------- enemy
gx.caption = "Post-game LANCE: MEGA SALAMENCE"
check("post-game (Elite Four beaten)", gx.event("EVENT_BEAT_ELITE_FOUR"))
swapped = []


def salamence_first(_):
    """First send-out: SALAMENCE swaps places with the first mon of the party."""
    if swapped:
        return
    count = gx.r8("wEnemyPartyCount")
    team = [gx.r8("wEnemyPartySpecies", i) for i in range(count)]
    k = team.index(C("SALAMENCE"))
    base = gx.addr("wEnemyMon1")
    a = [gx.mem(base + i) for i in range(44)]
    b = [gx.mem(base + 44 * k + i) for i in range(44)]
    for i in range(44):
        gx.set_mem(base + i, b[i])
        gx.set_mem(base + 44 * k + i, a[i])
    gx.w8("wEnemyPartySpecies", team[k], 0)
    gx.w8("wEnemyPartySpecies", team[0], k)
    swapped.append(team)


bank, addr = gx.sym["EnemySendOutFirstMon"]
gx.pb.hook_register(bank, addr, salamence_first, None)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurOpponent", C("OPP_LANCE"))
gx.w8("wTrainerNo", 2)                              # the rematch team
assert gx.battle_menu(), "no trainer battle"
gx.pb.hook_deregister(bank, addr)
check("LANCE's rematch team has SALAMENCE", swapped and C("SALAMENCE") in swapped[0], swapped)
check("SALAMENCE out", gx.r8("wEnemyMonSpecies") == C("SALAMENCE"), gx.r8("wEnemyMonSpecies"))
gx.w8("wBattleMonMoves", C("GROWL"))
n = gx.hits["DisplayBattleMenu"]
gx.press("a", after=10)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
gx.press("a")
gx.until(lambda: "MEGA EVOLVED" in gx.screen_text(1, 16, 18), "a", max_frames=2000)
gx.tick(10)
gx.snap("6_enemy_mega")
check("text: Enemy SALAMENCE / has MEGA EVOLVED!", "SALAMENCE" in gx.screen_text(1, 14, 18), gx.screen_text(1, 14, 18))
check("enemy form recorded", gx.r8("wEnemyMegaForm") == C("MEGA_SALAMENCE") and gx.r8("wMegaFlags") & 2)
check("enemy types DRAGON / FLYING", (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == tuple(C("DRAGON", "FLYING")))
check("◆ in the enemy's HUD", gx.tile(10, 1) == 0xDD, hex(gx.tile(10, 1)))
base = gx.addr("wEnemyMon1")                       # (SALAMENCE, swapped first)
sexp = [gx.mem(base + 0x11 + 2 * i) << 8 | gx.mem(base + 0x12 + 2 * i) for i in range(5)]
dv = gx.mem(base + 0x1B) << 8 | gx.mem(base + 0x1C)
lvl = gx.r8("wEnemyMonLevel")
a_, d_, sp_, sa_, sd_ = forms["MEGA_SALAMENCE"]["stats"]
exp_e = [gen1_stat(a_, dv >> 12, sexp[1], lvl), gen1_stat(d_, dv >> 8 & 15, sexp[2], lvl),
         gen1_stat(sp_, dv >> 4 & 15, sexp[3], lvl), gen1_stat(sa_, dv & 15, sexp[4], lvl),
         gen1_stat(sd_, dv & 15, sexp[4], lvl)]
got_e = [gx.r16("wEnemyMonUnmodifiedAttack", 2 * i) for i in range(4)] + [gx.r16("wEnemyMonUnmodifiedSpDef")]
check("enemy stats: MEGA SALAMENCE's base stats through the Gen 1 formula", got_e == exp_e, f"{got_e} expected {exp_e}")
gx.until_called("DisplayBattleMenu", "a", max_frames=3000)
gx.tick(20)
gx.snap("7_enemy_mega_turn")
gx.ko_enemy_party()
gx.press("up", after=6)
gx.press("left", after=6)
gx.a_until(lambda: not gx.in_battle(), 120, gap=20)
gx.settle()

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
