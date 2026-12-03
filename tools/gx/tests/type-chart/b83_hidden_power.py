"""B8.3 Hidden Power (PUISS. CACHEE): the data, the type for every DV pair (player and enemy, the
loaders), the damage against an independent copy of the formula and of the type chart (MODERN and
GEN 1 rules), the FIGHT menu (type, category, power, effectiveness mark), the trainer AI and the
smart AI seeing the right type, real battles (player, wild foe, a trainer with the fixed DVs
$98 / $88), Mirror Move.

Type = ((Atk DV & 3) << 2) | (Def DV & 3), an index into Crystal's 16 types, power 60, 100 %,
15 PP, Special in the split. Hidden Power is taught by the Move Tutor: see b83b_hidden_power_tutor.py."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b83_hidden_power")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
C = gx.const
HP_ = C("HIDDEN_POWER")
GEN1 = C("BIT_GEN1_BATTLE_RULES")
gx.watch("DisplayBattleMenu", "HandleMenuInput")

# Crystal's order (independent copy of the table: the ROM's is checked against it)
TYPES = ["FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL",
         "FIRE", "WATER", "GRASS", "ELECTRIC", "PSYCHIC_TYPE", "ICE", "DRAGON", "DARK"]
TYPE_FR = {"FIGHTING": "COMBAT", "FLYING": "VOL", "POISON": "POISON", "GROUND": "SOL", "ROCK": "ROCHE",
           "BUG": "INSECTE", "GHOST": "SPECTRE", "STEEL": "ACIER", "FIRE": "FEU", "WATER": "EAU",
           "GRASS": "PLANTE", "ELECTRIC": "ELECTRIK", "PSYCHIC_TYPE": "PSY", "ICE": "GLACE",
           "DRAGON": "DRAGON", "DARK": "TENEBRES", "NORMAL": "NORMAL"}
# Gen 1 rules: physical or special by type; with them GHOST and FAIRY are special too (>= SPECIAL)
SPECIAL_GEN1 = {"FIRE", "WATER", "GRASS", "ELECTRIC", "PSYCHIC_TYPE", "ICE", "DRAGON", "GHOST"}


def hp_type(atk_dv, def_dv):
    return TYPES[((atk_dv & 3) << 2) | (def_dv & 3)]


def dv_bytes(type_name, junk=0):
    """DVs (Atk / Def byte, Spd / Spc byte) giving `type_name`; the high bits of both DVs are free."""
    i = TYPES.index(type_name)
    atk, dfn = (i >> 2) | (junk & 12), (i & 3) | ((junk >> 2) & 12)
    return atk << 4 | dfn, 0x88


def set_dvs(side, type_name, junk=0):
    b0, b1 = dv_bytes(type_name, junk)
    gx.w8("wEnemyMonDVs" if side == "enemy" else "wBattleMonDVs", b0)
    gx.w8("wEnemyMonDVs" if side == "enemy" else "wBattleMonDVs", b1, 1)


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def damage(level, power, atk, dfn):
    return min((2 * level // 5 + 2) * power * atk // dfn // 50, 997) + 2


# ---------------------------------------------------------------- the data
check("Hidden Power follows Frustration ($C0); NUM_ATTACKS is $C5 since B9.12 (five moves after it)",
      (C("FRUSTRATION"), HP_, C("NUM_ATTACKS")) == (0xBF, 0xC0, 0xC5), (C("FRUSTRATION"), HP_, C("NUM_ATTACKS")))
bank, base = gx.sym["Moves"]
d = [gx.pb.memory[bank, base + (HP_ - 1) * 6 + i] for i in range(6)]
check("animation byte = move id", d[0] == HP_, d[0])
check("no additional effect", d[1] == C("NO_ADDITIONAL_EFFECT"), d[1])
check("power 60 (fixed: Gen 6+)", d[2] == 60, d[2])
check("table type Normal (the real one is set at load time)", d[3] == C("NORMAL"), d[3])
check("accuracy 100 %", d[4] == 255, d[4])
check("PP 15", d[5] == 15, d[5])
gx.screen_text(0, 0)  # builds the charmap


def move_name(mid):
    b, a = gx.sym["MoveNames"]
    i = 0
    for _ in range(mid - 1):
        while gx.pb.memory[b, a + i] != 0x50:
            i += 1
        i += 1
    out = ""
    while gx.pb.memory[b, a + i] != 0x50:
        out += gx._chars.get(gx.pb.memory[b, a + i], "?")
        i += 1
    return out


check("French name PUISS. CACHEE (13 letters)", move_name(HP_) == "PUISS. CACHEE", move_name(HP_))
check("the name before is FRUSTRATION", move_name(C("FRUSTRATION")) == "FRUSTRATION", move_name(C("FRUSTRATION")))
abank, aaddr = gx.sym["AttackAnimationPointers"]
anim = lambda mid: gx.pb.memory[abank, aaddr + (mid - 1) * 2] | gx.pb.memory[abank, aaddr + (mid - 1) * 2 + 1] << 8
check("animation = Conversion's (orbs and flashes)", anim(HP_) == anim(C("CONVERSION")), hex(anim(HP_)))
check("the animations after the moves moved by one, then by five more (SHOWPIC_ANIM is $C6 since B9.12)", C("SHOWPIC_ANIM") == 0xC6, hex(C("SHOWPIC_ANIM")))
sbank, saddr = gx.sym["SpecialMoveFlags"]
bit = gx.pb.memory[sbank, saddr + (HP_ - 1) // 8] >> ((HP_ - 1) % 8) & 1
check("Special in the split table (bit 191)", bit == 1, bit)
check("the flag table has 25 bytes (24 until B9.12)", (C("NUM_ATTACKS") + 7) // 8 == 25)
tb, ta = gx.sym["HiddenPowerTypes"]
rom_types = [gx.pb.memory[tb, ta + i] for i in range(16)]
check("the ROM's 16-entry type table is Crystal's, with this game's constants",
      rom_types == [C(t) for t in TYPES], rom_types)
check("no entry is Normal or Bird (the table type NORMAL and the unused ??? type)",
      C("NORMAL") not in rom_types and C("BIRD") not in rom_types)


# ---------------------------------------------------------------- the type, every DV pair
def run_set_power(side, atk_dv, def_dv):
    """SetHappinessMovePower with Hidden Power in the loaded move of `side`; the other side's
    DVs and move bytes are left alone (they must not change). Returns (type, power, other type)."""
    enemy = side == "enemy"
    own = "wEnemyMon" if enemy else "wBattleMon"
    other = "wBattleMon" if enemy else "wEnemyMon"
    gx.w8(own + "DVs", atk_dv << 4 | def_dv)
    gx.w8(own + "DVs", 0x77, 1)
    gx.w8(other + "DVs", 0x55)                      # the other side's DVs would give another type
    gx.w8(other + "DVs", 0x55, 1)
    for w in ("wPlayerMove", "wEnemyMove"):
        for i, v in enumerate((HP_, C("NO_ADDITIONAL_EFFECT"), 60, C("NORMAL"), 255, 15)):
            gx.w8(w + "Num", v, i)
    gx.w8("wPlayerMoveNum", 0 if enemy else HP_)
    gx.w8("wEnemyMoveNum", HP_ if enemy else 0)
    gx.w8("hWhoseTurn", 1 if enemy else 0)
    gx.call("SetHappinessMovePower")
    mine, theirs = ("wEnemyMove", "wPlayerMove") if enemy else ("wPlayerMove", "wEnemyMove")
    return gx.r8(mine + "Type"), gx.r8(mine + "Power"), gx.r8(theirs + "Type")


bad = []
for side in ("player", "enemy"):
    for a in range(16):
        for dv in range(16):
            t, p, other = run_set_power(side, a, dv)
            if t != C(hp_type(a, dv)) or p != 60 or other != C("NORMAL"):
                bad.append((side, a, dv, t, p, other))
check("all 256 (Atk, Def) DV pairs, both sides: Crystal's type, power 60, other side untouched",
      not bad, bad[:5] or "512 calls")
by_pair = {}
for a in range(4):
    for dv in range(4):
        by_pair[(a, dv)] = hp_type(a, dv)
check("the 16 (Atk & 3, Def & 3) pairs give 16 different types", len(set(by_pair.values())) == 16)
for (a, dv), want in ((0, 0), "FIGHTING"), ((0, 3), "GROUND"), ((1, 0), "ROCK"), ((3, 3), "DARK"), ((2, 0), "FIRE"):
    check(f"Atk&3={a} Def&3={dv} is {want}", hp_type(a, dv) == want)
# other moves are untouched, with the DVs of a Hidden Power mon
gx.w8("wBattleMonDVs", 0x33)
gx.w8("wBattleMonDVs", 0x33, 1)
for move in (C("TACKLE"), C("FRUSTRATION"), C("ZEN_HEADBUTT"), C("STRUGGLE")):
    gx.w8("wPlayerMoveNum", move)
    gx.w8("wPlayerMoveType", C("WATER"))
    gx.w8("hWhoseTurn", 0)
    gx.call("SetHappinessMovePower")
    check(f"move ${move:02x}: type kept", gx.r8("wPlayerMoveType") == C("WATER"))

# the loaders: GetCurrentMove (the FIGHT menu, each turn) and ReloadMoveData (Mirror Move, Metronome)
for side in ("player", "enemy"):
    for t in ("FIGHTING", "FIRE", "DARK", "GHOST"):
        enemy = side == "enemy"
        set_dvs("player", "GRASS" if enemy else t)
        set_dvs("enemy", t if enemy else "GRASS")
        gx.w8("hWhoseTurn", 1 if enemy else 0)
        gx.w8("wEnemySelectedMove" if enemy else "wPlayerSelectedMove", HP_)
        gx.call("GetCurrentMove")
        pre = "wEnemyMove" if enemy else "wPlayerMove"
        got = [gx.r8(pre + "Num", i) for i in range(6)]
        check(f"GetCurrentMove {side}: {t}", got == [HP_, C("NO_ADDITIONAL_EFFECT"), 60, C(t), 255, 15], got)
        buf = "".join(gx._chars.get(gx.r8("wStringBuffer", i), "?") for i in range(13))
        check(f"GetCurrentMove {side}: the name is PUISS. CACHEE", buf == "PUISS. CACHEE", buf)
gx.w8("hWhoseTurn", 0)
set_dvs("player", "ICE")
set_dvs("enemy", "STEEL")
for side, buf, want in (("player", "wPlayerMoveNum", "ICE"), ("enemy", "wEnemyMoveNum", "STEEL")):
    gx.w8("hWhoseTurn", 1 if side == "enemy" else 0)
    gx.w8("wPlayerMonNumber", 0)
    gx.w8("wEnemyMonPartyPos", 0)
    gx.call("ReloadMoveData", {"A": HP_, "D": gx.addr(buf) >> 8, "E": gx.addr(buf) & 0xFF})
    typ = gx.r8("wEnemyMoveType" if side == "enemy" else "wPlayerMoveType")
    check(f"ReloadMoveData {side} (Mirror Move / Metronome): the copier's own type ({want})", typ == C(want), typ)
gx.w8("hWhoseTurn", 0)

# ---------------------------------------------------------------- the helpers of the other callers
for side in range(16):
    gx.w8("wBattleMonMoves", C("TACKLE"))
    gx.w8("wBattleMonMoves", HP_, 1)
    set_dvs("player", TYPES[side])
    r = gx.call("HiddenPowerMarkType", {"D": C("NORMAL"), "E": 1})
    r0 = gx.call("HiddenPowerMarkType", {"D": C("NORMAL"), "E": 0})
    if r["D"] != C(TYPES[side]) or r["E"] != 1 or r0["D"] != C("NORMAL"):
        check("HiddenPowerMarkType", False, (side, r["D"], r0["D"]))
        break
else:
    check("HiddenPowerMarkType: d = the DVs' type for the slot of Hidden Power, e kept; other slots unchanged", True)
set_dvs("enemy", "WATER")
gx.w8("wEnemyMoveNum", HP_)
gx.w8("wEnemyMoveType", C("NORMAL"))
gx.call("HiddenPowerEnemyMove")
check("HiddenPowerEnemyMove: wEnemyMoveType = the enemy DVs' type", gx.r8("wEnemyMoveType") == C("WATER"))
gx.w8("wEnemyMoveNum", C("TACKLE"))
gx.w8("wEnemyMoveType", C("POISON"))
gx.call("HiddenPowerEnemyMove")
check("HiddenPowerEnemyMove: other moves keep their type", gx.r8("wEnemyMoveType") == C("POISON"))

# ---------------------------------------------------------------- the trainer AI (move choice)
gx.w8("wTrainerClass", C("LANCE"))


def ai_setup(moves, foe_types, dv_type, modern=True):
    gx.set_bit("wOptions2", GEN1, not modern)
    for i in range(4):
        gx.w8("wEnemyMonMoves", C(moves[i]) if i < len(moves) else 0, i)
    gx.w8("wBattleMonType1", C(foe_types[0]))
    gx.w8("wBattleMonType2", C(foe_types[-1]))
    gx.w8("wBattleMonStatus", 0)
    for name in ("wPlayerBattleStatus1", "wPlayerBattleStatus2", "wPlayerBattleStatus3", "wEnemyBattleStatus1",
                 "wEnemyBattleStatus2", "wEnemyBattleStatus3", "wEnemyDisabledMove", "wAILayer2Encouragement"):
        gx.w8(name, 0)
    for i in range(7):
        gx.w8("wEnemyMonStatMods", 7, i)
        gx.w8("wPlayerMonStatMods", 7, i)
    gx.w16("wEnemyMonHP", 200)
    gx.w16("wEnemyMonMaxHP", 200)
    gx.w16("wEnemyMonSpeed", 100)
    gx.w16("wBattleMonSpeed", 50)
    set_dvs("enemy", dv_type)


ALL = {C(m): m for m in ("HIDDEN_POWER", "SLAM", "TACKLE", "EARTHQUAKE", "ICE_BEAM")}


def ai_choice():
    r = gx.call("AIEnemyTrainerChooseMoves")
    hl = r["HL"]
    return sorted(ALL.get(gx.r8(hl, i), hex(gx.r8(hl, i))) for i in range(4) if gx.r8(hl, i))


for name, dv_type, foe, want in (
        ("Ice vs Dragon / Flying (4x): Hidden Power alone", "ICE", ("DRAGON", "FLYING"), ["HIDDEN_POWER"]),
        ("Fighting vs Dragon / Flying (0.5x): Slam", "FIGHTING", ("DRAGON", "FLYING"), ["SLAM"]),
        ("Ground vs Flying (no effect): Slam", "GROUND", ("FLYING", "FLYING"), ["SLAM"]),
        ("Ground vs Rock (2x): Hidden Power alone", "GROUND", ("ROCK", "ROCK"), ["HIDDEN_POWER"])):
    ai_setup(["HIDDEN_POWER", "SLAM"], foe, dv_type)
    got = ai_choice()
    check("trainer AI: " + name, got == want, got)
# the table's Normal would make it a neutral move everywhere: both cases of the AI need the DVs
ai_setup(["HIDDEN_POWER", "SLAM"], ("DRAGON", "FLYING"), "ICE")
gx.w8("wEnemyMonDVs", 0x00)                          # Fighting-ish DVs: the same call now picks Slam
check("trainer AI: the DVs of the enemy mon decide (same moves, other DVs)", ai_choice() == ["SLAM"], ai_choice())

# ---------------------------------------------------------------- the smart AI (rating of party mons)
GX_PARTY_DV = "wEnemyMon1DVs"
for dv_type, foe, want_offense in (("ICE", ("DRAGON", "FLYING"), 40), ("FIGHTING", ("DRAGON", "FLYING"), 5),
                                   ("GROUND", ("FLYING", "FLYING"), 0), ("WATER", ("FIRE", "ROCK"), 40)):
    base_addr = gx.addr("wEnemyMon1")
    gx.w8("wEnemyMon1", C("DRAGONITE"))
    gx.w16("wEnemyMon1HP", 100)
    for i in range(4):
        gx.w8("wEnemyMon1Moves", HP_ if i == 0 else 0, i)
    gx.w8("wEnemyMon1Type1", C("DRAGON"))
    gx.w8("wEnemyMon1Type2", C("DRAGON"))
    b0, b1 = dv_bytes(dv_type)
    gx.w8(GX_PARTY_DV, b0)
    gx.w8(GX_PARTY_DV, b1, 1)
    gx.w8("wBattleMonType1", C(foe[0]))
    gx.w8("wBattleMonType2", C(foe[-1]))
    gx.call("SmartAIRateMon", {"HL": base_addr})
    got = gx.r8("wBuffer", 3)
    check(f"smart AI: Hidden Power ({dv_type}) vs {'/'.join(foe)}: offense {want_offense}", got == want_offense, got)

# ---------------------------------------------------------------- damage: unit, exact
STATS = dict(a_atk=150, a_def=100, a_spc=120, a_spdef=70, d_atk=130, d_def=90, d_spc=110, d_spdef=80)
# attacker types, defender types, multipliers of the Gen 6+ chart (written by hand from the games)
CASES = [
    ("Fire vs Grass", "FIRE", ("PSYCHIC_TYPE",) * 2, ("GRASS",) * 2, [20]),
    ("Rock vs Fire / Flying", "ROCK", ("PSYCHIC_TYPE",) * 2, ("FIRE", "FLYING"), [20, 20]),
    ("Water with STAB vs Normal", "WATER", ("WATER",) * 2, ("NORMAL",) * 2, []),
    ("Fighting with STAB vs Normal / Rock", "FIGHTING", ("FIGHTING", "NORMAL"), ("NORMAL", "ROCK"), [20, 20]),
    ("Grass vs Water / Ground", "GRASS", ("PSYCHIC_TYPE",) * 2, ("WATER", "GROUND"), [20, 20]),
    ("Dark vs Psychic", "DARK", ("PSYCHIC_TYPE",) * 2, ("PSYCHIC_TYPE",) * 2, [20]),
    ("Ground vs Flying (no effect)", "GROUND", ("PSYCHIC_TYPE",) * 2, ("FLYING",) * 2, [0]),
    ("Electric with STAB vs Water", "ELECTRIC", ("ELECTRIC",) * 2, ("WATER",) * 2, [20]),
]
NO_REFLECT = ("wPlayerBattleStatus3", "wEnemyBattleStatus3", "wPlayerBattleStatus1", "wEnemyBattleStatus1")


def model(dv_type, atk_types, def_types, mults, modern, side):
    """Expected wDamage after GetDamageVars, CalculateDamage and AdjustDamageForMoveType: level 100,
    power 60, no critical hit, no stat stage."""
    special = modern or dv_type in SPECIAL_GEN1
    s = STATS
    if side == "player":
        atk = s["a_spc"] if special else s["a_atk"]
        dfn = (s["d_spdef"] if modern else s["d_spc"]) if special else s["d_def"]
    else:
        atk = s["d_spc"] if special else s["d_atk"]
        dfn = (s["a_spdef"] if modern else s["a_spc"]) if special else s["a_def"]
    dmg = damage(100, 60, atk, dfn)
    if dv_type in atk_types:
        dmg += dmg // 2
    for m in mults:
        dmg = dmg * m // 10
    return dmg


def unit_damage(side, dv_type, atk_types, def_types, modern):
    enemy = side == "enemy"
    gx.set_bit("wOptions2", GEN1, not modern)
    # attacker = `side`; the player's / the enemy's mon in the same slot names
    A, D = ("wEnemyMon", "wBattleMon") if enemy else ("wBattleMon", "wEnemyMon")
    s = STATS
    gx.w8(A + "Level", 100)
    gx.w8(D + "Level", 100)
    a_atk, a_def, a_spc, a_spd = ((s["d_atk"], s["d_def"], s["d_spc"], s["d_spdef"]) if enemy
                                  else (s["a_atk"], s["a_def"], s["a_spc"], s["a_spdef"]))
    d_atk, d_def, d_spc, d_spd = ((s["a_atk"], s["a_def"], s["a_spc"], s["a_spdef"]) if enemy
                                  else (s["d_atk"], s["d_def"], s["d_spc"], s["d_spdef"]))
    for pre, vals in ((A, (a_atk, a_def, a_spc, a_spd)), (D, (d_atk, d_def, d_spc, d_spd))):
        gx.w16(pre + "Attack", vals[0])
        gx.w16(pre + "Defense", vals[1])
        gx.w16(pre + "Special", vals[2])
        gx.w16(pre + "SpDef", vals[3])
    gx.w8(A + "Type1", C(atk_types[0]))
    gx.w8(A + "Type2", C(atk_types[-1]))
    gx.w8(D + "Type1", C(def_types[0]))
    gx.w8(D + "Type2", C(def_types[-1]))
    for n in NO_REFLECT:
        gx.w8(n, 0)
    gx.w8("wCriticalHitOrOHKO", 0)
    set_dvs(side, dv_type, junk=12 if dv_type in ("FIRE", "DARK") else 0)
    set_dvs("player" if enemy else "enemy", "GRASS" if dv_type != "GRASS" else "FIRE")
    gx.w8("hWhoseTurn", 1 if enemy else 0)
    gx.w8("wEnemySelectedMove" if enemy else "wPlayerSelectedMove", HP_)
    gx.call("GetCurrentMove")
    r = gx.call("GetDamageVarsForEnemyAttack" if enemy else "GetDamageVarsForPlayerAttack")
    gx.call("CalculateDamage", {k: r[k] for k in "BCDE"})
    gx.w8("wDamageMultipliers", 0)
    gx.call("AdjustDamageForMoveType")
    return gx.r16("wDamage")


for modern in (True, False):
    label = "MODERN" if modern else "GEN 1"
    for side in ("player", "enemy"):
        for name, dv_type, atk_types, def_types, mults in CASES:
            got = unit_damage(side, dv_type, atk_types, def_types, modern)
            want = model(dv_type, atk_types, def_types, mults, modern, side)
            check(f"{label} {side}: {name}: damage {want}", got == want, got)
gx.set_bit("wOptions2", GEN1, False)
gx.w8("hWhoseTurn", 0)

# ---------------------------------------------------------------- real battles
stub = gx.stub("CriticalHitTest")
stub.__enter__()
gx.w8("wCriticalHitOrOHKO", 0)


def set_stats(own_types, foe_types):
    s = STATS
    gx.w8("wBattleMonLevel", 100)
    gx.w8("wEnemyMonLevel", 100)
    for pre, vals in (("wBattleMon", (s["a_atk"], s["a_def"], s["a_spc"], s["a_spdef"])),
                      ("wEnemyMon", (s["d_atk"], s["d_def"], s["d_spc"], s["d_spdef"]))):
        gx.w16(pre + "Attack", vals[0])
        gx.w16(pre + "Defense", vals[1])
        gx.w16(pre + "Special", vals[2])
        gx.w16(pre + "SpDef", vals[3])
    gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
    gx.w16("wEnemyMonHP", 900)
    gx.w16("wEnemyMonMaxHP", 900)
    gx.w8("wBattleMonStatus", 0)
    gx.w8("wBattleMonType1", C(own_types[0]))
    gx.w8("wBattleMonType2", C(own_types[-1]))
    gx.w8("wEnemyMonType1", C(foe_types[0]))
    gx.w8("wEnemyMonType2", C(foe_types[-1]))


def start(modern, own_types, foe_types):
    gx.set_bit("wOptions2", GEN1, not modern)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", C("SNORLAX"))
    need(gx.battle_menu(), "no battle")
    gx.w8("wEnemyMonItem", 0)   # the wild RONFLEX holds RESTES since B9.5: it would heal
    gx.w8("wPlayerAbility", 0)   # RONFLEX has ISOGRAISSE since B9.8: it would halve Fire and Ice
    gx.w8("wEnemyAbility", 0)
    set_stats(own_types, foe_types)


def end():
    if gx.in_battle() and not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)


def pick(slot):
    for _ in range(8):
        if gx.r8("wCurrentMenuItem") == slot + 1:
            return
        gx.press("down", after=10)


def turn(slot=0):
    n = gx.hits["DisplayBattleMenu"]
    gx.press("a", after=10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    pick(slot)
    gx.press("a", after=10)
    gx.until(lambda: gx.hits["DisplayBattleMenu"] > n or not gx.in_battle(), max_frames=4000)
    if gx.in_battle():
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    return gx.in_battle()


def in_range(observed, expected):
    return expected * 217 // 255 <= observed <= expected


def moves_of(*ids):
    for i in range(4):
        gx.w8("wBattleMonMoves", ids[i] if i < len(ids) else 0, i)
        gx.w8("wBattleMonPP", 15 if i < len(ids) else 0, i)


# player's Hidden Power: the damage dealt, with the type of the DVs
for modern, dv_type, own, foe, mults in (
        (True, "FIRE", ("PSYCHIC_TYPE",) * 2, ("GRASS",) * 2, [20]),
        (True, "ROCK", ("PSYCHIC_TYPE",) * 2, ("FIRE", "FLYING"), [20, 20]),
        (False, "ROCK", ("PSYCHIC_TYPE",) * 2, ("FIRE", "FLYING"), [20, 20]),     # physical by type
        (False, "FIRE", ("FIRE",) * 2, ("GRASS",) * 2, [20])):                    # special by type, STAB
    label = "MODERN" if modern else "GEN 1"
    start(modern, own, foe)
    moves_of(HP_)
    set_dvs("player", dv_type)
    gx.w8("wEnemyMonStatus", 7)
    lost = 0
    for _ in range(6):
        set_stats(own, foe)
        gx.w8("wEnemyMonStatus", 7)
        hp0 = gx.r16("wEnemyMonHP")
        turn(0)
        lost = hp0 - gx.r16("wEnemyMonHP")
        if lost:
            break
    exp = model(dv_type, own, foe, mults, modern, "player")
    check(f"{label} battle: Hidden Power {dv_type} vs {'/'.join(foe)}: {lost} HP, expected {exp * 217 // 255}..{exp}",
          in_range(lost, exp), (lost, exp))
    check(f"{label} battle: wPlayerMoveType = {dv_type}", gx.r8("wPlayerMoveType") == C(dv_type), gx.r8("wPlayerMoveType"))
    end()

# the foe's Hidden Power (wild: its DVs are random: poke them), MODERN and GEN 1
for modern, dv_type, own, foe, mults in (
        (True, "WATER", ("FIRE",) * 2, ("NORMAL",) * 2, [20]),
        (False, "FIGHTING", ("NORMAL",) * 2, ("PSYCHIC_TYPE",) * 2, [20])):
    label = "MODERN" if modern else "GEN 1"
    start(modern, own, foe)
    set_dvs("enemy", dv_type)
    lost = 0
    for _ in range(6):
        set_stats(own, foe)
        gx.w8("wEnemyMonMoves", HP_)
        for i in (1, 2, 3):
            gx.w8("wEnemyMonMoves", 0, i)
        gx.w8("wEnemyMonPP", 15)
        gx.w8("wBattleMonStatus", 7)
        moves_of(C("TACKLE"))
        hp0 = gx.r16("wBattleMonHP")
        turn(0)
        lost = hp0 - gx.r16("wBattleMonHP")
        if lost:
            break
    exp = model(dv_type, foe, own, mults, modern, "enemy")
    check(f"{label} battle: the foe's Hidden Power {dv_type}: {lost} HP, expected {exp * 217 // 255}..{exp}",
          in_range(lost, exp), (lost, exp, gx.r8("wEnemyMoveType")))
    check(f"{label} battle: wEnemyMoveType = {dv_type}", gx.r8("wEnemyMoveType") == C(dv_type), gx.r8("wEnemyMoveType"))
    end()

# ---------------------------------------------------------------- the FIGHT menu
for modern in (True, False):
    label = "MODERN" if modern else "GEN 1"
    start(modern, ("PSYCHIC_TYPE",) * 2, ("GRASS",) * 2)
    moves_of(C("TACKLE"), HP_)
    set_dvs("player", "FIRE")
    gx.press("a", after=10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(20)
    pick(1)
    gx.tick(20)
    row = gx.screen_text(0, 10, 12)
    kind = "S"
    check(f"{label}: FIGHT menu on Hidden Power (Fire): category S, power 60, accuracy 100", row.startswith(f"│{kind} 60 100%"), row)
    check(f"{label}: FIGHT menu: the type is FEU", gx.screen_text(1, 9, 3) == "FEU", gx.screen_text(1, 9, 8))
    marks = [gx.screen_text(18, 13 + i, 1) for i in range(2)]
    check(f"{label}: effectiveness marks (Tackle neutral, Hidden Power Fire vs Grass '!')", marks == [" ", "!"], marks)
    gx.snap(f"fight_menu_{label.replace(' ', '').lower()}_fire")
    for dv_type in ("ROCK", "WATER", "STEEL", "DARK"):
        set_dvs("player", dv_type)
        gx.press("up", after=20)
        pick(1)
        gx.press("down", after=20)
        gx.press("up", after=20)
        gx.tick(10)
        cat = "S" if modern or dv_type in SPECIAL_GEN1 else "P"
        row = gx.screen_text(0, 10, 12)
        check(f"{label}: menu {dv_type}: type {TYPE_FR[dv_type]}, category {cat}",
              gx.screen_text(1, 9, len(TYPE_FR[dv_type])) == TYPE_FR[dv_type] and row.startswith(f"│{cat} 60 100%"),
              (gx.screen_text(1, 9, 9), row))
    gx.press("b", after=20)
    end()

# a mark against a Steel foe: Hidden Power Fire is super effective ("!"), Ground resisted... Hidden Power
# Water against a Water foe is not very effective ("▼")
start(True, ("PSYCHIC_TYPE",) * 2, ("WATER",) * 2)
moves_of(HP_, HP_)
set_dvs("player", "WATER")
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
check("Hidden Power Water vs Water: the mark is the resisted one", gx.screen_text(18, 13, 1) == "▼", gx.screen_text(18, 13, 1))
gx.snap("fight_menu_water_resisted")
gx.press("b", after=20)
end()

# ---------------------------------------------------------------- Mirror Move copies it with the copier's DVs
start(True, ("PSYCHIC_TYPE",) * 2, ("NORMAL",) * 2)
moves_of(C("MIRROR_MOVE"))
set_dvs("player", "ICE")
set_dvs("enemy", "FIRE")
gx.w8("wEnemyMonMoves", HP_)
for i in (1, 2, 3):
    gx.w8("wEnemyMonMoves", 0, i)
gx.w8("wEnemyMonPP", 15)
gx.w8("wEnemyMonStatus", 0)
set_stats(("PSYCHIC_TYPE",) * 2, ("NORMAL",) * 2)
turn(0)                                                          # the foe moves first or second: Mirror Move fails or copies
used = gx.r8("wEnemyUsedMove")
check("the foe used Hidden Power", used == HP_, used)
check("... as a Fire move (its DVs)", gx.r8("wEnemyMoveType") == C("FIRE"), gx.r8("wEnemyMoveType"))
gx.w8("wEnemyMonStatus", 7)
moves_of(C("MIRROR_MOVE"))
gx.w8("wPlayerUsedMove", 0)
set_stats(("PSYCHIC_TYPE",) * 2, ("NORMAL",) * 2)
gx.w8("wEnemyMonStatus", 7)
gx.w8("wEnemyUsedMove", HP_)
turn(0)
check("Mirror Move copied it as an Ice move (the copier's DVs)", gx.r8("wPlayerMoveNum") == HP_ and
      gx.r8("wPlayerMoveType") == C("ICE"), (gx.r8("wPlayerMoveNum"), gx.r8("wPlayerMoveType")))
end()
stub.__exit__(None, None, None)

# ---------------------------------------------------------------- a trainer: the fixed DVs $98 / $88 = Rock
gx.caption = "trainer with fixed DVs"
x, y = gx.warp_door(0, "BRUNOS_ROOM", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(5, 3)
gx.press("up")
need(gx.a_until(gx.in_battle, 40, gap=20), "no battle with Bruno")
gx.wait_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 900)
need(gx.battle_menu(), "no battle menu")
dvs = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
check("a trainer's mon has the fixed DVs $98 / $88", dvs == (0x98, 0x88), [hex(v) for v in dvs])
check("... which make Hidden Power a Rock move (Atk 9 & 3 = 1, Def 8 & 3 = 0)", hp_type(0x9, 0x8) == "ROCK")
gx.snap("bruno_fixed_dvs")
with gx.stub("SwitchEnemyMon"), gx.stub("CriticalHitTest"):
    gx.w8("wEnemyMonMoves", HP_)
    for i in (1, 2, 3):
        gx.w8("wEnemyMonMoves", 0, i)
    gx.w8("wEnemyMonPP", 15)
    moves_of(C("GROWL"))
    gx.w8("wBattleMonType1", C("FIRE"))
    gx.w8("wBattleMonType2", C("FLYING"))
    gx.w8("wEnemyMonType1", C("NORMAL"))
    gx.w8("wEnemyMonType2", C("NORMAL"))
    s = STATS
    lost = 0
    for _ in range(6):
        gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
        gx.w16("wBattleMonDefense", s["a_def"])
        gx.w16("wBattleMonSpDef", s["a_spdef"])
        gx.w16("wBattleMonSpecial", s["a_spc"])
        gx.w16("wEnemyMonSpecial", s["d_spc"])
        gx.w8("wEnemyMonLevel", 100)
        gx.w8("wEnemyMonMoves", HP_)
        gx.w8("wEnemyMonPP", 15)
        hp0 = gx.r16("wBattleMonHP")
        turn(0)
        lost = hp0 - gx.r16("wBattleMonHP")
        if lost:
            break
    exp = model("ROCK", ("NORMAL",), ("FIRE", "FLYING"), [20, 20], True, "enemy")
    check(f"Bruno's Hidden Power: ROCK (4x on Fire / Flying), {lost} HP, expected {exp * 217 // 255}..{exp}",
          gx.r8("wEnemyMoveType") == C("ROCK") and in_range(lost, exp), (gx.r8("wEnemyMoveType"), lost, exp))
gx.snap("bruno_hidden_power")
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
