"""B4.6: Mega Evolution (video). With the KEY STONE and MEWTWONITE X / Y in the bag,
START in the FIGHT menu shows "◆MEGA X", then "◆MEGA Y", then nothing; a move with
MEGA X on: the sparkles, the form's pic and colors, "a MEGA-EVOLUE!", the ◆ mark
in the HUD; its stats are the form's base stats through the Gen 1 formula (level,
DVs, EVs; HP unchanged), its types the form's; START is refused afterwards
(once per battle); it is mega again when sent back in; the party data never
changes. Without the KEY STONE, START is refused. A post-game Champion mega evolves
his starter; Lance and the Champion say a line before (B8.5)."""
import math
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import nature_tools as N

gx = GX("b46_mega", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "CyclePlayerMegaChoice", "MegaTurnStart", "PlaySound", "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayChooseQuantityMenu")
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
    exp = gx.evs(slot)  # HP, Atk, Def, Spe, SpA, SpD EVs
    dv = gx.mem(base + 0x1B) << 8 | gx.mem(base + 0x1C)
    level = gx.mem(base + 0x21)
    return exp, dv, level


def gen1_stat(base, dv, ev, level):
    return ((base + dv) * 2 + ev // 4) * level // 100 + 5


def expected_stats(form, slot=0):
    exp, dv, level = party_mon(slot)
    atk_dv, def_dv, spd_dv, spc_dv = dv >> 12, dv >> 8 & 15, dv >> 4 & 15, dv & 15
    a, d, s, sa, sd = forms[form]["stats"]
    nat = gx.nature_byte(slot)  # B7.4: the mon's nature applies to the form's stats (Atk, Def, Spe, SpA, SpD columns)
    # EVs: HP, Atk, Def, Spe, SpA, SpD (Sp. Def has its own EV, the Special DV is shared)
    return [N.apply_nature(gen1_stat(a, atk_dv, exp[1], level), nat, 0), N.apply_nature(gen1_stat(d, def_dv, exp[2], level), nat, 1),
            N.apply_nature(gen1_stat(s, spd_dv, exp[3], level), nat, 2), N.apply_nature(gen1_stat(sa, spc_dv, exp[4], level), nat, 3),
            N.apply_nature(gen1_stat(sd, spc_dv, exp[5], level), nat, 4)]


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
    # the enemy only growls too: a high roll of Snorlax's Double-Edge could faint Mewtwo (any change
    # of timing changes the rolls), and the checks below need it standing
    for i in range(4):
        gx.w8("wEnemyMonMoves", C("GROWL") if i == 0 else 0, i)
    gx.w8("wEnemyMonPP", 40)
    gx.w8("wEnemyMoveNum", 0)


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
gx.until(lambda: "GEMME SESAME" in gx.screen_text(1, 16, 18), "a", max_frames=600)
gx.snap("2_reacting")
gx.until(lambda: "EVOLUE" in gx.screen_text(1, 16, 18), "a", max_frames=1500)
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
check("party data untouched (species, types, DVs, EVs, level, stats)", party_fixed() == party_fixed(party0))

gx.caption = "Once per battle"
open_fight()
gx.press("start", after=20)
check("START refused after a mega", gx.r8("wPlayerMegaChoice") == 0, gx.r8("wPlayerMegaChoice"))
gx.press("b", after=20)
gx.battle_menu()

gx.caption = "Switch out and back: still mega"
gx.press("right", after=10)                          # PKMN
gx.press("a")
gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14) + gx.screen_text(0, 16), None, max_frames=900)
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
gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14) + gx.screen_text(0, 16), None, max_frames=900)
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
speech = []


def ace_first(species):
    """A hook for the first send-out: the ace (`species`) swaps places with the first mon of the party."""
    def swap(_):
        if swapped:
            return
        count = gx.r8("wEnemyPartyCount")
        team = [gx.r8("wEnemyPartySpecies", i) for i in range(count)]
        k = team.index(C(species))
        base = gx.addr("wEnemyMon1")
        a = [gx.mem(base + i) for i in range(44)]
        b = [gx.mem(base + 44 * k + i) for i in range(44)]
        for i in range(44):
            gx.set_mem(base + i, b[i])
            gx.set_mem(base + 44 * k + i, a[i])
        gx.w8("wEnemyPartySpecies", team[k], 0)
        gx.w8("wEnemyPartySpecies", team[0], k)
        swapped.append(team)
    return swap


def sample_speech():
    """True once the 'a MEGA-EVOLUE!' text shows; the lines of the trainer's line before it are kept (B8.5)."""
    for r in (14, 16):
        line = gx.screen_text(1, r, 18).replace("▼", "").rstrip()
        if line and line not in speech:
            speech.append(line)
    return "EVOLUE" in gx.screen_text(1, 16, 18)


bank, addr = gx.sym["EnemySendOutFirstMon"]
gx.pb.hook_register(bank, addr, ace_first("SALAMENCE"), None)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurOpponent", C("OPP_LANCE"))
gx.w8("wTrainerNo", 2)                              # the rematch team
assert gx.battle_menu(), "no trainer battle"
gx.pb.hook_deregister(bank, addr)
check("LANCE's rematch team has SALAMENCE", swapped and C("SALAMENCE") in swapped[0], swapped)
check("SALAMENCE out", gx.r8("wEnemyMonSpecies") == C("SALAMENCE"), gx.r8("wEnemyMonSpecies"))
gx.w8("wBattleMonMoves", C("GROWL"))
for i, m in enumerate((C("GROWL"), 0, 0, 0)):   # the debug party's DVs are random: Mewtwo must survive Salamence
    gx.w8("wEnemyMonMoves", m, i)
n = gx.hits["DisplayBattleMenu"]
gx.press("a", after=10)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
gx.press("a")
gx.until(sample_speech, "a", max_frames=2000)
gx.tick(10)
gx.snap("6_enemy_mega")
check("Lance says his line first (B8.5)", speech[:2] == ["PETER:", "Voici la vraie"] and "puissance des" in speech and "dragons!" in speech
      and "MEGA-EVOLUTION!" in speech, speech)
check("text: the enemy DRATTAK (SALAMENCE) mega evolves", "DRATTAK" in gx.screen_text(1, 14, 18), gx.screen_text(1, 14, 18))
check("enemy form recorded", gx.r8("wEnemyMegaForm") == C("MEGA_SALAMENCE") and gx.r8("wMegaFlags") & 2)
check("enemy types DRAGON / FLYING", (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == tuple(C("DRAGON", "FLYING")))
check("◆ in the enemy's HUD", gx.tile(10, 1) == 0xDD, hex(gx.tile(10, 1)))
base = gx.addr("wEnemyMon1")                       # (SALAMENCE, swapped first)
sexp = [gx.mem(base + 0x11 + i) for i in range(6)]  # the 6 EVs
dv = gx.mem(base + 0x1B) << 8 | gx.mem(base + 0x1C)
lvl = gx.r8("wEnemyMonLevel")
a_, d_, sp_, sa_, sd_ = forms["MEGA_SALAMENCE"]["stats"]
enat = gx.mem(base + C("MON_NATURE"))             # the trainer's hash nature applies to the form's stats (B7.4)
exp_e = [N.apply_nature(gen1_stat(a_, dv >> 12, sexp[1], lvl), enat, 0), N.apply_nature(gen1_stat(d_, dv >> 8 & 15, sexp[2], lvl), enat, 1),
         N.apply_nature(gen1_stat(sp_, dv >> 4 & 15, sexp[3], lvl), enat, 2), N.apply_nature(gen1_stat(sa_, dv & 15, sexp[4], lvl), enat, 3),
         N.apply_nature(gen1_stat(sd_, dv & 15, sexp[5], lvl), enat, 4)]
got_e = [gx.r16("wEnemyMonUnmodifiedAttack", 2 * i) for i in range(4)] + [gx.r16("wEnemyMonUnmodifiedSpDef")]
check("enemy stats: MEGA SALAMENCE's base stats through the Gen 1 formula with the nature", got_e == exp_e, f"{got_e} expected {exp_e}")
gx.until_called("DisplayBattleMenu", "a", max_frames=3000)
gx.tick(20)
gx.snap("7_enemy_mega_turn")
# the enemy hits hard and its damage rolls depend on the RNG (DIV timing): refill, so that MEWTWO
# cannot faint before the last turn and send the game to the party menu
gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
gx.ko_enemy_party()
gx.press("up", after=6)
gx.press("left", after=6)
gx.press("a", after=10)                    # FIGHT, then the first (damaging) move
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.menu_select(0)
# Lance's AI may heal the fainted foe with its Hyper Potion (a roll on the RNG, so it depends on
# the timing of the build): faint the party again until the battle ends
for _ in range(120):
    if not gx.in_battle():
        break
    if gx.r16("wEnemyMonHP"):
        gx.ko_enemy_party()
    gx.press("a", after=20)
gx.settle()

# the Champion (rival, rematch team with BLASTOISE) has a line too (B8.5)
gx.caption = "Post-game Champion: MEGA BLASTOISE"
swapped.clear()
speech.clear()
gx.pb.hook_register(bank, addr, ace_first("BLASTOISE"), None)
gx.w8("wCurOpponent", C("OPP_RIVAL3"))
gx.w8("wTrainerNo", 4)                              # the rematch team of the Squirtle rival
assert gx.battle_menu(), "no trainer battle"
gx.pb.hook_deregister(bank, addr)
check("the Champion's rematch team has BLASTOISE, out first", swapped and gx.r8("wEnemyMonSpecies") == C("BLASTOISE"), swapped)
gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
gx.w8("wBattleMonMoves", C("GROWL"))
for i, m in enumerate((C("GROWL"), 0, 0, 0)):
    gx.w8("wEnemyMonMoves", m, i)
gx.press("a", after=10)
gx.until_called(MENU, None, max_frames=120)
gx.tick(10)
gx.press("a")
gx.until(sample_speech, "a", max_frames=2000)
gx.tick(10)
gx.snap("6b_champion_mega")
check("the Champion says his line first", speech[0].endswith(":") and "Tu croyais avoir" in speech and "tout vu, minable?" in speech
      and "Admire ma" in speech and "MEGA-EVOLUTION!" in speech, speech)
check("the Champion's form recorded: MEGA BLASTOISE", gx.r8("wEnemyMegaForm") == C("MEGA_BLASTOISE"), gx.r8("wEnemyMegaForm"))
gx.until_called("DisplayBattleMenu", "a", max_frames=3000)
gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
gx.ko_enemy_party()
gx.press("up", after=6)
gx.press("left", after=6)
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.menu_select(0)
for _ in range(120):
    if not gx.in_battle():
        break
    if gx.r16("wEnemyMonHP"):
        gx.ko_enemy_party()
    gx.press("a", after=20)
gx.settle()

# ---------------------------------------------------------------- getting the items
def bag_count(item):
    n = gx.r8("wNumBagItems")
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(n) if gx.r8("wBagItems", 2 * i) == C(item))


def talk(at, facing):
    gx.walk_to(*at)
    gx.settle(stable=10)
    gx.pb.button_press(facing)
    gx.tick(2)
    gx.pb.button_release(facing)
    gx.tick(20)
    gx.press("a")


gx.caption = "Post-game: OAK gives the KEY STONE"
gx.fly_to("INDIGO_PLATEAU")
gx.walk_to(9, 5)
gx.wait_ready(extra=30)
check("in the lobby", gx.cur_map() == C("INDIGO_PLATEAU_LOBBY"), gx.cur_map())
keys = bag_count("KEY_STONE")
talk((3, 10), "left")                               # OAK stands at (2, 10)
gx.until(lambda: "reçoit" in gx.screen_text(1, 14, 18), "a", max_frames=1200)
gx.tick(10)
gx.snap("8_key_stone")
check("KEY STONE received once, event set", bag_count("KEY_STONE") == keys + 1 and gx.event("EVENT_GOT_KEY_STONE"))
gx.until(lambda: "MEGA-GEMMES" in gx.screen_text(1, 14, 18) + gx.screen_text(1, 16, 18), "a", max_frames=1200)
gx.snap("9_oak_explains")
gx.settle()
talk((3, 10), "left")
gx.until_called("DisplayTwoOptionMenu", "a", max_frames=600)
check("then OAK's challenge (no second stone)", bag_count("KEY_STONE") == keys + 1)
gx.until_called(MENU, None, max_frames=120)
gx.press("down", after=10)
gx.press("a")                                       # NO
gx.settle()

gx.caption = "CELADON 4F: the MEGA STONE counters"
gx.fly_to("CELADON_CITY")
x, y = gx.warp_door(0, "CELADON_MART_4F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
for i, b in enumerate((0x05, 0x00, 0x00)):
    gx.w8("wPlayerMoney", b, i)                     # ¥50000
talk((0, 5), "down")                                # clerk at (0, 7), over the counter
gx.until_called(MENU, None, max_frames=600)         # BUY / SELL / QUIT
gx.press("a")
gx.until_called("DisplayListMenuID", max_frames=600)
gx.tick(20)
p = gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8
stock = [gx.mem(p + 1 + i) for i in range(gx.mem(p))]
check("first counter: 10 stones from VENUSAURITE", len(stock) == 10 and stock[0] == C("VENUSAURITE"), stock)
gx.snap("10_mega_counter")
gx.press("a")
gx.until_called("DisplayChooseQuantityMenu", None, max_frames=300)
gx.tick(10)
gx.press("a")
gx.until_called("DisplayTwoOptionMenu", "a", max_frames=600)  # (A through "That will be...")
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                                       # YES
gx.until_called("DisplayListMenuID", None, max_frames=900)
money = "".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3))
check("VENUSAURITE bought for 9800", bag_count("VENUSAURITE") == 1 and money == "040200", money)
gx.press("b", after=30)
gx.settle(button="b")
talk((1, 5), "down")
gx.until_called(MENU, None, max_frames=600)
gx.press("a")
gx.until_called("DisplayListMenuID", max_frames=600)
gx.tick(20)
p = gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8
stock = [gx.mem(p + 1 + i) for i in range(gx.mem(p))]
check("second counter: the other 10, to SALAMENCITE", len(stock) == 10 and stock[-1] == C("SALAMENCITE"), stock)
gx.press("b", after=30)
gx.settle(button="b")

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
