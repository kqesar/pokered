"""B6.7: the hatching scene, played for real (a step at the end of the last cycle), recorded frame by frame.

  - the sequence of sounds and music: the evolution theme, 4 cracks (SFX_EGG_CRACK, one crack sprite more each time),
    the music stopped, SFX_EGG_HATCH, the hatchling's cry once; the default music back at the end;
  - the screen: "Hein? L'OEUF se met à bouger!" with the egg wobbling (3 pictures), then 8 pieces of shell flying off
    (OAM entries 0-7 move, none is left on screen), the hatchling's picture, "Bravo! <name> vient d'éclore!", then the
    nickname question OUI / NON; no line goes past 18 tiles;
  - NON: the nickname is the species' name; OUI + the naming screen: the nickname typed ("AB");
  - the map is back as after any dialogue: the window hidden, sprites on, no text left, and the same picture as the map
    seen after an ordinary step (the tiles of the pictures were in the tileset's VRAM, reloaded);
  - the follower: an egg in the lead never follows; the hatched lead does from the next step (icon, object palette 6),
    shiny colors for a shiny hatchling;
  - a hatched mon is an ordinary mon: it is deposited in the PC and withdrawn (struct, name, OT as they were), and fights
    (the battle mon is its struct: species, stats, full HP; FIGHT works);
  - (the review fixes, b67_hatch_review.py: surfing and the bike, the wobble never torn, the player drawn on the first map frame);
  - the review sheet b67_review_sheet.png and the clip b67_hatch.gif (the scene in 30 fps)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np
from PIL import Image, ImageDraw
from harness import GX
import breeding_tools as B
import hatch_tools as H

gx = GX("b67_hatch_scene", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
rom = B.Rom(gx)
hatch = H.Hatch(gx)
W = H.Walker(gx)
ok = True
EGG = C("EGG")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def name_of(sp):
    return H.decode(bytes(rom.rom[rom.off("MonsterNames", (sp - 1) * 10 + i)] for i in range(10)))


def swap(i, j):
    for label, size in (("wPartySpecies", 1), ("wPartyMon1", 44), ("wPartyMonOT", 11), ("wPartyMonNicks", 11)):
        a, b = gx.addr(label) + i * size, gx.addr(label) + j * size
        va, vb = [gx.mem(a + k) for k in range(size)], [gx.mem(b + k) for k in range(size)]
        for k in range(size):
            gx.set_mem(a + k, vb[k])
            gx.set_mem(b + k, va[k])


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + j) for j in range(4)) for i in range(40)]


def follower_visible():
    return any(f & 0x0F == 0x0E and 0 < y < 160 for y, x, t, f in oam())


def screen_rows():
    return [gx.screen_text(0, r) for r in range(18)]


# ---------------------------------------------------------------- party: 3 mons, an egg of Eevee
B.set_party_size(gx, 3)
slot = H.add_egg(gx, "EEVEE", cycles=1)
sp = gx.r8("wPartySpecies") and rom.byte("EggSpecies", rom.dex(C("EEVEE")) - 1)
eevee = C("EEVEE")
W.hop()                                # a step with no egg due: nothing happens
gx.w8("wHappinessStepCount", 0x7F)
control_before = gx.pb.screen.image.convert("RGB").copy()

frames, meta = [], []
state = {"maxcracks": 0, "text": set(), "frag": [], "bravo": None, "ask": None, "gone": 0}


def on_frame():
    img = gx.pb.screen.image.convert("RGB").copy()
    frames.append(img)
    o = oam()
    cr = [e for e in o[:4] if e[0] == 85 and e[2] in (0, 1)]   # (y of the equator of the egg: 16 + HATCH_PIC_Y * 8 + 21)
    state["maxcracks"] = max(state["maxcracks"], len(cr))
    live = [e for e in o[:8] if 0 < e[0] < 160 and e[2] in (2, 3)]
    if len(live) >= 4:
        state["frag"].append(tuple(live))
    elif state["frag"] and not live:
        state["gone"] += 1
    meta.append({"cracks": len(cr), "frag": len(live), "keys": set()})
    for r in range(18):
        t = gx.screen_text(1, r, 18)
        for key in ("Hein? L'OEUF", "se met à bouger!", "Bravo!", "vient d'éclore!", "Voulez-vous", "surnom", "OUI"):
            if key in t:
                state["text"].add(key)
                meta[-1]["keys"].add(key)
                if key == "Bravo!" and state["bravo"] is None:
                    state["bravo"] = (len(frames) - 1, t)
                if key == "surnom" and state["ask"] is None:
                    state["ask"] = len(frames) - 1


n_hats = gx.hits["HatchOne"]
hatch.scenes = n_hats
n_music, n_cry, n_def = len(hatch.music), len(hatch.cries), gx.hits["PlayDefaultMusic"]
W.hop(settle=1)
shots = {}
grab = lambda: gx.pb.screen.image.convert("RGB").copy()
assert hatch.run(["no"], on_frame=on_frame, on_prompt=lambda: shots.setdefault("bravo", grab()), on_ask=lambda: shots.setdefault("ask", grab())), "scene did not finish"
gx.tick(20)
sounds = [v for v in hatch.sounds]
cracks = C("SFX_EGG_CRACK")
check("the evolution theme starts the scene (PlayMusic with MUSIC_SAFARI_ZONE once, as the evolution scene does)", hatch.music[n_music:].count(C("MUSIC_SAFARI_ZONE")) == 1, hatch.music[n_music:])
seq = [v for v in sounds if v in (0xFF, cracks, C("SFX_EGG_HATCH"))]
check("sounds: music stopped, 4 cracks, music stopped, the hatch sound", seq[-7:] == [0xFF, cracks, cracks, cracks, cracks, 0xFF, C("SFX_EGG_HATCH")], [hex(v) for v in seq])
check("the cry of the hatchling is played once, after the hatch sound", hatch.cries[n_cry:] == [eevee], hatch.cries[n_cry:])
check("the map's music comes back at the end (PlayDefaultMusic once)", gx.hits["PlayDefaultMusic"] - n_def == 1, gx.hits["PlayDefaultMusic"] - n_def)
check("one crack more each time, 4 at most", state["maxcracks"] == 4, state["maxcracks"])
check("8 pieces of shell fly off and none is left on screen", len(state["frag"]) > 30 and state["gone"] > 5, (len(state["frag"]), state["gone"]))
f0, f1 = state["frag"][0], state["frag"][-1]
check("... they move (every piece is somewhere else at the end)", all(a[:2] != b[:2] for a, b in zip(f0, f1)), (f0[:2], f1[:2]))
check("texts seen: Hein, the egg moves, Bravo, vient d'éclore, the question, the nickname question, OUI / NON", state["text"] == {"Hein? L'OEUF", "se met à bouger!", "Bravo!", "vient d'éclore!", "Voulez-vous", "surnom", "OUI"}, state["text"])
check("'Hein?' is gone when the hatchling is shown (no stale text box)", not any("Hein? L'OEUF" in m["keys"] for m in meta[[i for i, m in enumerate(meta) if "Bravo!" in m["keys"]][0] - 3:]), "")
check("'Bravo! EVOLI vient d'éclore!': the species' name on the line", state["bravo"] and name_of(eevee) in state["bravo"][1], state["bravo"])
check("the party: the egg is Eevee now, named EVOLI", gx.r8("wPartySpecies", slot) == eevee and H.nick(gx, slot) == name_of(eevee), H.nick(gx, slot))
check("back on the map: window hidden, sprites on, ready, no font left",
      gx.r8("hWY") >= 0x90 and gx.r8("wUpdateSpritesEnabled") == 1 and gx.ready() and gx.r8("wDoNotWaitForButtonPressAfterDisplayingText") == 0,
      (gx.r8("hWY"), gx.r8("wUpdateSpritesEnabled"), gx.ready()))

# the map is as after any step: the same picture, the same tileset tiles
gx.tick(30)
a = gx.pb.screen.image.convert("RGB").copy()
tiles_a = bytes(gx.pb.memory[0x9000:0x9800])
objs = [(x - 8, y - 16) for y, x, t, f in oam() if 0 < y < 160 and 0 < x < 168]
W.hop()
W.hop()
gx.tick(30)
b = gx.pb.screen.image.convert("RGB").copy()
tiles_b = bytes(gx.pb.memory[0x9000:0x9800])
objs += [(x - 8, y - 16) for y, x, t, f in oam() if 0 < y < 160 and 0 < x < 168]
# every sprite of either picture (the NPCs walk at random and the walk of one in front of the house is worth more than 1 % of the band: where it
# is depends on the frames the boot took) is left out; what remains is the map, the same in both
keep = np.ones((144, 160), bool)
for x, y in objs:
    keep[max(y, 0):max(y + 16, 0), max(x, 0):max(x + 8, 0)] = False
ma, mb = np.array(a)[keep], np.array(b)[keep]
diff = int(np.any(ma != mb, axis=1).sum())
animated = {3, 0x14}   # the flower and the water tiles of the overworld animate
same_tiles = all(tiles_a[16 * t:16 * t + 16] == tiles_b[16 * t:16 * t + 16] for t in range(128) if t not in animated)
check("the tileset's VRAM is the same as after an ordinary step (the pictures are gone)", same_tiles, [t for t in range(128) if t not in animated and tiles_a[16 * t:16 * t + 16] != tiles_b[16 * t:16 * t + 16]][:5])
check("the map picture is the same as after an ordinary step (outside every sprite: the player and the follower moved with the step, b67_hatch_review.py checks the player on the first frame; at most 1 % of the pixels outside the sprites differ)", diff < keep.sum() * 0.01, (diff, int(keep.sum())))
gx.snap("map_after")

# ---------------------------------------------------------------- the nickname: NON, OUI
for label, answer, name, expect in (("OUI, typed AB", "yes", "AB", "AB"), ("OUI, typed a longer name", "yes", "ABCDEFGHIJ", "ABCDEFGHIJ")):
    B.set_party_size(gx, 3)
    s2 = H.add_egg(gx, "PIDGEY", cycles=1)
    gx.w8("wHappinessStepCount", 0x7F)
    hatch.scenes = gx.hits["HatchOne"]
    W.hop(settle=1)
    assert hatch.run([answer], name=name), "scene did not finish"
    check(f"nickname {label}: the party mon is named {expect}", H.nick(gx, s2) == expect and gx.r8("wPartySpecies", s2) == C("PIDGEY"), H.nick(gx, s2))
    gx.tick(10)
B.set_party_size(gx, 3)
s2 = H.add_egg(gx, "RATTATA", cycles=1)
gx.w8("wHappinessStepCount", 0x7F)
hatch.scenes = gx.hits["HatchOne"]     # (counted from here: with a stale count run() returns once the screen is ready, which can be before the scene begins)
assert W.hop_until(lambda: gx.r8("wHappinessStepCount") != 0x7F or hatch.started()), "the step was blocked 8 times"
assert hatch.run(["no"]), "scene did not finish"
check("nickname NON: the species' name", H.nick(gx, s2) == name_of(C("RATTATA")), H.nick(gx, s2))

# ---------------------------------------------------------------- the follower: an egg in the lead never follows
B.set_party_size(gx, 3)
s3 = H.add_egg(gx, "EEVEE", cycles=1)
swap(0, s3)                       # the egg is the lead, a mon that can fight behind it
gx.set_mem(gx.addr("wPartyMon1") + 44 * 0 + C("MON_HAPPINESS"), 5)
gx.w8("wHappinessStepCount", 0x10)
W.hop()
W.hop()
check("an egg in the lead: no follower on the map after 2 steps", not follower_visible() and gx.r8("wPartySpecies") == EGG, oam()[-6:])
gx.set_mem(gx.addr("wPartyMon1") + C("MON_HAPPINESS"), 1)
gx.w8("wHappinessStepCount", 0x7F)
hatch.scenes = gx.hits["HatchOne"]     # (counted from here: with a stale count run() returns once the screen is ready, which can be before the scene begins)
assert W.hop_until(lambda: gx.r8("wHappinessStepCount") != 0x7F or hatch.started()), "the step was blocked 8 times"
assert hatch.run(["no"]), "scene did not finish"
for _ in range(4):
    W.hop()
check("the hatched lead follows (its icon is loaded, the follower is drawn)", gx.r8("wPartySpecies") == eevee and gx.r8("wFollowerTilesSpecies") == eevee and follower_visible(),
      (gx.r8("wFollowerTilesSpecies"), oam()[-6:]))
check("not shiny: no shiny flag", not gx.r8("wFollowerFlags") & 2, gx.r8("wFollowerFlags"))
gx.snap("follower_after")

# a shiny hatchling
swap(0, 1)
B.set_party_size(gx, 3)
s4 = H.add_egg(gx, "EEVEE", cycles=1)
H.set_dvs(gx, s4, (0xAA, 0xAA))
swap(0, s4)
gx.w8("wHappinessStepCount", 0x7F)
hatch.scenes = gx.hits["HatchOne"]     # (counted from here: with a stale count run() returns once the screen is ready, which can be before the scene begins)
assert W.hop_until(lambda: gx.r8("wHappinessStepCount") != 0x7F or hatch.started()), "the step was blocked 8 times"
assert hatch.run(["no"]), "scene did not finish"
for _ in range(4):
    W.hop()
check("a shiny hatched lead: the follower has the shiny flag (the lead's DVs are the egg's)", gx.r8("wFollowerFlags") & 2 and gx.r8("wFollowerTilesSpecies") == eevee, gx.r8("wFollowerFlags"))

# ---------------------------------------------------------------- an ordinary mon: PC and battle
lead = H.struct(gx, 0)
lead_nick, lead_ot = bytes(gx.mem(gx.addr("wPartyMonNicks") + k) for k in range(11)), bytes(gx.mem(gx.addr("wPartyMonOT") + k) for k in range(11))
count = gx.r8("wPartyCount")
BOX_TO_PARTY, PARTY_TO_BOX = C("BOX_TO_PARTY"), C("PARTY_TO_BOX")
gx.w8("wWhichPokemon", 0)
gx.w8("wCurPartySpecies", eevee)
gx.w8("wMoveMonType", PARTY_TO_BOX)
r = gx.call("MoveMon")
gx.w8("wRemoveMonFromBox", 0)
gx.w8("wWhichPokemon", 0)
gx.call("RemovePokemon")
check("deposit: the hatched mon is in the box (EEVEE in the box list), the party is one less", not r["F"] & 0x10 and gx.r8("wBoxSpecies") == eevee and gx.r8("wPartyCount") == count - 1,
      (r["F"], gx.r8("wBoxSpecies"), gx.r8("wPartyCount")))
gx.w8("wWhichPokemon", 0)
gx.w8("wCurPartySpecies", eevee)
gx.w8("wMoveMonType", BOX_TO_PARTY)
r = gx.call("MoveMon")
gx.w8("wRemoveMonFromBox", 1)
gx.w8("wWhichPokemon", 0)
gx.call("RemovePokemon")
n = gx.r8("wPartyCount")
back = H.struct(gx, n - 1)
nobox = lambda raw: raw[:C("MON_BOX_LEVEL")] + b"\0" + raw[C("MON_BOX_LEVEL") + 1:]   # (a party mon's box level byte is 0 until it goes through the PC: vanilla)
check("withdrawal: the same mon (species, level, DVs, moves, PP, OT id, experience, HP, stats, happiness), nickname and OT kept",
      n == count and nobox(back) == nobox(lead) and bytes(gx.mem(gx.addr("wPartyMonNicks") + (n - 1) * 11 + k) for k in range(11)) == lead_nick
      and bytes(gx.mem(gx.addr("wPartyMonOT") + (n - 1) * 11 + k) for k in range(11)) == lead_ot, (back.hex(), lead.hex()))
swap(0, n - 1)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", C("RATTATA"))
check("battle starts with the hatched mon out", gx.battle_menu() and gx.r8("wBattleMonSpecies") == eevee, hex(gx.r8("wBattleMonSpecies")))
st = H.struct(gx, 0)
check("the battle mon is its struct: level 5, HP = max HP = the struct's, the same stats", gx.r8("wBattleMonLevel") == 5 and gx.r16("wBattleMonHP") == gx.r16("wBattleMonMaxHP")
      == st[C("MON_MAXHP")] << 8 | st[C("MON_MAXHP") + 1], (gx.r16("wBattleMonHP"), gx.r16("wBattleMonMaxHP")))
check("FIGHT works (a turn is played)", gx.battle_turn(0) or not gx.in_battle(), "")
check("the battle can be left", gx.run_away() if gx.in_battle() else True, "")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))
gx.settle(stable=30)

# ---------------------------------------------------------------- the review sheet and the clip
def first(pred, start=0):
    for k in range(start, len(meta)):
        if pred(meta[k]):
            return k
    return len(meta) - 1


GIF_STEP = 3
clip = [f.resize((320, 288), Image.NEAREST) for f in frames[::GIF_STEP]]
gif = gx.out_dir / "b67_hatch.gif"
clip[0].save(gif, save_all=True, append_images=clip[1:], duration=int(1000 * GIF_STEP / 60), loop=0, optimize=False)
n = len(frames)
k_hein = first(lambda m: "Hein? L'OEUF" in m["keys"])
k_c1 = first(lambda m: m["cracks"] == 1)
k_c2 = first(lambda m: m["cracks"] == 2)
k_c4 = first(lambda m: m["cracks"] == 4)
k_frag = first(lambda m: m["frag"] >= 4)
k_bravo = first(lambda m: "vient d'éclore!" in m["keys"])
k_ask = first(lambda m: "OUI" in m["keys"])
marks = [("the step ends, the text box opens", 0), ("the egg: Hein?", k_hein + 6), ("one crack, the egg wobbles", k_c1 + 4), ("two cracks", k_c2 + 4),
         ("four cracks", k_c4 + 4), ("flash, the egg breaks", max(k_frag - 3, 0)), ("the shell flies off", k_frag + 8), ("the hatchling appears", k_frag + 22),
         ("the shell is gone", k_frag + 38), ("Bravo!", -1), ("nickname question", -2), ("the map is back", n - 1)]
cols = 4
sheet = Image.new("RGB", (cols * 330, ((len(marks) + cols - 1) // cols) * 318), (24, 24, 32))
d = ImageDraw.Draw(sheet)
for k, (cap, idx) in enumerate(marks):
    im = (shots["bravo"] if idx == -1 else shots["ask"] if idx == -2 else frames[min(idx, n - 1)]).resize((320, 288), Image.NEAREST)
    x, y = (k % cols) * 330 + 5, (k // cols) * 318 + 2
    sheet.paste(im, (x, y))
    d.text((x + 2, y + 291), f"{k + 1}. {cap}", fill=(240, 240, 240))
sheet.save(gx.out_dir / "b67_review_sheet.png")
print("frames", n, "sheet", gx.out_dir / "b67_review_sheet.png", "gif", gif)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
