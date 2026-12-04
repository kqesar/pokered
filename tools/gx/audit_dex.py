#!/usr/bin/env python3
"""Pokédex completion audit: which species can a single player obtain without
trading with another cartridge?

Sources read from the repo: wild grass/water tables, good/super rod tables (old
rod = Magikarp), gifts (`lb bc, MON, level` + GivePokemon in scripts/), static
encounters (map objects with a species), in-game trades, Game Corner prizes,
then evolutions (level, item, stat, trade with the Cable Link) applied until
nothing changes.

Each source is tagged "many" (can be obtained repeatedly) or "once". A branching
evolution (Eevee, Tyrogue, Poliwhirl, Slowpoke, Gloom...) needs as many copies of
the base species as it has branches, so a "once" base only unlocks one branch.

Usage: audit_dex.py            (prints the report; see docs/pokedex-completion.md)
"""
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def text(p):
    return (ROOT / p).read_text()


def species_list():
    dex = re.findall(r"^\tconst DEX_(\w+)\s*; (\d+)$", text("constants/pokedex_constants.asm"), re.M)
    return {name: int(n) for name, n in dex}


def main():
    dex = species_list()
    mons = set(dex)
    sources = defaultdict(set)   # species -> {"wild", "rod", ...}
    many = set()

    def add(mon, how, repeat):
        if mon in mons:
            sources[mon].add(how)
            if repeat:
                many.add(mon)

    # wild grass / water
    for f in sorted((ROOT / "data/wild/maps").glob("*.asm")):
        for mon in re.findall(r"^\tdb +\d+, (\w+)", f.read_text(), re.M):
            add(mon, f"wild:{f.stem}", True)
    # rods
    add("MAGIKARP", "old rod", True)
    for f in ("data/wild/good_rod.asm", "data/wild/super_rod.asm"):
        for mon in re.findall(r"^\tdb +\d+, (\w+)", text(f), re.M):
            add(mon, "rod", True)
    # gifts
    for f in sorted((ROOT / "scripts").glob("*.asm")):
        s = f.read_text()
        for mon, _ in re.findall(r"lb bc, (\w+), (\d+)\n(?:.*\n){0,3}?\s*call GivePokemon", s):
            add(mon, f"gift:{f.stem}", False)
    # one-of-N choices: only the first counts, the others need another source
    add("BULBASAUR", "starter (one of three)", False)
    add("OMANYTE", "fossil (Mt. Moon, one of two)", False)
    if "EVENT_GOT_OTHER_FOSSIL" in text("scripts/CinnabarLabFossilRoom.asm"):
        add("KABUTO", "fossil (Cinnabar Lab, post-game: the other one)", False)
    add("AERODACTYL", "fossil (Old Amber)", False)
    # static encounters (map objects with a species and a level)
    for f in sorted((ROOT / "data/maps/objects").glob("*.asm")):
        for mon in re.findall(r"object_event .*?, (\w+), \d+$", f.read_text(), re.M):
            if mon in mons:
                add(mon, f"static:{f.stem}", False)
    for mon in ("SNORLAX",):
        add(mon, "static (Routes 12 / 16)", False)
    for mon in ("VOLTORB", "ELECTRODE"):
        add(mon, "static (Power Plant)", False)
    # in-game trades: received species, once each
    for give, get in re.findall(r"^\tnpctrade (\w+), +(\w+),", text("data/events/trades.asm"), re.M):
        add(get, f"trade for {give}", False)
    # Game Corner prizes: buyable repeatedly
    prizes = text("data/events/prizes.asm")
    for block in re.findall(r"PrizeMenuMon\dEntries:\n((?:\tdb \w+\n)+)", prizes):
        for mon in re.findall(r"\tdb (\w+)", block):
            add(mon, "game corner", True)

    # evolutions
    evos = defaultdict(list)  # base -> [(method, target)]
    cur = None
    for line in text("data/pokemon/evos_moves.asm").splitlines():
        m = re.match(r"^(\w+)EvosMoves:", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^\tdb (EVOLVE_\w+), (.*)$", line)
        if m and cur:
            method = m.group(1)
            continue
        m = re.match(r"^\tevo_species (\w+)$", line)  # 11.4 d: the species of the entry, on the next line
        if m and cur:
            evos[cur].append((method, m.group(1)))
    camel = {re.sub(r"_", "", n.title()).lower(): n for n in mons}

    def const_of(label):
        return camel.get(label.lower())

    obtainable = {m for m in sources}
    copies = {m: (99 if m in many else 1) for m in obtainable}
    changed = True
    while changed:
        changed = False
        for label, lst in evos.items():
            base = const_of(label)
            if base not in obtainable:
                continue
            branches = sorted({t for _, t in lst})
            for i, target in enumerate(branches):
                # with one copy of the base, only the first branch is reachable
                if copies[base] > i and target not in obtainable:
                    obtainable.add(target)
                    copies[target] = copies[base]
                    sources[target].add(f"evolves from {base}")
                    changed = True

    missing = sorted((dex[m], m) for m in mons if m not in obtainable)
    print(f"obtainable: {len(obtainable)}/{len(mons)}")
    print("missing:")
    for n, m in missing:
        print(f"  {n:3d} {m}")
    print("branching evolutions limited by a single copy:")
    for label, lst in evos.items():
        base = const_of(label)
        branches = sorted({t for _, t in lst})
        if base in obtainable and len(branches) > copies.get(base, 0):
            print(f"  {base} ({copies[base]} copy) -> {branches}")
    print("once-only species:")
    for m in sorted(obtainable - many, key=lambda m: dex[m]):
        if not any(s.startswith("evolves") for s in sources[m]):
            print(f"  {dex[m]:3d} {m:12s} {sorted(sources[m])}")


if __name__ == "__main__":
    main()
