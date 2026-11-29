"""B6.4: what the player sees of an egg (captures, review sheet). Party: Mewtwo, an egg of
Pikachu (3 cycles left), an egg of Eevee (30), Kadabra, Mew, Roucool.

  - START > POKéMON: the eggs show "OEUF" and their icon, no HP bar, level or status;
  - its submenu has STATS / ORDRE / RETOUR only, even with an HM in the bag;
  - STATS: the egg picture (the 7x7 tiles in the order of a flipped picture), name, ID,
    trainer, and the note of the counter: > 40 cycles, 11-40, 6-10, <= 5 (4 captures);
    A or B closes it and the party menu is there again; no cry, no Pokédex mark;
  - ORDRE: an egg can be moved (list, struct, name and OT together);
  - OBJET > POTION > USE: an egg is refused with the item text, the menu stays;
  - PC: STOCKER refuses the last mon that is not an egg; an egg is stored (it is EGG in the box
    list, the struct keeps the species and the counter) and RETIRER brings it back as an egg
    (0 HP, same counter, real species in the struct);
  - the review sheet `b64_review_sheet.png`."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX

gx = GX("b64_egg_screens", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
EGG = C("EGG")
M = "HandleMenuInput"
gx.watch(M, "EggStatusScreen", "PlayCry")
ok = True
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rows(a=0, b=18):
    return [gx.screen_text(0, r) for r in range(a, b)]


def shot(label, caption):
    shots.append((caption, gx.snap(label)))


def sp(i, lst="wPartySpecies"):
    return gx.mem(gx.addr(lst) + i)


gx.make_egg(1, cycles=3, species="PIKACHU")
gx.make_egg(2, cycles=30, species="EEVEE")
potion = gx.give_item("POTION", 3)
gx.give_item("HM_CUT")

# ---------------------------------------------------------------- party menu and submenu
gx.start_menu("POKéMON")
gx.until_called(M, None)
gx.tick(30)
shot("a_party", "START > POKéMON: two eggs")
for i in (1, 2):
    row = gx.screen_text(4, i * 2 + 1, 16)
    check(f"party row of egg {i}: name and no HP / level / status",
          gx.screen_text(3, i * 2, 6).startswith("OEUF") and row.strip() == "" and
          gx.screen_text(9, i * 2, 11).strip() == "", (gx.screen_text(3, i * 2, 12), row))
check("party row of a mon: level and HP", "100" in gx.screen_text(9, 0, 11) and "/" in gx.screen_text(9, 1, 11),
      (gx.screen_text(9, 0, 11), gx.screen_text(9, 1, 11)))


def pick(slot):
    """From the party menu: the submenu of party slot `slot`."""
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called(M, None)
    gx.tick(10)


def party_menu_back():
    gx.until_called(M, None, max_frames=300)
    gx.tick(20)


pick(1)
shot("b_submenu", "an egg: STATS / ORDRE / RETOUR")
sub = [gx.screen_text(11, r, 9) for r in range(10, 18)]
words = [w.replace("│", "").replace("▶", "").strip() for w in sub if any(c.isalpha() for c in w)]
check("submenu of an egg: STATS / ORDRE / RETOUR (no field move)", words == ["STATS", "ORDRE", "RETOUR"], words)

# ---------------------------------------------------------------- status screen
def dex():
    return bytes(gx.mem(a) for lo, hi in (("wPokedexOwned", "wPokedexOwnedEnd"), ("wPokedexSeen", "wPokedexSeenEnd"))
                 for a in range(gx.addr(lo), gx.addr(hi)))


dex_before = dex()
NOTES = [(1, 3, "bruit"), (1, 8, "déplace"), (2, 20, "attendre"), (2, 60, "sûrement")]
first = True
for slot, counter, word in NOTES:
    gx.w8("wPartyMon1Happiness", counter, slot * 44)
    if not first:
        pick(slot)
    first = False
    gx.press("a")                 # STATS (the cursor starts on it)
    check(f"counter {counter}: the egg screen opens", gx.until_called("EggStatusScreen", None, max_frames=300))
    gx.tick(60)
    r = rows()
    check(f"counter {counter}: note with '{word}'", any(word in line for line in r[9:17]), r[10:16])
    check(f"counter {counter}: name OEUF, ID number, trainer",
          "OEUF" in r[1] and any(ch.isdigit() for ch in r[4][9:]) and "DO" in r[5] and r[6][12:].strip() != "",
          (r[1], r[4], r[5], r[6]))
    pic = [gx.tile(1 + 6 - c, rr) for rr in range(7) for c in range(7)]
    check(f"counter {counter}: the 7x7 picture, tile ids 0-48", sorted(pic) == list(range(49)), pic[:8])
    shot(f"c_status_{counter}", f"STATS of an egg, {counter} cycles left")
    cries = gx.hits["PlayCry"]
    gx.press("b", after=40)
    party_menu_back()
    check(f"counter {counter}: B closes it, the party menu is back", gx.on_screen("OEUF") and not gx.on_screen("bruit"),
          rows()[0])
    check(f"counter {counter}: no cry", gx.hits["PlayCry"] == cries)

check("the status screens of the eggs marked nothing in the Pokédex", dex() == dex_before)

# ---------------------------------------------------------------- ORDRE moves an egg with its data
gx.w8("wPartyMon1Happiness", 30, 2 * 44)
pick(2)
gx.press("down", after=6)       # ORDRE
gx.press("a", after=10)
gx.menu_select(0)
gx.press("a", after=20)         # swap with Mewtwo
gx.tick(30)
nick = lambda i: gx.screen_text(3, i * 2, 6).strip()
check("ORDRE: the egg and Mewtwo traded places (list, name and counter)",
      sp(0) == EGG and sp(2) == C("MEWTWO") and nick(0).startswith("OEUF") and gx.r8("wPartyMon1Happiness") == 30
      and gx.mem(gx.addr("wPartyMon1")) == C("EEVEE"),
      (hex(sp(0)), hex(sp(2)), nick(0), gx.r8("wPartyMon1Happiness")))
shot("d_swapped", "ORDRE: the Eevee egg moved to the top")
gx.press("b", after=20)
gx.settle()


# ---------------------------------------------------------------- items
gx.w16("wPartyMon1HP", 5, 3 * 44)  # Kadabra: hurt, so Potion has an effect
gx.start_menu("OBJET")
gx.until_called(M, None)
gx.tick(10)
gx.list_select(potion)
gx.press("a")                      # USE / TOSS
gx.until_called(M, None)
gx.tick(6)
gx.press("a")                      # USE
gx.until_called(M, None, max_frames=300)
gx.tick(30)
check("the party menu of the item", gx.on_screen("OEUF") and gx.on_screen("MEWTWO"), rows()[0])
gx.menu_select(0)                  # the egg
gx.press("a", after=1)
text = ""
for _ in range(240):
    gx.tick()
    t = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    text = t if len(t) > len(text) else text
    if "OEUF." in text:
        gx.tick(10)
        shot("e_item_refused", "POTION on an egg")
        break
check("Potion on an egg: refused with the item text", "s'utilise" in text and "OEUF" in text, text)
gx.press("a", after=60)
check("the party menu is still there, nothing was used", gx.on_screen("MEWTWO") and gx.r8("wNumBagItems") > 0
      and gx.r8("wBagItems", 2 * potion + 1) == 3, gx.r8("wBagItems", 2 * potion + 1))
check("the egg is still at 0 HP", gx.r16("wPartyMon1HP", 0) == 0)
gx.menu_select(3)                  # Kadabra: the item works
gx.press("a", after=1)
gx.a_until(lambda: gx.r8("wBagItems", 2 * potion + 1) == 2, 12, gap=40)
check("Potion on a mon: used", gx.r8("wBagItems", 2 * potion + 1) == 2, gx.r8("wBagItems", 2 * potion + 1))
gx.settle()

# ---------------------------------------------------------------- PC
gx.set_event("EVENT_GOT_BOX_LINK", True)
for i in (3, 4, 5):                # only Mewtwo can fight: the others become eggs
    gx.make_egg(i, cycles=40 + i, species=("KADABRA", "MEW", "PIDGEY")[i - 3])
gx.set_mem(gx.addr("wPartySpecies") + 0, EGG)   # (slot 0 is the Eevee egg, slot 2 Mewtwo)
gx.start_menu("PC")
gx.until_called(M, None, max_frames=900)
gx.tick(20)
gx.press("a", after=30)
gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
gx.tick(20)
gx.menu_select(1)                  # STOCKER
gx.press("a", after=1)
gx.until_called(M, None, max_frames=300)
gx.tick(20)
shot("f_pc_deposit_list", "PC > STOCKER: the party list")
gx.menu_select(2)                  # Mewtwo, the only one that can fight
gx.press("a", after=1)
seen = []
for k in range(500):
    gx.tick()
    for y in (14, 16):
        line = gx.screen_text(1, y, 18).strip()
        if line and line not in seen:
            seen.append(line)
    if k % 50 == 49:
        gx.press("a", after=0)
    if any("déposer" in l for l in seen) and not shots[-1][0].startswith("PC: the last"):
        shot("g_pc_refused", "PC: the last mon that can fight")
    if any("combattre" in l for l in seen):
        break
text = " ".join(seen)
check("PC: the last mon that is not an egg is refused", "combattre" in text, text)
check("PC: still 6 in the party", gx.r8("wPartyCount") == 6 and gx.r8("wBoxCount") == 0)
gx.tick(20)
ROUTINES = {}


def say(until, presses=400):
    """Press A through the texts until one of the lines on screen contains `until`."""
    seen = []
    for k in range(presses):
        gx.tick()
        for y in (14, 16):
            line = gx.screen_text(1, y, 18).strip()
            if line and line not in seen:
                seen.append(line)
        if k % 40 == 39:
            gx.press("a", after=0)
        if any(until in l for l in seen):
            break
    return " ".join(seen)


# an egg is stored: the Eevee egg (party slot 0), then the other deposits are refused by the same rule
gx.a_until(lambda: gx.on_screen("Que faire") and not gx.on_screen("peux pas"), 12, gap=40)
gx.until_called(M, None, max_frames=300)
gx.tick(20)
gx.menu_select(1)
gx.press("a", after=1)              # STOCKER: the list
gx.until_called(M, None, max_frames=300)
gx.tick(20)
gx.menu_select(0)
gx.press("a", after=1)              # the small menu: STOCKER
gx.until_called(M, None, max_frames=300)
gx.tick(20)
shot("h_pc_deposit_menu", "PC: an egg in the party list, its menu")
gx.press("a", after=1)
text = say("stocké")
check("PC: an egg is stored", "OEUF" in text and "boîte" in text or "stocké" in text, text)
gx.tick(60)
check("PC: the box list holds EGG, the struct its species and counter",
      gx.r8("wBoxCount") >= 1 and gx.mem(gx.addr("wBoxSpecies")) == EGG
      and gx.mem(gx.addr("wBoxMon1")) in (C("EEVEE"), C("PIKACHU"), C("KADABRA"), C("MEW"), C("PIDGEY"))
      and gx.r8("wBoxMon1Happiness") in (3, 30, 43, 44, 45),
      (gx.r8("wBoxCount"), hex(gx.mem(gx.addr("wBoxSpecies"))), hex(gx.mem(gx.addr("wBoxMon1"))),
       gx.r8("wBoxMon1Happiness")))
check("PC: the egg left the party", gx.r8("wPartyCount") < 6, gx.r8("wPartyCount"))
for _ in range(3):                   # back to the PC menu, however many "deposit more" lists came up
    if gx.on_screen("RETIRER") and gx.on_screen("Que faire"):
        break
    gx.press("b", after=40)
gx.tick(30)
gx.menu_select(0)                    # RETIRER
gx.press("a", after=1)
gx.until_called(M, None, max_frames=300)
gx.tick(30)
shot("i_pc_withdraw_list", "PC > RETIRER: the egg in the box")
check("PC: the box list shows OEUF", gx.on_screen("OEUF"), rows(2, 10))
gx.menu_select(0)
gx.press("a", after=1)
gx.until_called(M, None, max_frames=300)
gx.tick(10)
gx.press("down", after=6)            # STATS
n = gx.hits["EggStatusScreen"]
gx.press("a", after=1)
check("PC: STATS of the egg in the box: its screen", gx.until_called("EggStatusScreen", None, max_frames=300))
gx.tick(60)
check("PC: ... with its note", gx.on_screen("OEUF") and (gx.on_screen("attendre") or gx.on_screen("bruit") or gx.on_screen("bouge")),
      rows(9, 17))
shot("j_box_egg_status", "PC: STATS of an egg in the box")
gx.press("b", after=60)
gx.until_called(M, None, max_frames=300)
gx.tick(20)
box0 = (gx.mem(gx.addr("wBoxMon1")), gx.r8("wBoxMon1Happiness"))   # (the egg taken out: the first of the box)
gx.menu_select(0)
gx.press("a", after=1)              # RETIRER (the first entry of the small menu)
say("retiré", 600)
gx.tick(60)
# (several may have come out: the menu offers the next one)
eggs = [(gx.mem(gx.addr("wPartyMon1") + i * 44), gx.r8("wPartyMon1Happiness", i * 44), gx.r16("wPartyMon1HP", i * 44),
         gx.r8("wPartyMon1Level", i * 44)) for i in range(gx.r8("wPartyCount")) if sp(i) == EGG]
check("PC: the withdrawn eggs are eggs again: 0 HP, a level, the species and counter they had in the box",
      (box0 + (0,)) in [e[:3] for e in eggs] and all(e[2] == 0 and e[3] > 0 for e in eggs), (box0, eggs))
gx.settle()

# ---------------------------------------------------------------- the review sheet
cols = 3
w = 330
rows_n = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 10) + 10, rows_n * (w + 34) + 10), (28, 28, 34))
d = ImageDraw.Draw(sheet)
for k, (caption, path) in enumerate(shots):
    im = Image.open(path).convert("RGB").crop((0, 0, 480, 432)).resize((w, int(w * 432 / 480)), Image.NEAREST)
    x, y = 10 + (k % cols) * (w + 10), 10 + (k // cols) * (w + 34)
    d.text((x, y), caption, fill=(255, 224, 140))
    sheet.paste(im, (x, y + 14))
sheet_path = gx.out_dir / "b64_review_sheet.png"
sheet.save(sheet_path)
print("sheet", sheet_path)
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
