"""5: alpha Pokémon (video). Random encounters in Mt. Moon with the alpha roll
forced: "Un X ALPHA apparaît!", α in the HUD, 5 levels higher, Defense / Speed / Special DVs 15
and Attack DV 15 or the species' female maximum (B6.2), deeper cry, x1.5 exp (one more
BoostExp than a plain encounter), caught with its DVs. A plain roll and a static encounter
(even with $ffff left in wEnemyMonDVs) stay plain."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("a5_alpha", video=True)
gx.boot_debug()
C = gx.const
MENU, LIST = "HandleMenuInput", "DisplayListMenuID"
gx.watch(MENU, LIST, "BoostExp", "GainExperience")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


force = {"a": None}
rolled = {}


def on_roll(_):
    rolled["level"] = gx.r8("wCurEnemyLevel")
    if force["a"] is not None:
        gx.pb.register_file.A = force["a"]


bank, addr = gx.sym["RollAlphaEncounter.roll"]
gx.pb.hook_register(bank, addr, on_roll, None)
cries = []


def on_cry(_):
    cries.append((gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8, gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8,
                  gx.pb.register_file.D << 8 | gx.pb.register_file.E))


bank, addr = gx.sym["_PlayCry"]
gx.pb.hook_register(bank, addr, on_cry, None)


def female_max(species):
    """highest Attack DV that is female with Speed DV 15 (None: no female / genderless)"""
    gx.w8("wPokedexNum", species)
    gx.call("IndexToPokedex")
    t = gx.pb.memory[gx.sym["BaseGender"][0], gx.sym["BaseGender"][1] + gx.r8("wPokedexNum") - 1]
    return None if t in (0, 0xFF) else (t - 15) >> 4


def cry_header(species):
    """(cry, pitch, length) of PokemonCries for a species (indexed by Pokédex number)."""
    gx.w8("wPokedexNum", species)
    gx.call("IndexToPokedex")
    n = gx.r8("wPokedexNum") - 1
    b, a = gx.sym["PokemonCries"]
    w = [gx.pb.memory[b, a + 6 * n + i] for i in range(6)]
    return w[0] | w[1] << 8, w[2] | w[3] << 8, w[4] | w[5] << 8


# Mt. Moon 1F (encounters anywhere in caves), every step an encounter
gx.encounters = False
x, y = gx.warp_door(0, "MT_MOON_1F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.walk_to(14, 33)


def encounter(a_value):
    force["a"] = a_value
    gx.encounters = False
    gx.walk_to(14, 33)
    gx.encounters = True
    for i in range(60):
        gx.w8("wGrassRate", 255)
        gx.w8("wRepelRemainingSteps", 0)
        gx.step("down" if i % 2 == 0 else "up")    # (14, 33) <-> (14, 34)
        if gx.in_battle():
            break
    gx.encounters = False
    assert gx.in_battle(), "no encounter"
    gx.until(lambda: "apparaît" in gx.screen_text(1, 16, 18), None, max_frames=1500)
    gx.tick(10)
    return gx.screen_text(1, 14, 18).rstrip(), gx.screen_text(1, 16, 17).rstrip()


# ---------------------------------------------------------------- alpha
gx.caption = "Alpha encounter"
cries.clear()
text = encounter(0)
species = gx.r8("wEnemyMonSpecies2")
name = gx.species.get(species, "?")
check("intro text", text[0].startswith("Un ") and text[1] == "ALPHA apparaît!", text)
gx.snap("alpha_intro")
check("5 levels higher", gx.r8("wEnemyMonLevel") == min(100, rolled["level"] + 5),
      f"{rolled['level']} -> {gx.r8('wEnemyMonLevel')}")
dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
alpha_dvs = dvs
check("alpha DVs: Defense, Speed, Special 15, Attack 15 or the female maximum", dvs & 0x0FFF == 0x0FFF and dvs >> 12 in (15, female_max(species)),
      f"{dvs:#06x} {name}")
cry, pitch, length = cry_header(species)
got = cries[0] if cries else None
exp = ((pitch - 0x10) & 0xFFFF, length + length // 8, cry)
check(f"deeper cry for {name}", got == exp, f"got {got}, header {(pitch, length)} -> {exp}")
alpha = gx.call("IsAlphaWildMon")
check("IsAlphaWildMon in battle", alpha["F"] & 0x10, alpha["F"])
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
gx.snap("alpha_battle")
check("α mark in the enemy HUD", gx.tile(10, 1) == 0xDE, hex(gx.tile(10, 1)))
boost0, gains0 = gx.hits["BoostExp"], gx.hits["GainExperience"]
gx.win_battle()
alpha_boosts = gx.hits["BoostExp"] - boost0

# ---------------------------------------------------------------- plain
gx.caption = "Plain encounter"
text = encounter(255)
check("plain intro text", text[0].startswith("Un "), text)
dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
plain = gx.call("IsAlphaWildMon")
check("plain: not an alpha", not plain["F"] & 0x10 and dvs != 0xFFFF, hex(dvs))
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
check("no α mark for a plain mon", gx.tile(10, 1) != 0xDE, hex(gx.tile(10, 1)))
boost0 = gx.hits["BoostExp"]
gx.win_battle()
plain_boosts = gx.hits["BoostExp"] - boost0
check("alpha gives one more x1.5 exp boost", alpha_boosts == plain_boosts + 1,
      f"BoostExp calls: alpha {alpha_boosts}, plain {plain_boosts}")

# ---------------------------------------------------------------- caught alpha
gx.caption = "Catching an alpha"
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
ball = gx.give_item("MASTER_BALL")
encounter(0)
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
assert gx.battle_menu()
caught_expected = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
gx.press("down", after=10)                         # ITEM
gx.press("a")
gx.until_called(LIST, None, max_frames=600)
gx.tick(20)
gx.list_select(ball)
gx.press("a")
gx.a_until(lambda: not gx.in_battle(), 60, gap=30)
gx.settle()
caught = gx.r8("wPartyMon1DVs", 5 * 44) << 8 | gx.r8("wPartyMon1DVs", 5 * 44 + 1)
check("caught alpha keeps its DVs", gx.r8("wPartyCount") == 6 and caught == caught_expected,
      f"party {gx.r8('wPartyCount')}, DVs {hex(caught)}, in battle {hex(caught_expected)}")

# ---------------------------------------------------------------- static
gx.caption = "Static encounter"
gx.w8("wEnemyMonDVs", 0xFF)
gx.w8("wEnemyMonDVs", 0xFF, 1)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
gx.until(lambda: "apparaît" in gx.screen_text(1, 16, 18), None, max_frames=1500)
gx.tick(10)
dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
check("static encounter never alpha", gx.screen_text(1, 16, 17) == "sauvage apparaît!" and dvs != 0xFFFF,
      f"{gx.screen_text(1, 16, 18).rstrip()} {hex(dvs)}")
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
gx.run_away()
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
