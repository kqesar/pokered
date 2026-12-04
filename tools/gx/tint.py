"""Reference model of the time-of-day colours (B5.7, color/time_of_day.asm; 10.6b) and
readers of the palette buffers, for tools/gx/tests/day-night/.

RED / YELLOW colour styles, and the follower's object palette 6 in every style: a filter,
per channel, on 5-bit values:  new = ((old * k) >> 5) + o, with one (k, o) pair per
channel (R, G, B) and per period. A fade between two periods uses the filter at step / 8
of the way, step 1-7 (integer average, truncated), then the new period's own filter.

GBC colour style (10.6b): Crystal's own rows. The model reads them from the source files
(color/data/period_palettes.asm, the night pair of roofpalettes.asm, SpritePalettesNite),
not from the ROM, and tests/day-night/b106b_crystal_data.py checks those files against
pokecrystal. A fade blends the palette data of the two periods per 5-bit channel:
(from * (8 - step) + to * step) // 8.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MORN, DAY, NITE = 0, 1, 2
NAMES = {MORN: "morning", DAY: "day", NITE: "night"}
# (kR, oR, kG, oG, kB, oB), as in TintFilters
FILTERS = {MORN: (32, 0, 31, 0, 27, 0), DAY: (32, 0, 32, 0, 32, 0), NITE: (17, 0, 16, 0, 21, 5)}
FADE_STEPS = 7
CLASSIC = ("GBC", "RED", "YELLOW")       # PALETTE_STYLE_*, bits 2-3 of wOptions2


def split(word):
    return word & 31, (word >> 5) & 31, (word >> 10) & 31


def pack(r, g, b):
    return r | g << 5 | b << 10


def channel(v, k, o):
    return ((v * k) >> 5) + o


def table(k, o):
    return [channel(v, k, o) for v in range(32)]


def tables(params):
    """The 3 x 32 bytes of W2_TintTables for a filter."""
    return [x for i in (0, 2, 4) for x in table(params[i], params[i + 1])]


def tint(word, params):
    r, g, b = split(word)
    return pack(channel(r, *params[0:2]), channel(g, *params[2:4]), channel(b, *params[4:6]))


def blend(a, b, step):
    """Filter `step`/8 of the way from a to b (each parameter: integer average)."""
    return tuple((x * (8 - step) + y * step) // 8 for x, y in zip(a, b))


def fade(src, dst):
    """The 7 intermediate filters from period src to dst, then dst's own."""
    return [blend(FILTERS[src], FILTERS[dst], s) for s in range(1, FADE_STEPS + 1)] + [FILTERS[dst]]


REPO = Path(__file__).resolve().parents[2]


def _rgb_words(text):
    """The RGB macro lines of an asm block as GBC colour words, in order."""
    import re
    out = []
    for line in text.splitlines():
        line = line.split(";")[0].strip()
        if line.startswith("RGB"):
            nums = [int(x) for x in re.findall(r"\d+", line)]
            out += [pack(*nums[i:i + 3]) for i in range(0, len(nums), 3)]
    return out


def _block(text, label):
    """The text after `label:` up to the next label line."""
    import re
    m = re.search(rf"^{label}:[^\n]*\n(.*?)(?=^\w+:|\Z)", text, re.M | re.S)
    return m.group(1)


def period_rows():
    """{'Morn', 'Nite', 'MornForest', 'NiteForest'}: 28 colour words each (7 palettes x 4)."""
    text = (REPO / "color/data/period_palettes.asm").read_text()
    return {n: _rgb_words(_block(text, "PeriodRows" + n)) for n in ("Morn", "Nite", "MornForest", "NiteForest")}


def roof_labels():
    """Roof label of each map id (RoofPalettes) and {label: [day1, day2, nite1, nite2]}."""
    import re
    text = (REPO / "color/data/roofpalettes.asm").read_text()
    table = _block(text, "RoofPalettes")
    labels = [m.group(1) for m in re.finditer(r"^\tdw (\w+)", table, re.M)]
    roofs = {m.group(1): _rgb_words(_block(text, m.group(1))) for m in re.finditer(r"^(\w+Roof):", text, re.M)}
    return labels, roofs


def sprite_lists():
    """(SpritePalettes, SpritePalettesNite): 32 colour words each."""
    text = (REPO / "color/data/spritepalettes.asm").read_text()
    return _rgb_words(_block(text, "SpritePalettes")), _rgb_words(_block(text, "SpritePalettesNite"))


def day_rows(set_label):
    """The 8 palettes (32 colour words) of a palette set of color/data/map_palette_sets.asm, from
    MapPalettes (map_palettes.asm): the day's colours before any roof."""
    import re
    pal_text = (REPO / "color/data/map_palettes.asm").read_text()
    pals = {m.group(1): _rgb_words(m.group(2)) for m in
            re.finditer(r"^; 0x[0-9a-f]+: (\w+)\n(.*?)(?=^; 0x|\Z)", pal_text, re.M | re.S)}
    sets = (REPO / "color/data/map_palette_sets.asm").read_text()
    m = re.search(rf"^{set_label}:\n(?:\w+PalSet:\n)*((?:\tdb \w+[^\n]*\n){{8}})", sets, re.M)
    names = re.findall(r"db (\w+)", m.group(1))
    return [w for n in names for w in pals[n]]


def blend_word(a, b, step):
    """Colour `step`/8 of the way from a to b, per channel, integer average."""
    return pack(*((x * (8 - step) + y * step) // 8 for x, y in zip(split(a), split(b))))


def rgb(word):
    """The screen colour PyBoy shows for a GBC colour word."""
    r, g, b = split(word)
    return (r << 3, g << 3, b << 3)


def luminance(word):
    r, g, b = split(word)
    return 0.30 * r + 0.59 * g + 0.11 * b


class Pal:
    """Palette buffers of a running GX harness (wram bank 2)."""

    def __init__(self, gx):
        self.gx = gx
        c = gx.const
        self.bg_base, self.spr_base = c("W2_BgPaletteData"), c("W2_SprPaletteData")
        self.bg_buf, self.spr_buf = c("W2_BgPaletteDataBuffer"), c("W2_SprPaletteDataBuffer")
        self.on, self.tables = c("W2_TintOn"), c("W2_TintTables")
        self.force = c("W2_ForceBGPUpdate"), c("W2_ForceOBPUpdate")

    def _words(self, base, n=32):
        m = self.gx.pb.memory
        return [m[2, base + 2 * i] | m[2, base + 2 * i + 1] << 8 for i in range(n)]

    def bg(self):
        """Palettes the hardware gets (BGP applied): 8 palettes x 4 colours."""
        return self._words(self.bg_buf)

    def spr(self):
        return self._words(self.spr_buf)

    def bg_data(self):
        """The palette data before the filter (what the map loaded)."""
        return self._words(self.bg_base)

    def spr_data(self):
        return self._words(self.spr_base)

    def tint_on(self):
        return self.gx.pb.memory[2, self.on]

    def tint_tables(self):
        m = self.gx.pb.memory
        return [m[2, self.tables + i] for i in range(96)]

    def pending(self):
        m = self.gx.pb.memory
        return any(m[2, a] for a in self.force)

    def gbc_style(self):
        return self.gx.r8("wOptions2") >> 2 & 3 in (0, 3)

    def period_of(self, params):
        return next(k for k, v in FILTERS.items() if v == params)

    def target_bg_data(self, period):
        """BG data the loaders write for `period` on the current map, GBC colour style (the
        day: what the map loaded; palette 7 is the text box's, the same at every hour)."""
        gx = self.gx
        tileset = gx.r8("wCurMapTileset")
        forest = tileset == gx.const("FOREST")
        out = day_rows("ForestPalSet" if forest else "OverworldPalSet")
        if period != DAY:
            out[:28] = period_rows()[("Nite" if period == NITE else "Morn") + ("Forest" if forest else "")]
        if tileset in gx.const("OVERWORLD", "PLATEAU"):
            labels, roofs = roof_labels()
            roof = roofs[labels[gx.r8("wCurMap")]]
            out[25:27] = roof[2:] if period == NITE else roof[:2]
        return out

    def target_spr_data(self, period):
        """Object data for `period`, GBC style: the day's list (object colour 0 is transparent, so the
        morning needs none) or SpritePalettesNite; palette 6 = what is loaded (the follower's)."""
        day, nite = sprite_lists()
        out = list(nite if period == NITE else day)
        if self.gx.r8("wFollowerTilesSpecies"):
            out[24:28] = self.spr_data()[24:28]
        return out

    def expect_bg(self, params):
        """What bg() must be for a period's filter. Classic styles: palettes 0-6 filtered, palette 7
        (text) not. GBC style: the loaders' data of the period, nothing filtered."""
        period = self.period_of(params)
        if self.gbc_style():
            return self.target_bg_data(period)
        return [tint(w, params) if i < 28 else w for i, w in enumerate(self.bg_data())]

    def expect_spr(self, params):
        period = self.period_of(params)
        if self.gbc_style():
            data = self.target_spr_data(period)
            if period != DAY and self.gx.r8("wFollowerTilesSpecies"):
                data[24:28] = [tint(w, params) for w in data[24:28]]
            return data
        return [tint(w, params) for w in self.spr_data()]

    def screen_colors(self):
        """Set of RGB colours on the current frame."""
        img = self.gx.pb.screen.image.convert("RGB")
        return {c for _, c in img.getcolors(maxcolors=1 << 16)}

    def screen_luma(self):
        """Mean brightness of the frame, 0-255."""
        import numpy as np
        a = np.asarray(self.gx.pb.screen.image.convert("RGB"), dtype=float)
        return float((a * (0.30, 0.59, 0.11)).sum(axis=2).mean())


def go_time(gx, hour, minute=30, ticks=120):
    """Set the clock and let the overworld loop notice it and finish the fade."""
    gx.set_rtc(0, hour, minute)
    gx.tick(ticks)


def set_palette_style(gx, style):
    """COLOR PALETTE option (0 GBC, 1 RED, 2 YELLOW), applied by rerunning the overworld
    palette command like the options menu does."""
    o = gx.r8("wOptions2") & ~0x0C | style << 2
    gx.w8("wOptions2", o)
    gx.call("RunDefaultPaletteCommand")
    gx.tick(10)


def sample(gx, P):
    """One frame's state, for a per-frame trace (see fade_checks)."""
    return {"tod": gx.r8("wTimeOfDay"), "cur": gx.r8("wCurTimeOfDay"), "on": P.tint_on(),
            "tables": tuple(gx.pb.memory[2, P.tables:P.tables + 96]), "walk": gx.r8("wWalkCounter"),
            "bg": tuple(P.bg()), "spr": tuple(P.spr()), "luma": P.screen_luma(), "frame": gx._frame}


def fade_checks(P, trace, src, dst, label):
    """Checks (name, ok, detail) of one fade seen in a trace of sample() taken every frame
    from before the clock moved to period dst. Step j (1-7 the blends, 8 the new filter)
    lasts frames flip + 4 (j - 1) .. + 3, flip being the first frame with wTimeOfDay = dst."""
    out = []
    flip = next((i for i, s in enumerate(trace) if s["tod"] == dst), None)
    out.append((f"{label}: the clock moves to {NAMES[dst]}", flip is not None, ""))
    if flip is None or flip + 36 >= len(trace):
        out.append((f"{label}: enough frames sampled", False, (flip, len(trace))))
        return out
    gbc = P.gbc_style()
    follower = bool(P.gx.r8("wFollowerTilesSpecies"))
    if gbc:
        a_bg, b_bg = P.target_bg_data(src), P.target_bg_data(dst)
        a_spr, b_spr = P.target_spr_data(src), P.target_spr_data(dst)
    else:
        data_bg, data_spr = P.bg_data(), P.spr_data()
    bad_tab, bad_buf = [], []
    for j, f in enumerate(fade(src, dst), 1):
        s = trace[flip + 4 * (j - 1) + 3]
        final_day = j == 8 and dst == DAY
        if (s["on"] != 0) if final_day else (s["on"] != 1 or list(s["tables"]) != tables(f)):
            bad_tab.append(j)
        if gbc:
            exp_bg = [blend_word(x, y, j) for x, y in zip(a_bg, b_bg)]
            exp_spr = [blend_word(x, y, j) for x, y in zip(a_spr, b_spr)]
            if follower and not final_day:  # the follower's palette 6 is filtered, not blended
                exp_spr[24:28] = [tint(w, f) for w in a_spr[24:28]]
        else:
            exp_bg = list(data_bg) if final_day else [tint(w, f) if k < 28 else w for k, w in enumerate(data_bg)]
            exp_spr = list(data_spr) if final_day else [tint(w, f) for w in data_spr]
        if list(s["bg"]) != exp_bg or list(s["spr"]) != exp_spr:
            bad_buf.append(j)
    out.append((f"{label}: 7 steps then the new filter, one per 4 frames, tables = the formula at each",
                not bad_tab, bad_tab or "8 steps"))
    out.append((f"{label}: palette buffers = {'Crystal rows blended' if gbc else 'the filter'} at each step, text palette untouched",
                not bad_buf, bad_buf or "8 steps"))
    last = trace[flip + 32]
    out.append((f"{label}: stable after the 8th step (36 frames on)", all(
        s["tables"] == last["tables"] and s["on"] == last["on"] and s["bg"] == last["bg"] for s in trace[flip + 32:]), ""))
    out.append((f"{label}: wCurTimeOfDay is the old period until the fade ends, the new one after",
                all(s["cur"] == src for s in trace[flip:flip + 28]) and all(s["cur"] == dst for s in trace[flip + 33:]),
                [s["cur"] for s in trace[flip:flip + 36:4]]))
    lumas = [trace[flip + 4 * (j - 1) + 3]["luma"] for j in range(1, 9)]
    darker = dst == NITE or (src == DAY and dst == MORN) or (src == MORN and dst == NITE)
    # 0.1: an animated tile or sprite (the flowers) moves the mean by a few hundredths with the frame timing of the build
    tol = 2.0 if gbc else 0.1  # Crystal's morning moves red up by one, at the last step only (floor): 0.3 * 8 on the screen scale
    mono = all(a >= b - tol for a, b in zip(lumas, lumas[1:])) if darker else all(a <= b + tol for a, b in zip(lumas, lumas[1:]))
    out.append((f"{label}: the screen gets steadily {'darker' if darker else 'lighter'}", mono and lumas[0] != lumas[-1],
                [round(x) for x in lumas]))
    out.append((f"{label}: no refresh left pending", not P.pending(), ""))
    return out
