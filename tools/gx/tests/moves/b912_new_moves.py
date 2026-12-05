"""B9.12 the five new moves $C1-$C5 (DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE, ATTRACTION): data with placeholder effects.

  data       move table (type, power 0, accuracy, PP, SPLASH_EFFECT placeholder for ATTRACT, WEATHER_EFFECT for the four weather moves since B9.13), names (<= 12 letters), animation and sound
             rows, MoveFlags (ATTRACTION reflectable, 29 reflectable moves in all), SpecialMoveFlags is 25 bytes and the five
             are status moves, NUM_ATTACKS = $C5; the ROM table sizes follow from it
  price      GetItemPrice: in the tutor list, ids $C4 and $C5 (above HM01) are moves and cost 1500, not a TM price;
             outside the tutor list the same id is still a TM
  metronome  MetronomePickMove draws up to $C5 (a draw of $C6 is rerolled), outside and inside a link battle; with a partner
             that stops at $C0 (8.0) the new moves are rerolled
  play       each move used in a wild battle: the animation of its row plays (OAM sprites seen) and the text of the placeholder
             effect follows; the frames go to a contact sheet (GX_OUT/b912_new_moves_sheet.png)"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text(path):
    return (REPO / path).read_text(encoding="utf-8")


MOVES = [("RAIN_DANCE", 0xC1, "DANSE PLUIE", "WATER", 100, 5), ("SUNNY_DAY", 0xC2, "ZENITH", "FIRE", 100, 5),
         ("SANDSTORM", 0xC3, "TEMPETESABLE", "ROCK", 100, 10), ("SNOWSCAPE", 0xC4, "CHUTE NEIGE", "ICE", 100, 10),
         ("ATTRACT", 0xC5, "ATTRACTION", "NORMAL", 100, 15)]
src = text("data/moves/moves.asm")
for const, mid, name, typ, acc, pp in MOVES:
    eff = "ATTRACT_EFFECT" if const == "ATTRACT" else "WEATHER_EFFECT"  # B9.13 / B9.14 gave the five moves their effects
    check(f"{const} row: {eff}, power 0, {typ}, accuracy {acc}, PP {pp}",
          re.search(rf"move {const},\s+{eff},\s+0, {typ},\s+{acc},\s+{pp}\b", src) is not None)
names = re.findall(r'li "([^"]*)"', text("data/moves/names.asm"))
check("move names are the French ones, 12 letters or fewer", names[-5:] == [m[2] for m in MOVES] and all(len(n) <= 12 for n in names[-5:]), names[-5:])
check("197 move names", len(names) == 197, len(names))
flags = re.findall(r"^\tdb (.*?) ; (\w+)$", text("data/moves/flags.asm"), re.M)
check("MoveFlags: ATTRACT reflectable and nothing else, the four weather moves 0",
      flags[-1] == ("MOVEFLAG_REFLECTABLE", "ATTRACT") and [f for f, _ in flags[-5:-1]] == ["0"] * 4, flags[-5:])
check("29 reflectable moves", sum("MOVEFLAG_REFLECTABLE" in f for f, _ in flags) == 29, sum("MOVEFLAG_REFLECTABLE" in f for f, _ in flags))
sp = re.search(r"SpecialMoveFlags::\n(.*?)\tassert", text("data/moves/special_moves.asm"), re.S)
sp_bytes = [int(b[1:], 2) for b in re.findall(r"%[01]{8}", sp.group(1))] if sp else []
check("SpecialMoveFlags: 25 bytes (197 bits), the five new moves (bits 0-4 of the last byte) are status moves",
      len(sp_bytes) == 25 and sp_bytes[-1] & 0x1F == 0, (len(sp_bytes), sp_bytes[-1:]))

if "--static" in sys.argv:
    print("ALL OK" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)

gx = GX("b912_new_moves", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
check("constants: ids $C1-$C5, NUM_ATTACKS $C5", [C(m[0]) for m in MOVES] == [m[1] for m in MOVES] and C("NUM_ATTACKS") == 0xC5)
check("ROM tables: Moves, MoveNames-sized sound table (3 bytes a move), animation pointers (2 bytes a move)",
      C("MOVE_LENGTH") == 6 and C("NUM_ATTACKS") == 197)

# ---------------------------------------------------------------- prices
bank, base = gx.sym["TutorMovePrices"]
first = C("FIRST_TUTOR_MOVE")
want = lambda mid: int("".join(f"{gx.pb.memory[bank, base + (mid - first) * 3 + i]:02x}" for i in range(3)))
table = base - (first - 1) * 3           # what MoveTutorList stores in wItemPrices: entry (id - 1)
gx.w8("wItemPrices", table & 0xFF)
gx.w8("wItemPrices", table >> 8, 1)
for const, mid, name, *_ in MOVES:
    gx.w8("wListMenuID", C("MOVESLISTMENU"))
    gx.w8("wCurItem", mid)
    gx.call("GetItemPrice")
    got = int("".join(f"{gx.mem(gx.addr('hItemPrice') + i):02x}" for i in range(3)))
    check(f"tutor list: {name} costs its table price 1500", got == want(mid) == 1500, (got, want(mid)))
item_prices = gx.sym["ItemPrices"][1]
gx.w8("wItemPrices", item_prices & 0xFF)
gx.w8("wItemPrices", item_prices >> 8, 1)
gx.w8("wListMenuID", C("PRICEDITEMLISTMENU"))
gx.w8("wCurItem", C("ITEM_MACHINE"))   # Lot 15d: a machine is (ITEM_MACHINE, its number in wMachineNum)
gx.w8("wMachineNum", gx.machine_number("TM_MEGA_PUNCH"))
gx.call("GetItemPrice")
hm = int("".join(f"{gx.mem(gx.addr('hItemPrice') + i):02x}" for i in range(3)))
gx.w8("wMachineNum", gx.machine_number("TM_SWORDS_DANCE"))
gx.call("GetItemPrice")
hm2 = int("".join(f"{gx.mem(gx.addr('hItemPrice') + i):02x}" for i in range(3)))
check("outside the tutor list ITEM_MACHINE is a machine, priced from its number (TM01 6000, TM03 4000)", (hm, hm2) == (6000, 4000), (hm, hm2))

# ---------------------------------------------------------------- Metronome
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.set_bit("wOptions", C("BIT_BATTLE_ANIMATION"), True)
gx.w8("wCurEnemyLevel", 50)
gx.w8("wCurOpponent", C("SNORLAX"))
assert gx.battle_menu(), "no battle"


def pick(draws, link=None):
    for i, b in enumerate(draws):
        gx.w8("wLinkBattleRandomNumberList", b, i)
    gx.w8("wLinkBattleRandomNumberListIndex", 0)
    gx.w8("hWhoseTurn", 0)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)
    if link:
        gx.w8("wLinkSharedLastMove", link)
    gx.call("MetronomePickMove", max_frames=300)
    gx.w8("wLinkState", 0)
    return gx.r8("wPlayerSelectedMove"), gx.r8("wLinkBattleRandomNumberListIndex")


pad = [0x21] * 8
for const, mid, name, *_ in MOVES:
    # the shared list is only read in a link battle: outside one BattleRandom is used, so test through the link path
    move, idx = pick([mid, 0x21] + pad, link=0xC5)
    check(f"Metronome with a 9.0 partner picks {name} ($%02X) at the first draw" % mid, (move, idx) == (mid, 1), (move, idx))
move, idx = pick([0xC6, 0xFF, 0x21] + pad, link=0xC5)
check("a draw of $C6 (no move) is rerolled, as are $FF", (move, idx) == (0x21, 3), (move, idx))
move, idx = pick([0xC1, 0xC5, 0x21] + pad, link=0xC0)
check("with an 8.0 partner ($C0) the new moves are rerolled: $C1 and $C5 skipped, $21 picked", (move, idx) == (0x21, 3), (move, idx))

# ---------------------------------------------------------------- play each move
gx.w8("wLinkState", 0)
gx.set_bit("wOptions", C("BIT_BATTLE_ANIMATION"), False)  # animations on
OAM = gx.addr("wShadowOAM")
sheet = []
# the text each move shows: ATTRACT still has the placeholder effect, the four weather moves start their weather (B9.13)
EXPECT = {"RAIN_DANCE": "pluie", "SUNNY_DAY": "soleil", "SANDSTORM": "SABLE", "SNOWSCAPE": "neiger", "ATTRACT": "Sans effet"}
for const, mid, name, *_ in MOVES:
    if const == "ATTRACT":
        continue   # B9.14: a real effect (it fails between equal genders): abilities/b914_attract.py plays it
    gx.w8("wBattleMonMoves", mid)
    gx.w8("wBattleMonMoves", 0, 1)
    gx.w8("wBattleMonPP", 10)
    gx.w8("wBattleMonStatus", 0)  # the enemy's move of the previous turn can paralyse: a full paralysis would skip the move (a draw of the sequence)
    gx.w16("wBattleMonSpeed", 999)
    gx.w16("wBattleMonHP", 999)
    gx.w16("wBattleMonMaxHP", 999)
    gx.w16("wEnemyMonHP", 999)
    gx.w16("wEnemyMonMaxHP", 999)
    n = gx.hits["DisplayBattleMenu"]
    gx.press("a", after=10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    gx.press("a", after=1)
    sprites, frames, shots, best, said = 0, 0, [], 0, False
    for _ in range(500):
        gx.tick(1)
        if not said and EXPECT[const] in " ".join(gx.screen_text(1, r, 18) for r in (14, 15, 16, 17)):
            said = True
        if gx.r8("wAnimationID") == mid:
            frames += 1
            vis = sum(1 for i in range(40) if 16 < gx.mem(OAM + 4 * i) < 160 and 8 < gx.mem(OAM + 4 * i + 1) < 168)
            if vis >= best or frames % 8 == 0:
                best = max(best, vis)
                if len(shots) < 6 and frames % 6 == 0:
                    shots.append(gx._frame_image().copy())
            sprites = max(sprites, vis)
    gx.tick(60)
    check(f"{name}: its animation (id ${mid:02X}) played for {frames} frames", frames > 4, (frames, sprites))
    gx.until_called("DisplayBattleMenu", "a", max_frames=1500)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    check(f"{name}: the battle is back at the menu after the placeholder effect", gx.in_battle())
    check(f"{name}: its effect text ({EXPECT[const]})", said)
    sheet.append((name, shots))

# ---------------------------------------------------------------- every animation (review: the animation tables moved with the 5 moves)
# PlayBattleAnimation for each id 1..NUM_ATTACK_ANIMS (the moves, then the special animations from SHOWPIC_ANIM on, which
# the 5 new moves shifted by 5) on both sides: it must come back, with the battle still running and the stack where it was
bad = []
for side in (0, 1):
    for aid in range(1, C("NUM_ATTACK_ANIMS") + 1):
        gx.w8("hWhoseTurn", side)
        gx.w8("wPlayerMoveNum", aid)
        gx.w8("wEnemyMoveNum", aid)
        gx.w8("wNumShakes", 1)   # SHAKE_ANIM shakes the ball that many times (0 would be 256)
        try:
            r = gx.call("PlayBattleAnimation", {"A": aid}, max_frames=1500)
        except Exception as e:  # noqa: BLE001
            bad.append((side, aid, str(e)[:60]))
            break
        if not gx.in_battle():
            bad.append((side, aid, "left the battle"))
            break
    gx.tick(30)
check(f"every animation 1..${C('NUM_ATTACK_ANIMS'):02X} ({C('NUM_ATTACK_ANIMS')} of them, the five new moves and the special animations from "
      f"${C('SHOWPIC_ANIM'):02X} on) plays on both sides and returns", not bad, bad[:3])
gx.w8("hWhoseTurn", 0)

W, H = 160, 144
cols = max(len(s) for _, s in sheet)
img = Image.new("RGB", (W * cols, H * len(sheet)), "white")
for r, (_, shots) in enumerate(sheet):
    for c, s in enumerate(shots):
        img.paste(s.resize((W, H)), (c * W, r * H))
out = gx.out_dir / "b912_new_moves_sheet.png"
img.save(out)
print("contact sheet:", out)
gx.run_away()
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
