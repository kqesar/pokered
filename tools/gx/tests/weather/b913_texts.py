"""B9.13: the weather texts and animations, rendered in a real battle screen (docs/weather.md "Texts").

Each scenario plays one turn of FIGHT and keeps a frame at every text that waits for a button, plus a frame every 16 frames (12 at most)
while a move animation plays (the "continues" animation of the tick, in the colours of the weather's type). The check says
every row fits the 18 tiles and the texts are those of the page; the contact sheets in ~/Images/pokemon-gx-tests/b913/ are the
real test: look at them. Pokémon named RHINOFEROS (the longest name) carry the abilities."""
import sys, pathlib, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from weather_battle import WeatherRun
from harness import OUT_DIR, PROMPT

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_texts")
gx = r.gx
C = r.C
out = OUT_DIR / "b913"
out.mkdir(parents=True, exist_ok=True)
NORMAL = ("NORMAL", "NORMAL")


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


def scenario(caption, weather="NONE", turns=4, move="SPLASH", foe_move="SPLASH", kind="trainer", before=None, watch=None, **kw):
    """One turn of FIGHT; returns (frames, texts)."""
    args = dict(p_moves=(move,), e_moves=(foe_move,), p_types=NORMAL, e_types=NORMAL, p_speed=200, e_speed=50)
    args.update(kw)
    r.setup_ab(kind, True, **args)
    gx.w8("wLinkState", 0)
    r.set_weather(weather, turns)
    put("wBattleMonNick", "RHINOFEROS")
    put("wEnemyMonNick", "RHINOFEROS")
    if before:
        before()
    n = gx.hits["DisplayBattleMenu"]
    gx.press("a", after=10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    gx.menu_select(0)
    seen = gx.hits[PROMPT]
    gx.press("a", after=2)
    frames, texts = [], []
    last_sample = 0
    window = 0   # `watch`: the frames after the text that contains it (the tick's animation) are sampled every 6 frames
    for f in range(4000):
        if gx.hits["DisplayBattleMenu"] > n or not gx.in_battle():
            break
        rows = box_rows()
        if gx.hits[PROMPT] > seen:
            seen = gx.hits[PROMPT]
            texts.append(rows)
            frames.append(frame())
            if watch and watch in rows:
                window = f + 120
            gx.press("a", after=0)
        elif window and f < window and f - last_sample >= 6 and len(frames) < 40:
            last_sample = f
            frames.append(frame())
        elif not watch and f - last_sample >= 16 and len(frames) < 12:
            last_sample = f
            frames.append(frame())
        gx.tick()
    frames.append(frame())
    return frames, texts


def sheet(name, scenes, cols=4):
    """scenes: [(caption, frames)] -> one PNG, each frame at 1x (160 x 144) under its caption."""
    cells = [(cap, im) for cap, ims in scenes for im in ims]
    rows = (len(cells) + cols - 1) // cols
    W, H = 160, 144 + 12
    sheet_img = Image.new("RGB", (cols * W, rows * H), "white")
    d = ImageDraw.Draw(sheet_img)
    for i, (cap, im) in enumerate(cells):
        x, y = (i % cols) * W, (i // cols) * H
        sheet_img.paste(im.resize((160, 144)), (x, y + 12))
        d.text((x + 2, y), cap[:28], fill="black")
    sheet_img.save(out / f"{name}.png")
    print(f"     {name}.png: {len(cells)} frames")


def fits(texts):
    return all(len(unicodedata.normalize("NFC", line.replace("▼", "").rstrip())) <= 18 for t in texts for line in t.split(" / "))


# ---- the four weathers: cast, then the next turn's tick, then the last tick
for w, mv in (("RAIN", "RAIN_DANCE"), ("SUN", "SUNNY_DAY"), ("SAND", "SANDSTORM"), ("SNOW", "SNOWSCAPE")):
    scenes = []
    f, t = scenario(f"{mv}: cast", move=mv)
    scenes.append((f"{mv} cast", f))
    report(fits(t) and any(r_ for r_ in t), f"{mv} cast: {t}")
    f, t = scenario(f"{w} tick", weather=w, turns=3, p_ab=0, watch="continue" if w != "SUN" and w != "SAND" else ("rayons" if w == "SUN" else "fait rage"))
    scenes.append((f"{w} tick (3 left)", f))
    report(fits(t), f"{w} tick: {t}")
    f, t = scenario(f"{w} ends", weather=w, turns=1)
    scenes.append((f"{w} ends", f))
    report(fits(t) and t, f"{w} ends: {t}")
    f, t = scenario(f"{mv} fails", weather=w, turns=3, move=mv)
    scenes.append((f"{mv} fails", f))
    report(fits(t) and any("échoue" in x for x in t), f"{mv} fails: {t}")
    sheet(f"weather_{w.lower()}", scenes)

# ---- the sand damage, the longest names: "La TEMPETE de / SABLE touche / RHINOFEROS ennemi"
f, t = scenario("sand hits", weather="SAND", turns=3)
sheet("sand_damage", [("sand damage", f)])
report(fits(t) and any("touche" in x for x in t), f"sand damage: {t}")

# ---- abilities
scenes = []
for cap, ab, w, side_hp, mod in (("CUVETTE rain", "RAIN_DISH", "RAIN", 150, None), ("PEAU SECHE rain", "DRY_SKIN", "RAIN", 150, None),
                                 ("PEAU SECHE sun", "DRY_SKIN", "SUN", 150, None), ("CORPS GEL snow", "ICE_BODY", "SNOW", 150, None),
                                 ("FORCE SOLEIL sun", "SOLAR_POWER", "SUN", 150, None), ("HYDRATATION rain", "HYDRATION", "RAIN", 150, 8)):
    kw = dict(p_ab=ab, p_hp=side_hp)
    if mod:
        kw["p_status"] = mod
    f, t = scenario(cap, weather=w, turns=3, kind="wild", **kw)
    scenes.append((cap, f))
    report(fits(t), f"{cap}: {t}")
sheet("weather_abilities", scenes)

scenes = []
for cap, ab, side in (("SECHERESSE entry", "DROUGHT", 0), ("CRACHIN entry", "DRIZZLE", 0), ("SABLE VOLANT entry", "SAND_STREAM", 0),
                      ("CIEL GRIS entry", "CLOUD_NINE", 0)):
    r.setup_ab("trainer", True, p_ab=ab, e_ab=0)
    gx.w8("wLinkState", 0)
    r.set_weather("NONE")
    put("wBattleMonNick", "RHINOFEROS")
    put("wEnemyMonNick", "RHINOFEROS")
    gx.w8("wCurrentMenuItem", 1)
    done = gx.call_async("AbilityEntryPlayer", None)
    seen = gx.hits[PROMPT]
    frames, texts = [], []
    for n in range(900):
        img = frame()
        if gx.hits[PROMPT] > seen:
            seen = gx.hits[PROMPT]
            texts.append(box_rows())
            frames.append(img)
            gx.press("a", after=0)
        if done():
            break
    scenes.append((cap, frames or [frame()]))
    report(fits(texts) and texts, f"{cap}: {texts}")
sheet("weather_entries", scenes)

# ---- SOLARBEAM: in the sun (no charge) and without
f1, t1 = scenario("SOLARBEAM sun", weather="SUN", turns=4, move="SOLARBEAM", foe_move="SPLASH")
f2, t2 = scenario("SOLARBEAM none", move="SOLARBEAM")
sheet("solarbeam", [("SOLARBEAM sun", f1), ("SOLARBEAM none", f2)])
report(fits(t1) and fits(t2), f"SOLARBEAM: {t1} / {t2}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
