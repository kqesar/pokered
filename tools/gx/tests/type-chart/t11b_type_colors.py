"""Move animation colours per type: `TypeColorTable` (color/sprites.asm) is indexed by the
move's type constant, so it must have one entry per constant of constants/type_constants.asm.

Static part (no emulator): the source table has a commented line per constant in order, the
ROM bytes equal the palette each line names, unused types are grey. Battle part: a
real Grass (Absorb, Mega Drain), Fire (Ember) and Water (Water Gun) move against a level 100
foe, then Ember's animation with the move type forced to each of the 19 types (no Ghost /
Dark / Steel / Fairy move of the game has sprites the table colours, and Razor Leaf or Thunder
Shock have fixed palettes): the attack sprites the type colours carry the table's palette (OAM
attribute) on every frame of the animation, and the frame is captured.
`GX_ROM_DIR=<older build>` runs it against another build (before / after sheets)."""
import os, re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


SRC = pathlib.Path(os.environ.get("GX_ROM_DIR") or REPO)
PAL = {"GREY": 0, "BLUE": 1, "RED": 2, "BROWN": 3, "YELLOW": 4, "GREEN": 5, "ICE": 6, "PURPLE": 7}
ATK = {"ATK_PAL_" + k: v for k, v in PAL.items()}
EXPECT = {  # type -> palette: the original choices, plus the three types added later
    "NORMAL": 0, "FIGHTING": 0, "FLYING": 0, "POISON": 7, "GROUND": 3, "ROCK": 3, "BIRD": 0,
    "BUG": 5, "DARK": 3, "STEEL": 0, "FIRE": 2, "WATER": 1, "GRASS": 5, "ELECTRIC": 4,
    "PSYCHIC_TYPE": 7, "ICE": 6, "DRAGON": 1, "GHOST": 7, "FAIRY": 7}

# constants/type_constants.asm: name -> value, in order
types = {}
for line in (SRC / "constants/type_constants.asm").read_text().splitlines():
    m = re.match(r"\s*const (\w+)\s*; \$([0-9a-f]+)", line, re.I)
    if m:
        types[m[1]] = int(m[2], 16)
num_types = max(types.values()) + 1
check("type constants", len(types) == len(EXPECT) and set(types) == set(EXPECT),
      f"{len(types)} named types, NUM_TYPES {num_types}")

# the table: one entry per type constant, the comment naming the constant and its value
text = (SRC / "color/sprites.asm").read_text()
body = text[text.index("TypeColorTable:"):text.index("assert_table_length NUM_TYPES")]
entries, pending = [], 0
for line in body.splitlines()[1:]:
    line = line.strip()
    if re.match(r"rept\b", line, re.I):
        pending = 1
    elif re.match(r"endr\b", line, re.I):
        pending = 0
    m = re.match(r"db (ATK_PAL_\w+)\s*;\s*(\w+)\s+\$([0-9a-f]{2})", line, re.I)
    if m and m[2] != "unused":
        entries.append((ATK[m[1]], m[2], int(m[3], 16)))
    elif line.startswith("db ") and pending:
        entries.append((ATK[line.split()[1]], "unused", None))
named = [e for e in entries if e[2] is not None]
check("one commented line per type", sorted(e[2] for e in named) == sorted(types.values()),
      f"{len(named)} lines")
check("lines match the constants", all(types.get(n.replace("PSYCHIC", "PSYCHIC_TYPE") if n == "PSYCHIC" else n) == v for _, n, v in named),
      "name and value of every comment")
check("lines in constant order", [e[2] for e in named] == sorted(e[2] for e in named))
UNUSED_FROM, UNUSED_TO = 0x0a, 0x13
check("unused types $0a-$13 are grey", all(p == 0 for p, n, _ in entries if n == "unused"))

for rom in ("pokered", "pokered_debug"):
    sym = {}
    for line in open(SRC / f"{rom}.sym"):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            sym[m[3]] = (int(m[1], 16), int(m[2], 16))
    bank, addr = sym["TypeColorTable"]
    data = (SRC / f"{rom}.gbc").read_bytes()
    off = bank * 0x4000 + addr - 0x4000 if bank else addr
    rom_table = list(data[off:off + num_types])
    want = [0] * num_types
    for name, v in types.items():
        want[v] = EXPECT[name]
    check(f"{rom} ROM table", rom_table == want,
          f"{num_types} bytes at {bank:02x}:{addr:04x}")
    nxt = min((a for n, (b, a) in sym.items() if b == bank and a > addr), default=addr + num_types)
    check(f"{rom} table length", nxt - addr == num_types, f"{nxt - addr} bytes up to the next label")

# ------------------------------------------------------------------ battles
if "--static" in sys.argv:
    print("all OK" if ok else "FAILURES")
    raise SystemExit(0 if ok else 1)

gx = GX("t11b_type_colors", video=False)
gx.boot_debug()
gx.watch("DisplayBattleMenu", "HandleMenuInput")
OAM = gx.addr("wShadowOAM")
EMBER = gx.const("EMBER")


def play(move, force=None, foe="SNORLAX", focus=None):
    """Use `move` once (first battle menu to the end of its animation) with the move type
    forced to `force` on every frame; returns {tile: {palette: frames}} of the visible OAM
    sprites during the animation and the frame to capture."""
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.w8("wPartyMon1Status", 0)
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", gx.const(foe))
    assert gx.until_called("DisplayBattleMenu", max_frames=1200), "no battle"
    gx.w8("wBattleMonStatus", 0)
    gx.w16("wBattleMonSpeed", 999)
    gx.w16("wBattleMonHP", 999)
    gx.w16("wBattleMonMaxHP", 999)
    gx.w8("wBattleMonMoves", gx.const(move))
    gx.w8("wBattleMonPP", 10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    gx.press("a", after=30)       # FIGHT
    gx.press("a", after=1)        # first move
    anim = gx.const(move)
    seen, frames, best = {}, 0, (0, None)
    for _ in range(600):
        gx.tick(1)
        if gx.r8("wAnimationID") == anim and gx.r8("hWhoseTurn") == 0:
            if force is not None:
                gx.w8("wPlayerMoveType", force)
            frames += 1
            count = 0
            for i in range(40):
                y, x, tile, attr = (gx.mem(OAM + 4 * i + k) for k in range(4))
                if 16 < y < 160 and 8 < x < 168:
                    pals = seen.setdefault(tile, {})
                    pals[attr & 7] = pals.get(attr & 7, 0) + 1
                    count += 1
            if focus:
                count = sum(1 for i in range(40) if gx.mem(OAM + 4 * i + 2) in focus
                            and 16 < gx.mem(OAM + 4 * i) < 160 and 8 < gx.mem(OAM + 4 * i + 1) < 168)
            if count > best[0]:       # the frame with the most sprites: the one to capture
                gx.tick(1)            # the screen shows an OAM one frame after it is written
                best = (count, gx._frame_image().resize((480, 480), Image.NEAREST))
    return seen, frames, best[1]


def finish():
    gx.battle_menu()
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=30)


def save(label, image):
    image.save(gx.out_dir / f"t11b_type_colors_{label}.png")


# real moves: the sprites the table colours (found by comparing a run with the type forced to
# NORMAL); the other sprites of an animation have a fixed palette of their own
COLOURED = {"ABSORB": (116, 122), "MEGA_DRAIN": (116, 122), "EMBER": (53, 54, 69, 70),
            "WATER_GUN": (103,)}
for move, typ in (("ABSORB", "GRASS"), ("MEGA_DRAIN", "GRASS"), ("EMBER", "FIRE"),
                  ("WATER_GUN", "WATER")):
    gx.caption = f"{move} ({typ})"
    seen, frames, image = play(move, focus=COLOURED[move])
    want = EXPECT[typ]
    pals = {p for t in COLOURED[move] for p in seen.get(t, {})}
    check(f"{move} ({typ}) -> palette {want}", pals == {want},
          f"{frames} frames, palettes of its type-coloured sprites {sorted(pals)}")
    save(f"real_{move.lower()}", image)
    finish()

# every type forced onto Ember's animation
for name, v in sorted(types.items(), key=lambda kv: kv[1]):
    want = EXPECT[name]
    gx.caption = f"Ember as {name}"
    seen, frames, image = play("EMBER", force=v, focus=COLOURED["EMBER"])
    pals = {p for t in COLOURED["EMBER"] for p in seen.get(t, {})}
    check(f"type {name} (${v:02x}) -> palette {want}", pals == {want},
          f"{frames} frames, palettes of the type-coloured sprites {sorted(pals)}")
    if name in ("GRASS", "FIRE", "WATER", "GHOST", "DARK", "STEEL", "FAIRY"):
        save(f"forced_{name.lower()}", image)
    finish()
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
