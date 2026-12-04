"""B6.7 review fixes (docs/breeding.md#hatching-b67), one regression test each:

  - surfing and the bike: a hatch while surfing or riding leaves wWalkBikeSurfState (and its copy) and hTileAnimations as they
    were, for NON and for OUI + the naming screen (LoadPlayerSpriteGraphics walks the player when hTileAnimations is 0), the
    surf (bike) music is back, and the player can go on over the water;
  - the wobble does not tear: the egg sits inside one third of the BG copy (rows 6-11: one third per frame), and across every
    frame of the wobble its top and bottom halves always show the same pose (3 poses, 3 pairs of crops, no mixed pair);
  - the map is back whole: on the first frame without the window the player's sprite is drawn (the sprites are updated on the
    saved map, not on the scene's tile map), and the NPCs too."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np
from PIL import Image, ImageDraw
from harness import GX
import breeding_tools as B
import hatch_tools as H

gx = GX("b67_hatch_review", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
hatch = H.Hatch(gx)
W = H.Walker(gx)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + j) for j in range(4)) for i in range(40)]


def drawn():
    return sum(1 for y, x, t, f in oam() if 0 < y < 160 and 0 < x < 168)


def drawn_centre():
    """The sprites away from the left and right edges of the screen (x 24-151): the player, the follower and whatever a scene leaves behind
    (its shell, its sparkles) are there. A wandering NPC standing at the very edge of the screen on one side of the scene and not on the
    other is not a leftover of the scene: where an NPC stands depends on every Random drawn since the boot, which moves with every change
    of the code that runs before the test (the debug boot makes six Pokémon), so the count ignores the two edge columns."""
    return sum(1 for y, x, t, f in oam() if 0 < y < 160 and 24 < x < 152)


def freeze_npcs():
    """The NPCs of the map stand still (movement byte $ff): one that walks into or out of view during a scene would change the count of
    sprites on screen, and the frames a scene takes decide where the random walks are. (11.4 e: this read the picture id of the struct at the
    wrong byte (wSpriteStateData2 + $0D is 0 for every NPC), so it froze nothing and the test passed by the luck of where a wandering NPC was.)"""
    for i in range(1, 16):
        if gx.r8("wSpriteStateData1", 16 * i):                             # a picture id: the struct is in use
            gx.w8("wSpriteStateData2", 0xFF, 16 * i + 6)
            gx.w8("wSpriteStateData1", 0, 16 * i)                          # and not drawn (picture id 0)


def shot():
    return np.array(gx.pb.screen.image.convert("RGB"))


# ---------------------------------------------------------------- the wobble and the return of the map (walking, OUI not needed)
B.set_party_size(gx, 3)
slot = H.add_egg(gx, "EEVEE", cycles=1)
freeze_npcs()
W.hop()
gx.tick(40)
sprites_settled = drawn()
centre_settled = drawn_centre()
player = [(y, x) for y, x, t, f in oam() if 0 < y < 160 and 56 <= x - 8 + 8 <= 90 and 50 <= y - 16 + 16 <= 100][:4]
py0, px0 = min(e[0] for e in player), min(e[1] for e in player)
box = (py0 - 16, py0, px0 - 8, px0 + 8)          # the player's 16 x 16 (OAM y, x are offset by 16, 8)
gx.w8("wHappinessStepCount", 0x7F)
frames, wy, wob, stamp, spark = [], [], [], [], []


def rec():
    frames.append(shot())
    wy.append(gx.r8("hWY"))
    wob.append(gx.on_screen("bouger"))
    stamp.append(gx._frame)
    spark.append(any(e[0] for e in oam()[12:24]))       # (B8.7: the sparkles of the night screen, from the 2nd crack on)


W.hop(settle=1)
assert hatch.run(["no"], on_frame=rec), "scene did not finish"
for _ in range(40):
    gx.tick()
    rec()

t_hatch = next(fr for fr, kind, v in hatch.log if kind == "sound" and v == C("SFX_EGG_HATCH"))
idx = [i for i, w in enumerate(wob) if w and stamp[i] < t_hatch and not spark[i]]    # (the wobble, up to the flash of the hatch: since B8.7
# the sparkles gather round the egg from the 2nd crack on, they are sprites over the picture, so the poses are compared before them)
check("the wobble was seen", len(idx) > 60, len(idx))
wf = np.array([frames[i] for i in idx]).astype(int)
dark = (wf.sum(3) < 100)[:, :96, 32:128]            # the egg's outline (black), above the text box: the night blue is lighter
ys = np.where(dark.any(axis=(0, 2)))[0]
xs = np.where(dark.any(axis=(0, 1)))[0]
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min() + 32, xs.max() + 32
check("the egg is as tall as its picture", 40 <= y1 - y0 + 1 <= 48, (y0, y1))
check("the egg is inside one third of the BG copy (8 rows of 6 tiles: pixel rows 48-95): it is never cut where two copies meet",
      y0 // 48 == y1 // 48, (y0, y1))
tops, bots = [], []
for f in wf:
    tops.append(f[y0:y0 + 16, x0 - 4:x1 + 5].astype("uint8").tobytes())
    bots.append(f[y1 - 15:y1 + 1, x0 - 4:x1 + 5].astype("uint8").tobytes())
pairs = set(zip(tops, bots))
check("3 poses (middle, left, right) on the top half", len(set(tops)) == 3, len(set(tops)))
check("3 poses on the bottom half", len(set(bots)) == 3, len(set(bots)))
check("every frame shows one pose: top and bottom halves always go together (no frame is cut in two)", len(pairs) == 3,
      f"{len(pairs)} pairs of crops over {len(wf)} frames")

# the first frame of the map: the player is drawn at once
last_window = max(i for i, w in enumerate(wy) if w < 0x90)
first = next(i for i in range(last_window + 1, len(frames)) if not (frames[i] == 248).all())   # (the screen is white until the palette comes back)
check("the map comes back", first < len(frames) - 20, (last_window, first, len(frames)))
f = frames[first]
check("the first frame with a picture is the map: no window, the scene's tiles gone", (wy[first] >= 0x90) and (f == frames[-1]).sum() > 0.9 * f.size, (wy[first], int((f == frames[-1]).mean() * 100)))
crop = lambda im: im[box[0]:box[1], box[2]:box[3]]
stands = crop(frames[-1])
check("... and the player is drawn on it, as when he stands", (crop(f) == stands).all(), f"first frame {first}")
gx.settle(stable=20)
# the hatch happens one square further than where sprites_settled was counted: a frozen NPC standing at the edge of the
# screen can come into view there (where the NPCs stand depends on every Random drawn since the boot), so the count is
# taken back on that square
gx.step({"left": "right", "right": "left"}[W.dir])
gx.settle(stable=20)
check("the number of sprites drawn (player, follower, scene; not the edge columns) is the same as before the hatch (back on the square of the count)",
      drawn_centre() == centre_settled, (drawn_centre(), centre_settled, drawn(), sprites_settled))
gx.snap("review_first_frame")
from PIL import Image
Image.fromarray(f).resize((320, 288), Image.NEAREST).save(gx.out_dir / "b67_first_map_frame.png")

# ---------------------------------------------------------------- the bike
OPT2 = gx.r8("wOptions2")
for label, state, music, bit in (("the bike", 1, "MUSIC_BIKE_RIDING", "BIT_BIKE_MUSIC"),):
    gx.w8("wOptions2", OPT2 | (1 << C(bit)))
    for answer, name in (("no", None), ("yes", "AB")):
        B.set_party_size(gx, 3)
        s = H.add_egg(gx, "PIDGEY", cycles=1)
        W.stand()
        gx.w8("wWalkBikeSurfState", state)
        gx.w8("wWalkBikeSurfStateCopy", state)
        gx.w8("wHappinessStepCount", 0x7F)
        n_music, anim = len(hatch.music), gx.r8("hTileAnimations")
        hatch.scenes = gx.hits["HatchOne"]
        W.hop(settle=1)
        assert hatch.run([answer], name=name, max_frames=12000), "scene did not finish"
        gx.tick(30)
        check(f"{label}, {answer}: still on it (state and copy)", gx.r8("wWalkBikeSurfState") == state and gx.r8("wWalkBikeSurfStateCopy") == state,
              (gx.r8("wWalkBikeSurfState"), gx.r8("wWalkBikeSurfStateCopy")))
        check(f"{label}, {answer}: hTileAnimations as before", gx.r8("hTileAnimations") == anim, (anim, gx.r8("hTileAnimations")))
        check(f"{label}, {answer}: its music is back", hatch.music[n_music:][-1:] == [C(music)], hatch.music[n_music:])
        W.stand()
        gx.w8("wWalkBikeSurfState", 0)
        gx.w8("wWalkBikeSurfStateCopy", 0)
        gx.tick(10)
gx.w8("wOptions2", OPT2)

# ---------------------------------------------------------------- surfing (the pond of Pallet Town)
x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
gx.settle(stable=20)
gx.press("a", after=20)
assert gx.until_called("DisplayTwoOptionMenu", max_frames=900), "no SURF prompt"
gx.tick(20)
gx.press("a")
gx.until(lambda: gx.r8("wWalkBikeSurfState") == 2, "a", max_frames=900)
gx.settle()
check("surfing", gx.r8("wWalkBikeSurfState") == 2, gx.pos())
gx.w8("wOptions2", gx.r8("wOptions2") | (1 << C("BIT_SURF_MUSIC")))


def water_neighbours():
    tiles = gx.map_tiles()
    px, py = gx.pos()
    return [d for d, (dx, dy) in (("up", (0, -1)), ("down", (0, 1)), ("left", (-1, 0)), ("right", (1, 0))) if tiles.get((px + dx, py + dy)) in (0x14,)]


for answer, name in (("no", None), ("yes", "AB")):
    if gx.r8("wPartyCount") >= 6:
        B.set_party_size(gx, 5)
    s = H.add_egg(gx, "EEVEE", cycles=1)
    anim, copy = gx.r8("hTileAnimations"), gx.r8("wWalkBikeSurfStateCopy")
    gx.w8("wHappinessStepCount", 0x7F)
    n_music = len(hatch.music)
    hatch.scenes = gx.hits["HatchOne"]
    sheet = {"before": shot()}
    sfr = []
    for d in water_neighbours():
        gx.step(d)
        gx.tick(2)
        if hatch.started():
            break
    check(f"surf, {answer}: the step on the water starts the hatch", hatch.started(), gx.pos())

    def srec():
        sfr.append((shot(), gx.r8("hWY"), gx.on_screen("bouger")))
    assert hatch.run([answer], name=name, max_frames=12000, on_frame=srec, on_prompt=lambda: sheet.setdefault("bravo", shot())), "scene did not finish"
    for _ in range(40):
        gx.tick()
        srec()
    wobble = [i for i, (im, w, b) in enumerate(sfr) if b]
    lw = max(i for i, (im, w, b) in enumerate(sfr) if w < 0x90)
    fm = next(i for i in range(lw + 1, len(sfr)) if not (sfr[i][0] == 248).all())
    sheet.update({"wobble": sfr[wobble[len(wobble) // 3]][0], "map": sfr[fm][0], "map30": sfr[min(fm + 30, len(sfr) - 1)][0]})
    gx.tick(30)
    check(f"surf, {answer}: still surfing (state, and the copy as it was)", gx.r8("wWalkBikeSurfState") == 2 and gx.r8("wWalkBikeSurfStateCopy") == copy,
          (gx.r8("wWalkBikeSurfState"), gx.r8("wWalkBikeSurfStateCopy"), copy))
    check(f"surf, {answer}: hTileAnimations as before", gx.r8("hTileAnimations") == anim, (anim, gx.r8("hTileAnimations")))
    check(f"surf, {answer}: the surf music is back", hatch.music[n_music:][-1:] == [C("MUSIC_SURFING")], hatch.music[n_music:])
    check(f"surf, {answer}: the egg hatched", gx.r8("wPartySpecies", s) == C("EEVEE"), "")
    wn = water_neighbours()
    p0 = gx.pos()
    gx.step(wn[0])
    gx.tick(4)
    check(f"surf, {answer}: the player goes on over the water ({wn[0]})", gx.pos() != p0 and gx.r8("wWalkBikeSurfState") == 2, (p0, gx.pos(), gx.r8("wWalkBikeSurfState")))
    if answer == "no":
        sheet["moved"] = shot()
        caps = [("before: surfing", "before"), ("the egg wobbles", "wobble"), ("Bravo!", "bravo"), ("the first frame of the map", "map"),
                ("30 frames later", "map30"), ("a step on over the water", "moved")]
        out = Image.new("RGB", (3 * 330, 2 * 318), (24, 24, 32))
        dr = ImageDraw.Draw(out)
        for k, (cap, key) in enumerate(caps):
            x, y = (k % 3) * 330 + 5, (k // 3) * 318 + 2
            out.paste(Image.fromarray(sheet[key]).resize((320, 288), Image.NEAREST), (x, y))
            dr.text((x + 2, y + 291), f"{k + 1}. {cap}", fill=(240, 240, 240))
        out.save(gx.out_dir / "b67_surf_hatch_sheet.png")
    B.set_party_size(gx, 3)

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
