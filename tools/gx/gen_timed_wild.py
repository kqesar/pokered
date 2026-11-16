#!/usr/bin/env python3
"""Time-based wild grass tables (B5.8, docs/day-night.md > Encounters).

Rewrites the grass block of data/wild/maps/*.asm as pokecrystal does: three encounter
rates (morning, day, night) and three tables of 10 slots. Our current table is the
DAY table (the middle one when a file already has three, so the script can be run
again); the morning and night tables are derived from it with the per-species rules
below, which come from the time patterns of pokecrystal's data/wild/kanto_grass.asm
(day-only Pidgey / Spearow / bugs, nocturnal Zubat / Rattata / Venonat / Oddish / Meowth /
Haunter, ...). Levels never change; the species pairs follow the evolution stage the
level calls for. Species Crystal uses and this game lacks (Hoothoot, Noctowl,
Spinarak, Ledyba, Murkrow...) are replaced by the closest nocturnal / morning Kanto
species. The GX 4 % slot (docs/new-pokemon.md) is identical in the three tables.
Water (Surf) and fishing are not time-based, as in Crystal; a map with no grass keeps
`def_grass_wildmons 0, 0, 0`.

usage: gen_timed_wild.py [--table] [--verify [crystal.asm]]
  (no option)   rewrite data/wild/maps/*.asm
  --table       also print the per-map decisions as a Markdown table (docs)
  --verify      compare the encounter rates and the swap rules with Crystal's file
                (read from the given path, else fetched with `gh api`)
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NUM = 10
GX_SLOT = 8  # index of the 4.3 % slot where a GX baby / fossil species lives

# ---- rules: day species -> (species below the level, level, species from it) or a species
Z = ("ZUBAT", 22, "GOLBAT")
R = ("RATTATA", 20, "RATICATE")
V = ("VENONAT", 31, "VENOMOTH")
O = ("ODDISH", 21, "GLOOM")
M = ("MEOWTH", 28, "PERSIAN")
G = ("GASTLY", 25, "HAUNTER")

# Routes (Crystal: Hoothoot / Noctowl replace the day birds, Zubat / Rattata /
# Venonat / Oddish / Meowth the rest). Evidence per rule in docs/day-night.md.
NIGHT_ROUTE = {
    "PIDGEY": Z, "PIDGEOTTO": Z, "PIDGEOT": "GOLBAT", "FEAROW": Z, "DODUO": Z, "DODRIO": Z,
    "SPEAROW": R, "EKANS": R, "ARBOK": "RATICATE", "SANDSHREW": R, "SANDSLASH": "RATICATE",
    "CATERPIE": V, "WEEDLE": V, "METAPOD": O, "KAKUNA": O,
    "BUTTERFREE": "GLOOM", "BEEDRILL": "VENOMOTH",
    "NIDORINO": V, "NIDORINA": V,
    "PONYTA": M, "RAPIDASH": "PERSIAN",
    "GROWLITHE": G, "ARCANINE": "HAUNTER",
}
MORNING_ROUTE_2 = {"PIDGEY": "CATERPIE", "PIDGEOTTO": "BUTTERFREE"}  # Crystal: Ledyba / Ledian
NIGHT_ROCK_TUNNEL = {"CUBONE": "ZUBAT", "MACHOP": "GEODUDE", "GRAVELER": "HAUNTER"}
NIGHT_VICTORY_ROAD = {"GRAVELER": "GOLBAT", "RHYDON": "GOLEM"}
NIGHT_MT_MOON = {"SANDSHREW": "CLEFAIRY"}  # (no Sandshrew in our Mt. Moon: unchanged)

# our map file -> (Crystal map used as the pattern, night rules, morning rules)
CRYSTAL = {f"Route{n}": (f"ROUTE_{n}", NIGHT_ROUTE, {}) for n in
           (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 15, 16, 17, 18, 21, 22, 24, 25)}
CRYSTAL["Route2"] = ("ROUTE_2", NIGHT_ROUTE, MORNING_ROUTE_2)
CRYSTAL["Route10"] = ("ROUTE_10_NORTH", NIGHT_ROUTE, {})
CRYSTAL["Route12"] = ("ROUTE_13 (no grass in Crystal)", NIGHT_ROUTE, {})
CRYSTAL["Route23"] = ("ROUTE_26 (no Route 23 in Crystal)", NIGHT_ROUTE, {})
CRYSTAL["DiglettsCave"] = ("DIGLETTS_CAVE", {}, {})
for f in ("MtMoon1F", "MtMoonB1F", "MtMoonB2F"):
    CRYSTAL[f] = ("MOUNT_MOON", NIGHT_MT_MOON, {})
CRYSTAL["RockTunnel1F"] = ("ROCK_TUNNEL_1F", NIGHT_ROCK_TUNNEL, {})
CRYSTAL["RockTunnelB1F"] = ("ROCK_TUNNEL_B1F", NIGHT_ROCK_TUNNEL, {})
for f in ("VictoryRoad1F", "VictoryRoad2F", "VictoryRoad3F"):
    CRYSTAL[f] = ("VICTORY_ROAD", NIGHT_VICTORY_ROAD, {})

# encounter rate ratios morning : day : night, from Crystal (the others are 1 : 1 : 1)
RATIOS = {"DiglettsCave": (4, 2, 8)}


def species_constants():
    s = (ROOT / "constants/pokemon_constants.asm").read_text()
    return set(re.findall(r"^\tconst (\w+)", s, re.M))


def gx_slot_species():
    """Species the docs say live in a 4 % slot: they stay in every table."""
    names = re.findall(r"^\| \d+ \| ([^|]+?) \|.*\(4 %\)", (ROOT / "docs/new-pokemon.md").read_text(), re.M)
    return {n.upper().replace(" ", "_").replace(".", "") for n in names}


def pick(rule, level):
    if isinstance(rule, str):
        return rule
    low, evo, high = rule
    return low if level < evo else high


def parse(path):
    """-> (head, rates, day, water): head = text before the grass block, rates = list of
    3 ints, day = the day table as (level, species), water = the text from
    def_water_wildmons on. Reads the old one-rate format and the new three-rate one."""
    text = path.read_text()
    m = re.search(r"\tdef_grass_wildmons ([^;\n]*)", text)
    e = text.index("\tend_grass_wildmons")
    w = text.index("\tdef_water_wildmons")
    rates = [int(x) for x in m.group(1).replace(" ", "").split(",")]
    entries = [(int(a), b) for a, b in re.findall(r"^\tdb +(\d+), (\w+)", text[m.end():e], re.M)]
    if len(rates) == 1:
        rates = rates * 3 if rates[0] else [0, 0, 0]
        day = entries
    else:
        day = entries[NUM:2 * NUM] if entries else []
    return text[:m.start()], rates, day, text[w:]


def render(head, rates, tables, water):
    out = [head, f"\tdef_grass_wildmons {rates[0]}, {rates[1]}, {rates[2]} ; encounter rates: morning, day, night\n"]
    if any(rates):
        for name, table in zip(("morning", "day", "night"), tables):
            out.append(f"\t; {name}\n")
            out.extend(f"\tdb {lv:2}, {sp}\n" for lv, sp in table)
    out.append("\tend_grass_wildmons\n\n")
    out.append(water)
    return "".join(out)


def transform(day, rules, gx):
    out = []
    for i, (lv, sp) in enumerate(day):
        if (i == GX_SLOT and sp in gx) or sp not in rules:
            out.append((lv, sp))
        else:
            out.append((lv, pick(rules[sp], lv)))
    return out


def verify(crystal_path):
    """Crystal's rates and the swaps it makes, against the rules above."""
    if crystal_path:
        text = Path(crystal_path).read_text()
    else:
        text = subprocess.run(
            ["gh", "api", "-H", "Accept: application/vnd.github.raw",
             "repos/pret/pokecrystal/contents/data/wild/kanto_grass.asm"],
            check=True, capture_output=True, text=True).stdout
    crystal = {}
    for blk in text.split("def_grass_wildmons ")[1:]:
        name = blk.split("\n")[0].strip()
        rates = tuple(int(x) for x in re.search(r"db (\d+) percent, (\d+) percent, (\d+) percent", blk).groups())
        parts = re.split(r"\t; (?:morn|day|nite)\n", blk)[1:]
        crystal[name] = (rates, [re.findall(r"db (\d+), (\w+)", p) for p in parts])
    ok = True
    for ours, ratio in RATIOS.items():
        got = crystal[CRYSTAL[ours][0]][0]
        print(("OK  " if got == ratio else "FAIL"), ours, "rate ratio", got)
        ok &= got == ratio
    for name, (rates, (m, d, n)) in sorted(crystal.items()):
        swaps = {(d[i][1], n[i][1]) for i in range(len(d)) if d[i][1] != n[i][1]}
        print(f"{name:16} rates {rates} night swaps {sorted(swaps)}")
    return ok


def main(argv):
    consts, gx = species_constants(), gx_slot_species()
    assert gx <= consts, gx - consts
    rows = []
    for path in sorted((ROOT / "data/wild/maps").glob("*.asm")):
        head, rates, day, water = parse(path)
        stem = path.stem
        if not any(rates):
            path.write_text(render(head, [0, 0, 0], [], water))
            continue
        crystal, night_rules, morning_rules = CRYSTAL.get(stem, (None, {}, {}))
        for rule in list(night_rules.values()) + list(morning_rules.values()):
            for sp in ([rule] if isinstance(rule, str) else [rule[0], rule[2]]):
                assert sp in consts, f"{stem}: unknown species {sp}"
        ratio = RATIOS.get(stem, (1, 1, 1))
        r_day = rates[1]
        new_rates = [r_day * ratio[0] // ratio[1], r_day, r_day * ratio[2] // ratio[1]]
        assert max(new_rates) < 256, (stem, new_rates)
        tables = [transform(day, morning_rules, gx), day, transform(day, night_rules, gx)]
        for t in tables:
            assert len(t) == NUM and all(1 <= lv <= 100 and sp in consts for lv, sp in t), stem
            assert t[GX_SLOT][1] == day[GX_SLOT][1] or day[GX_SLOT][1] not in gx, stem
        path.write_text(render(head, new_rates, tables, water))
        rows.append((stem, crystal, new_rates, day, tables))
    if "--table" in argv:
        print("| Map | Pattern from | Rates (M / D / N) | Morning vs day | Night vs day |")
        print("|-----|--------------|-------------------|----------------|--------------|")
        for stem, crystal, rates, day, (m, d, n) in rows:
            def diff(t):
                ch = sorted({f"{a[1]} to {b[1]}" for a, b in zip(day, t) if a != b})
                return ", ".join(ch) if ch else "same"
            print(f"| {stem} | {crystal or 'none (same table)'} | {rates[0]} / {rates[1]} / {rates[2]} "
                  f"| {diff(m)} | {diff(n)} |")
    if "--verify" in argv:
        i = argv.index("--verify")
        arg = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else None
        return 0 if verify(arg) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
