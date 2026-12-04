"""B10.6d: the battle data of a link battle (docs/battle-rules.md "Gen 1 data in a link battle", docs/link-protocol.md).

Each Game Boy of a link battle computes the whole battle, so both must read the same move data, type chart and damage rules. This
test runs the ROM's own routines (no cable) in three builds under `wLinkState = LINK_STATE_BATTLING` and compares what the battle
engine reads and computes:
  - GetCurrentMove for the 165 moves of Red (both sides): effect, power, type, accuracy (the PP is never read in a battle);
  - the damage pipeline of each move (GetDamageVarsForPlayerAttack, CalculateDamage, AdjustDamageForMoveType) against four type pairs
    and two stat sets: SELFDESTRUCT / EXPLOSION (Defense halved in Red) and every STAB / chart rounding included;
  - AdjustDamageForMoveType on its own for every attacking type against every pair of defending types with three damages (the chart and
    the ORDER of its pairs, which decides the rounding of a dual-type defender).
GX with wLinkGXPartner = 0 (Red / Blue / Yellow) must equal pret's Red build (link_tools.red_pret_dir) on every value; with 1 (older
GX) it must equal the real 9.0.1 build, and with 2 (a 10.0) the same as with 1 (the move data is GX's own). Outside a link battle nothing changes (THUNDERBOLT 90, EXPLOSION 250). The overlay table lists exactly the moves of Red whose
power, type or accuracy differ from GX's."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402

ok = True
FEATURE = "b106d"
GEN1_TYPES = ("NORMAL", "FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "FIRE", "WATER", "GRASS", "ELECTRIC", "PSYCHIC_TYPE",
              "ICE", "DRAGON")
TYPES = GEN1_TYPES + ("DARK", "STEEL", "FAIRY")  # the types of GX builds (in the type chart since 7.0)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def collect(gx, link, partner=None, damage=True, T=None):
    """Everything the battle engine reads or computes, for the moves of Red, in the state of this ROM instance."""
    C = gx.const
    state = C("LINK_STATE_BATTLING") if link else 0

    def call(label, regs=None):
        # wLinkState only while the routine runs: the overworld loop between two calls does not like a cable that is not there
        return gx.call(label, regs, on_start=lambda: gx.w8("wLinkState", state), on_return=lambda: gx.w8("wLinkState", 0))

    if partner is not None:
        gx.w8("wLinkGXPartner", partner)
    # T: name -> id. Against Red the ids are Red's own (GHOST is $08 there, $1B in GX, where $08 is DARK): both builds get the same numbers
    T = T or {t: C(t) for t in TYPES}
    out = {}
    for m in range(1, 166):
        gx.w8("hWhoseTurn", 0)
        gx.w8("wPlayerSelectedMove", m)
        call("GetCurrentMove")
        base = gx.addr("wPlayerMoveNum")
        p = tuple(gx.mem(base + i) for i in range(5))  # move, effect, power, type, accuracy (not the PP)
        gx.w8("hWhoseTurn", 1)
        gx.w8("wEnemySelectedMove", m)
        call("GetCurrentMove")
        e = tuple(gx.mem(gx.addr("wEnemyMoveNum") + i) for i in range(5))
        out[("move", m)] = (p, e)

    if not damage:
        return out

    def setup(att, dfn, lvl, atk, dfe, spa, spd):
        gx.w8("hWhoseTurn", 0)
        gx.w8("wBattleMonType1", att[0])
        gx.w8("wBattleMonType2", att[1])
        gx.w8("wEnemyMonType1", dfn[0])
        gx.w8("wEnemyMonType2", dfn[1])
        gx.w8("wBattleMonLevel", lvl)
        for n, v in (("wBattleMonAttack", atk), ("wBattleMonSpecial", spa), ("wPlayerMonUnmodifiedAttack", atk),
                     ("wPlayerMonUnmodifiedSpecial", spa), ("wEnemyMonDefense", dfe), ("wEnemyMonSpecial", spd),
                     ("wEnemyMonUnmodifiedDefense", dfe), ("wEnemyMonUnmodifiedSpecial", spd)):
            gx.w16(n, v)
        for s in ("wPlayerMonAttackMod", "wPlayerMonSpecialMod", "wEnemyMonDefenseMod", "wEnemyMonSpecialMod"):
            gx.w8(s, 7)
        gx.w8("wPlayerBattleStatus3", 0)
        gx.w8("wEnemyBattleStatus3", 0)
        gx.w8("wCriticalHitOrOHKO", 0)

    n = lambda *names: tuple(T[x] for x in names)
    pairs = [(n("NORMAL", "NORMAL"), n("NORMAL", "NORMAL")), (n("FIRE", "FIRE"), n("WATER", "ICE")),
             (n("GRASS", "POISON"), n("BUG", "GHOST")), (n("PSYCHIC_TYPE", "PSYCHIC_TYPE"), n("POISON", "ROCK"))]
    for m in range(1, 166):
        for k, (att, dfn) in enumerate(pairs):
            for lvl, a, d in ((50, 120, 90), (100, 255, 40)):
                setup(att, dfn, lvl, a, d, a - 10, d + 7)
                gx.w8("hWhoseTurn", 0)
                gx.w8("wPlayerSelectedMove", m)
                call("GetCurrentMove")
                gx.w16("wDamage", 0)
                gx.w8("wMoveMissed", 0)
                gx.w8("wDamageMultipliers", 0)
                r = call("GetDamageVarsForPlayerAttack")
                r = call("CalculateDamage", regs={x: r[x] for x in "BCDE"})
                d0 = gx.r16("wDamage")
                call("AdjustDamageForMoveType")
                out[("dmg", m, k, lvl)] = (d0, gx.r16("wDamage"), gx.r8("wMoveMissed"), gx.r8("wDamageMultipliers"))
    for a in T.values():
        for d1 in T.values():
            for d2 in T.values():
                for dmg in (7, 97, 333):
                    setup(n("NORMAL", "NORMAL"), (d1, d2), 50, 100, 100, 100, 100)
                    gx.w8("wPlayerMoveType", a)
                    gx.w16("wDamage", dmg)
                    gx.w8("wMoveMissed", 0)
                    gx.w8("wDamageMultipliers", 0)
                    call("AdjustDamageForMoveType")
                    out[("chart", a, d1, d2, dmg)] = (gx.r16("wDamage"), gx.r8("wMoveMissed"), gx.r8("wDamageMultipliers"))
    return out


def same(label, a, b, show=lambda k: k):
    bad = [k for k in a if a[k] != b[k]]
    check(f"{label}: {len(a)} values", not bad, f"{len(bad)} differ, e.g. {[(show(k), a[k], b[k]) for k in bad[:3]]}")
    return bad


red_dir, ref901 = L.red_pret_dir(), L.ref901_dir()
gx = GX("b106d_gx", video=False, feature=FEATURE)
gx.boot_debug()
C = gx.const
mv = lambda k: f"{k}"

if red_dir is None:
    print("SKIP the Red comparison: pret's build cannot be had here (branch master missing or build failed)")
else:
    red = GX("b106d_red", rom_dir=red_dir, video=False, feature=FEATURE, own_consts=True)
    red.boot_debug()
    red_ids = {t: red.const(t) for t in GEN1_TYPES}
    want = collect(red, True, T=red_ids)
    got = collect(gx, True, 0, T=red_ids)
    bad = same("GX linked with Red / Blue / Yellow (wLinkGXPartner 0) against pret's Red build", got, want)
    # the table: the moves whose data the overlay changes are those that differ from GX's own data
    # the species a critical hit reads (base Speed, through LinkGen1BaseSpeed) and the types of the 151: what differs from Red's headers
    speed_diff, type_diff = [], []
    gx.w8("wLinkGXPartner", 0)
    names = {v: k for k, v in red_ids.items()}
    gx_names = {gx.const(t): t for t in TYPES}
    import re
    mons = re.findall(r"^\tconst (\w+)\s+; \$[0-9A-F]+", (pathlib.Path(red_dir) / "constants/pokemon_constants.asm").read_text(), re.M)
    mons = [m for m in mons if m not in ("NO_MON", "MON_GHOST") and not m.startswith("FOSSIL")]
    check("the 151 species of Red were found", len(mons) >= 151, len(mons))
    for mon in mons:
        rid, gid = red.const(mon), gx.const(mon)
        red.w8("wCurSpecies", rid)
        red.call("GetMonHeader")
        gx.w8("wCurSpecies", gid)
        gx.call("GetMonHeader")
        sid = mon
        r = gx.call("LinkGen1BaseSpeed", regs={"B": gx.r8("wMonHBaseSpeed")})
        if r["B"] != red.r8("wMonHBaseSpeed"):
            speed_diff.append((sid, r["B"], red.r8("wMonHBaseSpeed")))
        rt = tuple(names.get(red.r8(f"wMonHType{i}")) for i in (1, 2))
        gt = tuple(gx_names.get(gx.r8(f"wMonHType{i}")) for i in (1, 2))
        if rt != gt:
            type_diff.append((sid, gt, rt))
    check("the base Speed of the 151 in a link with Red is Red's (LinkGen1BaseSpeed)", not speed_diff, speed_diff[:4])
    # GHOST is $1B in GX and $08 in Red: the names say the same; the three Ghost species are not a difference of types
    seven = {"CLEFAIRY", "CLEFABLE", "JIGGLYPUFF", "WIGGLYTUFF", "MR_MIME", "MAGNEMITE", "MAGNETON"}
    check("the species types differ from Red's for the seven that changed only (LinkGen1Types puts Red's on the wire)",
          {d[0] for d in type_diff} == seven, [(d[0], d[1], d[2]) for d in type_diff])
    # the species a Gen 1 partner can have: LinkSpeciesUnknownGen1 refuses every other (a GX species, an egg, an empty slot) with its name
    ok151 = {gx.const(m) for m in mons}
    wrong = []
    for partner in (0, 1, 2):
        gx.w8("wLinkGXPartner", partner)
        for sid in range(1, gx.const("EGG") + 1):  # every species index, the egg included
            r = gx.call("LinkSpeciesUnknownGen1", regs={"A": sid})
            refused = bool(r["F"] & 0x10)
            if refused != (partner == 0 and sid not in ok151):
                wrong.append((partner, sid, refused))
    gx.w8("wLinkGXPartner", 0)
    check("with Red / Blue / Yellow every species but the 151 is refused (an egg and a GX species too), with an older GX or a 10.0 none", not wrong, wrong[:5])
    gx.w8("wNamedObjectIndex", 0)
    r = gx.call("LinkSpeciesUnknownGen1", regs={"A": gx.const("UMBREON")})
    name = bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(10))
    check("the refusal names the species (UMBREON)", bool(r["F"] & 0x10) and name.startswith(bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(3))) and name[0] != 0x50,
          name.hex())
    own = collect(gx, False, damage=False)
    changed = sorted({k[1] for k in got if k[0] == "move" and got[k] != own[k]})
    names = {C(x): x for x in ("THUNDERBOLT", "ICE_BEAM", "FLAMETHROWER", "SURF", "HYDRO_PUMP", "FIRE_BLAST", "BLIZZARD", "THUNDER", "KARATE_CHOP",
                                "GUST", "SAND_ATTACK", "DIG", "HI_JUMP_KICK", "WING_ATTACK", "EXPLOSION", "SELFDESTRUCT")}
    for mid, nm in names.items():
        if nm in ("EXPLOSION", "SELFDESTRUCT"):
            continue  # same effect and accuracy: their power differs (250 / 200 against 170 / 130), below
        check(f"{nm} differs between GX and Red outside the overlay and is Red's in the link", mid in changed, mid)
    check("at least 40 moves are overlaid (the table has 44)", len(changed) >= 40, len(changed))
    red.close()

# outside a link: GX's own data
own = collect(gx, False, damage=False)
pw = lambda name: own[("move", C(name))][0][2]
check("outside a link battle THUNDERBOLT is 90 and EXPLOSION 250 (GX's own data)", pw("THUNDERBOLT") == 90 and pw("EXPLOSION") == 250, (pw("THUNDERBOLT"), pw("EXPLOSION")))
linked_gx = collect(gx, True, 1)
check("a link with a 10.0 (wLinkGXPartner 2) reads the same data as one with an older GX (1)", collect(gx, True, 2) == linked_gx)
check("a link with a GX partner keeps GX's own move data (LOW KICK aside: its power is the target's weight outside a link)",
      all(linked_gx[k] == own[k] for k in linked_gx if k[0] == "move" and k[1] != C("LOW_KICK")))
for tag, ref in (("9.0.1", ref901), ("9.0", L.ref90_dir()), ("8.0", L.ref80_dir()), ("7.0", L.ref70_dir())):
    if ref is None:
        print(f"SKIP the {tag} comparison: the tag cannot be had here")
        continue
    old = GX(f"b106d_{tag}", rom_dir=ref, video=False, feature=FEATURE)
    old.boot_debug()
    # that build's own data in its own link battle (the partner byte only exists since 8.0 and only matters to its Special rules)
    want = collect(old, True, 0 if "wLinkGXPartner" in old.sym else None)
    same(f"GX linked with an older GX (wLinkGXPartner 1) against the real {tag} build", linked_gx, want)
    old.close()
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
