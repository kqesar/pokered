"""B10.6c: the modern types in battle (docs/types.md; debug ROM).

  - AdjustDamageForMoveType (STAB, then every matching pair of the chart) called on its own for the seven species whose types
    changed, as defender and as attacker, against a damage of 100: Fairy vs Dragon x2 with STAB for Clefairy, Dragon vs Fairy
    x0 (the move misses), Fighting / Bug / Dark vs Fairy x0.5, Poison / Steel vs Fairy x2, Ghost vs Jigglypuff (Normal / Fairy) x0 but vs
    Clefairy x1 (it was x0), Ground vs Magnemite (Electric / Steel) x4, Poison vs Magnemite x0, Dark vs Mr. Mime (Psychic / Fairy) x0 and
    so on, each against the multiplier of the games;
  - a real wild battle: the lead Clefairy (types given by RefreshPartyTypes from its species) uses MOONBLAST on a level-100 Dratini: the
    engine applies x2 and the STAB bit; with the types of 9.0.1 (NORMAL, NORMAL) written back, x2 and no STAB: the battle really reads
    the types of the struct."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b106c_battle", video=False, feature="b106c")
gx.boot_debug()
gx.encounters = False
C = gx.const
T = {  # species: its types
    "CLEFAIRY": ("FAIRY", "FAIRY"), "JIGGLYPUFF": ("NORMAL", "FAIRY"), "MR_MIME": ("PSYCHIC_TYPE", "FAIRY"),
    "MAGNEMITE": ("ELECTRIC", "STEEL"), "DRATINI": ("DRAGON", "DRAGON"), "GENGAR": ("GHOST", "POISON")}
# (attacker, move type, defender, the multipliers x10 of the chart pairs that match, as the games have them)
CASES = [
    ("CLEFAIRY", "FAIRY", "DRATINI", (20,)),             # MOONBLAST on a Dragon
    ("DRATINI", "DRAGON", "CLEFAIRY", (0,)),             # Dragon cannot hit Fairy
    ("GENGAR", "FIGHTING", "CLEFAIRY", (5,)),            # Fighting / Bug / Dark are resisted by Fairy
    ("GENGAR", "BUG", "CLEFAIRY", (5,)),
    ("GENGAR", "DARK", "CLEFAIRY", (5,)),
    ("GENGAR", "POISON", "CLEFAIRY", (20,)),             # Poison and Steel beat Fairy
    ("GENGAR", "STEEL", "CLEFAIRY", (20,)),
    ("GENGAR", "GHOST", "CLEFAIRY", ()),                 # Ghost used to be a x0 on Normal Clefairy
    ("GENGAR", "GHOST", "JIGGLYPUFF", (0,)),             # Normal / Fairy: still immune through Normal
    ("GENGAR", "FIGHTING", "JIGGLYPUFF", (20, 5)),       # x2 on Normal, x0.5 on Fairy: x1 in all
    ("GENGAR", "DARK", "MR_MIME", (20, 5)),              # x2 on Psychic, x0.5 on Fairy
    ("GENGAR", "POISON", "MR_MIME", (20,)),              # x1 on Psychic, x2 on Fairy
    ("GENGAR", "GROUND", "MAGNEMITE", (20, 20)),         # Electric x2, Steel x2: x4
    ("GENGAR", "POISON", "MAGNEMITE", (0,)),             # Steel is immune to Poison
    ("GENGAR", "ELECTRIC", "MAGNEMITE", (5,)),           # x0.5 on Electric, x1 on Steel
    ("GENGAR", "NORMAL", "MAGNEMITE", (5,)),             # Steel resists Normal
    ("MAGNEMITE", "ELECTRIC", "DRATINI", (5,)),          # (the attacker's STAB: Electric / Steel)
    ("MAGNEMITE", "STEEL", "CLEFAIRY", (20,)),
    ("MR_MIME", "FAIRY", "DRATINI", (20,)),
    ("JIGGLYPUFF", "FAIRY", "DRATINI", (20,)),
]
gx.w8("wLinkState", 0)
bad = []
for att, mtype, dfn, steps in CASES:
    a_t, d_t = T[att], T[dfn]
    gx.w8("hWhoseTurn", 0)  # the player's mon attacks the enemy
    gx.w8("wBattleMonType1", C(a_t[0]))
    gx.w8("wBattleMonType2", C(a_t[1]))
    gx.w8("wEnemyMonType1", C(d_t[0]))
    gx.w8("wEnemyMonType2", C(d_t[1]))
    gx.w8("wPlayerMoveType", C(mtype))
    gx.w8("wDamageMultipliers", 0)
    gx.w8("wMoveMissed", 0)
    gx.w16("wDamage", 100)
    gx.w8("wBattleMonSpecies", C(att))
    gx.w8("wEnemyMonSpecies", C(dfn))
    gx.call("AdjustDamageForMoveType")
    stab = mtype in a_t
    want = 100 + 100 // 2 if stab else 100
    for m in steps:
        want = want * m // 10
    got = gx.r16("wDamage")
    stab_bit = bool(gx.r8("wDamageMultipliers") & 0x80)
    if got != want or stab_bit != stab:
        bad.append((att, mtype, dfn, got, want))
    total = 1.0
    for m in steps:
        total *= m / 10
    check(f"{att} {mtype} on {dfn}: x{total:g}{' with STAB' if stab else ''}: damage {want} of 100", got == want and stab_bit == stab, (got, want))
check("the 20 cases", not bad, bad[:3])

# ---- a real wild battle
slot0 = gx.mon_addr(0)
gx.set_mem(slot0, C("CLEFAIRY"))
gx.w8("wPartySpecies", C("CLEFAIRY"))
gx.set_mem(slot0 + 5, C("NORMAL"))  # what a struct of 9.0.1 holds
gx.set_mem(slot0 + 6, C("NORMAL"))
seen = []
gx.watch("DisplayBattleMenu", "HandleMenuInput")
gx.pb.hook_register(*gx.sym["DisplayEffectiveness"], lambda _: seen.append(gx.r8("wDamageMultipliers")), None)


def fight(label, refresh):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wPartyMon1Status", 0)
    if refresh:
        gx.call("RefreshPartyTypes")  # what CONTINUE of a save and every withdraw do: the struct gets the species' types
    else:
        gx.set_mem(slot0 + 5, C("NORMAL"))
        gx.set_mem(slot0 + 6, C("NORMAL"))
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", C("DRATINI"))
    assert gx.until_called("DisplayBattleMenu", max_frames=1500), "no battle"
    gx.w8("wBattleMonStatus", 0)
    gx.w16("wBattleMonSpeed", 999)
    gx.w16("wBattleMonHP", 999)
    gx.w16("wBattleMonMaxHP", 999)
    gx.w8("wBattleMonMoves", C("MOONBLAST"))
    gx.w8("wBattleMonPP", 10)
    types = (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2"))
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    got = None
    for _ in range(6):
        del seen[:]
        n = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=30)
        gx.press("a", after=10)
        gx.until(lambda: seen or gx.r8("wMoveMissed"), max_frames=900)
        if seen:
            got = seen[0]
            break
        gx.until(lambda: gx.hits["DisplayBattleMenu"] > n, max_frames=1500)
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    gx.tick(60)
    check(f"{label}: the battle mon has types {types}, MOONBLAST on Dratini gives {got and hex(got)}", got is not None, (types, got))
    gx.battle_menu()
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=30)
    return types, got


t_new, m_new = fight("types of the species (a loaded save / a withdraw)", True)
check("Clefairy: FAIRY / FAIRY in battle, x2 and the STAB bit (0x80 | 20)", t_new == (C("FAIRY"), C("FAIRY")) and m_new == 0x80 | 20, (t_new, m_new))
t_old, m_old = fight("types of 9.0.1 left in the struct", False)
check("Clefairy with NORMAL / NORMAL (a 9.0.1 struct that was never refreshed): x2 and no STAB", t_old == (C("NORMAL"), C("NORMAL")) and m_old == 20, (t_old, m_old))
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
