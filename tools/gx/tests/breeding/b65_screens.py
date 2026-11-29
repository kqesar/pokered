"""B6.5: what the player sees of the second slot (captures, review sheet `b65_review_sheet.png`).

  - the Day Care room: the gentleman and the old woman sit either side of the table;
  - the party menu of both keepers (DAYCARE_PARTY_MENU) shows the gender under each name (the tile at
    column 3 of the HP line: male, female, nothing for a genderless mon or an egg); every other party
    menu (START, items, Name Rater) does not;
  - the old woman's dialogue: introduction, which mon, kept, grown + fee, given back, no room, no money,
    a mon that knows an HM move, an egg refused."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX
import daycare_tools as D

gx = GX("b65_screens", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
MALE, FEMALE = 0xEF, 0xF5
ok = True
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def shot(caption, label):
    shots.append((caption, gx.out_dir / f"b65_screens_{label}.png"))


def set_dvs(slot, dvs):
    gx.w8("wPartyMon1DVs", dvs[0], slot * 44)
    gx.w8("wPartyMon1DVs", dvs[1], slot * 44 + 1)


D.enter(gx)
D.set_money(gx, 99999)
# Mewtwo (genderless), Exeggutor (F50), Haunter (F50), Kadabra (F25), Mew (genderless), Pidgey (F50)
set_dvs(1, (0x2B, 0x2A))      # Attack 2, Speed 2: $22 <= threshold: female
set_dvs(2, (0x97, 0xC7))      # Attack 9, Speed 12: $9C: male
set_dvs(3, (0x2B, 0x2A))      # $22 <= $3F: female
set_dvs(5, (0xF0, 0xF0))      # $FF: male
EXPECT = [None, FEMALE, MALE, FEMALE, None, MALE]
gx.snap("room_start")
gx.walk_to(4, 5)
gx.tick(10)
gx.snap("room")
shot("the Day Care: gentleman (2,3), old woman (5,3)", "room")


def party_glyphs():
    return [gx.tile(3, 2 * i + 1) for i in range(gx.r8("wPartyCount"))]


# ---------------------------------------------------------------- the gender in the party menu, both keepers
for who in D.KEEPER:
    seen = {}

    def grab():
        seen["glyphs"] = party_glyphs()
        seen["names"] = [gx.screen_text(3, 2 * i, 10).strip() for i in range(6)]

    D.face(gx, who)
    gx.press("a", after=20)
    assert gx.until_called(D.YESNO)
    gx.until_called(D.MENU, None, max_frames=120)
    gx.press("a")
    assert gx.until_called(D.PARTY)
    gx.until_called(D.MENU, None, max_frames=120)
    gx.tick(20)
    grab()
    gx.snap(f"party_{who}")
    shot(f"{who}: the party menu with the gender", f"party_{who}")
    glyphs = [g if g in (MALE, FEMALE) else None for g in seen["glyphs"]]
    check(f"{who}: gender under each name (genderless and eggs: nothing)", glyphs == EXPECT, [hex(g) for g in seen["glyphs"]])
    check(f"{who}: the names are intact", seen["names"][:4] == ["MEWTWO", "NOADKOKO", "SPECTRUM", "KADABRA"], seen["names"])
    gx.press("b")                       # leave
    gx.settle()
    gx.tick(10)

# an egg in the menu: no glyph on its row, the rest unchanged
saved_row = (gx.r8("wPartySpecies", 1), [gx.mem(gx.addr("wPartyMon1") + 44 + i) for i in range(44)],
             [gx.mem(gx.addr("wPartyMonNicks") + 11 + i) for i in range(11)])
gx.make_egg(1, cycles=20, species="EXEGGUTOR")
D.face(gx, "granny")
gx.press("a", after=20)
gx.until_called(D.YESNO)
gx.until_called(D.MENU, None, max_frames=120)
gx.press("a")
gx.until_called(D.PARTY)
gx.until_called(D.MENU, None, max_frames=120)
gx.tick(20)
g = [x if x in (MALE, FEMALE) else None for x in party_glyphs()]
check("an egg shows no glyph, the others keep theirs", g == [None, None, MALE, FEMALE, None, MALE], [hex(x) for x in party_glyphs()])
gx.snap("party_egg")
shot("granny: an egg has no gender", "party_egg")
gx.press("b")
gx.settle()
# row 1 is the Exeggutor it was, byte for byte (list entry, struct and nickname)
gx.set_mem(gx.addr("wPartySpecies") + 1, saved_row[0])
for i, v in enumerate(saved_row[1]):
    gx.set_mem(gx.addr("wPartyMon1") + 44 + i, v)
for i, v in enumerate(saved_row[2]):
    gx.set_mem(gx.addr("wPartyMonNicks") + 11 + i, v)

# ---------------------------------------------------------------- other party menus: no glyph
gx.start_menu("POKéMON")
gx.until_called(D.MENU, None, max_frames=120)
gx.tick(30)
check("START > POKéMON: no gender", all(g not in (MALE, FEMALE) for g in party_glyphs()), [hex(g) for g in party_glyphs()])
check("START > POKéMON: row 1 is the real NOADKOKO again", gx.screen_text(3, 2, 10).strip() == "NOADKOKO"
      and gx.r8("wPartySpecies", 1) == C("EXEGGUTOR"), gx.screen_text(3, 2, 10))
gx.snap("start_party")
shot("START > POKéMON: no gender", "start_party")
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle()

# ---------------------------------------------------------------- the old woman's dialogue
gx.w8("wPartyMon1Moves", C("TACKLE"), 5 * 44 + 2)     # Pidgey: no HM move
gx.w8("wPartyMon1PP", 35, 5 * 44 + 2)
D.converse(gx, "granny", ["yes", 1], shots={"Lequel": "which", "ne garde pas": "hm"})   # EXEGGUTOR knows HM moves
shot("granny: which mon?", "which")
shot("granny: a mon with an HM move", "hm")
D.converse(gx, "granny", ["yes", 5], shots={"veille": "kept"})
shot("granny: kept", "kept")
D.set_slot_exp(gx, "granny", 5460)       # Pidgey from level 5 to 20
D.converse(gx, "granny", ["no"], shots={"Oh, ton": "grown", "Cela fera": "fee"})
shot("granny: the mon has grown", "grown")
shot("granny: the fee", "fee")
D.set_money(gx, 99)
D.converse(gx, "granny", ["yes"], shots={"assez": "nomoney"})
shot("granny: not enough money", "nomoney")
D.set_money(gx, 99999)
n, species = gx.r8("wPartyCount"), [gx.r8("wPartySpecies", i) for i in range(8)]
gx.w8("wPartyCount", 6)
gx.w8("wPartySpecies", species[0], 5)
gx.w8("wPartySpecies", 0xFF, 6)
D.converse(gx, "granny", ["yes"], shots={"pleine": "full"})
shot("granny: the party is full", "full")
gx.w8("wPartyCount", n)
for i, v in enumerate(species):
    gx.w8("wPartySpecies", v, i)
D.converse(gx, "granny", ["yes", "yes"], shots={"Tiens, le voil": "back"})
shot("granny: given back", "back")
gx.close()

# ---------------------------------------------------------------- the review sheet
shots[:] = [(c, p) for c, p in shots if p.exists()]
cols = 3
w = 330
rows_n = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 10) + 10, rows_n * (w + 34) + 10), (28, 28, 34))
dr = ImageDraw.Draw(sheet)
for k, (caption, path) in enumerate(shots):
    im = Image.open(path).convert("RGB").crop((0, 0, 480, 432)).resize((w, int(w * 432 / 480)), Image.NEAREST)
    x, y = 10 + (k % cols) * (w + 10), 10 + (k // cols) * (w + 34)
    dr.text((x, y), caption, fill=(255, 224, 140))
    sheet.paste(im, (x, y + 14))
sheet_path = gx.out_dir / "b65_review_sheet.png"
sheet.save(sheet_path)
print("sheet", sheet_path)
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
