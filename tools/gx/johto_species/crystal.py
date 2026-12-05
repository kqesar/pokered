"""Readers for the pokecrystal data that Lot 13 lifts (all read-only, nothing is built or run).

Species are addressed by their pokecrystal constant (CHIKORITA, HO_OH...), which is also the GX constant. The French
names and Pokédex texts come from the pokecrystal-mobile-fra clone, whose data files have the same layout.
"""
import re
from pathlib import Path

from PIL import Image


def lines_of(path):
    return Path(path).read_text(encoding="utf-8").splitlines()


def strip_comment(line):
    """The code part of an asm line (a ';' inside a string is kept)."""
    out, quoted = [], False
    for ch in line:
        if ch == '"':
            quoted = not quoted
        if ch == ";" and not quoted:
            break
        out.append(ch)
    return "".join(out).strip()


class Crystal:
    """One pokecrystal-shaped checkout (the English one, or the French mobile-fra one)."""

    def __init__(self, root):
        self.root = Path(root).expanduser()

    @property
    def order(self):
        """[const] for ids 1..251, plus EGG and the Unown letters."""
        if not hasattr(self, "_order"):
            self._order = self._species_order()
        return self._order

    @property
    def id(self):
        return {c: i for i, c in enumerate(self.order, 1)}

    def p(self, rel):
        return self.root / rel

    def _species_order(self):
        text = self.p("constants/pokemon_constants.asm").read_text()
        return [c for c, _ in re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", text, re.M)
                if c != "NO_MON"]

    # ------------------------------------------------------------------ base stats
    def base_stats(self, const):
        """The fields of data/pokemon/base_stats/<name>.asm as a dict (the numbers are lifted as they are).
        The file is a fixed sequence of db/dn lines: dex id, 6 stats, types, catch rate, base exp, items, gender,
        unknown, step cycles, unknown, growth rate, egg groups, then the tmhm list."""
        rows, tmhm = [], []
        for raw in lines_of(self.p(f"data/pokemon/base_stats/{const.lower()}.asm")):
            line = strip_comment(raw)
            if line.startswith(("db ", "dn ")):
                rows.append([a.strip() for a in line[3:].split(",")])
            elif line.startswith("tmhm"):
                tmhm = [a.strip() for a in line[4:].split(",") if a.strip()]
        assert len(rows) == 12 and rows[0] == [const], (const, rows)
        return {
            "stats": tuple(int(v) for v in rows[1]),       # hp atk def spd sat sdf
            "types": tuple(rows[2]), "catch": int(rows[3][0]), "exp": int(rows[4][0]),
            "items": tuple(rows[5]), "gender": rows[6][0], "cycles": int(rows[8][0]),
            "growth": rows[10][0], "egg_groups": tuple(rows[11]), "tmhm": tmhm,
        }

    # ------------------------------------------------------------------ evolutions and level-up moves
    def evos_attacks(self):
        """{const: (evolutions, learnset)}: evolutions are tuples ('LEVEL', n, target), ('ITEM', item, target),
        ('TRADE', item or None, target), ('HAPPINESS', 'TR_x', target), ('STAT', level, 'ATK_x_DEF', target);
        learnset is [(level, move)]."""
        text = lines_of(self.p("data/pokemon/evos_attacks.asm"))
        pointers = re.findall(r"^\tdw (\w+)", self.p("data/pokemon/evos_attacks_pointers.asm").read_text(), re.M)
        blocks, label, state = {}, None, None
        for raw in text:
            m = re.match(r"^(\w+EvosAttacks):", raw)
            if m:
                label, state = m.group(1), "evo"
                blocks[label] = ([], [])
                continue
            line = strip_comment(raw)
            if not label or not line.startswith("db "):
                continue
            args = [a.strip() for a in line[3:].split(",")]
            if state == "evo":
                if args == ["0"]:
                    state = "moves"
                elif args[0] == "EVOLVE_LEVEL":
                    blocks[label][0].append(("LEVEL", int(args[1]), args[2]))
                elif args[0] == "EVOLVE_ITEM":
                    blocks[label][0].append(("ITEM", args[1], args[2]))
                elif args[0] == "EVOLVE_TRADE":
                    blocks[label][0].append(("TRADE", None if args[1] == "-1" else args[1], args[2]))
                elif args[0] == "EVOLVE_HAPPINESS":
                    blocks[label][0].append(("HAPPINESS", args[1], args[2]))
                elif args[0] == "EVOLVE_STAT":
                    blocks[label][0].append(("STAT", int(args[1]), args[2], args[3]))
                else:
                    raise ValueError(raw)
            elif state == "moves":
                if args == ["0"]:
                    state = None
                else:
                    blocks[label][1].append((int(args[0]), args[1]))
        return {self.order[i]: blocks[lb] for i, lb in enumerate(pointers)}

    # ------------------------------------------------------------------ egg moves
    def egg_moves(self):
        """{const: [move]} (an empty list when the species has none)."""
        pointers = re.findall(r"^\tdw (\w+)", self.p("data/pokemon/egg_move_pointers.asm").read_text(), re.M)
        blocks, label = {}, None
        for raw in lines_of(self.p("data/pokemon/egg_moves.asm")):
            m = re.match(r"^(\w+):", raw)
            if m:
                label = m.group(1)
                blocks[label] = []
                continue
            line = strip_comment(raw)
            if label and line.startswith("db "):
                arg = line[3:].strip()
                if arg != "-1":
                    blocks[label].append(arg)
        return {self.order[i]: blocks.get(lb, []) if lb != "NoEggMoves" else [] for i, lb in enumerate(pointers)}

    def moves(self):
        """{move id: constant}: pokecrystal's move constants (the ids are PokeAPI's up to 251)."""
        text = self.p("constants/move_constants.asm").read_text()
        return {int(h, 16): n for n, h in re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", text, re.M) if n != "NO_MOVE"}

    # ------------------------------------------------------------------ cries, names
    def cries(self):
        """{const: (CRY_x, pitch, length)}"""
        out = {}
        for raw in lines_of(self.p("data/pokemon/cries.asm")):
            m = re.match(r"^\tmon_cry (\w+),\s*(-?\d+),\s*(-?\d+)\s*; (\w+)", raw)
            if m:
                out[m.group(4)] = (m.group(1), int(m.group(2)), int(m.group(3)))
        return out

    def names(self):
        """{const: name} from data/pokemon/names.asm (English here, French in mobile-fra)."""
        names = re.findall(r'^\t(?:db|dname) "([^"]*)"', self.p("data/pokemon/names.asm").read_text(), re.M)
        return {self.order[i]: n.rstrip("@") for i, n in enumerate(names)}

    # ------------------------------------------------------------------ Pokédex
    def dex_entry(self, const):
        """{'category', 'height', 'weight', 'lines': [('text'|'next'|'page', string)]} from dex_entries/<name>.asm."""
        out = {"lines": []}
        vals = []
        for raw in lines_of(self.p(f"data/pokemon/dex_entries/{const.lower()}.asm")):
            line = strip_comment(raw)
            m = re.match(r'^(db\s+|next\s+|page\s+|para\s+|cont\s+)?"([^"]*)"$', line)
            if line.startswith('db "') and "category" not in out:
                out["category"] = re.match(r'db "([^"]*)"', line).group(1).rstrip("@")
            elif m and m.group(1) and m.group(1).strip() in ("db", "next", "page", "para", "cont"):
                kind = {"db": "text"}.get(m.group(1).strip(), m.group(1).strip())
                out["lines"].append((kind, m.group(2)))
            elif line.startswith("db ") or line.startswith("dw "):
                vals += [int(v) for v in re.findall(r"\d+", line)]
        out["height"], out["weight"] = vals[0], vals[1]
        return out

    # ------------------------------------------------------------------ pictures and palettes
    def pic_dir(self, const):
        """The folder of the species' pictures. Unown's pictures are one folder per letter: letter A is the species'."""
        name = "unown_a" if const == "UNOWN" else const.lower()
        return self.p(f"gfx/pokemon/{name}")

    def rgb_lines(self, path):
        return [[int(v) for v in m] for m in re.findall(r"RGB\s+(\d+),\s*(\d+),\s*(\d+)", Path(path).read_text())]

    def pal_dir(self, const):
        """Unown has one palette for its 26 pictures, in gfx/pokemon/unown."""
        return self.p("gfx/pokemon/unown") if const == "UNOWN" else self.pic_dir(const)

    def shiny(self, const):
        return self.rgb_lines(self.pal_dir(const) / "shiny.pal")[:2]

    def png_colors(self, const):
        """The two middle colours (light, dark) of front.png's palette, in 0-31: the normal palette."""
        if (self.pal_dir(const) / "normal.pal").exists():
            return self.rgb_lines(self.pal_dir(const) / "normal.pal")[:2]
        img = Image.open(self.pic_dir(const) / "front.png")
        pal = img.getpalette()
        return [[min(31, round(v * 31 / 255)) for v in pal[3 * k:3 * k + 3]] for k in (1, 2)]

    def icon_name(self, const):
        """The menu icon type (ICON_x) of the species."""
        rows = re.findall(r"^\tdb (ICON_\w+)\s*; (\w+)", self.p("data/pokemon/menu_icons.asm").read_text(), re.M)
        return dict((c, i) for i, c in rows).get(const)
