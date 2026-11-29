"""B6.4: eggs in battle (captures). Party: egg, egg, Kadabra, Mew, Roucool (+ Mewtwo moved to
the end): a wild battle sends out the first mon that can fight (not an egg); in the PKMN menu
an egg shows its name and icon only, its submenu has SWITCH / STATS / CANCEL, SWITCH says
"an egg cannot fight" and stays in the party menu, STATS opens the egg's screen and comes
back; the battle goes on with the same mon. AnyPartyAlive ignores the eggs (a party of eggs
and fainted mons is a white-out: in isolation, then in a real battle where the last mon that
can fight faints), and the mirror match leaves them out."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b64_egg_battle", video=False)
gx.boot_debug()
C = gx.const
EGG = C("EGG")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def swap(i, j):
    for label, size in (("wPartySpecies", 1), ("wPartyMon1", 44), ("wPartyMonOT", 11), ("wPartyMonNicks", 11)):
        a, b = gx.addr(label) + i * size, gx.addr(label) + j * size
        va, vb = [gx.mem(a + k) for k in range(size)], [gx.mem(b + k) for k in range(size)]
        for k in range(size):
            gx.set_mem(a + k, vb[k])
            gx.set_mem(b + k, va[k])


def rows():
    return [gx.screen_text(0, r) for r in range(18)]


# party: Mewtwo, Kadabra, Mew, Roucool, ... -> egg, egg, Kadabra, Mew, Roucool, Mewtwo
swap(0, 5)  # Roucool first
gx.make_egg(0, cycles=3, species="PIKACHU")
gx.make_egg(1, cycles=30, species="EEVEE")
print("party", [hex(gx.mem(gx.addr("wPartySpecies") + i)) for i in range(6)])
gx.watch("StatusScreen", "EggStatusScreen", "HasMonFainted", "PrintNoWillText")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
check("battle starts", gx.battle_menu())
first = gx.r8("wPlayerMonNumber")
check("the first mon out is the first that can fight", first == 2 and gx.r8("wBattleMonSpecies") == gx.mem(gx.addr("wPartySpecies") + 2),
      (first, hex(gx.r8("wBattleMonSpecies"))))

gx.press("right", after=6)          # PKMN
gx.press("a", after=40)
gx.until_called("HandleMenuInput", None, max_frames=200)
gx.tick(20)
gx.snap("a_battle_party")
r = rows()
check("party menu: egg rows have a name and no HP / level",
      "OEUF" in r[0] + r[2] and all(not any(ch.isdigit() for ch in gx.screen_text(9, y, 11)) for y in (0, 1, 2, 3)),
      [gx.screen_text(0, y) for y in (0, 1, 2, 3)])
gx.press("a", after=20)             # the first egg
gx.until_called("HandleMenuInput", None, max_frames=100)
gx.tick(10)
gx.snap("b_battle_submenu")
sub = " ".join(gx.screen_text(10, y, 10).strip() for y in range(8, 18))
words = [w.replace("│", "").replace("▶", "").strip() for w in
         (gx.screen_text(11, y, 9) for y in range(8, 18)) if any(c.isalpha() for c in w)]
check("battle submenu of an egg: SWITCH (ORDRE) / STATS / CANCEL (RETOUR)", words == ["ORDRE", "STATS", "RETOUR"],
      (words, sub))

# SWITCH (first entry here: the submenu cursor starts on it)
gx.press("a", after=1)
text = ""
for _ in range(300):
    gx.tick()
    t = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    text = t if len(t) > len(text) else text
    if "battre" in text and "battre" in t:
        gx.tick(10)
        gx.snap("c_egg_cannot_fight")
        break
check("SWITCH on an egg: it cannot fight", "battre" in text, text)
check("HasMonFainted ran, the mon in battle is unchanged", gx.hits["HasMonFainted"] >= 1 and gx.r8("wPlayerMonNumber") == 2)
gx.press("a", after=60)             # the text's arrow: the party menu comes back
gx.snap("d_after_refusal")
check("back in the party menu with the eggs listed", gx.on_screen("OEUF") and not gx.on_screen("battre"), rows()[0])

# the cursor is on the first egg; STATS is the second entry of its submenu
gx.press("a", after=20)
gx.until_called("HandleMenuInput", None, max_frames=100)
gx.press("down", after=6)
gx.press("a", after=1)
check("STATS of an egg opens its screen", gx.until_called("EggStatusScreen", None, max_frames=300))
gx.tick(60)
gx.snap("e_egg_screen_in_battle")
check("the egg screen: its name and note", gx.on_screen("OEUF") and gx.on_screen("bruit"), rows()[10])
gx.press("b", after=60)
check("back in the battle, same mon out", gx.in_battle() and gx.r8("wPlayerMonNumber") == 2)

# review sheet of the captures
from PIL import Image, ImageDraw
caps = [("a_battle_party", "PKMN: eggs in the battle party menu"), ("b_battle_submenu", "an egg's submenu"),
        ("c_egg_cannot_fight", "SWITCH on an egg"), ("e_egg_screen_in_battle", "STATS of an egg in battle")]
w = 330
sheet = Image.new("RGB", (2 * (w + 10) + 10, 2 * (w + 34) + 10), (28, 28, 34))
d = ImageDraw.Draw(sheet)
for k, (label, caption) in enumerate(caps):
    im = Image.open(gx.out_dir / f"b64_egg_battle_{label}.png").convert("RGB").crop((0, 0, 480, 432))
    x, y = 10 + (k % 2) * (w + 10), 10 + (k // 2) * (w + 34)
    d.text((x, y), caption, fill=(255, 224, 140))
    sheet.paste(im.resize((w, int(w * 432 / 480)), Image.NEAREST), (x, y + 14))
sheet.save(gx.out_dir / "b64_battle_sheet.png")
gx.close()
gx = GX("b64_egg_battle2", video=False)
gx.boot_debug()
C = gx.const
EGG = C("EGG")
gx.make_egg(1, cycles=3)
gx.make_egg(2, cycles=30, species="EEVEE")
for i in (0, 3, 4, 5):
    gx.w16("wPartyMon1HP", 0, i * 44)
r = gx.call("AnyPartyAlive")
check("AnyPartyAlive: eggs and fainted mons only: nobody", r["D"] == 0, r["D"])
gx.w16("wPartyMon1HP", 5, 3 * 44)
r = gx.call("AnyPartyAlive")
check("AnyPartyAlive: one mon with HP", r["D"] != 0)

mine = [(gx.mem(gx.addr("wPartyMon1") + i * 44), gx.r8("wPartyMon1Level", i * 44)) for i in range(6) if i not in (1, 2)]
gx.w8("wEnemyPartyCount", 0)
gx.w8("wTrainerNo", C("MIRROR_TRAINER_NO"))
gx.call("ReadGeneratedTrainer", {"A": C("MIRROR_TRAINER_NO")})
theirs = [(gx.r8("wEnemyPartySpecies", i), gx.r8("wEnemyMon1Level", i * 44)) for i in range(gx.r8("wEnemyPartyCount"))]
check("mirror match: the party without its eggs", theirs == mine, f"{theirs} vs {mine}")
moves = all(gx.r8("wEnemyMon1Moves", i * 44 + k) == gx.r8("wPartyMon1Moves", j * 44 + k)
            for i, j in enumerate((0, 3, 4, 5)) for k in range(4))
check("mirror match: their moves are the mons' moves, no gap", moves)
gx.close()

# ---------------------------------------------------------------- a real white-out
gx = GX("b64_egg_battle3", video=False)
gx.boot_debug()
C = gx.const
EGG = C("EGG")
gx.make_egg(1, cycles=3)
gx.make_egg(2, cycles=30, species="EEVEE")
gx.w8("wPartyMon1Level", 5)           # the only mon that can fight: slot 0, 1 HP, nothing to hurt a level 100 Mewtwo
gx.w16("wPartyMon1HP", 1)
for i in (3, 4, 5):                   # the others are fainted
    gx.w16("wPartyMon1HP", 0, i * 44)
gx.watch("HandlePlayerBlackOut")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 100)
gx.w8("wCurOpponent", C("MEWTWO"))
check("battle starts (eggs and fainted mons behind one mon with 1 HP)", gx.battle_menu())
for k in range(4):                    # the enemy only has damaging moves
    gx.w8("wEnemyMonMoves", C("TACKLE"), k)
    gx.w8("wEnemyMonPP", 35, k)
for _ in range(8):                    # FIGHT until the mon is down (an enemy turn can miss)
    if not gx.battle_turn(0):
        break
    gx.w16("wPartyMon1HP", 1)
gx.settle()
check("the battle is over", not gx.in_battle())
check("... by a white-out: HandlePlayerBlackOut ran", gx.hits["HandlePlayerBlackOut"] == 1, gx.hits["HandlePlayerBlackOut"])
check("... the eggs are still eggs with no HP, the party is whole",
      gx.r8("wPartyCount") == 6 and all(gx.mem(gx.addr("wPartySpecies") + i) == EGG for i in (1, 2))
      and all(gx.r16("wPartyMon1HP", i * 44) == 0 for i in (1, 2)),
      [hex(gx.mem(gx.addr("wPartySpecies") + i)) for i in range(6)])
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
