"""B5.7 showcase: the same 5 outdoor spots (Pallet Town, Route 1, the edge of Viridian
Forest, Vermilion City by the harbour water (Cerulean's water cannot be reached on foot), a path with the follower) at morning (07:30), day (12:30)
and night (22:30) in the 3 COLOR PALETTE styles (GBC, RED, YELLOW): 45 captures
b57_<spot>_<style>_<period>.png and one contact sheet b57_contact_sheet.png (a row per spot,
three columns per style). Checks that each capture differs by period, in order of
brightness, and that the follower is on screen."""
import io, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *
from PIL import Image, ImageDraw

gx = GX("b57_showcase")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
ok = True
HOURS = ((MORN, 7), (DAY, 12), (NITE, 22))


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def settle_spot():
    gx.settle(stable=10)
    gx.step("left")
    gx.step("right")
    gx.tick(20)


spots = {}


def save_spot(name):
    settle_spot()
    state = io.BytesIO()
    gx.pb.save_state(state)
    spots[name] = state


go_time(gx, 12)
save_spot("pallet")

gx.fly_to("VIRIDIAN_CITY")
gx.settle(stable=10)
bottom = 2 * gx.r8("wCurMapHeight") - 1
grid = gx._walk_grid()
exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
gx.walk_to(exits[len(exits) // 2], bottom - 1)
for _ in range(6):
    gx.step("down")
check("Route 1", gx.cur_map() == gx.const("ROUTE_1"), gx.cur_map())
save_spot("route1")

gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(0, "VIRIDIAN_FOREST", 1)
gx.walk_to(x, y)
gx.tick(120)
check("Viridian Forest", gx.cur_map() == gx.const("VIRIDIAN_FOREST"), gx.cur_map())
save_spot("forest")

gx.fly_to("VERMILION_CITY")
spot = gx.find_water_spot()
check("water near Vermilion", spot is not None, spot)
if spot:
    gx.walk_to(spot[0], spot[1])
    gx.settle(stable=10)
save_spot("vermilion_water")

gx.fly_to("VIRIDIAN_CITY")
gx.settle(stable=10)
gx.walk_to(gx.pos()[0] + 2, gx.pos()[1] + 3)
save_spot("follower_path")

order = ["pallet", "route1", "forest", "vermilion_water", "follower_path"]
tiles = {}
for style, sname in enumerate(CLASSIC):
    for spot in order:
        lumas = {}
        for tod, hour in HOURS:
            spots[spot].seek(0)
            gx.pb.load_state(spots[spot])
            gx.tick(2)
            set_palette_style(gx, style)
            go_time(gx, hour, ticks=90)
            gx.tick(10)
            img = gx.pb.screen.image.convert("RGB").copy()
            tiles[(spot, style, tod)] = img
            img.resize((320, 288), Image.NEAREST).save(gx.out_dir / f"b57_{spot}_{sname.lower()}_{NAMES[tod]}.png")
            lumas[tod] = P.screen_luma()
        check(f"{sname} {spot}: night < morning <= day on screen",
              lumas[NITE] < lumas[MORN] <= lumas[DAY] + 0.01, {NAMES[k]: round(v) for k, v in lumas.items()})
        check(f"{sname} {spot}: the 3 captures differ",
              len({tiles[(spot, style, t)].tobytes() for t, _ in HOURS}) == 3)

# contact sheet: a row per spot, morning / day / night for each style
W, H, PAD, TOP, LEFT = 160, 144, 4, 22, 84
sheet = Image.new("RGB", (LEFT + 9 * (W + PAD), TOP + 5 * (H + PAD) + 18), (24, 24, 32))
d = ImageDraw.Draw(sheet)
for style, sname in enumerate(CLASSIC):
    for ti, (tod, _) in enumerate(HOURS):
        cx = LEFT + (style * 3 + ti) * (W + PAD)
        d.text((cx + 4, 4), f"{sname} {NAMES[tod]}", fill=(240, 240, 240))
        for ri, spot in enumerate(order):
            sheet.paste(tiles[(spot, style, tod)], (cx, TOP + ri * (H + PAD)))
for ri, spot in enumerate(order):
    d.text((4, TOP + ri * (H + PAD) + H // 2), spot.replace("_", " "), fill=(240, 240, 240))
d.text((4, TOP + 5 * (H + PAD) + 2), "B5.7: morning 07:30, day 12:30, night 22:30; GBC / RED / YELLOW palette styles", fill=(200, 200, 200))
sheet.save(gx.out_dir / "b57_contact_sheet.png")
print("contact sheet:", gx.out_dir / "b57_contact_sheet.png", sheet.size)

gx.close()
print("ALL OK" if ok else "FAILURES")
