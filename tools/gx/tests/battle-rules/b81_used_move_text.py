"""B8.1: "<mon> lance <move>!" now lives in its own ROMX section (callfar from Battle Core).
Checks, for every move and both sides: the text box says "<mon>" / "lance <move>" and wPlayerUsedMove /
wEnemyUsedMove hold the move (Mirror Move reads them); the disobedience variant ("à la place:");
a real turn each side, Metronome (the move it picks is the one named) and Mirror Move (copies the foe's
last move). If $GX_REF70_DIR holds a build of the 7.0 tag (git archive gx-7.0, make
pokered_debug.gbc), every tile map is also compared with the 7.0 one (B8.2: except the moves whose name
has 13 letters, where "lance" stands alone on its line; those are in move-info-box/b82_long_names.py)."""
import os, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

REF = os.environ.get("GX_REF70_DIR")
ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def start(gx):
    gx.boot_debug()
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", gx.const("SNORLAX"))
    assert gx.battle_menu(), "no battle"


def restart_battle(gx):
    """A new wild battle once the last one is over (a move Metronome picked, Whirlwind, Explosion...
    ends it: the RNG decides, so the test must not depend on it)."""
    gx.settle()
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", gx.const("SNORLAX"))
    assert gx.battle_menu(), "no battle after a restart"


def leave_if_fainted(gx):
    """EXPLOSION / SELFDESTRUCT (Metronome may pick them: the RNG decides, and the frames the boot takes decide the RNG) faint the player,
    and the battle waits on "Appeler un autre POKéMON?": answer NON, which runs from the wild battle (the next turn starts a new one)."""
    if gx.in_battle() and gx.r16("wBattleMonHP") == 0:
        gx.press("down", after=10)
        gx.press("a", after=60)
        gx.settle()


def clear_states(gx):
    """A state left by a picked move (recharge, sleep from Rest, THRASH's lock, a two-turn move, the foe put to sleep or paralysed...) would skip or replace the next turn."""
    for st in ("wBattleMonStatus", "wEnemyMonStatus", "wPlayerBattleStatus1", "wPlayerBattleStatus2", "wPlayerBattleStatus3",
               "wEnemyBattleStatus1", "wEnemyBattleStatus2", "wEnemyBattleStatus3", "wPlayerNumAttacksLeft", "wEnemyNumAttacksLeft"):
        gx.w8(st, 0)


def to_menu(gx):
    """A picked move can leave the turn on a text (a multi-turn move: THRASH, BIDE...) when the last turn returned: A until the FIGHT menu shows,
    or the battle is over."""
    for _ in range(60):
        if not gx.in_battle() or (gx.on_screen("ATTAQ") and gx.on_screen("FUITE")):
            break
        # a short press: with the usual 4 frames the A that ends the last text is still down when the battle menu starts
        # reading keys, and it selects FIGHT (B11.1: a build whose frames fall the other way ran two more Metronome turns here)
        gx.press("a", hold=1, after=43)
    gx.tick(10)


def box(gx, rows=range(12, 18)):
    return [gx.screen_text(0, r, 20) for r in rows]


def name_of(gx):
    """The move name in wStringBuffer (charmap bytes = tile ids), decoded like the screen."""
    base = gx.addr("wStringBuffer")
    raw = bytes(gx.pb.memory[base + i] for i in range(14))
    raw = raw[:raw.index(0x50)] if 0x50 in raw else raw
    chars = []
    tile0 = gx.pb.memory[gx.addr("wTileMap")]
    for b in raw:
        gx.pb.memory[gx.addr("wTileMap")] = b      # decode through the screen reader
        chars.append(gx.screen_text(0, 0, 1))
    gx.pb.memory[gx.addr("wTileMap")] = tile0      # (the next tile map is compared with 7.0's)
    return "".join(chars)


def used(gx, move, side, disobey=False):
    """GetCurrentMove + DisplayUsedMoveText for `move`, like the two call sites; returns the box rows."""
    gx.w8("hWhoseTurn", side)
    gx.w8("wPlayerSelectedMove" if side == 0 else "wEnemySelectedMove", move)
    gx.w8("wPlayerUsedMove", 0)
    gx.w8("wEnemyUsedMove", 0)
    gx.call("GetCurrentMove")
    gx.w8("wMonIsDisobedient", 1 if disobey else 0)
    snap = {}
    gx.call("DisplayUsedMoveText", button="a" if disobey else None, on_return=lambda: snap.update(rows=box(gx), map=bytes(
        gx.pb.memory[gx.addr("wTileMap"):gx.addr("wTileMap") + 360])))
    gx.w8("wMonIsDisobedient", 0)
    return snap["rows"], snap["map"], name_of(gx)


gx = GX("b81_used_move_text")
start(gx)
ref = None
if REF:
    ref = GX("b81_ref70", rom_dir=REF)
    start(ref)
else:
    print("note: GX_REF70_DIR not set, tile maps not compared with the 7.0 build")

n_moves = gx.const("NUM_ATTACKS")
bad = []
diff = []
for side in (0, 1):
    for move in range(1, n_moves + 1):
        for disobey in ((False, True) if move in (1, 33, 118, n_moves) else (False,)):
            rows, tmap, name = used(gx, move, side, disobey)
            text = [r.strip("│ ") for r in rows]
            if disobey:      # 3 lines scroll the box: "lance à la place:" / name
                good = text[2] == "lance à la place:" and text[4] == name
            elif len(name) >= 13:     # B8.2: "lance" alone, the name on the next line (the box scrolls)
                good = text[2] == "lance" and text[4] == name
            else:
                good = text[2] == ("MEWTWO", "RONFLEX ennemi")[side] and text[4] == "lance " + name
            used_reg = gx.r8("wPlayerUsedMove" if side == 0 else "wEnemyUsedMove")
            other = gx.r8("wEnemyUsedMove" if side == 0 else "wPlayerUsedMove")
            if not (good and used_reg == move and other == 0):
                bad.append((side, move, disobey, name, text[2:5], used_reg, other))
            if ref and len(name) < 13:      # the 13-letter names (B8.2) are new in this build
                _, rmap, _ = used(ref, move, side, disobey)
                if rmap != tmap:
                    diff.append((side, move, disobey, [(i % 20, i // 20, tmap[i], rmap[i]) for i in range(360) if tmap[i] != rmap[i]][:6]))
report(not bad, f"{2 * n_moves} used-move boxes ok (text, wPlayerUsedMove / wEnemyUsedMove)")
for b in bad[:6]:
    print("   ", b)
if ref:
    report(not diff, f"tile maps identical to the 7.0 build for every move and side, except the 13-letter names ({len(diff)} differ)")
    for d in diff[:6]:
        print("   ", d)

gx.snap("01_player_box")
used(gx, gx.const("TACKLE"), 0)
gx.snap("02_tackle")
used(gx, gx.const("SWORDS_DANCE"), 1, True)
gx.snap("03_instead")

# ---------------------------------------------------------------- real turns
def lance_lines(gx, moves, enemy_used=0, enemy_moves=("GROWL",) * 4):
    """FIGHT with `moves` in slot 0 (player) and `enemy_moves` (foe); every "lance ..." line shown
    while the turn plays, polled each frame (a partial line is dropped when a longer one extends it)."""
    gx.w8("wEnemyUsedMove", enemy_used)
    gx.w8("wPlayerUsedMove", 0)
    gx.w8("wPlayerAbility", 0)   # B9.8: an ability that stops a picked move (VACCIN vs POISON GAS) would hide its box
    gx.w8("wEnemyAbility", 0)
    for i, m in enumerate(moves):
        gx.w8("wBattleMonMoves", gx.const(m), i)
    for i, m in enumerate(enemy_moves):
        gx.w8("wEnemyMonMoves", gx.const(m), i)
    gx.w8("wBattleMonPP", 40)
    gx.w8("wEnemyMonPP", 40)
    seen = []
    gx.stored = [0, 0]      # last non-zero wPlayerUsedMove / wEnemyUsedMove during the turn
    orig = gx.tick

    def tick(n=1):
        for _ in range(n):
            orig(1)
            for k, reg in enumerate(("wPlayerUsedMove", "wEnemyUsedMove")):
                gx.stored[k] = gx.r8(reg) or gx.stored[k]
            for r in range(13, 18):
                t = gx.screen_text(1, r, 18).strip()
                nxt = gx.screen_text(1, r + 2, 18).strip() if r + 2 < 18 else ""
                if t == "lance" and nxt and not set(nxt) <= set("─│"):   # (a frame of the scroll shows the border)
                    t = "lance " + nxt      # a 13-letter name: on the next line
                if t.startswith("lance") and (not seen or seen[-1] != t):
                    if seen and t.startswith(seen[-1]):
                        seen[-1] = t
                    else:
                        seen.append(t)
    gx.tick = tick
    try:
        gx.battle_turn(0)
    finally:
        gx.tick = orig
    return seen


# a plain turn, both sides
lines = lance_lines(gx, ["GROWL"], enemy_moves=("EMBER",) * 4)
turn_lines = lines
print("   turn:", lines)
report(any(l == "lance RUGISSEMENT" for l in lines) and any("FLAMM" in l for l in lines),
       "a real turn shows the player's and the foe's used-move boxes")
report(gx.stored == [gx.const("GROWL"), gx.const("EMBER")],
       f"wPlayerUsedMove = GROWL, wEnemyUsedMove = EMBER ({gx.stored})")
gx.snap("04_real_turn")

# Metronome: it names METRONOME, then the move it picked, which wPlayerUsedMove holds
good = acted = 0
for i in range(16):
    if acted >= 5:
        break
    if not gx.in_battle():
        restart_battle(gx)
    gx.w16("wEnemyMonHP", gx.r16("wEnemyMonMaxHP"))
    clear_states(gx)
    to_menu(gx)
    lines = lance_lines(gx, ["METRONOME"])
    stored = gx.stored[0]
    leave_if_fainted(gx)
    if not gx.in_battle():
        print("   metronome: the battle ended", stored)
        continue      # not counted: the next turn runs in a new battle
    # a charge move (RAZOR_WIND...) is named on its second turn only, and RAGE, THRASH and PETAL_DANCE lock the user
    # into the move for several turns (the lines repeat): Metronome picks at random, so skip those turns
    if stored and stored not in gx.const("RAZOR_WIND", "FLY", "SOLARBEAM", "DIG", "SKULL_BASH", "SKY_ATTACK",
                                         "RAGE", "THRASH", "PETAL_DANCE"):
        acted += 1
        picked = used(gx, stored, 0)[2]
        good += (stored != gx.const("METRONOME") and lines[:2] == ["lance METRONOME", "lance " + picked])
    print("   metronome:", lines, stored)
report(acted >= 5 and good == acted, f"Metronome names itself, then the move it picked, which wPlayerUsedMove holds ({good}/{acted} turns)")
gx.snap("05_metronome")

# Mirror Move copies the foe's last move (EMBER): it names itself, then EMBER
leave_if_fainted(gx)
to_menu(gx)                  # B9.12: the last Metronome pick may have won the battle (its win text is still up): A until the menu or the map
if not gx.in_battle():
    restart_battle(gx)
gx.w16("wEnemyMonHP", gx.r16("wEnemyMonMaxHP"))
clear_states(gx)
lines = lance_lines(gx, ["MIRROR_MOVE"], enemy_used=gx.const("EMBER"))
mirror = (lines, gx.stored)
print("   mirror move:", mirror)
report(lines[:2] == ["lance MIMIQUE", "lance FLAMMECHE"] and gx.stored == [gx.const("EMBER"), gx.const("GROWL")],
       "Mirror Move names itself, then the copied move; wPlayerUsedMove = EMBER, wEnemyUsedMove = GROWL")
gx.snap("06_mirror")
if ref:
    ref.close()
    # same scenarios on the 7.0 build (the plain turn and Mirror Move are deterministic enough to compare)
    ref = GX("b81_ref70_turns", rom_dir=REF)
    start(ref)
    rl = lance_lines(ref, ["GROWL"], enemy_moves=("EMBER",) * 4)
    report(rl == turn_lines, f"plain turn identical to 7.0: {rl}")
    rl = lance_lines(ref, ["MIRROR_MOVE"], enemy_used=ref.const("EMBER"))
    report((rl, ref.stored) == mirror, f"Mirror Move identical to 7.0: {rl} {ref.stored}")
    ref.close()

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
