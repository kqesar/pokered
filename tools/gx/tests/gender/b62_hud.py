"""B6.2: gender in the battle HUDs (captures). Enemy HUD: status in column 6 as Crystal, gender at
(9,1), alpha / mega marks at (10,1); player HUD: status in column 14, gender at (17,8). For every
status and level 100, with both genders and a genderless mon: nothing overlaps, nothing is clipped.
The player's gender comes from the party struct (not the battle mon: Transform and a Mega
Evolution change that one), the enemy's from its own DVs (not the DVs a Ditto copies)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b62_hud", video=False)
gx.boot_debug()
C = gx.const
ok = True
MALE, FEMALE, LV = 0xEF, 0xF5, 0x6E


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def swap_party(i, j):
    """swap two party slots (species, struct, OT, nickname)"""
    for label, size in (("wPartySpecies", 1), ("wPartyMon1", 44), ("wPartyMonOT", 11), ("wPartyMonNicks", 11)):
        a, b = gx.addr(label) + i * size, gx.addr(label) + j * size
        va, vb = [gx.mem(a + k) for k in range(size)], [gx.mem(b + k) for k in range(size)]
        for k in range(size):
            gx.set_mem(a + k, vb[k])
            gx.set_mem(b + k, va[k])


STATUS = {"": 0, "PAR": 1 << 6, "PSN": 1 << 3, "BRU": 1 << 4, "GEL": 1 << 5, "SOM": 3}
swap_party(0, 2)                      # lead: Haunter (male, Atk 9 Spd 12 -> $9c > $7f)
# Haunter 0x97 0xc7 male; Exeggutor now in slot 2 (female DVs 0x2b 0x2a)
FEM_DVS, MALE_DVS = (0x2B, 0x2A), (0x97, 0xC7)
# the debug party's DVs are random (they depend on the frame the New Game ran): write the ones
# the checks above assume
for slot, dvs in ((0, MALE_DVS), (2, FEM_DVS)):
    gx.w8("wPartyMon1DVs", dvs[0], slot * 44)
    gx.w8("wPartyMon1DVs", dvs[1], slot * 44 + 1)


def set_enemy(dvs=None, status=0, level=None):
    if dvs:
        gx.w8("wEnemyMonDVs", dvs[0])
        gx.w8("wEnemyMonDVs", dvs[1], 1)
    gx.w8("wEnemyMonStatus", status)
    if level:
        gx.w8("wEnemyMonLevel", level)


def set_player(status=0, level=None):
    gx.w8("wBattleMonStatus", status)
    if level:
        gx.w8("wBattleMonLevel", level)


def redraw(label=None):
    gx.call("DrawHUDsAndHPBars")
    gx.tick(20)
    if label:
        gx.snap(label)


def enemy_row():
    return [gx.tile(c, 1) for c in range(4, 12)]


gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 20)
gx.w8("wCurOpponent", C("RATTATA"))
gx.encounters = False
assert gx.battle_menu()
gx.w8("wBattleMonLevel", 56)
gx.w8("wPartyMon1Level", 56)
redraw()

# ---------------------------------------------------------------- genders
gx.caption = "Genders"
set_enemy(FEM_DVS)
redraw("enemy_female_player_male")
check("enemy female: ♀ at (9,1)", gx.tile(9, 1) == FEMALE, hex(gx.tile(9, 1)))
check("player male (party DVs): ♂ at (17,8)", gx.tile(17, 8) == MALE, hex(gx.tile(17, 8)))
check("level at (6,1): :L then 20", gx.tile(6, 1) == LV and gx.screen_text(7, 1, 2) == "20", gx.screen_text(6, 1, 4))
check("player level at (14,8): :L then 56", gx.tile(14, 8) == LV and gx.screen_text(15, 8, 2) == "56", gx.screen_text(14, 8, 4))
set_enemy(MALE_DVS)
redraw("enemy_male")
check("enemy male: ♂ at (9,1)", gx.tile(9, 1) == MALE, hex(gx.tile(9, 1)))
# the player's gender: from the party struct
gx.w8("wPartyMon1DVs", FEM_DVS[0]); gx.w8("wPartyMon1DVs", FEM_DVS[1], 1)
redraw("player_female")
check("player female (party DVs): ♀ at (17,8)", gx.tile(17, 8) == FEMALE, hex(gx.tile(17, 8)))

# Transform / Mega Evolution change the battle mon, not the party struct
gx.w8("wBattleMonDVs", MALE_DVS[0]); gx.w8("wBattleMonDVs", MALE_DVS[1], 1)
gx.w8("wBattleMonSpecies", C("MEWTWO"))
redraw("player_transformed")
check("player: Transform (battle mon is now a genderless Mewtwo) keeps ♀", gx.tile(17, 8) == FEMALE, hex(gx.tile(17, 8)))
gx.w8("wBattleMonSpecies", C("HAUNTER"))
gx.w8("wPartyMon1DVs", MALE_DVS[0]); gx.w8("wPartyMon1DVs", MALE_DVS[1], 1)

# the enemy: its own DVs, not the ones a Ditto copies
gx.w8("wEnemyBattleStatus3", gx.mem(gx.addr("wEnemyBattleStatus3")) | 1 << C("TRANSFORMED"))
gx.w8("wTransformedEnemyMonOriginalDVs", FEM_DVS[0]); gx.w8("wTransformedEnemyMonOriginalDVs", FEM_DVS[1], 1)
set_enemy(MALE_DVS)
redraw("enemy_transformed")
check("enemy transformed: the original DVs (♀), not the copied ones", gx.tile(9, 1) == FEMALE, hex(gx.tile(9, 1)))
gx.w8("wEnemyBattleStatus3", gx.mem(gx.addr("wEnemyBattleStatus3")) & ~(1 << C("TRANSFORMED")))

# genderless: nothing at all
gx.w8("wEnemyMonSpecies2", C("MAGNEMITE"))
set_enemy(MALE_DVS)
redraw("enemy_genderless")
check("genderless enemy (Magnemite): no mark at (9,1)", gx.tile(9, 1) not in (MALE, FEMALE), hex(gx.tile(9, 1)))
gx.w8("wEnemyMonSpecies2", C("RATTATA"))
swap_party(0, 2)                            # Mewtwo (now in slot 2) leads: the party struct is read
redraw("player_genderless")
check("genderless player (Mewtwo): no mark at (17,8)", gx.tile(17, 8) not in (MALE, FEMALE), hex(gx.tile(17, 8)))
swap_party(0, 2)

# ---------------------------------------------------------------- statuses and level 100
gx.caption = "Statuses"
set_enemy(FEM_DVS)
for name, bits in STATUS.items():
    if not name:
        continue
    set_enemy(status=bits)
    set_player(status=bits)
    redraw(f"status_{name.lower()}")
    check(f"enemy {name}: text at (6,1), ♀ at (9,1), no level", gx.screen_text(6, 1, 3) == name and gx.tile(9, 1) == FEMALE
          and gx.tile(5, 1) != LV, gx.screen_text(5, 1, 6))
    check(f"player {name}: text at (14,8), ♂ at (17,8)", gx.screen_text(14, 8, 3) == name and gx.tile(17, 8) == MALE,
          gx.screen_text(13, 8, 6))
set_enemy(status=0)
set_player(status=0)

gx.caption = "Level 100"
set_enemy(level=100)
set_player(level=100)
redraw("level_100")
check("enemy level 100 at (6,1)-(8,1), ♀ at (9,1)", gx.screen_text(6, 1, 3) == "100" and gx.tile(9, 1) == FEMALE,
      gx.screen_text(5, 1, 6))
check("player level 100 at (14,8)-(16,8), ♂ at (17,8)", gx.screen_text(14, 8, 3) == "100" and gx.tile(17, 8) == MALE,
      gx.screen_text(13, 8, 6))
set_enemy(status=STATUS["PAR"])
set_player(status=STATUS["PAR"])
redraw("level_100_status")
check("level 100 with a status: the status only", gx.screen_text(6, 1, 3) == "PAR" and gx.screen_text(14, 8, 3) == "PAR")

# ---------------------------------------------------------------- alpha mark
gx.caption = "Alpha"
set_enemy(status=0, level=25)
set_player(level=56)
gx.w8("wCurOpponent", 0)                   # an alpha is a wild mon of a random encounter
set_enemy(dvs=(0xFF, 0xFF))
redraw("alpha_male")
check("alpha male: ♂ at (9,1), α at (10,1)", gx.tile(9, 1) == MALE and gx.tile(10, 1) == 0xDE, (hex(gx.tile(9, 1)), hex(gx.tile(10, 1))))
set_enemy(dvs=(0x7F, 0xFF))   # female alpha of a 50 % species: Attack DV 7
redraw("alpha_female")
check("alpha female: ♀ at (9,1), α at (10,1)", gx.tile(9, 1) == FEMALE and gx.tile(10, 1) == 0xDE, (hex(gx.tile(9, 1)), hex(gx.tile(10, 1))))
set_enemy(status=STATUS["SOM"], level=25)
redraw("alpha_status")
check("alpha with a status: SOM, ♀, α side by side", gx.screen_text(6, 1, 3) == "SOM" and gx.tile(9, 1) == FEMALE and gx.tile(10, 1) == 0xDE)
gx.w8("wCurOpponent", C("RATTATA"))
redraw()
check("not an alpha (trainer / static): no α", gx.tile(10, 1) != 0xDE, hex(gx.tile(10, 1)))

gx.run_away()
gx.settle()
gx.close()
print("ALL OK" if ok else "FAILURES")
