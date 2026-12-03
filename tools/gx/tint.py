"""Reference model of the time-of-day colour filter (B5.7, color/time_of_day.asm) and
readers of the palette buffers, for tools/gx/tests/day-night/b57_*.py.

The filter is per channel, on 5-bit values:  new = ((old * k) >> 5) + o, with one
(k, o) pair per channel (R, G, B) and per period. A fade between two periods uses the
filter at step / 8 of the way, step 1-7 (integer average, truncated), then the new
period's own filter.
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

    def expect_bg(self, params):
        """What bg() must be for a filter: palettes 0-6 filtered, palette 7 (text) not."""
        data = self.bg_data()
        return [tint(w, params) if i < 28 else w for i, w in enumerate(data)]

    def expect_spr(self, params):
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
    data_bg, data_spr = P.bg_data(), P.spr_data()
    bad_tab, bad_buf = [], []
    for j, f in enumerate(fade(src, dst), 1):
        s = trace[flip + 4 * (j - 1) + 3]
        final_day = j == 8 and dst == DAY
        if (s["on"] != 0) if final_day else (s["on"] != 1 or list(s["tables"]) != tables(f)):
            bad_tab.append(j)
        exp_bg = list(data_bg) if final_day else [tint(w, f) if k < 28 else w for k, w in enumerate(data_bg)]
        exp_spr = list(data_spr) if final_day else [tint(w, f) for w in data_spr]
        if list(s["bg"]) != exp_bg or list(s["spr"]) != exp_spr:
            bad_buf.append(j)
    out.append((f"{label}: 7 steps then the new filter, one per 4 frames, tables = the formula at each",
                not bad_tab, bad_tab or "8 steps"))
    out.append((f"{label}: palette buffers (BG 0-6, objects) = the filter at each step, text palette untouched",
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
    mono = all(a >= b - 0.1 for a, b in zip(lumas, lumas[1:])) if darker else all(a <= b + 0.1 for a, b in zip(lumas, lumas[1:]))
    out.append((f"{label}: the screen gets steadily {'darker' if darker else 'lighter'}", mono and lumas[0] != lumas[-1],
                [round(x) for x in lumas]))
    out.append((f"{label}: no refresh left pending", not P.pending(), ""))
    return out
