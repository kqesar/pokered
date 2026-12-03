"""8.0: Metronome in a link battle picks only a move both builds know (docs/hidden-power.md "Link cable").

Hidden Power is move $C0; 7.0 ends at $BF and rerolls a draw of $C0. Both Game Boys draw from the same shared
link RNG, so 8.0 must reroll it too against a partner that does not know it, or every later random number
differs (the battle desyncs). MetronomePickMove is called in a wild battle with wLinkState = LINK_STATE_BATTLING
and a chosen shared random list (wLinkBattleRandomNumberList, index 0):
  1. wLinkSharedLastMove $BF (a 7.0 or Red partner): $C0 then $55 gives $55, two draws used; $C0 is never picked;
     0, $C1, STRUGGLE, METRONOME, $C0 are skipped in a row; both sides (hWhoseTurn 0 and 1);
  2. wLinkSharedLastMove $C0 (an 8.0 partner): $C0 is picked at the first draw, as before;
  3. outside a link battle the byte is not read: with a stale $02, Metronome still picks among all the moves;
  4. against the 7.0 build itself (gx-7.0 built outside the repo, link_tools.ref70_dir; skipped if it cannot be
     had): 60 random lists full of $C0, $C1 and $FF draws, both sides, give the same move and the same list index
     on 7.0 and on 8.0 with $BF."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def start(gx):
    gx.boot_debug()
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.set_bit("wOptions", gx.const("BIT_BATTLE_ANIMATION"), True)  # animations off: shorter calls
    gx.w8("wCurEnemyLevel", 50)
    gx.w8("wCurOpponent", gx.const("SNORLAX"))
    assert gx.battle_menu(), "no battle"


def pick(gx, draws, side, shared=None, link=True):
    """MetronomePickMove with the shared list `draws` (10 bytes, index 0); returns (move, list index after)."""
    if shared is not None:
        gx.w8("wLinkSharedLastMove", shared)
    for i, b in enumerate(draws):
        gx.w8("wLinkBattleRandomNumberList", b, i)
    gx.w8("wLinkBattleRandomNumberListIndex", 0)
    gx.w8("wLinkState", gx.const("LINK_STATE_BATTLING") if link else 0)
    gx.w8("hWhoseTurn", side)
    gx.call("MetronomePickMove", max_frames=300)
    gx.w8("wLinkState", 0)
    move = gx.r8("wPlayerSelectedMove" if side == 0 else "wEnemySelectedMove")
    return move, gx.r8("wLinkBattleRandomNumberListIndex")


gx = GX("b83c_metronome_link", video=False)
start(gx)
C = gx.const
HP, STRUGGLE, METRONOME = C("HIDDEN_POWER"), C("STRUGGLE"), C("METRONOME")
check("constants: HIDDEN_POWER $C0 (the last move of 8.0), NUM_ATTACKS $C5 (B9.12), LINK_OLD_LAST_MOVE $BF", (HP, C("NUM_ATTACKS"), C("LINK_OLD_LAST_MOVE")) == (0xC0, 0xC5, 0xBF))
rest = [0x21] * 8
for side in (0, 1):
    got = pick(gx, [HP, 0x55] + rest, side, 0xBF)
    check(f"1: side {side}, partner $BF: $C0 then $55 gives $55, 2 draws", got == (0x55, 2), got)
    got = pick(gx, [0, 0xC1, STRUGGLE, METRONOME, HP, 0x10, 0x21, 0x21, 0x21, 0x21], side, 0xBF)
    check(f"1: side {side}, partner $BF: 0, $C1, STRUGGLE, METRONOME, $C0 skipped, $10 picked at draw 6", got == (0x10, 6), got)
    got = pick(gx, [HP, 0x55] + rest, side, 0xC0)
    check(f"2: side {side}, partner $C0 (8.0): $C0 picked at the first draw", got == (HP, 1), got)
    check(f"2: side {side}: the move data loaded is Hidden Power's", gx.r8("wPlayerMoveNum" if side == 0 else "wEnemyMoveNum") == HP)
gx.w8("wLinkSharedLastMove", 0x02)
picks = {pick(gx, rest + [0x21, 0x21], 0, link=False)[0] for _ in range(12)}
check("3: outside a link battle the stale byte ($02) is not read: Metronome picks among all moves (up to NUM_ATTACKS, the B9.12 moves too)", max(picks) > 0x02 and all(1 <= p <= C("NUM_ATTACKS") for p in picks), sorted(picks))

ref = L.ref70_dir()
if ref is None:
    print("SKIP 4: the gx-7.0 build cannot be had here")
else:
    g7 = GX("b83c_metronome_link_70", rom_dir=ref, video=False)
    start(g7)
    rng = random.Random(0x8C0)
    bad = []
    for case in range(60):
        draws = [rng.choice((HP, HP, 0xC1, 0xFF, 0, STRUGGLE, METRONOME, rng.randrange(1, 0xC0))) for _ in range(9)] + [rng.randrange(1, 0xBF)]
        side = case & 1
        a, b = pick(g7, draws, side), pick(gx, draws, side, 0xBF)
        if a != b:
            bad.append((bytes(draws).hex(), side, a, b))
    check("4: 60 shared lists, both sides: 8.0 against a 7.0 partner picks what 7.0 picks, same list index", not bad, bad[:3])
    g7.close()
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
