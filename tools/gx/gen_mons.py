#!/usr/bin/env python3
"""Add the GX species (Pokédex 153+) to every Pokémon table of the game, from
PokeAPI data (latest generation) and the sprites converted by convert_sprites.py.

Also adds the new evolutions of Gen 1 species and inserts the GX moves into the
Gen 1 level-up learnsets. Run once on a tree that only has Steelix; it refuses to
run twice.

Note (B5.3): the names, Pokédex categories and Pokédex texts these data files hold were translated to
French by hand afterwards (the tables below are the English source). Regenerating would bring the English
back: the tables are one-shot and the generated files are now hand-maintained.

Usage: gen_mons.py <pokeapi csv dir> <palettes.json>
"""
import csv
import json
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_moves import NEW_MOVES  # noqa: E402
from gx_dex import EXTRA  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

# --------------------------------------------------------------------------
# Species definitions (GX dex order, after STEELIX)
#   name: displayed name (max 10)
#   icon: Gen 1 party icon family
#   pal: "new" (own GBC palette from palettes.json) or an existing PAL_*
#   cry: ("gen2",) = Crystal cry of the same species, or (base species, dpitch, dlength)
#   evos: evolutions of this species
# --------------------------------------------------------------------------
L, I, S, H = "LEVEL", "ITEM", "STAT", "HAPPINESS"
SPECIES = {
    "PICHU":      dict(name="PICHU", icon="ICON_FAIRY", pal="PAL_PIKACHU", cry=("gen2",), evos=[(H, "TR_ANYTIME", "PIKACHU")]),
    "CLEFFA":     dict(name="CLEFFA", icon="ICON_FAIRY", pal="PAL_CLEFAIRY", cry=("gen2",), evos=[(H, "TR_ANYTIME", "CLEFAIRY")]),
    "IGGLYBUFF":  dict(name="IGGLYBUFF", icon="ICON_FAIRY", pal="PAL_JIGGLYPUFF", cry=("gen2",), evos=[(H, "TR_ANYTIME", "JIGGLYPUFF")]),
    "CROBAT":     dict(name="CROBAT", icon="ICON_MON", pal="new", cry=("gen2",), evos=[]),
    "BELLOSSOM":  dict(name="BELLOSSOM", icon="ICON_GRASS", pal="new", cry=("gen2",), evos=[]),
    "POLITOED":   dict(name="POLITOED", icon="ICON_MON", pal="new", cry=("gen2",), evos=[]),
    "ESPEON":     dict(name="ESPEON", icon="ICON_QUADRUPED", pal="PAL_DITTO", cry=("gen2",), evos=[]),
    "UMBREON":    dict(name="UMBREON", icon="ICON_QUADRUPED", pal="new", cry=("gen2",), evos=[]),
    "SLOWKING":   dict(name="SLOWKING", icon="ICON_MON", pal="PAL_LICKITUNG", cry=("gen2",), evos=[]),
    "SCIZOR":     dict(name="SCIZOR", icon="ICON_BUG", pal="PAL_POLIWAG", cry=("gen2",), evos=[]),
    "KINGDRA":    dict(name="KINGDRA", icon="ICON_WATER", pal="new", cry=("gen2",), evos=[]),
    "PORYGON2":   dict(name="PORYGON2", icon="ICON_MON", pal="PAL_PORYGON", cry=("gen2",), evos=[(I, "DUBIOUS_DISC", "PORYGON_Z")]),
    "TYROGUE":    dict(name="TYROGUE", icon="ICON_MON", pal="PAL_HITMONLEE", cry=("gen2",),
                       evos=[(S, 20, "ATK_GT_DEF", "HITMONLEE"), (S, 20, "ATK_LT_DEF", "HITMONCHAN"),
                             (S, 20, "ATK_EQ_DEF", "HITMONTOP")]),
    "HITMONTOP":  dict(name="HITMONTOP", icon="ICON_MON", pal="PAL_DRAGONITE", cry=("gen2",), evos=[]),
    "SMOOCHUM":   dict(name="SMOOCHUM", icon="ICON_MON", pal="new", cry=("gen2",), evos=[(L, 30, "JYNX")]),
    "ELEKID":     dict(name="ELEKID", icon="ICON_MON", pal="PAL_ELECTABUZZ", cry=("gen2",), evos=[(L, 30, "ELECTABUZZ")]),
    "MAGBY":      dict(name="MAGBY", icon="ICON_MON", pal="PAL_MAGMAR", cry=("gen2",), evos=[(L, 30, "MAGMAR")]),
    "BLISSEY":    dict(name="BLISSEY", icon="ICON_FAIRY", pal="PAL_CHANSEY", cry=("gen2",), evos=[]),
    "LARVITAR":   dict(name="LARVITAR", icon="ICON_MON", pal="new", cry=("gen2",), evos=[(L, 30, "PUPITAR")]),
    "PUPITAR":    dict(name="PUPITAR", icon="ICON_BALL", pal="new", cry=("gen2",), evos=[(L, 55, "TYRANITAR")]),
    "TYRANITAR":  dict(name="TYRANITAR", icon="ICON_MON", pal="new", cry=("gen2",), evos=[]),
    "ARON":       dict(name="ARON", icon="ICON_QUADRUPED", pal="new", cry=("GEODUDE", 64, -32), evos=[(L, 32, "LAIRON")]),
    "LAIRON":     dict(name="LAIRON", icon="ICON_QUADRUPED", pal="PAL_ARON", cry=("ONIX", 16, 0), evos=[(L, 42, "AGGRON")]),
    "AGGRON":     dict(name="AGGRON", icon="ICON_MON", pal="PAL_ARON", cry=("RHYDON", -80, 64), evos=[]),
    "BAGON":      dict(name="BAGON", icon="ICON_MON", pal="PAL_GOLDUCK", cry=("DRATINI", 32, -16), evos=[(L, 30, "SHELGON")]),
    "SHELGON":    dict(name="SHELGON", icon="ICON_BALL", pal="new", cry=("DRAGONAIR", -32, 0), evos=[(L, 50, "SALAMENCE")]),
    "SALAMENCE":  dict(name="SALAMENCE", icon="ICON_SNAKE", pal="new", cry=("CHARIZARD", -64, 64), evos=[]),
    "MIME_JR":    dict(name="MIME JR.", icon="ICON_MON", pal="new", cry=("MR_MIME", 96, -32), evos=[(L, 18, "MR_MIME")]),
    "HAPPINY":    dict(name="HAPPINY", icon="ICON_FAIRY", pal="PAL_CHANSEY", cry=("CHANSEY", 80, -32), evos=[(I, "OVAL_STONE", "CHANSEY")]),
    "MUNCHLAX":   dict(name="MUNCHLAX", icon="ICON_MON", pal="PAL_SNORLAX", cry=("SNORLAX", 64, -32), evos=[(H, "TR_ANYTIME", "SNORLAX")]),
    "MAGNEZONE":  dict(name="MAGNEZONE", icon="ICON_BALL", pal="PAL_MAGNETON", cry=("MAGNETON", -32, 32), evos=[]),
    "LICKILICKY": dict(name="LICKILICKY", icon="ICON_MON", pal="PAL_LICKITUNG", cry=("LICKITUNG", -32, 32), evos=[]),
    "RHYPERIOR":  dict(name="RHYPERIOR", icon="ICON_MON", pal="PAL_RHYDON", cry=("RHYDON", -48, 48), evos=[]),
    "TANGROWTH":  dict(name="TANGROWTH", icon="ICON_GRASS", pal="new", cry=("TANGELA", -48, 48), evos=[]),
    "ELECTIVIRE": dict(name="ELECTIVIRE", icon="ICON_MON", pal="PAL_ELECTABUZZ", cry=("ELECTABUZZ", -48, 48), evos=[]),
    "MAGMORTAR":  dict(name="MAGMORTAR", icon="ICON_MON", pal="PAL_MAGMAR", cry=("MAGMAR", -48, 48), evos=[]),
    "LEAFEON":    dict(name="LEAFEON", icon="ICON_QUADRUPED", pal="new", cry=("EEVEE", -24, 64), evos=[]),
    "GLACEON":    dict(name="GLACEON", icon="ICON_QUADRUPED", pal="PAL_DRAGONAIR", cry=("EEVEE", 40, 64), evos=[]),
    "PORYGON_Z":  dict(name="PORYGON-Z", icon="ICON_MON", pal="new", cry=("PORYGON", -64, 64), evos=[]),
    "SYLVEON":    dict(name="SYLVEON", icon="ICON_QUADRUPED", pal="new", cry=("EEVEE", 72, 96), evos=[]),
    "ANNIHILAPE": dict(name="ANNIHILAPE", icon="ICON_MON", pal="new", cry=("PRIMEAPE", -64, 64), evos=[]),
}
# GBC palette key in palettes.json when it differs from the lowercase constant
PAL_SOURCE = {"PAL_ARON": "aron"}

# New evolutions of Gen 1 species (added before their "db 0")
GEN1_EVOS = {
    "GOLBAT": [(L, 35, "CROBAT")],
    "GLOOM": [(I, "SUN_STONE", "BELLOSSOM")],
    "POLIWHIRL": [(I, "KINGS_ROCK", "POLITOED")],
    "EEVEE": [(I, "SUN_STONE", "ESPEON"), (I, "MOON_STONE", "UMBREON"), (I, "LEAF_STONE", "LEAFEON"),
              (I, "ICE_STONE", "GLACEON"), (I, "SHINY_STONE", "SYLVEON")],
    "SLOWPOKE": [(I, "KINGS_ROCK", "SLOWKING")],
    "SCYTHER": [(I, "METAL_COAT", "SCIZOR")],
    "SEADRA": [(I, "DRAGON_SCALE", "KINGDRA")],
    "PORYGON": [(I, "UP_GRADE", "PORYGON2")],
    "CHANSEY": [(L, 40, "BLISSEY")],
    "MAGNETON": [(I, "THUNDER_STONE", "MAGNEZONE")],
    "LICKITUNG": [(L, 33, "LICKILICKY")],
    "RHYDON": [(I, "PROTECTOR", "RHYPERIOR")],
    "TANGELA": [(L, 33, "TANGROWTH")],
    "ELECTABUZZ": [(I, "ELECTIRIZER", "ELECTIVIRE")],
    "MAGMAR": [(I, "MAGMARIZER", "MAGMORTAR")],
    "PRIMEAPE": [(L, 35, "ANNIHILAPE")],
}

TYPES = {1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND", 6: "ROCK",
         7: "BUG", 8: "GHOST", 9: "STEEL", 10: "FIRE", 11: "WATER", 12: "GRASS",
         13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE", 16: "DRAGON", 17: "DARK", 18: "FAIRY"}
GROWTH = {1: "GROWTH_SLOW", 2: "GROWTH_MEDIUM_FAST", 3: "GROWTH_FAST", 4: "GROWTH_MEDIUM_SLOW",
          5: "GROWTH_SLOW", 6: "GROWTH_SLOW"}
# learnset source, most recent first (spin-offs and DLC subsets excluded)
VERSION_GROUPS = [25, 20, 23, 18, 17, 16, 15, 14, 11, 10, 9, 8, 7, 6, 5, 4, 3]
CLASSIC_PALS = ["PAL_REDMON", "PAL_CYANMON", "PAL_PURPLEMON", "PAL_BROWNMON", "PAL_GREENMON",
                "PAL_PINKMON", "PAL_YELLOWMON", "PAL_GRAYMON", "PAL_BLUEMON", "PAL_MEWMON"]
# species names too long for the 10-character Pokédex field
GENUS_FIX = {
    "MAGNEZONE": "MAGNETAREA", "ELECTIVIRE": "THUNDER", "SYLVEON": "INTERTWINE",
    "ANNIHILAPE": "RAGEMONKEY",
}


def read(csv_dir, name):
    return list(csv.DictReader(open(csv_dir / f"{name}.csv", encoding="utf-8")))


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def rep(path, old, new, count=1):
    p = ROOT / path
    s = p.read_text()
    assert s.count(old) == count, (path, old[:80], s.count(old))
    p.write_text(s.replace(old, new))


def evo_line(e):
    # 11.4 d: the species of an entry is a word (macros/data.asm: evo_species), on a line of its own
    if e[0] == L:
        return f"\tdb EVOLVE_LEVEL, {e[1]}\n\tevo_species {e[2]}\n"
    if e[0] == I:
        return f"\tdb EVOLVE_ITEM, {e[1]}, 1\n\tevo_species {e[2]}\n"
    if e[0] == H:
        return f"\tdb EVOLVE_HAPPINESS, {e[1]}\n\tevo_species {e[2]}\n"
    return f"\tdb EVOLVE_STAT, {e[1]}, {e[2]}\n\tevo_species {e[3]}\n"


# ------------------------------------------------------------------ text
def display_len(s):
    return len(s.replace("#", "POKé"))


def wrap(text, width=18):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}" if cur else w
        if display_len(cand) <= width:
            cur = cand
        else:
            if display_len(w) > width:
                return None
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def clean(text):
    t = " ".join(text.replace("\f", " ").replace("\n", " ").split())
    t = re.sub(r"POK[ÉéE]MON|Pok[ée]mon", "#MON", t)
    for a, b in (("’", "'"), ("‘", "'"), ("“", ""), ("”", ""), ('"', ""), ("—", "-"), ("–", "-"),
                 ("…", "..."), ("é", "é")):
        t = t.replace(a, b)
    return "".join(ch for ch in t if ch.isascii() or ch == "é")


def pick_dex_text(texts):
    """Most recent English text that fits 6 lines of 18 characters."""
    for t in texts:
        lines = wrap(clean(t))
        if lines and len(lines) <= 6:
            return lines
    # fallback: first sentences of the most recent one
    sentences = re.split(r"(?<=[.!?]) ", clean(texts[0]))
    while sentences:
        lines = wrap(" ".join(sentences))
        if lines and len(lines) <= 6:
            return lines
        sentences.pop()
    raise ValueError(texts[0])


# ------------------------------------------------------------------ main
def main():
    csv_dir, pal_json = Path(sys.argv[1]), Path(sys.argv[2])
    gbc_pals = json.loads(pal_json.read_text())
    assert "PICHU" not in (ROOT / "constants/pokemon_constants.asm").read_text(), "already applied"

    species = {int(r["id"]): r for r in read(csv_dir, "pokemon_species")}
    pokemon = {int(r["species_id"]): r for r in read(csv_dir, "pokemon") if r["is_default"] == "1"}
    stats, types = {}, {}
    for r in read(csv_dir, "pokemon_stats"):
        stats.setdefault(int(r["pokemon_id"]), {})[int(r["stat_id"])] = int(r["base_stat"])
    for r in read(csv_dir, "pokemon_types"):
        types.setdefault(int(r["pokemon_id"]), []).append((int(r["slot"]), int(r["type_id"])))
    genus = {int(r["pokemon_species_id"]): r["genus"] for r in read(csv_dir, "pokemon_species_names")
             if r["local_language_id"] == "9"}
    version_order = {int(r["id"]): int(r["id"]) for r in read(csv_dir, "versions")}
    flavor = {}
    for r in read(csv_dir, "pokemon_species_flavor_text"):
        if r["language_id"] == "9":
            flavor.setdefault(int(r["species_id"]), []).append((version_order[int(r["version_id"])], r["flavor_text"]))
    learn = {}
    for r in read(csv_dir, "pokemon_moves"):
        learn.setdefault(int(r["pokemon_id"]), []).append(
            (int(r["version_group_id"]), int(r["move_id"]), int(r["pokemon_move_method_id"]), int(r["level"] or 0)))

    # move id (PokeAPI) -> constant, for every move that exists in the game
    move_consts = re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$",
                             (ROOT / "constants/move_constants.asm").read_text(), re.M)
    pokeapi_moves = {r["identifier"]: int(r["id"]) for r in read(csv_dir, "moves")}
    move_of = {}
    for name, h in move_consts:
        if int(h, 16) <= 165:
            move_of[int(h, 16)] = name
    for const, _, ident, _, _ in NEW_MOVES:
        move_of[pokeapi_moves[ident]] = const
    tm_moves = re.findall(r"^\tadd_(?:tm|hm) +(\w+)", (ROOT / "constants/item_constants.asm").read_text(), re.M)

    def learnset(pid):
        rows = learn.get(pid, [])
        groups = {g for g, _, m, _ in rows if m == 1}
        vg = next(g for g in VERSION_GROUPS if g in groups)
        lv = sorted({(max(1, lvl), move_of[mid]) for g, mid, m, lvl in rows
                     if g == vg and m == 1 and mid in move_of})
        tms = [t for t in tm_moves if any(move_of.get(mid) == t for _, mid, _, _ in rows)]
        return lv, tms

    # ---------------------------------------------------------- indexes
    pc = (ROOT / "constants/pokemon_constants.asm").read_text()
    skips = [int(h, 16) for h in re.findall(r"^\tconst_skip\s*; \$([0-9A-F]{2})$", pc, re.M)]
    new_consts = [c for c, _ in EXTRA[1:]]  # STEELIX already in the game
    assert len(new_consts) == len(SPECIES)
    last = int(re.findall(r"^\tconst \w+\s*; \$([0-9A-F]{2})$", pc, re.M)[-1], 16)
    slots = skips + list(range(last + 1, last + 1 + len(new_consts) - len(skips)))
    assert max(slots) < 255, "Pokémon indexes must stay below OPPONENT_TRAINER ($ff, the wCurOpponent marker of a trainer)"
    # EGG (NUM_POKEMON_INDEXES + 1, $C5) is an id the saves hold: no new species may take it (nor $00 or $FF)
    egg = last + 1  # DEF EGG EQU NUM_POKEMON_INDEXES + 1
    assert egg not in slots and 0 not in slots, f"a slot would take the EGG id ${egg:02X}: species past it go above $100 (Lot 11.4)"
    index_of = dict(zip(new_consts, slots))
    for c, i in index_of.items():
        if i <= last:
            pc = re.sub(rf"^\tconst_skip(\s*); \${i:02X}$", f"\tconst {c:18s} ; ${i:02X}", pc, count=1, flags=re.M)
    tail = "".join(f"\tconst {c:18s} ; ${i:02X}\n" for c, i in index_of.items() if i > last)
    last_line = f"\tconst VICTREEBEL         ; ${last:02X}\n"
    assert last_line in pc
    pc = pc.replace(last_line, last_line + tail, 1)
    (ROOT / "constants/pokemon_constants.asm").write_text(pc)

    # pokedex constants
    rep("constants/pokedex_constants.asm", "\tconst DEX_STEELIX    ; 152\n",
        "\tconst DEX_STEELIX    ; 152\n" + "".join(
            f"\tconst DEX_{c:10s} ; {153 + n}\n" for n, c in enumerate(new_consts)))

    # ---------------------------------------------------------- index tables
    def by_index(path, start_marker, end_marker, line_for):
        p = ROOT / path
        s = p.read_text()
        a = s.index(start_marker) + len(start_marker)
        b = s.index(end_marker, a)
        lines = s[a:b].splitlines(keepends=True)
        entries = [k for k, l in enumerate(lines) if l.strip() and not l.strip().startswith(";")]
        for c, i in index_of.items():
            if i <= last:
                lines[entries[i - 1]] = line_for(c)
        lines += [line_for(c) for c, i in index_of.items() if i > last]
        p.write_text(s[:a] + "".join(lines) + s[b:])

    by_index("data/pokemon/names.asm", "table_width NAME_LENGTH - 1, MonsterNames\n", "\tassert_table_length",
             lambda c: f'\tdb "{(SPECIES[c]["name"] + "@" * 10)[:10]}"\n')
    by_index("data/pokemon/dex_order.asm", "table_width 1\n", "\tassert_table_length",
             lambda c: f"\tdb DEX_{c}\n")
    by_index("data/pokemon/dex_entries.asm", "table_width 2\n", "\tassert_table_length",
             lambda c: f"\tdw {camel(c)}DexEntry\n")
    # evos pointer table: MissingNo blocks are replaced in place below
    evos_path = ROOT / "data/pokemon/evos_moves.asm"
    evos = evos_path.read_text()
    ptr_start = evos.index("EvosMovesPointerTable:")
    ptr_end = evos.index("\tassert_table_length NUM_POKEMON_INDEXES", ptr_start)
    ptr_lines = evos[ptr_start:ptr_end].splitlines(keepends=True)
    ptr_entries = [k for k, l in enumerate(ptr_lines) if l.startswith("\tdw ")]
    gen1_label = {}  # const -> evos label, from the pointer table and the constants
    all_consts = re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]{2})$",
                            (ROOT / "constants/pokemon_constants.asm").read_text(), re.M)
    const_at = {int(h, 16): c for c, h in all_consts}

    new_blocks_tail = ""
    for c, i in index_of.items():
        lv, tms = learnset(int(pokemon[[n for k, n in EXTRA if k == c][0]]["id"]))
        block = f"{camel(c)}EvosMoves:\n; Evolutions\n" + "".join(evo_line(e) for e in SPECIES[c]["evos"]) + \
            "\tdb 0\n; Learnset\n" + "".join(f"\tdb {l}, {m}\n" for l, m in lv if l > 1) + "\tdb 0\n"
        SPECIES[c]["learn"], SPECIES[c]["tms"] = lv, tms
        if i <= last:
            old_label = ptr_lines[ptr_entries[i - 1]].split()[1]
            assert old_label.startswith("MissingNo"), old_label
            ptr_lines[ptr_entries[i - 1]] = f"\tdw {camel(c)}EvosMoves\n"
            evos = evos.replace(f"{old_label}:\n; Evolutions\n\tdb 0\n; Learnset\n\tdb 0\n", block, 1)
        else:
            ptr_lines.append(f"\tdw {camel(c)}EvosMoves\n")
            new_blocks_tail += "\n" + block
    evos = evos[:ptr_start] + "".join(ptr_lines) + evos[ptr_end:]
    evos = evos.rstrip("\n") + "\n" + new_blocks_tail
    for idx, line_no in enumerate(ptr_entries):
        c = const_at.get(idx + 1)
        if c:
            gen1_label[c] = ptr_lines[line_no].split()[1]

    # Gen 1 evolutions
    for c, add in GEN1_EVOS.items():
        label = gen1_label[c]
        m = re.search(rf"^{label}:\n; Evolutions\n((?:[ \t]+db EVOLVE.*\n)*)[ \t]+db 0\n", evos, re.M)
        assert m, label
        evos = evos[:m.start(1)] + m.group(1) + "".join(evo_line(e) for e in add) + evos[m.end(1):]

    # GX moves in Gen 1 learnsets (latest level-up data)
    gx_move_consts = {c for c, *_ in NEW_MOVES}
    added_moves = []
    dex_consts = re.findall(r"^\tconst DEX_(\w+)\s*; (\d+)$", (ROOT / "constants/pokedex_constants.asm").read_text(), re.M)
    for name, num in dex_consts:
        num = int(num)
        if num > 152 or name not in gen1_label:
            continue
        national = num if num <= 151 else 208
        lv, _ = learnset(int(pokemon[national]["id"]))
        extra = [(l, m) for l, m in lv if m in gx_move_consts and l > 1]
        if not extra:
            continue
        label = gen1_label[name]
        m = re.search(rf"^{label}:\n; Evolutions\n(?:.*\n)*?; Learnset\n((?:[ \t]+db \d+, \w+\n)*)[ \t]+db 0\n", evos, re.M)
        assert m, label
        cur = [(int(a), b) for a, b in re.findall(r"db (\d+), (\w+)", m.group(1))]
        merged = sorted(set(cur + extra))
        evos = evos[:m.start(1)] + "".join(f"\tdb {a}, {b}\n" for a, b in merged) + evos[m.end(1):]
        added_moves.append(f"{name}: " + ", ".join(f"{b} {a}" for a, b in extra))
    evos_path.write_text(evos)

    # ---------------------------------------------------------- base stats
    inc = ""
    for n, c in enumerate(new_consts):
        national = dict(EXTRA)[c]
        pid = int(pokemon[national]["id"])
        st, sp = stats[pid], species[national]
        ty = [TYPES[t] for _, t in sorted(types[pid])]
        if len(ty) == 1:
            ty *= 2
        lv1 = [m for l, m in SPECIES[c]["learn"] if l == 1][:4]
        lv1 += ["NO_MOVE"] * (4 - len(lv1))
        tms = SPECIES[c]["tms"]
        tm_text = ""
        if tms:
            rows = [tms[k:k + 5] for k in range(0, len(tms), 5)]
            tm_text = "\ttmhm " + ", \\\n\t     ".join(", ".join(row) for row in rows) + "\n"
        else:
            tm_text = "\ttmhm\n"
        cm = camel(c)
        lower = c.lower()
        (ROOT / f"data/pokemon/base_stats/{lower}.asm").write_text(f"""\tdb DEX_{c} ; pokedex id

\tdb {st[1]:3d}, {st[2]:3d}, {st[3]:3d}, {st[6]:3d}, {st[4]:3d}
\t;   hp  atk  def  spd  spc

\tdb {ty[0]}, {ty[1]} ; type
\tdb {int(sp['capture_rate'])} ; catch rate
\tdb {min(255, int(pokemon[national]['base_experience'] or 100))} ; base exp

\tINCBIN "gfx/pokemon/gsfront/{lower}.pic", 0, 1 ; sprite dimensions
\tdw {cm}PicFront, {cm}PicBack

\tdb {", ".join(lv1)} ; level 1 learnset
\tdb {GROWTH[int(sp['growth_rate_id'])]} ; growth rate

\t; tm/hm learnset
{tm_text}\t; end

\tdb BANK({cm}PicFront)
\tassert BANK({cm}PicFront) == BANK({cm}PicBack)
""")
        inc += f'INCLUDE "data/pokemon/base_stats/{lower}.asm"\n'
    rep("data/pokemon/base_stats.asm", 'INCLUDE "data/pokemon/base_stats/steelix.asm"\n',
        'INCLUDE "data/pokemon/base_stats/steelix.asm"\n' + inc)

    # ---------------------------------------------------------- pics
    pics = "; GX species (Pokédex 153+): one section per species so that front and back\n" \
           "; pics share a bank. Used by every sprite style.\n"
    gen1_red, gen1_yellow = "", ""
    for c in new_consts:
        cm, lower = camel(c), c.lower()
        pics += f'\nSECTION "GX Pics {cm}", ROMX\n{cm}PicFront:: INCBIN "gfx/pokemon/gsfront/{lower}.pic"\n' \
                f'{cm}PicBack::  INCBIN "gfx/pokemon/gsback/{lower}b.pic"\n'
        entry = f'\tINCBIN "gfx/pokemon/gsfront/{lower}.pic", 0, 1 ; sprite dimensions\n' \
                f"\tgen1_mon_pics {cm}PicFront, {cm}PicBack\n"
        gen1_red += entry
        gen1_yellow += entry
    (ROOT / "gfx/pics_gx.asm").write_text(pics)
    p = ROOT / "gfx/pics.asm"
    s = p.read_text()
    if 'INCLUDE "gfx/pics_gx.asm"' not in s:
        p.write_text(s.rstrip("\n") + '\n\nINCLUDE "gfx/pics_gx.asm"\n')
    g1 = (ROOT / "data/pokemon/gen1_pics.asm").read_text()
    marker = "\tgen1_mon_pics SteelixPicFrontRed, SteelixPicBackGen1\n"
    g1 = g1.replace(marker, marker + gen1_red, 1)
    marker = "\tgen1_mon_pics SteelixPicFrontYellow, SteelixPicBackGen1\n"
    g1 = g1.replace(marker, marker + gen1_yellow, 1)
    (ROOT / "data/pokemon/gen1_pics.asm").write_text(g1)

    # ---------------------------------------------------------- palettes
    new_pals = []
    for c in new_consts:
        if SPECIES[c]["pal"] == "new":
            new_pals.append(f"PAL_{c}")
            SPECIES[c]["pal"] = f"PAL_{c}"
    pc_text = (ROOT / "constants/palette_constants.asm").read_text()
    used = len(re.findall(r"^\s*const PAL_\w+", pc_text, re.M))
    assert used + len(new_pals) <= 0xff, f"too many palettes: {used + len(new_pals)}"
    rep("constants/palette_constants.asm", "    \tconst PAL_STEELIX       ; $EC\n",
        "    \tconst PAL_STEELIX       ; $EC\n" + "".join(
            f"    \tconst {p:17s} ; ${0xED + n:02X}\n" for n, p in enumerate(new_pals)))
    rgb_lines = ""
    for p in new_pals:
        key = PAL_SOURCE.get(p, p[4:].lower())
        light, dark = gbc_pals[key]
        rgb_lines += "    \tRGB 31,31,31, {:02d},{:02d},{:02d}, {:02d},{:02d},{:02d}, 00,00,00 ; {}\n".format(
            *light, *dark, p)
    rep("data/sgb/sgb_palettes.asm",
        "    \tRGB 31,31,31, 17,15,26, 12,08,12, 00,00,00 ; PAL_STEELIX\n",
        "    \tRGB 31,31,31, 17,15,26, 12,08,12, 00,00,00 ; PAL_STEELIX\n" + rgb_lines)

    # classic (RED / YELLOW style) palettes: nearest Gen 1 color family
    sgb = (ROOT / "data/sgb/sgb_palettes.asm").read_text()
    classic = {}
    for name in CLASSIC_PALS:
        m = re.search(rf"RGB\s*31,\s*31,\s*31,\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),"
                      rf"\s*00,\s*00,\s*00\s*;\s*{name}\b", sgb)
        classic[name] = [int(x) for x in m.groups()] if m else None
    gen2_rows, gen1_rows = "", ""
    for c in new_consts:
        gen2_rows += f"\tdb {SPECIES[c]['pal']}\n"
        key = c.lower() if c.lower() in gbc_pals else None
        light = gbc_pals[key][0] if key else [20, 20, 20]
        best = min((n for n in classic if classic[n]),
                   key=lambda n: sum((a - b) ** 2 for a, b in zip(light, classic[n][:3])))
        gen1_rows += f"\tdb {best:13s} ; {c}\n"
    rep("data/pokemon/palettes.asm", "\tdb PAL_STEELIX\n", "\tdb PAL_STEELIX\n" + gen2_rows)
    rep("data/pokemon/palettes.asm", "\tdb PAL_MEWMON    ; STEELIX\n", "\tdb PAL_MEWMON    ; STEELIX\n" + gen1_rows)

    # ---------------------------------------------------------- icons, cries
    rep("data/pokemon/menu_icons.asm", "\tnybble ICON_SNAKE     ; Steelix\n",
        "\tnybble ICON_SNAKE     ; Steelix\n" + "".join(
            f"\tnybble {SPECIES[c]['icon']:14s} ; {SPECIES[c]['name'].title()}\n" for c in new_consts))
    cries = (ROOT / "crysaudio/cry_headers.asm").read_text()
    first_table = cries[:cries.index("\tassert_table_length NUM_POKEMON")]
    gen1_cries = re.findall(r"^\tmon_cry (\w+),\s*(-?\d+),\s*(\d+) ; (\w+)$", first_table, re.M)
    gen1_by_dex = {n + 1: v for n, v in enumerate(gen1_cries)}
    gen2_cries = {name: (base, int(p), int(l)) for base, p, l, name in
                  re.findall(r"^\tmon_cry (\w+),\s*(-?\d+),\s*(\d+) ; (\w+)$",
                             cries[cries.index("\tassert_table_length NUM_POKEMON"):], re.M)}
    dex_num = {name: int(num) for name, num in dex_consts}
    cry_rows = ""
    for c in new_consts:
        spec = SPECIES[c]["cry"]
        if spec[0] == "gen2":
            base, p, l = gen2_cries[c]
        else:
            b = gen1_by_dex[dex_num[spec[0]]]
            base, p, l = b[0], int(b[1]) + spec[1], int(b[2]) + spec[2]
        cry_rows += f"\tmon_cry {base + ',':16s}{p:5d}, {l:4d} ; {c}\n"
    rep("crysaudio/cry_headers.asm", "\tmon_cry CRY_TYPHLOSION,  239,  247 ; STEELIX\n\tassert_table_length NUM_POKEMON\n",
        "\tmon_cry CRY_TYPHLOSION,  239,  247 ; STEELIX\n" + cry_rows + "\tassert_table_length NUM_POKEMON\n")

    # ---------------------------------------------------------- pokédex
    entries, texts = "", ""
    for c in new_consts:
        national = dict(EXTRA)[c]
        cm = camel(c)
        g = GENUS_FIX.get(c) or genus[national].replace(" Pokémon", "").upper()
        assert len(g) <= 10, (c, g)
        height_dm, weight_hg = int(pokemon[national]["height"]), int(pokemon[national]["weight"])  # French dex units
        texts_all = [t for _, t in sorted(flavor[national], reverse=True)]
        lines = pick_dex_text(texts_all)
        p1, p2 = lines[:3], lines[3:]  # a short entry fits on one page
        entries += f'{cm}DexEntry:\n\tdb "{g}@"\n\tdb {height_dm}\n\tdw {weight_hg}\n' \
                   f"\ttext_far _{cm}DexEntry\n\ttext_end\n\n"
        body = f'\ttext "{p1[0]}"\n' + "".join(f'\tnext "{l}"\n' for l in p1[1:])
        if p2:
            body += f'\n\tpage "{p2[0]}"\n' + "".join(f'\tnext "{l}"\n' for l in p2[1:])
        texts += f"\n_{cm}DexEntry::\n{body}\tdex\n"
    rep("data/pokemon/dex_entries.asm", "MissingNoDexEntry:\n", entries + "MissingNoDexEntry:\n")
    p = ROOT / "data/pokemon/dex_text.asm"
    p.write_text(p.read_text().rstrip("\n") + "\n" + texts)

    print("indexes:", {c: f"${i:02X}" for c, i in index_of.items()})
    print("new palettes:", new_pals)
    print("GX moves added to Gen 1 learnsets:\n  " + "\n  ".join(added_moves))


if __name__ == "__main__":
    main()
