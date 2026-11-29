"""B6.2: alphas have a gender (a female alpha gets the highest female Attack DV).
Unit part (RollAlphaDVs, IsAlphaWildMon, no battle):
  - Defense, Speed and Special DVs are 15; the Attack DV is 15 (male, genderless, GENDER_F0) or the
    species' female maximum ((threshold - 15) >> 4: 1, 3, 7, 11, 14 for 12.5 / 25 / 50 / 75 / 100 %);
  - the gender follows the species' ratio (loose statistics), always female for GENDER_F100;
  - IsAlphaWildMon accepts those DVs and only those (not a lower Attack DV, not Defense 14...).
Battle part: random encounters with the alpha roll and the gender roll forced: the DVs, the HUD
gender at (9,1) next to the α at (10,1), the caught Pokémon keeps its gender."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b62_alpha_gender", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


F0, F100, UNKNOWN = C("GENDER_F0", "GENDER_F100", "GENDER_UNKNOWN")
UNKNOWN &= 0xFF
BANK, BASE = gx.sym["BaseGender"]


def threshold(species):
    gx.w8("wPokedexNum", species)
    gx.call("IndexToPokedex")
    return gx.pb.memory[BANK, BASE + gx.r8("wPokedexNum") - 1]


def female_max(t):
    return None if t in (F0, UNKNOWN) else (t - 15) >> 4


def is_alpha(species, dvs, battle=1):
    gx.w8("wIsInBattle", battle)
    gx.w8("wCurOpponent", 0)  # (a static encounter is checked by a5_alpha: a non-zero value here would start a battle)
    gx.w8("wEnemyMonSpecies2", species)
    gx.w8("wEnemyMonDVs", dvs >> 8)
    gx.w8("wEnemyMonDVs", dvs & 0xFF, 1)
    r = gx.call("IsAlphaWildMon")
    gx.w8("wIsInBattle", 0)
    return bool(r["F"] & 0x10)


def gender_of(species, dvs):
    gx.w8("wBuffer", dvs >> 8)
    gx.w8("wBuffer", dvs & 0xFF, 1)
    r = gx.call("GetGender", {"A": species, "HL": gx.addr("wBuffer")})
    return "none" if r["F"] & 0x10 else ("female" if r["F"] & 0x80 else "male")


def roll(species):
    gx.w8("wEnemyMonSpecies2", species)
    gx.call("RollAlphaDVs")
    return gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)


# ---------------------------------------------------------------- unit: the DVs
classes = {"BULBASAUR": 0x1F, "PIKACHU": 0x7F, "CLEFAIRY": 0xBF, "CHANSEY": F100, "TAUROS": F0, "MAGNEMITE": UNKNOWN}
allowed = {}
for sp, t in classes.items():
    idx = C(sp)
    check(f"{sp} threshold {t:#04x}", threshold(idx) == t, hex(threshold(idx)))
    fm = female_max(t)
    good = {15} if fm is None else ({fm} if t == F100 else {15, fm})
    females = 0
    bad = []
    for _ in range(80):
        dvs = roll(idx)
        atk = dvs >> 12
        if dvs & 0x0FFF != 0x0FFF or atk not in good:
            bad.append(hex(dvs))
        females += gender_of(idx, dvs) == "female"
    check(f"{sp}: Defense / Speed / Special 15, Attack in {sorted(good)}", not bad, bad[:3])
    expect = {F0: (0, 0), UNKNOWN: (0, 0), F100: (80, 80), 0x1F: (1, 30), 0x7F: (20, 60), 0xBF: (40, 78)}[t]
    check(f"{sp}: {females} females out of 80 (expected {expect[0]}-{expect[1]})", expect[0] <= females <= expect[1])
    # IsAlphaWildMon: exactly the alpha DVs
    check(f"{sp}: alpha DVs recognized", all(is_alpha(idx, 0xFFFF if a == 15 else a << 12 | 0x0FFF) for a in good))
    if fm is not None:
        check(f"{sp}: a lower Attack DV is not an alpha", fm == 0 or not is_alpha(idx, (fm - 1) << 12 | 0x0FFF))
    else:
        check(f"{sp}: no female maximum: Attack DV 7 is not an alpha", not is_alpha(idx, 0x7FFF))
    check(f"{sp}: Defense 14 / Speed 14 / Special 14 are not alphas",
          not is_alpha(idx, 0xFFFE) and not is_alpha(idx, 0xFFEF) and not is_alpha(idx, 0xFEFF))
    check(f"{sp}: not an alpha outside a wild battle", not is_alpha(idx, 0xFFFF, battle=0))

# every species, once: the DVs are valid and the gender follows the table
bad = []
for dex_idx in range(1, C("NUM_POKEMON_INDEXES") + 1):
    t = threshold(dex_idx)
    gx.w8("wPokedexNum", dex_idx)
    gx.call("IndexToPokedex")
    if gx.r8("wPokedexNum") == 0:
        continue
    dvs = roll(dex_idx)
    fm = female_max(t)
    if dvs & 0x0FFF != 0x0FFF or (dvs >> 12) not in ({15} if fm is None else {15, fm}):
        bad.append((dex_idx, hex(dvs)))
    if t == F100 and gender_of(dex_idx, dvs) != "female":
        bad.append((dex_idx, "F100 not female"))
    if t in (F0,) and gender_of(dex_idx, dvs) != "male":
        bad.append((dex_idx, "F0 not male"))
check("every species: valid alpha DVs, F100 always female, F0 always male", not bad, bad[:5])

# ---------------------------------------------------------------- battle: forced alpha and gender rolls
MENU = "HandleMenuInput"
gx.watch(MENU, "GainExperience")
force = {"alpha": None, "gender": None}


def on_alpha_roll(_):
    if force["alpha"] is not None:
        gx.pb.register_file.A = force["alpha"]


bank, addr = gx.sym["RollAlphaEncounter.roll"]
gx.pb.hook_register(bank, addr, on_alpha_roll, None)
# RollAlphaDVs draws the gender with Random: 0 -> female (below every threshold), 255 -> male
rf = gx.pb.register_file
lo, hi = gx.sym["RollAlphaDVs"][1], gx.sym["FemaleAlphaAttackDV"][1]


def on_random(_):
    sp = rf.SP
    ret = gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8
    if force["gender"] is not None and lo <= ret < hi:
        rf.A = force["gender"]
        rf.PC = ret
        rf.SP = sp + 2


gx.pb.hook_register(0, gx.sym["Random"][1], on_random, None)

gx.encounters = False
x, y = gx.warp_door(0, "MT_MOON_1F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.walk_to(14, 33)


def encounter():
    gx.encounters = False
    gx.walk_to(14, 33)
    gx.encounters = True
    for i in range(60):
        gx.w8("wGrassRate", 255)
        gx.w8("wRepelRemainingSteps", 0)
        gx.step("down" if i % 2 == 0 else "up")
        if gx.in_battle():
            break
    gx.encounters = False
    assert gx.in_battle(), "no encounter"
    gx.until(lambda: "apparaît" in gx.screen_text(1, 16, 18), None, max_frames=1500)
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
    assert gx.battle_menu()


gx.caption = "Alpha genders"
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
ball = gx.give_item("MASTER_BALL", 10)
for want, label in ((0, "female"), (255, "male")):
    force.update(alpha=0, gender=want)
    encounter()
    species = gx.r8("wEnemyMonSpecies2")
    dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
    t = threshold(species)
    expect_female = t == F100 or (want == 0 and t not in (F0, UNKNOWN))
    expect = "none" if t == UNKNOWN else ("female" if expect_female else "male")
    got = gender_of(species, dvs)
    mark = {0xEF: "male", 0xF5: "female"}.get(gx.tile(9, 1), "none")
    name = gx.species.get(species, "?")
    gx.snap(f"alpha_{label}_{name.lower()}")
    check(f"forced {label} roll: {name} ({t:#04x}) DVs {dvs:#06x} are a {expect} alpha", got == expect,
          (got, hex(dvs)))
    check(f"HUD: gender mark {mark} at (9,1), α at (10,1)", mark == expect and gx.tile(10, 1) == 0xDE,
          (hex(gx.tile(9, 1)), hex(gx.tile(10, 1))))
    # catch it with a Master Ball: the party Pokémon keeps the DVs, so the gender
    gx.press("down", after=10)
    gx.press("a")
    gx.watch("DisplayListMenuID")
    gx.until_called("DisplayListMenuID", None, max_frames=600)
    gx.tick(20)
    gx.list_select(ball)
    gx.press("a")
    gx.a_until(lambda: not gx.in_battle(), 60, gap=30)
    gx.settle()
    n = gx.r8("wPartyCount")
    pdv = gx.r8("wPartyMon1DVs", (n - 1) * 44) << 8 | gx.r8("wPartyMon1DVs", (n - 1) * 44 + 1)
    check(f"caught: DVs kept ({pdv:#06x}), gender {gender_of(species, pdv)}", pdv == dvs and gender_of(species, pdv) == expect,
          f"party {n}")
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)

gx.close()
print("ALL OK" if ok else "FAILURES")
