"""B9.10: the texts of the stage II abilities with the longest names and the new messages, rendered in a real battle screen and
checked on the tile map: the announce of the 12-letter names with the longest species name ("PEAU CELESTE de /
RHINOFEROS ennemi!"), SUINTEMENT, BOOM FINAL, RAMASSAGE (the longest item names), the stat texts of the stage II reactions.
Contact sheets in ~/Images/pokemon-gx-tests/b910/ (look at them: the check only says the rows fit)."""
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


r = AbilityRun("b910_texts")
gx = r.gx
C = r.C
out = OUT_DIR / "b910"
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


def show(caption, label, regs, expect=None, extra=None, wait=30):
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
        elif n == wait and not got and not done():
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


# the announce: the 12-letter stage II names, both sides
NAMES = (("ARMUROUILLEE", "WEAK_ARMOR"), ("PIEDS CONFUS", "TANGLED_FEET"), ("POING DE FER", "IRON_FIST"),
         ("LENTITEINTEE", "TINTED_LENS"), ("ANNULE GARDE", "NO_GUARD"), ("MULTIECAILLE", "MULTISCALE"),
         ("ECAILLE SPE.", "MARVEL_SCALE"), ("PEAU CELESTE", "AERILATE"))
for side, who in ((1, "RHINOFEROS ennemi!"), (0, "RHINOFEROS!")):
    for ab, const in NAMES:
        show(f"announce {ab}, {'enemy' if side else 'player'}", "AbilityAnnounceFor",
             {"D": side, "E": C("ABILITY_" + const)}, expect=f"{ab} de / {who}")

# the new texts printed for a side (AbilityPrintFor puts the side in hWhoseTurn: <USER> is that side)
for text, side, expect in (("AbilityOozeText", 1, "RHINOFEROS ennemi / perd des PV!"),
                           ("AbilityOozeText", 0, "RHINOFEROS / perd des PV!"),
                           ("AbilityAftermathText", 1, "RHINOFEROS ennemi / est blessé!"),
                           ("AbilityAftermathText", 0, "RHINOFEROS / est blessé!")):
    got = show(f"{text} (side {side})", "AbilityPrintFor", {"HL": text_addr(text), "D": side})
    report(expect in got[0][0], f"{text} (side {side}): {got[0][0]!r} contains {expect!r}")
    report(all(len(line.rstrip()) <= 18 for line in got[0][0].split(" / ")), f"{text} (side {side}): every row fits")

# RAMASSAGE: "NOM / ramasse / OBJET!", the longest item names of the table, through the real routine (forced draws)
import breeding_tools as B
rom = B.Rom(gx)
NUM = C("NUM_POKEMON_INDEXES")
ITEMS = [rom.byte("AbilityPickupItems", i) for i in range(32)]


def mon_row(sp):
    o = rom.off("MonAbilities", (sp - 1) * 3)
    return tuple(rom.rom[o:o + 3])


PICK = next(sp for sp in range(1, NUM + 1) if mon_row(sp)[0] == C("ABILITY_PICKUP"))
names = {}
for it in sorted(set(ITEMS)):
    gx.w8("wNamedObjectIndex", it)
    gx.call("GetItemName")
    names[it] = bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(14))
length = lambda it: names[it].index(0x50) if 0x50 in names[it] else 14
longest = sorted(sorted(set(ITEMS)), key=length)[-3:]
for it in longest:
    idx = ITEMS.index(it)

    def setup(idx=idx):
        gx.w8("wPartyCount", 1)
        gx.w8("wPartySpecies", PICK)
        gx.w8("wPartySpecies", 0xFF, 1)
        gx.w8("wPartyMon1", PICK, C("MON_SPECIES"))
        gx.w8("wPartyMon1", (1 << C("BIT_NATURE_V4")) | C("ABILITY_SLOT_1") | 3, C("MON_NATURE"))
        gx.w8("wPartyMon1", [1, 20, 40, 60][idx // 8], C("MON_LEVEL"))
        gx.w8("wPartyMon1", 0, C("MON_ITEM"))
        put("wPartyMonNicks", "RHINOFEROS")
    with B.ForcedRandom(gx, [0, idx % 8]) as fr:
        fr.start()
        got = show(f"RAMASSAGE item {it} ({length(it)} letters)", "AbilityAfterBattle", None, extra=setup, wait=700)
        fr.stop()
    report("ramasse" in got[-1][0] and all(len(line.rstrip()) <= 18 for line in got[-1][0].split(" / ")),
           f"RAMASSAGE item {it}: {got[-1][0]!r} every row fits")

# the stat texts of the stage II reactions: Attack +1 (JUSTIFIED, MOXIE), +2 (DEFIANT), Defense -1 and Speed +2 (WEAK ARMOR), Speed +1
for mod, e, amount in (("MOD_ATTACK", 0, 1), ("MOD_ATTACK", 0, 2), ("MOD_ATTACK", 0, 6), ("MOD_DEFENSE", 1, 1), ("MOD_SPEED", 0, 2), ("MOD_SPEED", 0, 1)):
    for side in (0, 1):
        show(f"{'raise' if e == 0 else 'drop'} {amount} {mod}, side {side}", "AbilityChangeStat",
             {"D": side, "B": C(mod), "C": amount, "E": e})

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
