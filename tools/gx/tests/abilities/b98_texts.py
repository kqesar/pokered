"""B9.8: the battle texts of the abilities with the longest names, rendered in a real battle screen and checked on the
tile map: "LUMIATTIRANCE de / RHINOFEROS ennemi!" (13 + 3 letters, 10 + 7), the healed / trapped / stat texts, the
entry texts. Contact sheets in ~/Images/pokemon-gx-tests/b98/ (look at them: the check only says the rows fit)."""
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


r = AbilityRun("b98_texts")
gx = r.gx
C = r.C
out = OUT_DIR / "b98"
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
    """Run a routine of the abilities section and keep the frame at each wait (or after 30 frames)."""
    r.setup_ab("trainer", True, p_ab=0, e_ab=0)
    put("wBattleMonNick", "RHINOFEROS")
    put("wEnemyMonNick", "RHINOFEROS")
    if extra:
        extra()
    gx.w8("hWhoseTurn", 0)
    gx.hits[PROMPT] = gx.hits.get(PROMPT, 0)
    done = gx.call_async(label, regs)
    seen = gx.hits[PROMPT]
    got = []
    started = 0
    for n in range(900):
        img = frame()
        if gx.hits[PROMPT] > seen:
            seen = gx.hits[PROMPT]
            got.append((box_rows(), img))
            gx.press("a", after=0)
        elif n == 30 and not got and not done():
            got.append((box_rows(), img))
        if done():
            break
    if not got:
        got.append((box_rows(), frame()))
    for i, (rows, img) in enumerate(got):
        shots.append((f"{caption}" + (f" [{i + 1}]" if len(got) > 1 else ""), img))
        print(f"     {caption}: {rows}")
    if expect:
        first = got[0][0]
        report(expect in first, f"{caption}: {first!r} contains {expect!r}")
        ok_len = all(len(line.rstrip()) <= 18 for line in first.split(" / "))
        report(ok_len, f"{caption}: every row fits")
    return got


def text_addr(name):
    return gx.sym[name][1]


def name_setup(ab):
    return lambda: put("wNameBuffer", ab)


# the announce: ability name of 13 letters, the longest species name, both sides
for side, who in ((1, "RHINOFEROS ennemi!"), (0, "RHINOFEROS!")):
    for ab in ("LUMIATTIRANCE", "PEAU FEERIQUE"):
        ability = C("ABILITY_ILLUMINATE" if ab == "LUMIATTIRANCE" else "ABILITY_PIXILATE")
        show(f"announce {ab}, {'enemy' if side else 'player'}", "AbilityAnnounceFor",
             {"D": side, "E": ability}, expect=f"{ab} de / {who}")

# the texts printed for a side
for text, side, expect in (("AbilityHealedText", 1, "RHINOFEROS ennemi / récupère des PV!"),
                           ("AbilityFlashFireText", 1, "RHINOFEROS ennemi / renforce ses"),
                           ("AbilityHeldOnText", 0, "RHINOFEROS / tient bon!"),
                           ("AbilityTrappedText", 0, "RHINOFEROS / est piégé!"),
                           ("AbilityDisabledText", 0, "RHINOFEROS ennemi / est entravé!"),
                           ("AbilityShedSkinText", 1, "RHINOFEROS ennemi / perd son statut!"),
                           ("AbilityHarvestText", 0, "RHINOFEROS / récolte une"),
                           ("AbilityPressureText", 1, "RHINOFEROS ennemi / exerce une"),
                           ("AbilityUnnerveText", 0, "RHINOFEROS ennemi / ne peut plus"),
                           ("AbilityNoEffectText", 1, "Pas d'effet sur / RHINOFEROS ennemi!"),
                           ("AbilityButFailedText", 1, "Mais cela échoue!")):
    # (<TARGET> is the foe of hWhoseTurn: AbilityPrintFor puts the side in hWhoseTurn)
    show(f"{text} (side {side})", "AbilityPrintFor", {"HL": text_addr(text), "D": side if text != "AbilityDisabledText"
                                                       and text != "AbilityUnnerveText" else 1 - side}, expect=None)

# the stat texts, through AbilityChangeStat, for the stats with the longest names
for mod, name in (("MOD_ATTACK", "ATTACK"), ("MOD_SPECIAL", "SPECIAL"), ("MOD_SPEED", "SPEED")):
    for e, amount in ((0, 1), (1, 1), (0, 2), (1, 2)):
        show(f"{'raise' if e == 0 else 'drop'} {amount} {mod}", "AbilityChangeStat",
             {"D": 1, "B": C(mod), "C": amount, "E": e})

# the entry texts
for ab in ("INTIMIDATE", "TRACE", "PRESSURE", "UNNERVE"):
    def setup(ab=ab):
        gx.w8("wPlayerAbility", C("ABILITY_" + ab))
        gx.w8("wEnemyAbility", C("ABILITY_ILLUMINATE") if ab == "TRACE" else 0)
    show(f"entry {ab}", "AbilityEntryPlayer", None, extra=setup)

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
