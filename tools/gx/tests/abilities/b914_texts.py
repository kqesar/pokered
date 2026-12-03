"""B9.14: the battle texts of ATTRACTION and of the last abilities, rendered in a real battle screen and checked on the tile
map (every row fits, the expected words are there). Contact sheets in ~/Images/pokemon-gx-tests/b914/ (look at them:
the check only says the rows fit)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from ability_battle import AbilityRun
from harness import OUT_DIR, PROMPT

ok = True
shots = []


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b914_texts")
gx = r.gx
C = r.C
out = OUT_DIR / "b914"
out.mkdir(parents=True, exist_ok=True)


def encode(s):
    return bytes(0x80 + ord(c) - 65 if c.isalpha() else {"-": 0xE3, " ": 0x7F, ".": 0xE8}[c] for c in s) + b"\x50"


def put(label, s):
    for i, b in enumerate(encode(s)):
        gx.w8(label, b, i)


def frame():
    gx.pb.tick(1, True)
    return gx.pb.screen.image.convert("RGB").copy()


def box_rows():
    return " / ".join(gx.screen_text(1, row, 18).rstrip() for row in (14, 16))


def show(caption, label, regs, expect=None, extra=None):
    """Run a routine and keep the frame at each wait (or after 30 frames)."""
    r.setup_ab("trainer", True, p_ab=0, e_ab=0)
    gx.w8("wLinkState", 0)
    put("wBattleMonNick", "RHINOFEROS")
    put("wEnemyMonNick", "RHINOFEROS")
    gx.w8("hWhoseTurn", 0)
    if extra:
        extra()
    gx.hits[PROMPT] = gx.hits.get(PROMPT, 0)
    done = gx.call_async(label, regs)
    seen = gx.hits[PROMPT]
    got = []
    for n in range(1500):
        img = frame()
        if gx.hits[PROMPT] > seen:
            seen = gx.hits[PROMPT]
            got.append((box_rows(), img))
            gx.press("a", after=0)
        elif n in (30, 60) and not done():
            rows = box_rows()
            if rows.strip(" /") and (not got or got[-1][0] != rows):
                got.append((rows, img))
        if done():
            break
    if not got:
        got.append((box_rows(), frame()))
    for i, (rows, img) in enumerate(got):
        shots.append((f"{caption}" + (f" [{i + 1}]" if len(got) > 1 else ""), img))
        print(f"     {caption}: {rows}")
    if expect:
        flat = " ".join(rows for rows, _ in got)
        report(expect in flat, f"{caption}: {flat!r} contains {expect!r}")
    return got


def text_addr(name):
    return gx.sym[name][1]


def game_name(kind, const):
    """The name the game prints (GetMoveName / GetItemName), in wNameBuffer: what a real turn shows."""
    gx.w8("wNamedObjectIndex", C(const))
    gx.call("GetMoveName" if kind == "move" else "GetItemName")


# the texts of ATTRACTION, for the side that speaks
for text, side, expect in (("AttractedText", 1, "RHINOFEROS ennemi / est amoureux!"),
                           ("AttractedText", 0, "RHINOFEROS / est amoureux!"),
                           ("AttractInLoveText", 1, "RHINOFEROS ennemi / ne pense qu'à"),
                           ("AttractInLoveText", 0, "RHINOFEROS / ne pense qu'à"),
                           ("AttractImmobileText", 1, "L'amour de / RHINOFEROS ennemi"),
                           ("AttractImmobileText", 0, "L'amour de / RHINOFEROS"),
                           ("AttractObliviousText", 1, "RHINOFEROS ennemi / reste insensible"),
                           ("AttractObliviousText", 0, "RHINOFEROS / reste insensible"),
                           ("AttractFailedText", 0, "Mais"),
                           ("AbilityGasText", 0, "Un gaz inhibiteur")):
    show(f"{text} (side {side})", "IvPrintFor", {"HL": text_addr(text), "D": side}, expect=expect.split(" / ")[0])

# the announces of the last abilities
for ab, side in (("NEUTRALIZING_GAS", 1), ("ANTICIPATION", 1), ("MAGIC_BOUNCE", 0), ("PARENTAL_BOND", 1)):
    show(f"announce {ab}", "AbilityAnnounceFor", {"D": side, "E": C("ABILITY_" + ab)})

# the texts that name a move or an item (the name is in wNameBuffer)
for text, kind, const, side, expect in (("AbilityBounceText", "move", "EARTHQUAKE", 1, "renvoie"),
                                         ("AbilityForewarnText", "move", "SELFDESTRUCT", 0, "détecte"),
                                         ("AbilityFriskText", "item", "EXP_ALL", 1, "tient"),
                                         ("AbilityShudderText", "move", "TACKLE", 1, "frissonne")):
    show(f"{text} ({const})", "IvPrintFor", {"HL": text_addr(text), "D": side}, expect=expect,
         extra=lambda k=kind, c=const: game_name(k, c))

# the entry abilities, from the real routine
TACKLE, EARTHQUAKE, SELFDESTRUCT = C("TACKLE"), C("EARTHQUAKE"), C("SELFDESTRUCT")


def entry(ab, side=0, **kw):
    def extra():
        gx.w8("wPlayerAbility" if side == 0 else "wEnemyAbility", C("ABILITY_" + ab))
        for i, m in enumerate((TACKLE, EARTHQUAKE, SELFDESTRUCT)):
            gx.w8("wEnemyMonMoves" if side == 0 else "wBattleMonMoves", m, i)
        gx.w8("wEnemyMonItem" if side == 0 else "wBattleMonItem", C("MOON_STONE"))
        gx.w8("wBattleMonType" if side == 0 else "wEnemyMonType", C("ELECTRIC"))
        gx.w8(("wBattleMonType" if side == 0 else "wEnemyMonType"), C("ELECTRIC"), 1)
        gx.w8("hWhoseTurn", side)
    return extra


for ab, expect in (("FRISK", "tient"), ("FOREWARN", "détecte"), ("ANTICIPATION", "frissonne"), ("NEUTRALIZING_GAS", "gaz")):
    show(f"entry {ab}", "AbilityEntryIVHook", {"A": C("ABILITY_" + ab)}, expect=expect, extra=entry(ab))
    show(f"entry {ab}, enemy", "AbilityEntryIVHook", {"A": C("ABILITY_" + ab)}, expect=expect, extra=entry(ab, 1))

# the strongest move is named: SELFDESTRUCT (power 130) over EARTHQUAKE (100) over TACKLE
got = show("PREDICTION names the strongest move", "AbilityEntryIVHook", {"A": C("ABILITY_FOREWARN")}, extra=entry("FOREWARN"))
report("DESTRUCTION" in " ".join(rows for rows, _ in got), "PREDICTION: the strongest move (power 130) is the one named")

# contact sheets: 6 per sheet (3 x 2), 3x, with the caption
for n in range(0, len(shots), 6):
    part = shots[n:n + 6]
    cw, ch = 160 * 3, 144 * 3 + 14
    img = Image.new("RGB", (cw * 3, ch * 2), (24, 24, 32))
    for i, (cap, frame_) in enumerate(part):
        x, y = (i % 3) * cw, (i // 3) * ch
        img.paste(frame_.resize((160 * 3, 144 * 3), Image.NEAREST), (x, y + 14))
        ImageDraw.Draw(img).text((x + 4, y + 1), cap[:70], fill=(240, 240, 240))
    path = out / f"sheet_{n // 6 + 1}.png"
    img.save(path)
    print("sheet:", path)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
